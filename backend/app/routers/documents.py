from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.ai import embed
from app.database import get_db
from app.dependencies import require_admin
from app.models import Chunk, Document, User
from app.processing import chunk_text, extract_text

router = APIRouter(prefix="/documents", tags=["documents"])
MAX_SIZE = 5 * 1024 * 1024  # 5 MB


@router.post("", status_code=201)
def upload(file: UploadFile, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    if not file.filename.lower().endswith((".pdf", ".docx")):
        raise HTTPException(400, "Only PDF and DOCX files are allowed")

    data = file.file.read(MAX_SIZE + 1)
    if len(data) > MAX_SIZE:
        raise HTTPException(413, "File is larger than 5 MB")

    try:
        text = extract_text(file.filename, data)
    except Exception:
        raise HTTPException(400, "Could not read this file")
    if not text:
        raise HTTPException(400, "No text found in this file")

    chunks = chunk_text(text)
    try:
        vectors = embed(chunks, "RETRIEVAL_DOCUMENT")
    except Exception as error:
        print("Embedding failed:", error)
        raise HTTPException(502, "AI service failed, try again")

    doc = Document(company_id=admin.company_id, filename=file.filename, status="ready")
    db.add(doc)
    db.flush()

    for piece, vector in zip(chunks, vectors):
        db.add(Chunk(company_id=admin.company_id, document_id=doc.id, content=piece, embedding=vector))
    db.commit()

    return {"id": doc.id, "filename": doc.filename, "chunks": len(chunks)}


@router.get("")
def list_documents(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    docs = db.scalars(select(Document).where(Document.company_id == admin.company_id))
    return [{"id": d.id, "filename": d.filename, "status": d.status} for d in docs]


@router.delete("/{document_id}", status_code=204)
def delete_document(document_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    doc = db.get(Document, document_id)
    if doc is None or doc.company_id != admin.company_id:
        raise HTTPException(404, "Document not found")

    db.execute(delete(Chunk).where(Chunk.document_id == doc.id))  # chunks first
    db.delete(doc)
    db.commit()