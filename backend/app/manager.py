from fastapi import WebSocket

rooms: dict[int, set[WebSocket]] = {}


def join(conversation_id: int, ws: WebSocket):
    rooms.setdefault(conversation_id, set()).add(ws)


def leave(conversation_id: int, ws: WebSocket):
    rooms.get(conversation_id, set()).discard(ws)


async def broadcast(conversation_id: int, data: dict):
    for ws in list(rooms.get(conversation_id, ())):
        try:
            await ws.send_json(data)
        except Exception:
            leave(conversation_id, ws)