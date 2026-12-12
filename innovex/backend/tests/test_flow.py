import os
import tempfile

_db = os.path.join(tempfile.mkdtemp(), "test.db")
os.environ["DATABASE_URL"] = f"sqlite:///{_db}"
os.environ["AI_PROVIDER"] = "local"
os.environ["SECRET_KEY"] = "test-secret-key-for-innovex-unit-tests-0123456789"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def c():
    with TestClient(app) as client:
        yield client


def login(c, email, pw="Demo@1234"):
    r = c.post("/api/auth/login", json={"email": email, "password": pw})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def test_health(c):
    assert c.get("/api/health").json()["status"] == "ok"


def test_auth_rules(c):
    assert c.get("/api/challenges").status_code == 401
    assert c.post("/api/auth/login", json={"email": "gov@innovex.in", "password": "wrong123"}).status_code == 401
    r = c.post("/api/auth/register", json={"name": "Hacker", "email": "h@x.in", "password": "abcd1234", "role": "admin"})
    assert r.status_code == 422


def test_full_lifecycle(c):
    # new organization registers
    r = c.post("/api/auth/register", json={"name": "Asha", "email": "asha@corp.in", "password": "Secret123", "role": "org_admin",
                                            "organization_name": "Test Foods Ltd", "organization_type": "Corporate", "sector": "Manufacturing"})
    assert r.status_code == 200, r.text
    org = {"Authorization": f"Bearer {r.json()['token']}"}

    # 1. Challenge Copilot
    cp = c.post("/api/ai/copilot", headers=org, json={"problem": "Our packaging line has too many defects and mistakes in labels; reduce errors 30% in 45 days, budget 6-12 lakh"}).json()
    assert cp["category"] == "Quality & Accuracy" and cp["target_value"] == 30 and cp["pilot_days"] == 45 and cp["budget_max"] == 12
    body = {k: cp[k] for k in ("title", "description", "sector", "category", "target_metric", "metric_direction", "target_value", "pilot_days",
                               "budget_min", "budget_max", "kpis", "required_tech", "success_criteria")}
    body["annual_process_cost"] = 50
    ch = c.post("/api/challenges", headers=org, json=body).json()
    cid = ch["id"]

    # 2. Solution Matcher — explainable
    m = c.get(f"/api/challenges/{cid}/matches", headers=org).json()["matches"]
    assert m and m[0]["score"] >= m[-1]["score"] and m[0]["reasons"]

    # innovator cannot create challenges
    inv = login(c, "visionai@innovex.in")
    assert c.post("/api/challenges", headers=inv, json=body).status_code == 403

    # opportunities for innovator include the new challenge
    assert any(o["id"] == cid for o in c.get("/api/startups/me/opportunities", headers=inv).json())

    # 3+4. Proposal with automatic analysis + risk
    prop = {"challenge_id": cid, "summary": "Vision-based label inspection with automatic rejection of defective packs.",
            "approach": "Install cameras on the line, train on labelled samples, measure baseline for a week, run live with operator confirmation and daily reports.",
            "claimed_improvement": 35, "cost": 9, "timeline_days": 45, "integrations": "PLC, MES", "evidence": "34% defect reduction measured in a casting pilot",
            "data_handling": "Images processed on-premise, encrypted"}
    pre = c.post("/api/proposals/precheck", headers=inv, json=prop).json()
    assert "strengths" in pre["analysis"] and "risks" in pre["risk"]
    p = c.post("/api/proposals", headers=inv, json=prop).json()
    assert p["ai_analysis"]["suggested_scores"]["impact"] > 0 and p["risk_report"]["red_team"]
    assert c.post("/api/proposals", headers=inv, json=prop).status_code == 409

    # simulator
    sim = c.post(f"/api/challenges/{cid}/simulate", headers=org, json={"proposal_id": p["id"]}).json()
    assert len(sim["horizons"]) == 3 and 0 <= sim["horizons"][0]["probability_meet_target"] <= 100

    # 5. Evaluation (human) and decision
    ev = login(c, "evaluator@innovex.in")
    scores = {k: 8 for k in ("innovation", "feasibility", "cost", "security", "scalability", "team", "impact")}
    assert c.post(f"/api/proposals/{p['id']}/evaluations", headers=ev, json={"scores": scores, "recommendation": "select"}).status_code == 200
    assert c.post(f"/api/proposals/{p['id']}/decision", headers=org, json={"status": "selected"}).status_code == 422  # baseline required
    d = c.post(f"/api/proposals/{p['id']}/decision", headers=org, json={"status": "selected", "baseline": 5.0, "metric_unit": "%"}).json()
    pid = d["pilot_id"]
    assert pid

    # 6. Pilot tracking — vendor cannot record KPI values
    assert c.post(f"/api/pilots/{pid}/measurements", headers=inv, json={"day": 0, "value": 5}).status_code == 403
    for day, val, cost in ((0, 5.0, 0), (15, 4.2, 3), (30, 3.6, 6), (45, 3.3, 8.5)):
        r = c.post(f"/api/pilots/{pid}/measurements", headers=org, json={"day": day, "value": val, "cost_spent": cost})
        assert r.status_code == 200
    for rating in (5, 4, 4):
        c.post(f"/api/pilots/{pid}/events", headers=org, json={"kind": "feedback", "title": "Operator", "rating": rating, "day": 40})
    intel = c.get(f"/api/pilots/{pid}", headers=org).json()
    assert intel["analysis"]["current_improvement_pct"] == 34.0
    assert intel["impact"]["annual_savings_lakh"] == 17.0
    assert intel["advice"]["recommendation"] == "scale" and intel["advice"]["plan"]["rollout_plan"]
    assert intel["impact"]["verified"] is False

    # independent validation
    intel = c.post(f"/api/pilots/{pid}/validate", headers=ev, json={"verified": True, "notes": "Checked MES logs"}).json()
    assert intel["impact"]["verified"] is True

    # 7. Human decision + procurement package
    out = c.post(f"/api/pilots/{pid}/decision", headers=org, json={"decision": "scale", "notes": "Approved"}).json()
    assert out["pilot"]["status"] == "completed"
    md = c.get(f"/api/pilots/{pid}/procurement-package", headers=org).text
    assert "Procurement Decision Package" in md and "VERIFIED IMPACT" in md

    # passport updated
    sp = c.get("/api/startups/me", headers=inv).json()["passport"]
    assert sp["verified_pilots"] >= 8


def test_insights(c):
    h = login(c, "admin@innovex.in")
    assert c.get("/api/insights/heatmap", headers=h).json()["cells"]
    assert c.get("/api/insights/radar", headers=h).json()["technologies"]
    assert c.get("/api/insights/graph", headers=h).json()["nodes"]
    assert c.get("/api/insights/failure-vault", headers=h).json()["failures"]
    assert c.get("/api/admin/audit", headers=h).json()
    assert c.get("/api/admin/audit", headers=login(c, "gov@innovex.in")).status_code == 403
