"""Verifies LLM outputs are validated and merged (no network: the LLM call is mocked)."""
from app.ai import engine


def _fake(system, prompt, max_tokens=1500):
    if "Challenge Copilot" in system:
        return {"title": "Inbound Dock Throughput", "sector": "Logistics", "target_value": "30", "pilot_days": 45,
                "budget_min": 12, "budget_max": 6, "kpis": ["Dock time", "Errors"], "required_tech": ["Computer Vision", "Teleportation"],
                "metric_direction": "sideways"}
    if "Proposal Analyzer" in system:
        return {"summary": "LLM summary.", "strengths": ["Clear plan"], "weaknesses": [], "missing_evidence": ["References"],
                "suggested_scores": {"innovation": 10, "feasibility": "bad"}}
    if "Risk Copilot" in system:
        return {"risks": [{"category": "Vendor lock-in", "level": "high", "finding": "Proprietary format", "mitigation": "Export clause"},
                          {"category": "x", "level": "extreme", "finding": "ignored"}], "red_team": ["Q1?", "Q2?"]}
    if "Scale Advisor" in system:
        return {"narrative": "Committee narrative."}
    return None


def test_merge(monkeypatch):
    monkeypatch.setattr(engine, "complete_json", _fake)
    monkeypatch.setattr(engine, "active_provider", lambda: "anthropic")
    c = engine.challenge_copilot("Trucks wait too long at the warehouse dock")
    assert c["title"] == "Inbound Dock Throughput" and c["target_value"] == 30 and c["pilot_days"] == 45
    assert c["budget_min"] == 6 and c["budget_max"] == 12            # swapped into order
    assert c["required_tech"] == ["Computer Vision"]                # unknown tech dropped
    assert c["metric_direction"] == "decrease"                      # invalid value ignored
    assert c["engine"] == "anthropic+local"

    ch = {"title": "t", "description": "d", "target_value": 25, "pilot_days": 60, "budget_max": 10, "required_tech": [], "kpis": []}
    p = {"summary": "s", "approach": "a", "claimed_improvement": 30, "cost": 8, "timeline_days": 50, "integrations": "", "evidence": "", "data_handling": ""}
    s = {"id": 1, "name": "X", "technologies": [], "readiness": "mvp", "team_size": 5, "deployments": 1, "security_certified": False}
    a = engine.analyze_proposal(ch, p, s, {})
    assert a["summary"] == "LLM summary." and a["strengths"] == ["Clear plan"] and 1 <= a["suggested_scores"]["feasibility"] <= 10
    r = engine.assess_risk(ch, p, s)
    assert any(x.get("source") == "llm" for x in r["risks"]) and not any(x["level"] == "extreme" for x in r["risks"])
    assert r["red_team"] == ["Q1?", "Q2?"]
