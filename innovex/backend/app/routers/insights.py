from collections import Counter, defaultdict

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..ai import engine as ai
from ..db import get_db
from ..models import AuditLog, Challenge, Organization, Pilot, Proposal, Startup, User
from ..security import get_current_user, require_roles
from ..services import passports, pilot_dict, user_dict

router = APIRouter(prefix="/api", tags=["insights"])


@router.get("/public/stats")
def public_stats(db: Session = Depends(get_db)):
    """Aggregate, non-sensitive platform numbers for the public landing page."""
    return _overview(db)


@router.get("/insights/overview")
def overview(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _overview(db)


def _overview(db: Session):
    pilots = db.scalars(select(Pilot)).all()
    done = [pilot_dict(p, full=False) for p in pilots if p.status in ("completed", "failed")]
    impacts = [d["achieved_pct"] for d in done if d["achieved_pct"] is not None and d["status"] == "completed"]
    return {
        "organizations": db.scalar(select(func.count()).select_from(Organization)),
        "innovators": db.scalar(select(func.count()).select_from(Startup)),
        "challenges": db.scalar(select(func.count()).select_from(Challenge)),
        "open_challenges": db.scalar(select(func.count()).select_from(Challenge).where(Challenge.status.in_(("open", "evaluating")))),
        "proposals": db.scalar(select(func.count()).select_from(Proposal)),
        "active_pilots": sum(1 for p in pilots if p.status == "active"),
        "completed_pilots": sum(1 for p in pilots if p.status == "completed"),
        "failed_pilots": sum(1 for p in pilots if p.status == "failed"),
        "scaled": sum(1 for p in pilots if p.decision == "scale"),
        "avg_verified_impact": round(sum(impacts) / len(impacts), 1) if impacts else None,
    }


@router.get("/insights/heatmap")
def heatmap(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Problem Heatmap: which problem categories each sector faces most."""
    grid: dict = defaultdict(Counter)
    for c in db.scalars(select(Challenge)).all():
        grid[c.sector][c.category or "Other"] += 1
    categories = sorted({cat for row in grid.values() for cat in row})
    sectors = sorted(grid)
    cells = [{"sector": s, "category": cat, "count": grid[s][cat]} for s in sectors for cat in categories]
    top = Counter()
    for row in grid.values():
        top.update(row)
    return {"sectors": sectors, "categories": categories, "cells": cells, "max": max([c["count"] for c in cells], default=0),
            "top_problems": [{"category": k, "count": v} for k, v in top.most_common(5)]}


@router.get("/insights/radar")
def radar(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Innovation Radar: demand (challenges) vs supply (innovators) per technology."""
    demand, supply = Counter(), Counter()
    for c in db.scalars(select(Challenge)).all():
        demand.update(set(c.required_tech or []))
    for s in db.scalars(select(Startup)).all():
        supply.update(set(s.technologies or []))
    success = Counter()
    for p in db.scalars(select(Pilot).where(Pilot.status == "completed")).all():
        success.update(set(p.startup.technologies or []))
    rows = []
    for t in ai.TECHNOLOGIES:
        d, s = demand[t], supply[t]
        if not d and not s:
            continue
        ring = "Adopt" if success[t] >= 2 else "Trial" if success[t] == 1 or (d >= 2 and s >= 2) else "Assess" if d or s >= 2 else "Hold"
        rows.append({"technology": t, "demand": d, "supply": s, "proven_pilots": success[t], "gap": d - s, "ring": ring})
    rows.sort(key=lambda r: (-r["demand"], -r["supply"]))
    return {"technologies": rows,
            "opportunities": [r["technology"] for r in rows if r["gap"] > 0][:5]}


@router.get("/insights/graph")
def solution_graph(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Solution Graph: Problem ↔ Technology ↔ Startup ↔ Pilot ↔ Outcome."""
    nodes, links, seen = [], [], set()

    def node(nid, label, kind):
        if nid not in seen:
            seen.add(nid)
            nodes.append({"id": nid, "label": label, "kind": kind})

    for p in db.scalars(select(Pilot)).all():
        d = pilot_dict(p, full=False)
        cid, sid, pid = f"c{p.challenge_id}", f"s{p.startup_id}", f"p{p.id}"
        node(cid, p.challenge.title, "problem")
        node(sid, p.startup.name, "startup")
        node(pid, f"Pilot #{p.id}", "pilot")
        outcome = "Scaled" if p.decision == "scale" else "Failed" if p.status == "failed" else "In progress" if p.status == "active" else (p.decision or p.status).title()
        oid = f"o{outcome}"
        node(oid, outcome, "outcome")
        for t in (p.startup.technologies or [])[:2]:
            node(f"t{t}", t, "technology")
            links.append({"source": cid, "target": f"t{t}"})
            links.append({"source": f"t{t}", "target": sid})
        links.append({"source": sid, "target": pid})
        links.append({"source": pid, "target": oid, "value": d["achieved_pct"]})
    return {"nodes": nodes, "links": links}


@router.get("/insights/failure-vault")
def failure_vault(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = []
    for p in db.scalars(select(Pilot).where(Pilot.status == "failed").order_by(Pilot.created_at.desc())).all():
        d = pilot_dict(p, full=False)
        rows.append({"pilot_id": p.id, "challenge": p.challenge.title, "sector": p.challenge.sector, "category": p.challenge.category,
                     "startup": p.startup.name, "organization": p.organization.name, "achieved_pct": d["achieved_pct"],
                     "target_pct": p.target_pct, "failure_reason": p.failure_reason, "notes": p.decision_notes,
                     "technologies": p.startup.technologies})
    lessons = Counter()
    for r in rows:
        low = (r["failure_reason"] or "").lower()
        for key, label in (("data", "Data quality / availability"), ("integrat", "Integration with legacy systems"), ("adopt", "Low user adoption"),
                           ("connect", "Connectivity / infrastructure"), ("accura", "Model accuracy in real conditions"), ("cost", "Cost overrun"),
                           ("train", "Insufficient training"), ("hardware", "Hardware reliability")):
            if key in low:
                lessons[label] += 1
    return {"failures": rows, "common_causes": [{"cause": k, "count": v} for k, v in lessons.most_common()]}


@router.get("/insights/leaderboard")
def leaderboard(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    pps = sorted(passports(db).values(), key=lambda p: (-p["trust_score"], -(p["verified_pilots"] or 0)))
    return [{k: p[k] for k in ("startup_id", "name", "trust_score", "trust_level", "verified_pilots", "successful_pilots", "average_impact_pct", "badge")} for p in pps[:10]]


@router.get("/admin/audit")
def audit_log(limit: int = 200, db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    rows = db.scalars(select(AuditLog).order_by(AuditLog.id.desc()).limit(min(limit, 1000))).all()
    return [{"id": a.id, "user": a.user.name if a.user else None, "role": a.user.role if a.user else None, "action": a.action,
             "entity": a.entity, "entity_id": a.entity_id, "detail": a.detail, "created_at": a.created_at.isoformat()} for a in rows]


@router.get("/admin/users")
def users(db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    return [user_dict(u) | {"is_active": u.is_active} for u in db.scalars(select(User).order_by(User.id)).all()]


@router.post("/admin/users/{uid}/toggle")
def toggle_user(uid: int, db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    u = db.get(User, uid)
    if not u or u.id == user.id:
        from fastapi import HTTPException
        raise HTTPException(400, "Cannot change this user")
    u.is_active = not u.is_active
    db.commit()
    return {"id": u.id, "is_active": u.is_active}
