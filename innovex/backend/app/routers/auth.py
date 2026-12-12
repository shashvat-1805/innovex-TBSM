from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..ai.engine import SECTORS, TECHNOLOGIES
from ..db import get_db
from ..models import READINESS, Organization, Startup, User
from ..security import audit, create_token, get_current_user, hash_password, rate_limit, verify_password
from ..services import user_dict

router = APIRouter(prefix="/api/auth", tags=["auth"])


class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: str
    organization_name: str | None = None
    organization_type: str | None = "Corporate"
    sector: str | None = None
    city: str | None = ""
    startup_name: str | None = None
    startup_kind: str | None = "Startup"
    tagline: str | None = ""
    description: str | None = ""
    technologies: list[str] = []
    sectors: list[str] = []
    readiness: str | None = "mvp"

    @field_validator("role")
    @classmethod
    def _role(cls, v):
        if v not in ("org_admin", "innovator", "evaluator"):
            raise ValueError("role must be org_admin, innovator or evaluator")
        return v

    @field_validator("password")
    @classmethod
    def _pw(cls, v):
        if not any(c.isdigit() for c in v) or not any(c.isalpha() for c in v):
            raise ValueError("password must contain letters and numbers")
        return v


class LoginIn(BaseModel):
    email: EmailStr
    password: str


@router.post("/register", dependencies=[Depends(rate_limit(10, 60))])
def register(body: RegisterIn, db: Session = Depends(get_db)):
    email = body.email.lower()
    if db.scalar(select(User).where(func.lower(User.email) == email)):
        raise HTTPException(409, "An account with this email already exists")
    user = User(email=email, name=body.name.strip(), password_hash=hash_password(body.password), role=body.role)
    if body.role == "org_admin":
        if not body.organization_name:
            raise HTTPException(422, "organization_name is required for organizations")
        org = db.scalar(select(Organization).where(Organization.name == body.organization_name.strip()))
        if not org:
            org = Organization(name=body.organization_name.strip(), org_type=body.organization_type or "Corporate",
                               sector=body.sector if body.sector in SECTORS else "Corporate", city=body.city or "")
            db.add(org)
            db.flush()
        user.organization_id = org.id
    elif body.role == "innovator":
        if not body.startup_name:
            raise HTTPException(422, "startup_name is required for innovators")
        if db.scalar(select(Startup).where(Startup.name == body.startup_name.strip())):
            raise HTTPException(409, "A solution provider with this name already exists")
        st = Startup(name=body.startup_name.strip(), kind=body.startup_kind or "Startup", tagline=body.tagline or "",
                     description=body.description or "", technologies=[t for t in body.technologies if t in TECHNOLOGIES],
                     sectors=[s for s in body.sectors if s in SECTORS], readiness=body.readiness if body.readiness in READINESS else "mvp",
                     city=body.city or "")
        db.add(st)
        db.flush()
        user.startup_id = st.id
    db.add(user)
    db.flush()
    audit(db, user, "register", "user", user.id, f"role={user.role}")
    db.commit()
    db.refresh(user)
    return {"token": create_token(user), "user": user_dict(user)}


@router.post("/login", dependencies=[Depends(rate_limit(20, 60))])
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(func.lower(User.email) == body.email.lower()))
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Invalid email or password")
    if not user.is_active:
        raise HTTPException(403, "Account disabled")
    audit(db, user, "login", "user", user.id)
    db.commit()
    return {"token": create_token(user), "user": user_dict(user)}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return user_dict(user)


@router.get("/meta")
def meta():
    return {"sectors": SECTORS, "technologies": TECHNOLOGIES, "readiness": list(READINESS),
            "org_types": ["Government", "Corporate", "Hospital", "University", "NGO", "Smart City", "Enterprise"],
            "startup_kinds": ["Startup", "MSME", "Research Lab", "Solution Provider"]}
