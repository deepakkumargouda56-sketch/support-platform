from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_admin
from app.models import User
from app.schemas import AgentCreate
from app.security import hash_password

router = APIRouter(prefix="/users", tags=["users"])


@router.post("/agents", status_code=201)
def add_agent(data: AgentCreate, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    email = data.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "Email already registered")

    agent = User(
        company_id=admin.company_id,  # from the token, never from the request
        email=email,
        password_hash=hash_password(data.password),
        role="agent",
    )
    db.add(agent)
    db.commit()
    return {"id": agent.id, "email": agent.email, "role": agent.role}


@router.get("")
def list_users(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    users = db.scalars(select(User).where(User.company_id == admin.company_id))
    return [{"id": u.id, "email": u.email, "role": u.role} for u in users]