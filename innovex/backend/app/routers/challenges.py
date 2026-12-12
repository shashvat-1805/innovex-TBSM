from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..ai import engine as ai
from ..ai.llm import provider_info
from ..db import get_db
from ..models import Challenge, Proposal, Startup, User
from ..security import audit, get_current_user, require_roles
from ..services import challenge_dict, passport_for, passports, proposal_dict, similar_org_count, startup_dict

router = APIRouter(prefix="/api", tags=["challenges"])

STATUSES = ("draft", "open", "evaluating", "piloting", "closed")


class CopilotIn(BaseModel):
    problem: str = Field(min_length=15, max_length=5000)


class ChallengeIn(BaseModel):
    title: str = Field(min_length=4, max_length=200)
    raw_problem: str = ""
    description: str = Field(min_length=10)
    sector: str
    category: str = ""
    target_metric: str = ""
    metric_direction: str = "decrease"
    target_value: float = Field(25, gt=0, le=100)
    pilot_days: int = Field(60, ge=7, le=365)
    budget_min: float = Field(0, ge=0)
    budget_max: float = Field(0, ge=0)
    annual_process_cost: float = Field(0, ge=0)
    kpis: list[str] = []
    required_tech: list[str] = []
    success_criteria: list[str] = []
    status: str = "open"
    deadline: str = ""


class ChallengePatch(BaseModel):
    title: str | None = None
    description: str | None = None
    status: str | None = None
    deadline: str | None = None
    target_value: float | None = None
    budget_min: float | None = None
    budget_max: float | None = None
    annual_process_cost: float | None = None


class SimulateIn(BaseModel):
    startup_id: int | None = None
    proposal_id: int | None = None
    horizons: list[int] = [30, 60, 90]


@router.get("/ai/status")
def ai_status():
    return provider_info()


@router.post("/ai/copilot")
def copilot(body: CopilotIn, user: User = Depends(require_roles("org_admin"))):
    sector = user.organization.sector if user.organization else None
    return ai.challenge_copilot(body.problem, sector)


def _get(db: Session, cid: int) -> Challenge:
    c = db.get(Challenge, cid)
    if not c:
        raise HTTPException(404, "Challenge not found")
    return c


def _can_manage(user: User, c: Challenge) -> bool:
    return user.role == "admin" or (user.role == "org_admin" and user.organization_id == c.organization_id)


@router.get("/challenges")
def list_challenges(q: str = "", sector: str = "", status: str = "", mine: bool = False,
                    db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    stmt = select(Challenge).order_by(Challenge.created_at.desc())
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(or_(func.lower(Challenge.title).like(like), func.lower(Challenge.description).like(like)))
    if sector:
        stmt = stmt.where(Challenge.sector == sector)
    if status:
        stmt = stmt.where(Challenge.status == status)
    if mine and user.organization_id:
        stmt = stmt.where(Challenge.organization_id == user.organization_id)
    rows = db.scalars(stmt).all()
    counts = dict(db.execute(select(Proposal.challenge_id, func.count()).group_by(Proposal.challenge_id)).all())
    out = []
    for c in rows:
        if c.status == "draft" and not _can_manage(user, c):
            continue
        out.append(challenge_dict(c, {"proposal_count": counts.get(c.id, 0)}))
    return out


@router.post("/challenges")
def create_challenge(body: ChallengeIn, db: Session = Depends(get_db), user: User = Depends(require_roles("org_admin"))):
    if not user.organization_id:
        raise HTTPException(400, "Your account is not linked to an organization")
    if body.status not in ("draft", "open"):
        raise HTTPException(422, "status must be draft or open")
    if body.budget_max and body.budget_min > body.budget_max:
        raise HTTPException(422, "budget_min cannot exceed budget_max")
    c = Challenge(organization_id=user.organization_id, created_by=user.id, **body.model_dump())
    db.add(c)
    db.flush()
    audit(db, user, "create", "challenge", c.id, c.title)
    db.commit()
    db.refresh(c)
    return challenge_dict(c)


@router.get("/challenges/{cid}")
def get_challenge(cid: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    c = _get(db, cid)
    if c.status == "draft" and not _can_manage(user, c):
        raise HTTPException(404, "Challenge not found")
    n = db.scalar(select(func.count()).select_from(Proposal).where(Proposal.challenge_id == cid))
    mine = None
    if user.startup_id:
        p = db.scalar(select(Proposal).where(Proposal.challenge_id == cid, Proposal.startup_id == user.startup_id))
        mine = p.id if p else None
    return challenge_dict(c, {"proposal_count": n, "can_manage": _can_manage(user, c), "my_proposal_id": mine})


@router.patch("/challenges/{cid}")
def update_challenge(cid: int, body: ChallengePatch, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    c = _get(db, cid)
    if not _can_manage(user, c):
        raise HTTPException(403, "Only the owning organization can edit this challenge")
    data = body.model_dump(exclude_none=True)
    if "status" in data and data["status"] not in STATUSES:
        raise HTTPException(422, f"status must be one of {STATUSES}")
    for k, v in data.items():
        setattr(c, k, v)
    audit(db, user, "update", "challenge", c.id, str(data))
    db.commit()
    return challenge_dict(c)


@router.get("/challenges/{cid}/matches")
def matches(cid: int, top: int = Query(10, le=50), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    c = _get(db, cid)
    startups = [startup_dict(s) for s in db.scalars(select(Startup)).all()]
    return ai.match_solutions(challenge_dict(c), startups, passports(db), top)


@router.get("/challenges/{cid}/similar")
def similar(cid: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    c = _get(db, cid)
    n, sim = similar_org_count(db, c)
    return {"other_organizations": n, "message": f"{n} other organization(s) have similar problems" if n else "No similar challenges found yet",
            "similar": sim}


@router.post("/challenges/{cid}/simulate")
def simulate(cid: int, body: SimulateIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    c = _get(db, cid)
    claimed = cost = None
    sid = body.startup_id
    if body.proposal_id:
        p = db.get(Proposal, body.proposal_id)
        if not p or p.challenge_id != cid:
            raise HTTPException(404, "Proposal not found for this challenge")
        sid, claimed, cost = p.startup_id, p.claimed_improvement, p.cost
    if not sid:
        raise HTTPException(422, "startup_id or proposal_id is required")
    s = db.get(Startup, sid)
    if not s:
        raise HTTPException(404, "Startup not found")
    horizons = sorted({h for h in body.horizons if 7 <= h <= 365})[:6] or [30, 60, 90]
    return ai.simulate_pilot(challenge_dict(c), startup_dict(s), passport_for(db, s), claimed, cost, tuple(horizons))


@router.get("/challenges/{cid}/proposals")
def challenge_proposals(cid: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    c = _get(db, cid)
    stmt = select(Proposal).where(Proposal.challenge_id == cid).order_by(Proposal.created_at)
    if user.role == "innovator":
        stmt = stmt.where(Proposal.startup_id == user.startup_id)
    elif not (_can_manage(user, c) or user.role == "evaluator"):
        raise HTTPException(403, "Not allowed")
    return [proposal_dict(p, db) for p in db.scalars(stmt).all()]
