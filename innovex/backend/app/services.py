"""Serializers and shared domain helpers that connect DB models to the AI engine."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from .ai import engine as ai
from .models import Challenge, Evaluation, Organization, Pilot, Proposal, Startup, User


def org_dict(o: Organization | None) -> dict | None:
    if not o:
        return None
    return {"id": o.id, "name": o.name, "org_type": o.org_type, "sector": o.sector, "city": o.city}


def startup_dict(s: Startup) -> dict:
    return {
        "id": s.id, "name": s.name, "kind": s.kind, "tagline": s.tagline, "description": s.description,
        "sectors": s.sectors or [], "technologies": s.technologies or [], "deployments": s.deployments,
        "readiness": s.readiness, "team_size": s.team_size, "price_min": s.price_min, "price_max": s.price_max,
        "security_certified": s.security_certified, "city": s.city, "website": s.website,
    }


def user_dict(u: User) -> dict:
    return {"id": u.id, "email": u.email, "name": u.name, "role": u.role, "organization": org_dict(u.organization),
            "startup": {"id": u.startup.id, "name": u.startup.name} if u.startup else None}


def challenge_dict(c: Challenge, extra: dict | None = None) -> dict:
    d = {
        "id": c.id, "organization_id": c.organization_id, "org_name": c.organization.name if c.organization else None,
        "org_type": c.organization.org_type if c.organization else None,
        "title": c.title, "raw_problem": c.raw_problem, "description": c.description, "sector": c.sector, "category": c.category,
        "target_metric": c.target_metric, "metric_direction": c.metric_direction, "target_value": c.target_value,
        "pilot_days": c.pilot_days, "budget_min": c.budget_min, "budget_max": c.budget_max, "annual_process_cost": c.annual_process_cost,
        "kpis": c.kpis or [], "required_tech": c.required_tech or [], "success_criteria": c.success_criteria or [],
        "status": c.status, "deadline": c.deadline, "created_at": c.created_at.isoformat() if c.created_at else None,
    }
    if extra:
        d.update(extra)
    return d


def evaluation_dict(e: Evaluation) -> dict:
    vals = [v for v in (e.scores or {}).values() if isinstance(v, (int, float))]
    return {"id": e.id, "proposal_id": e.proposal_id, "evaluator": e.evaluator.name if e.evaluator else None, "evaluator_id": e.evaluator_id,
            "scores": e.scores, "average": round(sum(vals) / len(vals), 1) if vals else None, "comments": e.comments,
            "recommendation": e.recommendation, "created_at": e.created_at.isoformat()}


def proposal_dict(p: Proposal, db: Session | None = None, include_evals: bool = True) -> dict:
    d = {
        "id": p.id, "challenge_id": p.challenge_id, "challenge_title": p.challenge.title if p.challenge else None,
        "startup_id": p.startup_id, "startup_name": p.startup.name if p.startup else None,
        "summary": p.summary, "approach": p.approach, "claimed_improvement": p.claimed_improvement, "cost": p.cost,
        "timeline_days": p.timeline_days, "integrations": p.integrations, "evidence": p.evidence, "data_handling": p.data_handling,
        "status": p.status, "ai_analysis": p.ai_analysis or {}, "risk_report": p.risk_report or {},
        "created_at": p.created_at.isoformat() if p.created_at else None,
    }
    if db is not None and include_evals:
        evs = db.scalars(select(Evaluation).where(Evaluation.proposal_id == p.id)).all()
        d["evaluations"] = [evaluation_dict(e) for e in evs]
        avgs = [e["average"] for e in d["evaluations"] if e["average"] is not None]
        d["evaluation_avg"] = round(sum(avgs) / len(avgs), 1) if avgs else None
        d["evaluation_count"] = len(avgs)
    return d


def pilot_dict(p: Pilot, full: bool = True) -> dict:
    d = {
        "id": p.id, "challenge_id": p.challenge_id, "challenge_title": p.challenge.title if p.challenge else None,
        "proposal_id": p.proposal_id, "startup_id": p.startup_id, "startup_name": p.startup.name if p.startup else None,
        "organization_id": p.organization_id, "org_name": p.organization.name if p.organization else None,
        "org_type": p.organization.org_type if p.organization else None,
        "status": p.status, "start_date": p.start_date, "duration_days": p.duration_days, "budget": p.budget,
        "metric_name": p.metric_name, "metric_unit": p.metric_unit, "direction": p.direction, "baseline": p.baseline,
        "target_pct": p.target_pct, "promised_pct": p.promised_pct, "decision": p.decision, "decision_notes": p.decision_notes,
        "failure_reason": p.failure_reason, "validated": p.validated, "validation_notes": p.validation_notes,
    }
    ms = sorted(p.measurements, key=lambda m: m.day)
    d["achieved_pct"] = round(ai.improvement_pct(p.baseline, ms[-1].value, p.direction), 1) if ms else None
    if full:
        d["measurements"] = [{"id": m.id, "day": m.day, "value": m.value, "cost_spent": m.cost_spent, "note": m.note} for m in ms]
        d["events"] = [{"id": e.id, "kind": e.kind, "title": e.title, "detail": e.detail, "severity": e.severity, "rating": e.rating, "day": e.day}
                       for e in sorted(p.events, key=lambda e: e.day)]
    return d


def passports(db: Session) -> dict[int, dict]:
    pilots = db.scalars(select(Pilot)).all()
    by_startup: dict[int, list] = {}
    for p in pilots:
        by_startup.setdefault(p.startup_id, []).append(pilot_dict(p, full=False))
    return {s.id: ai.passport(startup_dict(s), by_startup.get(s.id, [])) for s in db.scalars(select(Startup)).all()}


def passport_for(db: Session, s: Startup) -> dict:
    pilots = db.scalars(select(Pilot).where(Pilot.startup_id == s.id)).all()
    return ai.passport(startup_dict(s), [pilot_dict(p, full=False) for p in pilots])


def similar_org_count(db: Session, ch: Challenge) -> tuple[int, list[dict]]:
    others = [challenge_dict(c) for c in db.scalars(select(Challenge)).all()]
    sim = ai.similar_challenges(challenge_dict(ch), others)
    orgs = {s["organization_id"] for s in sim if s["organization_id"] != ch.organization_id}
    return len(orgs), sim


def full_pilot_intel(db: Session, p: Pilot) -> dict:
    pd = pilot_dict(p)
    ch = challenge_dict(p.challenge)
    st = startup_dict(p.startup)
    analysis = ai.analyze_pilot(pd)
    impact = ai.calculate_impact(pd, analysis, ch)
    n_orgs, _ = similar_org_count(db, p.challenge)
    advice = ai.scale_advice(pd, analysis, impact, ch, st, n_orgs)
    return {"pilot": pd, "challenge": ch, "startup": st, "analysis": analysis, "impact": impact, "advice": advice}
