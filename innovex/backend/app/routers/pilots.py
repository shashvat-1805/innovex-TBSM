from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..ai import engine as ai
from ..db import get_db
from ..models import Measurement, Pilot, PilotEvent, Proposal, User
from ..security import audit, get_current_user, require_roles
from ..services import full_pilot_intel, org_dict, passport_for, pilot_dict, proposal_dict

router = APIRouter(prefix="/api/pilots", tags=["pilots"])


class MeasurementIn(BaseModel):
    day: int = Field(ge=0, le=730)
    value: float
    cost_spent: float = Field(0, ge=0)
    note: str = ""


class EventIn(BaseModel):
    kind: str
    title: str = Field(min_length=2, max_length=200)
    detail: str = ""
    severity: str = "low"
    rating: int | None = Field(None, ge=1, le=5)
    day: int = Field(0, ge=0, le=730)


class ValidateIn(BaseModel):
    verified: bool
    notes: str = ""


class PilotDecisionIn(BaseModel):
    decision: str  # scale | extend | modify | stop
    notes: str = ""
    failure_reason: str = ""


def _get(db: Session, pid: int, user: User) -> Pilot:
    p = db.get(Pilot, pid)
    if not p:
        raise HTTPException(404, "Pilot not found")
    if user.role in ("admin", "evaluator"):
        return p
    if user.role == "org_admin" and user.organization_id == p.organization_id:
        return p
    if user.role == "innovator" and user.startup_id == p.startup_id:
        return p
    raise HTTPException(404, "Pilot not found")


def _is_owner(user: User, p: Pilot) -> bool:
    return user.role == "admin" or (user.role == "org_admin" and user.organization_id == p.organization_id)


@router.get("")
def list_pilots(status: str = "", db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    stmt = select(Pilot).order_by(Pilot.created_at.desc())
    if status:
        stmt = stmt.where(Pilot.status == status)
    if user.role == "org_admin":
        stmt = stmt.where(Pilot.organization_id == user.organization_id)
    elif user.role == "innovator":
        stmt = stmt.where(Pilot.startup_id == user.startup_id)
    out = []
    for p in db.scalars(stmt).all():
        d = pilot_dict(p, full=False)
        d["analysis_status"] = ai.analyze_pilot(pilot_dict(p))["status"] if p.status == "active" else p.status
        out.append(d)
    return out


@router.get("/{pid}")
def get_pilot(pid: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = _get(db, pid, user)
    intel = full_pilot_intel(db, p)
    intel["can_manage"] = _is_owner(user, p)
    intel["can_validate"] = user.role in ("evaluator", "admin")
    intel["passport"] = passport_for(db, p.startup)
    return intel


@router.post("/{pid}/measurements")
def add_measurement(pid: int, body: MeasurementIn, db: Session = Depends(get_db), user: User = Depends(require_roles("org_admin"))):
    """KPI readings are recorded by the adopting organization (not the vendor) to keep evidence independent."""
    p = _get(db, pid, user)
    if not _is_owner(user, p):
        raise HTTPException(403, "Only the adopting organization records KPI measurements")
    if p.status != "active":
        raise HTTPException(400, "Pilot is closed")
    db.add(Measurement(pilot_id=p.id, **body.model_dump()))
    audit(db, user, "measure", "pilot", p.id, f"day={body.day} value={body.value}")
    db.commit()
    db.refresh(p)
    return full_pilot_intel(db, p)


@router.post("/{pid}/events")
def add_event(pid: int, body: EventIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = _get(db, pid, user)
    if body.kind not in ("incident", "feedback", "milestone", "evidence"):
        raise HTTPException(422, "kind must be incident, feedback, milestone or evidence")
    if user.role == "innovator" and body.kind not in ("milestone", "evidence"):
        raise HTTPException(403, "Vendors can log milestones and evidence only")
    if user.role == "evaluator":
        raise HTTPException(403, "Evaluators cannot log pilot events")
    if body.kind == "feedback" and not body.rating:
        raise HTTPException(422, "Feedback requires a 1-5 rating")
    if body.severity not in ("low", "medium", "high"):
        raise HTTPException(422, "severity must be low, medium or high")
    db.add(PilotEvent(pilot_id=p.id, **body.model_dump()))
    audit(db, user, f"event_{body.kind}", "pilot", p.id, body.title)
    db.commit()
    db.refresh(p)
    return full_pilot_intel(db, p)


@router.post("/{pid}/validate")
def validate(pid: int, body: ValidateIn, db: Session = Depends(get_db), user: User = Depends(require_roles("evaluator"))):
    p = _get(db, pid, user)
    if not p.measurements:
        raise HTTPException(400, "Nothing to validate yet — no measurements recorded")
    p.validated = body.verified
    p.validated_by = user.id
    p.validation_notes = body.notes
    audit(db, user, "validate" if body.verified else "reject_validation", "pilot", p.id, body.notes)
    db.commit()
    return full_pilot_intel(db, p)


@router.post("/{pid}/decision")
def decide(pid: int, body: PilotDecisionIn, db: Session = Depends(get_db), user: User = Depends(require_roles("org_admin"))):
    """Human approval of the Scale Advisor recommendation."""
    p = _get(db, pid, user)
    if not _is_owner(user, p):
        raise HTTPException(403, "Only the adopting organization can decide")
    if body.decision not in ("scale", "extend", "modify", "stop"):
        raise HTTPException(422, "decision must be scale, extend, modify or stop")
    if body.decision == "stop" and not body.failure_reason.strip():
        raise HTTPException(422, "Please record why the pilot is being stopped (goes to the Failure Vault)")
    p.decision, p.decision_notes, p.decided_by = body.decision, body.notes, user.id
    if body.decision == "scale":
        p.status = "completed"
        p.challenge.status = "closed"
    elif body.decision == "stop":
        p.status = "failed"
        p.failure_reason = body.failure_reason
        p.challenge.status = "closed"
    elif body.decision == "extend":
        p.duration_days += 30
    audit(db, user, f"pilot_{body.decision}", "pilot", p.id, body.notes or body.failure_reason)
    db.commit()
    return full_pilot_intel(db, p)


@router.get("/{pid}/procurement-package", response_class=PlainTextResponse)
def procurement(pid: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = _get(db, pid, user)
    intel = full_pilot_intel(db, p)
    prop = proposal_dict(db.get(Proposal, p.proposal_id), db) if p.proposal_id else None
    md = ai.procurement_package(intel["pilot"], intel["challenge"], intel["startup"], org_dict(p.organization), intel["analysis"],
                                intel["impact"], intel["advice"], passport_for(db, p.startup), prop)
    audit(db, user, "export_package", "pilot", p.id)
    db.commit()
    return PlainTextResponse(md, media_type="text/markdown; charset=utf-8")
