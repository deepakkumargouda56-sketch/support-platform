from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai import FALLBACK, embed, generate_answer
from app.models import Chunk


def answer_question(db: Session, company_id: int, question: str) -> str:
    vector = embed([question], "RETRIEVAL_QUERY")[0]
    chunks = db.scalars(
        select(Chunk.content)
        .where(Chunk.company_id == company_id, Chunk.embedding.is_not(None))
        .order_by(Chunk.embedding.cosine_distance(vector))
        .limit(4)
    ).all()
    return generate_answer(question, chunks) if chunks else FALLBACK