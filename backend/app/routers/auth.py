import secrets

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Company, User
from app.schemas import RegisterRequest
from app.security import hash_password

from app.dependencies import get_current_user, require_admin
from app.schemas import LoginRequest
from app.security import create_token, verify_password
from fastapi import Request

from app.ratelimit import allow

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=201)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    email = data.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "Email already registered")

    company = Company(name=data.company_name, widget_key=secrets.token_urlsafe(32))
    db.add(company)
    db.flush()  # gives company.id before saving

    user = User(
        company_id=company.id,
        email=email,
        password_hash=hash_password(data.password),
        role="admin",
    )
    db.add(user)
    db.commit()

    return {"company_id": company.id, "user_id": user.id}


@router.post("/login")
def login(data: LoginRequest, request: Request, db: Session = Depends(get_db)):
    if not allow(f"login:{request.client.host}", 5, 60):
        raise HTTPException(429, "Too many attempts. Wait a minute.")
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    if user is None or not verify_password(data.password, user.password_hash):
        raise HTTPException(401, "Wrong email or password")
    return {"access_token": create_token(user.id), "token_type": "bearer"}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {"id": user.id, "email": user.email, "role": user.role, "company_id": user.company_id}

@router.get("/company")
def my_company(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    company = db.get(Company, admin.company_id)
    return {"name": company.name, "widget_key": company.widget_key}