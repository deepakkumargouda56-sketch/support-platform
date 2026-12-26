from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Conversation, Ticket, User

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.get("")
def list_tickets(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    tickets = db.scalars(
        select(Ticket)
        .where(Ticket.company_id == user.company_id, Ticket.status != "closed")
        .order_by(Ticket.id)
    )
    return [
        {"id": t.id, "conversation_id": t.conversation_id, "status": t.status, "agent_id": t.agent_id}
        for t in tickets
    ]


@router.post("/{ticket_id}/accept")
def accept(ticket_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    result = db.execute(
        update(Ticket)
        .where(Ticket.id == ticket_id, Ticket.company_id == user.company_id, Ticket.status == "open")
        .values(status="assigned", agent_id=user.id)
    )
    if result.rowcount == 0:
        raise HTTPException(409, "Ticket is not available")

    ticket = db.get(Ticket, ticket_id)
    db.get(Conversation, ticket.conversation_id).status = "human"
    db.commit()
    return {"id": ticket.id, "status": ticket.status}

@router.post("/{ticket_id}/close")
def close(ticket_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ticket = db.get(Ticket, ticket_id)
    if (
        ticket is None
        or ticket.company_id != user.company_id
        or ticket.agent_id != user.id
        or ticket.status != "assigned"
    ):
        raise HTTPException(404, "Ticket not found")

    ticket.status = "closed"
    db.get(Conversation, ticket.conversation_id).status = "ai"  # AI takes over again
    db.commit()
    return {"id": ticket.id, "status": ticket.status}