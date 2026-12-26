import jwt
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import select

from app import manager
from app.ai import FALLBACK
from app.answering import answer_question
from app.database import SessionLocal, settings
from app.models import Company, Conversation, Message, Ticket
import time

from app.ratelimit import allow

router = APIRouter()


def to_dict(message):
    return {"id": message.id, "sender": message.sender_type, "content": message.content}


def save_message(db, conversation_id, sender, content):
    message = Message(conversation_id=conversation_id, sender_type=sender, content=content)
    db.add(message)
    db.commit()
    return to_dict(message)


def get_history(db, conversation_id):
    rows = db.scalars(
        select(Message).where(Message.conversation_id == conversation_id).order_by(Message.id)
    )
    return [to_dict(m) for m in rows]


def open_chat(widget_key, visitor_id):
    with SessionLocal() as db:
        company = db.scalar(select(Company).where(Company.widget_key == widget_key))
        if company is None:
            return None
        convo = db.scalar(
            select(Conversation).where(
                Conversation.company_id == company.id,
                Conversation.visitor_id == visitor_id,
                Conversation.status != "closed",
            )
        )
        if convo is None:
            convo = Conversation(company_id=company.id, visitor_id=visitor_id)
            db.add(convo)
            db.commit()
        return convo.id, get_history(db, convo.id)


def open_agent_chat(token, conversation_id):
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
    except jwt.InvalidTokenError:
        return None
    with SessionLocal() as db:
        ticket = db.scalar(
            select(Ticket).where(
                Ticket.conversation_id == conversation_id,
                Ticket.agent_id == int(payload["sub"]),
                Ticket.status == "assigned",
            )
        )
        if ticket is None:
            return None
        return get_history(db, conversation_id)


def add_message(conversation_id, sender, content):
    with SessionLocal() as db:
        return save_message(db, conversation_id, sender, content)


def add_ai_reply(conversation_id, question):
    with SessionLocal() as db:
        convo = db.get(Conversation, conversation_id)
        if convo.status == "human":
            return None
        try:
            answer = answer_question(db, convo.company_id, question)
        except Exception as error:
            print("AI failed:", error)
            answer = "Sorry, something went wrong. Please try again."
        if FALLBACK in answer:
            convo.status = "waiting"
            existing = db.scalar(
                select(Ticket).where(Ticket.conversation_id == convo.id, Ticket.status != "closed")
            )
            if existing is None:
                db.add(Ticket(company_id=convo.company_id, conversation_id=convo.id))
        return save_message(db, convo.id, "ai", answer)


@router.websocket("/ws/visitor/{widget_key}")
async def visitor_chat(ws: WebSocket, widget_key: str):
    await ws.accept()
    conversation_id = None
    try:
        visitor_id = str((await ws.receive_json()).get("visitor_id", ""))
        chat = None
        if 10 <= len(visitor_id) <= 64:
            chat = await run_in_threadpool(open_chat, widget_key, visitor_id)
        if chat is None:
            await ws.close(code=1008)
            return

        conversation_id, history = chat
        await ws.send_json({"type": "history", "messages": history})
        manager.join(conversation_id, ws)

        while True:
            data = await ws.receive_json()
            content = str(data.get("content", "")).strip()[:500]
            if not content:
                continue
            if not allow(f"chat:{ws.client.host}", 10, 60):
                notice = {"id": f"limit-{time.time()}", "sender": "ai",
                          "content": "Too many messages. Please wait a minute."}
                await ws.send_json({"type": "message", "message": notice})
                continue
            message = await run_in_threadpool(add_message, conversation_id, "visitor", content)
            await manager.broadcast(conversation_id, {"type": "message", "message": message})
            await ws.send_json({"type": "typing"})
            reply = await run_in_threadpool(add_ai_reply, conversation_id, content)
            if reply:
                await manager.broadcast(conversation_id, {"type": "message", "message": reply})
            else:
                await ws.send_json({"type": "idle"})
    except WebSocketDisconnect:
        pass
    finally:
        if conversation_id:
            manager.leave(conversation_id, ws)


@router.websocket("/ws/agent/{conversation_id}")
async def agent_chat(ws: WebSocket, conversation_id: int):
    await ws.accept()
    try:
        token = str((await ws.receive_json()).get("token", ""))
        history = await run_in_threadpool(open_agent_chat, token, conversation_id)
        if history is None:
            await ws.close(code=1008)
            return

        await ws.send_json({"type": "history", "messages": history})
        manager.join(conversation_id, ws)

        while True:
            data = await ws.receive_json()
            content = str(data.get("content", "")).strip()[:500]
            if not content:
                continue
            message = await run_in_threadpool(add_message, conversation_id, "agent", content)
            await manager.broadcast(conversation_id, {"type": "message", "message": message})
    except WebSocketDisconnect:
        pass
    finally:
        manager.leave(conversation_id, ws)