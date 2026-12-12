from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..ai import engine as ai
from ..db import get_db
from ..models import CRITERIA, Challenge, Evaluation, Pilot, Proposal, User
from ..security import audit, get_current_user, require_roles
from ..services import challenge_dict, passport_for, proposal_dict, startup_dict

router = APIRouter(prefix="/api/proposals", tags=["proposals"])


class ProposalIn(BaseModel):
    challenge_id: int
    summary: str = Field(min_length=10, max_length=2000)
    approach: str = Field("", max_length=8000)
    claimed_improvement: float = Field(0, ge=0, le=100)
    cost: float = Field(0, ge=0)
    timeline_days: int = Field(60, ge=1, le=730)
    integrations: str = ""
    evidence: str = ""
    data_handling: str = ""


class EvaluationIn(BaseModel):
    scores: dict[str, float]
    comments: str = ""
    recommendation: str = "shortlist"


class DecisionIn(BaseModel):
    status: str  # shortlisted | rejected | selected
    baseline: float | None = None
    metric_unit: str = ""
    start_date: str | None = None


def _analyse(db: Session, ch: Challenge, p: Proposal) -> None:
    s = p.startup
    pp = passport_for(db, s)
    cd, sd, pd = challenge_dict(ch), startup_dict(s), proposal_dict(p, include_evals=False)
    p.ai_analysis = ai.analyze_proposal(cd, pd, sd, pp)
    p.risk_report = ai.assess_risk(cd, pd, sd)


def _visible(user: User, p: Proposal) -> bool:
    if user.role in ("admin", "evaluator"):
        return True
    if user.role == "innovator":
        return p.startup_id == user.startup_id
    return user.organization_id == p.challenge.organization_id


@router.post("/precheck")
def precheck(body: ProposalIn, db: Session = Depends(get_db), user: User = Depends(require_roles("innovator"))):
    """Run the Proposal Analyzer + Risk Copilot on a draft without saving it."""
    ch = db.get(Challenge, body.challenge_id)
    if not ch or not user.startup:
        raise HTTPException(404, "Challenge or startup profile not found")
    pd = body.model_dump() | {"id": 0}
    sd = startup_dict(user.startup)
    cd = challenge_dict(ch)
    return {"analysis": ai.analyze_proposal(cd, pd, sd, passport_for(db, user.startup)), "risk": ai.assess_risk(cd, pd, sd)}


@router.post("")
def submit(body: ProposalIn, db: Session = Depends(get_db), user: User = Depends(require_roles("innovator"))):
    if not user.startup_id:
        raise HTTPException(400, "Create your startup profile first")
    ch = db.get(Challenge, body.challenge_id)
    if not ch or ch.status not in ("open", "evaluating"):
        raise HTTPException(400, "This challenge is not accepting proposals")
    if db.scalar(select(Proposal).where(Proposal.challenge_id == ch.id, Proposal.startup_id == user.startup_id)):
        raise HTTPException(409, "You have already submitted a proposal to this challenge")
    p = Proposal(startup_id=user.startup_id, **body.model_dump())
    db.add(p)
    db.flush()
    db.refresh(p)
    _analyse(db, ch, p)
    audit(db, user, "submit", "proposal", p.id, f"challenge={ch.id}")
    db.commit()
    return proposal_dict(p, db)


@router.get("/mine")
def mine(db: Session = Depends(get_db), user: User = Depends(require_roles("innovator"))):
    rows = db.scalars(select(Proposal).where(Proposal.startup_id == user.startup_id).order_by(Proposal.created_at.desc())).all()
    return [proposal_dict(p, db) for p in rows]


@router.get("/queue")
def queue(db: Session = Depends(get_db), user: User = Depends(require_roles("evaluator", "org_admin"))):
    """Proposals awaiting evaluation by this user."""
    stmt = select(Proposal).where(Proposal.status.in_(("submitted", "shortlisted"))).order_by(Proposal.created_at)
    rows = db.scalars(stmt).all()
    if user.role == "org_admin":
        rows = [p for p in rows if p.challenge.organization_id == user.organization_id]
    done = set(db.scalars(select(Evaluation.proposal_id).where(Evaluation.evaluator_id == user.id)).all())
    return [proposal_dict(p, db) | {"evaluated_by_me": p.id in done} for p in rows]


@router.get("/{pid}")
def get_one(pid: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = db.get(Proposal, pid)
    if not p or not _visible(user, p):
        raise HTTPException(404, "Proposal not found")
    return proposal_dict(p, db)


@router.post("/{pid}/reanalyze")
def reanalyze(pid: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = db.get(Proposal, pid)
    if not p or not _visible(user, p):
        raise HTTPException(404, "Proposal not found")
    _analyse(db, p.challenge, p)
    db.commit()
    return proposal_dict(p, db)


@router.post("/{pid}/evaluations")
def evaluate(pid: int, body: EvaluationIn, db: Session = Depends(get_db), user: User = Depends(require_roles("evaluator", "org_admin"))):
    p = db.get(Proposal, pid)
    if not p or not _visible(user, p):
        raise HTTPException(404, "Proposal not found")
    scores = {}
    for c in CRITERIA:
        v = body.scores.get(c)
        if v is None or not (0 <= float(v) <= 10):
            raise HTTPException(422, f"Score for '{c}' must be between 0 and 10")
        scores[c] = round(float(v), 1)
    if body.recommendation not in ("select", "shortlist", "reject"):
        raise HTTPException(422, "recommendation must be select, shortlist or reject")
    ev = db.scalar(select(Evaluation).where(Evaluation.proposal_id == pid, Evaluation.evaluator_id == user.id))
    if ev:
        ev.scores, ev.comments, ev.recommendation = scores, body.comments, body.recommendation
    else:
        ev = Evaluation(proposal_id=pid, evaluator_id=user.id, scores=scores, comments=body.comments, recommendation=body.recommendation)
        db.add(ev)
    if p.challenge.status == "open":
        p.challenge.status = "evaluating"
    audit(db, user, "evaluate", "proposal", pid, f"recommendation={body.recommendation}")
    db.commit()
    return proposal_dict(p, db)


@router.post("/{pid}/decision")
def decide(pid: int, body: DecisionIn, db: Session = Depends(get_db), user: User = Depends(require_roles("org_admin"))):
    """Human decision on a proposal. Selecting it creates a pilot."""
    p = db.get(Proposal, pid)
    if not p:
        raise HTTPException(404, "Proposal not found")
    ch = p.challenge
    if user.role != "admin" and user.organization_id != ch.organization_id:
        raise HTTPException(403, "Only the challenge owner can decide")
    if body.status not in ("shortlisted", "rejected", "selected"):
        raise HTTPException(422, "status must be shortlisted, rejected or selected")
    p.status = body.status
    pilot = None
    if body.status == "selected":
        if body.baseline is None or body.baseline <= 0:
            raise HTTPException(422, "A positive baseline value for the primary KPI is required to start a pilot")
        if db.scalar(select(Pilot).where(Pilot.proposal_id == p.id)):
            raise HTTPException(409, "A pilot already exists for this proposal")
        pilot = Pilot(challenge_id=ch.id, proposal_id=p.id, startup_id=p.startup_id, organization_id=ch.organization_id,
                      start_date=body.start_date or date.today().isoformat(), duration_days=ch.pilot_days, budget=p.cost or ch.budget_max,
                      metric_name=ch.target_metric or "Primary KPI", metric_unit=body.metric_unit, direction=ch.metric_direction,
                      baseline=body.baseline, target_pct=ch.target_value, promised_pct=p.claimed_improvement or ch.target_value)
        db.add(pilot)
        ch.status = "piloting"
    db.flush()
    audit(db, user, f"proposal_{body.status}", "proposal", p.id, f"pilot={pilot.id if pilot else None}")
    db.commit()
    return {"proposal": proposal_dict(p, db), "pilot_id": pilot.id if pilot else None}
