from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai import FALLBACK, embed, generate_answer
from app.database import get_db
from app.dependencies import get_current_user
from app.models import Chunk, User
from app.schemas import AskRequest

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/ask")
def ask(data: AskRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        vector = embed([data.question], "RETRIEVAL_QUERY")[0]
        chunks = db.scalars(
            select(Chunk.content)
            .where(Chunk.company_id == user.company_id, Chunk.embedding.is_not(None))
            .order_by(Chunk.embedding.cosine_distance(vector))
            .limit(4)
        ).all()
        answer = generate_answer(data.question, chunks) if chunks else FALLBACK
    except Exception as error:
        print("AI failed:", error)
        raise HTTPException(502, "AI service failed, try again")

    return {"answer": answer, "needs_human": FALLBACK in answer}