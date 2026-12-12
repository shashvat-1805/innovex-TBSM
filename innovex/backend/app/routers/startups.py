from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..ai import engine as ai
from ..db import get_db
from ..models import READINESS, Challenge, Startup, User
from ..security import audit, get_current_user, require_roles
from ..services import challenge_dict, passport_for, passports, startup_dict

router = APIRouter(prefix="/api/startups", tags=["startups"])


class StartupUpdate(BaseModel):
    tagline: str | None = Field(None, max_length=300)
    description: str | None = None
    kind: str | None = None
    sectors: list[str] | None = None
    technologies: list[str] | None = None
    deployments: int | None = Field(None, ge=0)
    readiness: str | None = None
    team_size: int | None = Field(None, ge=1)
    price_min: float | None = Field(None, ge=0)
    price_max: float | None = Field(None, ge=0)
    security_certified: bool | None = None
    city: str | None = None
    website: str | None = None


@router.get("")
def list_startups(q: str = "", tech: str = "", sector: str = "", db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    stmt = select(Startup).order_by(Startup.name)
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(or_(func.lower(Startup.name).like(like), func.lower(Startup.description).like(like), func.lower(Startup.tagline).like(like)))
    rows = [startup_dict(s) for s in db.scalars(stmt).all()]
    if tech:
        rows = [r for r in rows if tech in r["technologies"]]
    if sector:
        rows = [r for r in rows if sector in r["sectors"]]
    pps = passports(db)
    for r in rows:
        pp = pps.get(r["id"], {})
        r["passport"] = {k: pp.get(k) for k in ("verified_pilots", "successful_pilots", "average_impact_pct", "trust_level", "trust_score", "badge")}
    return rows


@router.get("/me")
def my_startup(db: Session = Depends(get_db), user: User = Depends(require_roles("innovator"))):
    if not user.startup:
        raise HTTPException(404, "No startup profile")
    return startup_dict(user.startup) | {"passport": passport_for(db, user.startup)}


@router.put("/me")
def update_mine(body: StartupUpdate, db: Session = Depends(get_db), user: User = Depends(require_roles("innovator"))):
    s = user.startup
    if not s:
        raise HTTPException(404, "No startup profile")
    data = body.model_dump(exclude_none=True)
    if "readiness" in data and data["readiness"] not in READINESS:
        raise HTTPException(422, f"readiness must be one of {READINESS}")
    if "technologies" in data:
        data["technologies"] = [t for t in data["technologies"] if t in ai.TECHNOLOGIES]
    if "sectors" in data:
        data["sectors"] = [t for t in data["sectors"] if t in ai.SECTORS]
    for k, v in data.items():
        setattr(s, k, v)
    audit(db, user, "update", "startup", s.id)
    db.commit()
    return startup_dict(s)


@router.get("/me/opportunities")
def opportunities(db: Session = Depends(get_db), user: User = Depends(require_roles("innovator"))):
    """Challenge auto-matching from the startup side: open challenges ranked for this startup."""
    s = user.startup
    if not s:
        return []
    pps = passports(db)
    all_st = [startup_dict(x) for x in db.scalars(select(Startup)).all()]
    out = []
    for c in db.scalars(select(Challenge).where(Challenge.status.in_(("open", "evaluating")))).all():
        ranked = ai.match_solutions(challenge_dict(c), all_st, pps, len(all_st))["matches"]
        mine = next((m for m in ranked if m["startup_id"] == s.id), None)
        if mine:
            rank = ranked.index(mine) + 1
            out.append(challenge_dict(c) | {"match": mine | {"rank": rank, "of": len(ranked)}})
    out.sort(key=lambda r: -r["match"]["score"])
    return out


@router.get("/{sid}")
def get_startup(sid: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    s = db.get(Startup, sid)
    if not s:
        raise HTTPException(404, "Startup not found")
    return startup_dict(s) | {"passport": passport_for(db, s)}
