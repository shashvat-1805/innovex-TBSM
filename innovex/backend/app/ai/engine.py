"""INNOVEX AI layer.

Modules (all return JSON-serialisable dicts with an `engine` field):
  1. challenge_copilot   problem text  -> structured challenge
  2. match_solutions     challenge     -> ranked, explained startup matches
  3. analyze_proposal    proposal      -> strengths / weaknesses / missing evidence / suggested scores
  4. assess_risk         proposal      -> risk register + AI red-team questions
  5. analyze_pilot       pilot data    -> progress, trend, projection, alerts
  6. calculate_impact    pilot data    -> verified impact, savings, ROI
  7. scale_advice        everything    -> Scale / Extend / Modify / Stop + rollout plan
  +  simulate_pilot (Pilot Simulator / digital twin), similar_challenges (cross-org reuse),
     procurement_package (pilot-to-procurement converter), passport (trust layer)

Scoring is deterministic and explainable. When an LLM is configured it refines the narrative
parts (titles, descriptions, strengths, risks, rationale) and its output is validated before use.
"""
from __future__ import annotations

import json
import math
import random
import re
from datetime import date

from .llm import active_provider, complete_json
from .text import TfIdf, tokens

# ----------------------------------------------------------------------------------------------
# Domain knowledge
# ----------------------------------------------------------------------------------------------
SECTOR_WORDS = {
    "Government": ["government", "department", "ministry", "citizen", "public", "scheme", "tender", "district", "collector", "panchayat", "e-governance", "grievance"],
    "Healthcare": ["hospital", "patient", "clinic", "health", "medical", "diagnos", "doctor", "nurse", "opd", "ambulance", "medicine"],
    "Agriculture": ["farm", "crop", "farmer", "soil", "irrigation", "agri", "harvest", "pest", "livestock", "mandi"],
    "Logistics": ["warehouse", "shipment", "delivery", "fleet", "logistic", "supply", "inventory", "goods", "truck", "freight", "dispatch"],
    "Manufacturing": ["factory", "plant", "production", "machine", "assembly", "defect", "manufactur", "shop floor", "maintenance", "downtime"],
    "University": ["student", "university", "campus", "course", "exam", "college", "faculty", "admission", "attendance"],
    "Sustainability": ["energy", "carbon", "emission", "waste", "solar", "recycl", "pollution", "water", "electricity"],
    "Smart City": ["traffic", "city", "municipal", "street", "parking", "urban", "garbage", "pothole", "flood", "drain"],
    "Corporate": ["employee", "customer", "sales", "office", "hr", "finance", "invoice", "onboarding"],
}
SECTORS = list(SECTOR_WORDS)

PATTERNS = [
    {"key": "delay", "words": ["slow", "delay", "too long", "time", "wait", "backlog", "queue", "turnaround", "late", "pending"],
     "category": "Process Efficiency", "title": "{s} Processing Optimization", "metric": "Processing time", "unit": "minutes", "direction": "decrease",
     "kpis": ["Processing time", "Cost per transaction", "Error rate", "Throughput"], "tech": ["Automation", "AI/ML", "Analytics"]},
    {"key": "cost", "words": ["cost", "expensive", "spend", "overrun", "budget", "loss", "leakage"],
     "category": "Cost Reduction", "title": "{s} Cost Reduction", "metric": "Operating cost", "unit": "INR", "direction": "decrease",
     "kpis": ["Operating cost", "Cost per unit", "Resource utilisation"], "tech": ["Analytics", "AI/ML", "Automation"]},
    {"key": "quality", "words": ["defect", "error", "mistake", "quality", "accuracy", "fraud", "fake", "wrong", "mismatch"],
     "category": "Quality & Accuracy", "title": "{s} Accuracy Improvement", "metric": "Error rate", "unit": "%", "direction": "decrease",
     "kpis": ["Error rate", "Detection accuracy", "Rework cost"], "tech": ["Computer Vision", "AI/ML", "Analytics"]},
    {"key": "resource", "words": ["waste", "energy", "emission", "water", "leak", "electricity", "fuel", "consumption"],
     "category": "Resource Efficiency", "title": "{s} Resource Efficiency", "metric": "Resource consumption", "unit": "units", "direction": "decrease",
     "kpis": ["Resource consumption", "Cost savings", "CO2 avoided"], "tech": ["IoT", "Analytics", "Renewable Energy"]},
    {"key": "service", "words": ["access", "reach", "rural", "grievance", "complaint", "service delivery", "helpdesk", "citizens", "response"],
     "category": "Service Delivery", "title": "{s} Service Delivery Improvement", "metric": "Resolution time", "unit": "hours", "direction": "decrease",
     "kpis": ["Resolution time", "Citizen satisfaction", "First-contact resolution"], "tech": ["NLP", "Chatbot", "Mobile", "GIS"]},
    {"key": "safety", "words": ["accident", "safety", "crime", "flood", "disaster", "fire", "injury", "theft", "hazard"],
     "category": "Safety & Risk", "title": "{s} Safety & Early Warning", "metric": "Incident rate", "unit": "incidents", "direction": "decrease",
     "kpis": ["Incident rate", "Detection lead time", "False alarm rate"], "tech": ["Computer Vision", "IoT", "GIS", "AI/ML"]},
    {"key": "yield", "words": ["yield", "productivity", "output", "production capacity", "income"],
     "category": "Productivity", "title": "{s} Productivity Boost", "metric": "Output per unit", "unit": "units", "direction": "increase",
     "kpis": ["Output per unit", "Input cost", "Adoption rate"], "tech": ["IoT", "Drones", "AI/ML", "Analytics"]},
    {"key": "engage", "words": ["adoption", "engagement", "attendance", "dropout", "satisfaction", "participation", "retention"],
     "category": "Engagement", "title": "{s} Engagement Improvement", "metric": "Engagement rate", "unit": "%", "direction": "increase",
     "kpis": ["Engagement rate", "Retention", "Satisfaction score"], "tech": ["Mobile", "Analytics", "NLP"]},
]

TECHNOLOGIES = ["AI/ML", "Computer Vision", "NLP", "Chatbot", "IoT", "Robotics", "Automation", "Blockchain", "Drones", "GIS",
                "Analytics", "Cloud", "Mobile", "AR/VR", "Renewable Energy", "Cybersecurity", "Edge Computing", "Digital Twin"]
TECH_WORDS = {
    "Computer Vision": ["camera", "vision", "image", "video", "cctv", "scan", "visual", "photo"],
    "NLP": ["language", "text", "document", "marathi", "hindi", "speech", "voice", "nlp"],
    "Chatbot": ["chatbot", "whatsapp", "assistant", "helpdesk"],
    "IoT": ["sensor", "iot", "device", "meter", "tracking", "rfid", "gps", "monitor"],
    "Robotics": ["robot", "robotic", "arm", "picking"],
    "Automation": ["automat", "workflow", "manual", "rpa", "paperwork"],
    "Blockchain": ["blockchain", "ledger", "tamper", "traceab"],
    "Drones": ["drone", "aerial", "uav"],
    "GIS": ["map", "gis", "location", "geospatial", "satellite"],
    "Analytics": ["dashboard", "analytics", "report", "data", "insight", "forecast"],
    "Mobile": ["mobile", "app", "smartphone", "sms"],
    "Renewable Energy": ["solar", "renewable", "battery", "wind"],
    "Cybersecurity": ["security", "cyber", "breach", "privacy"],
    "AI/ML": ["predict", "ai", "machine learning", "intelligent", "detect", "recommend"],
}
READINESS_SCORE = {"prototype": 0.25, "mvp": 0.5, "production": 0.8, "enterprise": 1.0}
READINESS_FACTOR = {"prototype": 0.6, "mvp": 0.75, "production": 0.9, "enterprise": 0.95}
CRITERIA = ["innovation", "feasibility", "cost", "security", "scalability", "team", "impact"]


def _engine_name(used_llm: bool) -> str:
    return f"{active_provider()}+local" if used_llm else "local"


def _clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def _contains(text: str, word: str) -> bool:
    return word in text


def _detect_tech(text: str) -> list[str]:
    low = (text or "").lower()
    found = []
    for tech, words in TECH_WORDS.items():
        if any(re.search(rf"\b{re.escape(w)}", low) for w in words):
            found.append(tech)
    for tech in TECHNOLOGIES:
        if tech.lower() in low and tech not in found:
            found.append(tech)
    return found


def _str_list(v, limit=8) -> list[str] | None:
    if isinstance(v, list) and all(isinstance(x, str) for x in v) and v:
        return [x.strip()[:300] for x in v if x.strip()][:limit]
    return None


def _num(v, lo=None, hi=None):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    if math.isnan(f) or (lo is not None and f < lo) or (hi is not None and f > hi):
        return None
    return f


# ----------------------------------------------------------------------------------------------
# 1. Challenge Copilot
# ----------------------------------------------------------------------------------------------
def _parse_numbers(text: str) -> dict:
    low = text.lower().replace(",", "")
    out: dict = {}
    pct = re.findall(r"(\d+(?:\.\d+)?)\s*(?:%|percent)", low)
    if pct:
        out["target_value"] = float(pct[0])
    m = re.search(r"(\d+)\s*(day|days|week|weeks|month|months)\b", low)
    if m:
        n, unit = int(m.group(1)), m.group(2)
        out["pilot_days"] = n * (30 if unit.startswith("month") else 7 if unit.startswith("week") else 1)
    m = re.search(r"(?:₹|rs\.?|inr)?\s*(\d+(?:\.\d+)?)\s*(?:-|to|–)\s*(\d+(?:\.\d+)?)\s*(lakh|lakhs|lac|l|crore|cr)\b", low)
    if m:
        f = 100 if m.group(3).startswith("cr") else 1
        out["budget_min"], out["budget_max"] = float(m.group(1)) * f, float(m.group(2)) * f
    else:
        m = re.search(r"(?:₹|rs\.?|inr)\s*(\d+(?:\.\d+)?)\s*(lakh|lakhs|lac|l|crore|cr)?\b", low) or re.search(
            r"(\d+(?:\.\d+)?)\s*(lakh|lakhs|lac|crore|cr)\b", low)
        if m:
            f = 100 if (m.group(2) or "").startswith("cr") else 1
            out["budget_max"] = float(m.group(1)) * f
            out["budget_min"] = round(out["budget_max"] * 0.5, 1)
    return out


def _detect_sector(low: str, fallback: str | None) -> tuple[str, str | None]:
    best, best_hits, subject = None, 0, None
    for sector, words in SECTOR_WORDS.items():
        hits = [w for w in words if w in low]
        if len(hits) > best_hits:
            best, best_hits, subject = sector, len(hits), hits[0]
    if fallback and fallback in SECTORS and best_hits <= 1:
        return fallback, subject
    return best or fallback or "Corporate", subject


def _local_copilot(raw: str, org_sector: str | None) -> dict:
    low = raw.lower()
    sector, subject = _detect_sector(low, org_sector)
    scored = sorted(PATTERNS, key=lambda p: -sum(low.count(w) for w in p["words"]))
    pat = scored[0] if sum(low.count(w) for w in scored[0]["words"]) else PATTERNS[0]
    if not subject:
        toks = [t for t in re.findall(r"[a-z]{5,}", low) if t not in {"their", "which", "there", "about", "being", "these"}]
        subject = toks[0] if toks else sector
    subject_title = subject.rstrip("s").replace("-", " ").title() if subject else sector
    nums = _parse_numbers(raw)
    default_budget = {"Government": (10, 25), "Healthcare": (8, 20), "Manufacturing": (8, 20)}.get(sector, (5, 10))
    tech = list(dict.fromkeys(_detect_tech(raw) + pat["tech"]))[:5]
    target = nums.get("target_value", 25.0)
    days = nums.get("pilot_days", 60)
    title = pat["title"].format(s=subject_title)
    desc = (
        f"{raw.strip()}\n\nWe are seeking solution providers who can {'reduce' if pat['direction'] == 'decrease' else 'increase'} the "
        f"{pat['metric'].lower()} by at least {target:g}% within a {days}-day controlled pilot. "
        f"Proposals must state a measurable baseline, integration needs and data-handling approach."
    )
    direction_word = "reduction" if pat["direction"] == "decrease" else "increase"
    return {
        "title": title,
        "description": desc,
        "sector": sector,
        "category": pat["category"],
        "target_metric": pat["metric"],
        "metric_unit": pat["unit"],
        "metric_direction": pat["direction"],
        "target_value": target,
        "pilot_days": days,
        "budget_min": nums.get("budget_min", float(default_budget[0])),
        "budget_max": nums.get("budget_max", float(default_budget[1])),
        "kpis": pat["kpis"],
        "required_tech": tech,
        "success_criteria": [
            f"≥{target:g}% {direction_word} in {pat['metric'].lower()} vs. measured baseline",
            "No high-severity incidents during the pilot",
            "≥70% positive end-user feedback",
            "Pilot delivered within approved budget",
        ],
        "clarifying_questions": [
            f"What is the current baseline {pat['metric'].lower()} and how is it measured?",
            "How many sites/units should the pilot cover?",
            "Which existing systems must the solution integrate with?",
            "Are there data-residency or security constraints (e.g. personal data, CERT-In)?",
        ],
    }


def challenge_copilot(raw: str, org_sector: str | None = None) -> dict:
    local = _local_copilot(raw, org_sector)
    llm = complete_json(
        "You are INNOVEX Challenge Copilot. Convert an organization's messy problem description into a structured, "
        "measurable innovation challenge suitable for startups to bid on. Budgets are in INR lakh.",
        f"Problem description:\n{raw}\n\nOrganization sector hint: {org_sector or 'unknown'}\n\n"
        "Return JSON with keys: title (<=8 words), description (2-4 sentences, measurable), sector (one of "
        f"{SECTORS}), category, target_metric, metric_unit, metric_direction ('decrease' or 'increase'), target_value "
        "(percent improvement number), pilot_days (int), budget_min, budget_max (INR lakh numbers), kpis (3-5 strings), "
        f"required_tech (subset of {TECHNOLOGIES}), success_criteria (3-5 strings), clarifying_questions (3-4 strings).",
    )
    used = False
    if llm:
        for k in ("title", "description", "category", "target_metric", "metric_unit"):
            if isinstance(llm.get(k), str) and llm[k].strip():
                local[k] = llm[k].strip()[:2000]
                used = True
        if llm.get("sector") in SECTORS:
            local["sector"] = llm["sector"]
        if llm.get("metric_direction") in ("decrease", "increase"):
            local["metric_direction"] = llm["metric_direction"]
        for k, lo, hi in (("target_value", 1, 100), ("pilot_days", 7, 365), ("budget_min", 0, 100000), ("budget_max", 0, 100000)):
            v = _num(llm.get(k), lo, hi)
            if v is not None:
                local[k] = int(v) if k == "pilot_days" else v
        for k in ("kpis", "success_criteria", "clarifying_questions"):
            v = _str_list(llm.get(k))
            if v:
                local[k] = v
        t = _str_list(llm.get("required_tech"))
        if t:
            local["required_tech"] = [x for x in t if x in TECHNOLOGIES] or local["required_tech"]
        if local["budget_min"] > local["budget_max"]:
            local["budget_min"], local["budget_max"] = local["budget_max"], local["budget_min"]
    local["engine"] = _engine_name(used)
    return local


# ----------------------------------------------------------------------------------------------
# Trust layer: Innovation Passport
# ----------------------------------------------------------------------------------------------
def improvement_pct(baseline: float, value: float, direction: str) -> float:
    if not baseline:
        return 0.0
    if direction == "increase":
        return (value - baseline) / abs(baseline) * 100
    return (baseline - value) / abs(baseline) * 100


def passport(startup: dict, pilots: list[dict]) -> dict:
    finished = [p for p in pilots if p["status"] in ("completed", "failed")]
    successful = [p for p in finished if p["status"] == "completed" and p.get("achieved_pct", 0) >= p.get("target_pct", 0) * 0.9]
    impacts = [p["achieved_pct"] for p in finished if p.get("achieved_pct") is not None]
    gov = sum(1 for p in finished if p.get("org_type") == "Government")
    validated = sum(1 for p in finished if p.get("validated"))
    avg = round(sum(impacts) / len(impacts), 1) if impacts else None
    rate = len(successful) / len(finished) if finished else None
    trust = 30 + 10 * READINESS_SCORE.get(startup.get("readiness", "mvp"), 0.5) * 2
    if finished:
        trust = 20 + 45 * rate + 15 * min(1, len(finished) / 5) + 10 * (validated / len(finished)) + 10 * (1 if startup.get("security_certified") else 0)
    level = "Platinum" if trust >= 85 else "Gold" if trust >= 70 else "Silver" if trust >= 50 else "Emerging"
    return {
        "startup_id": startup["id"],
        "name": startup["name"],
        "verified_pilots": len(finished),
        "successful_pilots": len(successful),
        "active_pilots": sum(1 for p in pilots if p["status"] == "active"),
        "success_rate": round(rate * 100) if rate is not None else None,
        "average_impact_pct": avg,
        "government_deployments": gov,
        "corporate_deployments": len(finished) - gov,
        "independent_validations": validated,
        "security_status": "Verified" if startup.get("security_certified") else "Self-declared",
        "readiness": startup.get("readiness"),
        "trust_score": round(trust),
        "trust_level": level,
        "badge": (f"INNOVEX-verified: {avg:g}% average measured improvement across {len(finished)} pilot{'s' if len(finished) != 1 else ''}"
                  if avg is not None else "No verified pilots yet"),
        "history": [
            {"pilot_id": p["id"], "challenge": p.get("challenge_title"), "organization": p.get("org_name"),
             "status": p["status"], "achieved_pct": p.get("achieved_pct"), "target_pct": p.get("target_pct"), "validated": p.get("validated")}
            for p in pilots
        ],
    }


# ----------------------------------------------------------------------------------------------
# 2. Solution Matcher
# ----------------------------------------------------------------------------------------------
def _startup_doc(s: dict) -> str:
    return " ".join([s["name"], s.get("tagline", ""), s.get("description", ""), " ".join(s.get("technologies", [])), " ".join(s.get("sectors", []))])


def _challenge_doc(c: dict) -> str:
    return " ".join([c["title"], c.get("description", ""), c.get("raw_problem", ""), c.get("category", ""), c.get("target_metric", ""),
                     " ".join(c.get("kpis", [])), " ".join(c.get("required_tech", []))])


def match_solutions(challenge: dict, startups: list[dict], passports: dict[int, dict], top: int = 10) -> dict:
    if not startups:
        return {"matches": [], "engine": "local"}
    tf = TfIdf([_startup_doc(s) for s in startups])
    sims = tf.query(_challenge_doc(challenge))
    max_sim = max(sims) or 1
    req = set(challenge.get("required_tech") or []) | set(_detect_tech(_challenge_doc(challenge)))
    req_core = set(challenge.get("required_tech") or []) or req
    bmax = challenge.get("budget_max") or 0
    results = []
    for s, sim in zip(startups, sims):
        st_tech = set(s.get("technologies", []))
        shared = sorted(req_core & st_tech)
        tech = len(shared) / len(req_core) if req_core else 0.5
        sector_ok = challenge.get("sector") in (s.get("sectors") or [])
        if bmax and s.get("price_min"):
            budget = 1.0 if s["price_min"] <= bmax else 0.5 if s["price_min"] <= bmax * 1.3 else 0.0
        else:
            budget = 0.7
        ready = READINESS_SCORE.get(s.get("readiness", "mvp"), 0.5)
        pp = passports.get(s["id"]) or {}
        if pp.get("verified_pilots"):
            track = 0.6 * (pp["success_rate"] or 0) / 100 + 0.4 * min(1, pp["verified_pilots"] / 4)
        else:
            track = 0.25 + 0.25 * min(1, s.get("deployments", 0) / 10)
        sim_n = sim / max_sim
        breakdown = {"text_similarity": sim_n, "technology_fit": tech, "sector_fit": 1.0 if sector_ok else 0.0,
                     "budget_fit": budget, "readiness": ready, "track_record": track}
        weights = {"text_similarity": 0.28, "technology_fit": 0.25, "sector_fit": 0.15, "budget_fit": 0.10, "readiness": 0.08, "track_record": 0.14}
        score = sum(breakdown[k] * w for k, w in weights.items())
        reasons, gaps = [], []
        if sector_ok:
            reasons.append(f"Same industry ({challenge.get('sector')})")
        if shared:
            reasons.append(f"Same technology: {', '.join(shared)}")
        missing = sorted(req_core - st_tech)
        if missing and len(missing) < len(req_core):
            gaps.append(f"Does not list: {', '.join(missing)}")
        elif missing:
            gaps.append("No overlap with required technologies")
        if s.get("deployments", 0) >= 3:
            reasons.append(f"Similar deployments: {s['deployments']} live installations")
        if pp.get("verified_pilots"):
            reasons.append(pp["badge"])
        else:
            gaps.append("No INNOVEX-verified pilots yet")
        if budget == 1.0 and bmax:
            reasons.append(f"Within budget (from ₹{s['price_min']:g}L vs ₹{bmax:g}L cap)")
        elif budget == 0.5:
            gaps.append("Pricing slightly above budget")
        elif budget == 0.0:
            gaps.append("Pricing above budget")
        if ready >= 0.8:
            reasons.append(f"{s.get('readiness', '').title()}-ready solution")
        elif ready <= 0.25:
            gaps.append("Prototype-stage maturity")
        if s.get("security_certified"):
            reasons.append("Security verified")
        if "integrat" in s.get("description", "").lower() or "api" in s.get("description", "").lower():
            reasons.append("Required integration available (APIs)")
        if sim_n > 0.8:
            reasons.append("Solution description closely matches the problem")
        results.append({
            "startup_id": s["id"], "name": s["name"], "tagline": s.get("tagline", ""), "readiness": s.get("readiness"),
            "technologies": s.get("technologies", []), "score": round(score * 100),
            "breakdown": {k: round(v * 100) for k, v in breakdown.items()}, "reasons": reasons, "gaps": gaps,
            "trust_level": pp.get("trust_level"),
        })
    results.sort(key=lambda r: -r["score"])
    return {"matches": results[:top], "weights": {"text_similarity": 28, "technology_fit": 25, "sector_fit": 15, "budget_fit": 10, "readiness": 8, "track_record": 14},
            "engine": "local", "method": "Explainable weighted scoring: TF-IDF semantic similarity + technology, sector, budget, readiness and verified track record."}


# ----------------------------------------------------------------------------------------------
# 3. Proposal Analyzer
# ----------------------------------------------------------------------------------------------
EVIDENCE_WORDS = ["case study", "pilot", "deployed", "deployment", "customer", "client", "certified", "iso", "reference", "results", "measured", "patent", "award"]


def _local_proposal(ch: dict, p: dict, s: dict, pp: dict) -> dict:
    strengths, weaknesses, missing = [], [], []
    target = ch.get("target_value") or 25
    claim = p.get("claimed_improvement") or 0
    text = " ".join([p.get("summary", ""), p.get("approach", ""), p.get("evidence", "")]).lower()
    if claim >= target:
        strengths.append(f"Claims {claim:g}% improvement, meeting the {target:g}% target")
    elif claim > 0:
        weaknesses.append(f"Claimed improvement ({claim:g}%) is below the {target:g}% target")
    else:
        missing.append("No quantified improvement claim")
    bmax = ch.get("budget_max") or 0
    if bmax:
        if p.get("cost", 0) <= bmax:
            strengths.append(f"Pilot cost ₹{p.get('cost', 0):g}L is within the ₹{bmax:g}L budget")
        else:
            weaknesses.append(f"Pilot cost ₹{p.get('cost', 0):g}L exceeds the ₹{bmax:g}L budget")
    days = ch.get("pilot_days") or 60
    if p.get("timeline_days", 0) <= days:
        strengths.append(f"Delivers within the {days}-day pilot window")
    else:
        weaknesses.append(f"Timeline ({p.get('timeline_days')} days) is longer than the {days}-day pilot")
    shared = sorted(set(ch.get("required_tech") or []) & set(s.get("technologies") or []))
    if shared:
        strengths.append(f"Uses required technologies: {', '.join(shared)}")
    ev_hits = [w for w in EVIDENCE_WORDS if w in text]
    if len(ev_hits) >= 2 or len(p.get("evidence", "")) > 80:
        strengths.append("Provides supporting evidence from previous work")
    else:
        missing.append("Case studies or references from comparable deployments")
    if pp.get("verified_pilots"):
        strengths.append(pp["badge"])
    if not re.search(r"\d", p.get("evidence", "")):
        missing.append("Quantified results from earlier deployments")
    if len(p.get("approach", "")) < 120:
        weaknesses.append("Implementation approach is thin on detail")
    if not p.get("integrations", "").strip():
        missing.append("Integration plan with existing systems")
    if not p.get("data_handling", "").strip():
        missing.append("Data handling / privacy approach")
    if "baseline" not in text:
        missing.append("How the baseline will be measured")
    if s.get("readiness") in ("prototype",):
        weaknesses.append("Solution is still at prototype stage")
    if s.get("team_size", 5) < 4:
        weaknesses.append(f"Small team ({s.get('team_size')}) for delivery and support")

    ready = READINESS_SCORE.get(s.get("readiness", "mvp"), 0.5)
    novelty = len(set(tokens(text)) - set(tokens(_challenge_doc(ch))))
    cost_ratio = (p.get("cost", 0) / bmax) if bmax else 0.8
    sc = {
        "innovation": 5 + min(3, novelty / 25) + (1 if len(shared) >= 2 else 0),
        "feasibility": 4 + 4 * ready + (1 if p.get("timeline_days", 99) <= days else -1),
        "cost": 9 - 4 * _clamp(cost_ratio, 0, 1.5),
        "security": 5 + (3 if s.get("security_certified") else 0) + (1 if p.get("data_handling") else -1),
        "scalability": 4 + 3 * ready + min(2, s.get("deployments", 0) / 5),
        "team": 4 + min(3, s.get("team_size", 5) / 8) + (2 if pp.get("verified_pilots") else 0),
        "impact": 3 + 6 * _clamp(claim / max(target * 1.4, 1)),
    }
    sc = {k: round(_clamp(v, 1, 10), 1) for k, v in sc.items()}
    overall = round(sum(sc.values()) / len(sc), 1)
    summary = (f"{s['name']} proposes {p.get('summary', '')[:160].rstrip('.')}. Overall AI pre-score {overall}/10 "
               f"with {len(strengths)} strengths, {len(weaknesses)} weaknesses and {len(missing)} evidence gaps.")
    return {"summary": summary, "strengths": strengths, "weaknesses": weaknesses, "missing_evidence": missing,
            "suggested_scores": sc, "overall_score": overall}


def analyze_proposal(ch: dict, p: dict, s: dict, pp: dict) -> dict:
    local = _local_proposal(ch, p, s, pp)
    llm = complete_json(
        "You are INNOVEX Proposal Analyzer, an impartial procurement evaluation assistant. Be specific and evidence-based.",
        f"CHALLENGE:\n{json.dumps({k: ch.get(k) for k in ('title', 'description', 'target_metric', 'target_value', 'pilot_days', 'budget_min', 'budget_max', 'kpis', 'required_tech')})}\n\n"
        f"STARTUP:\n{json.dumps({k: s.get(k) for k in ('name', 'description', 'technologies', 'readiness', 'team_size', 'deployments', 'security_certified')})}\n"
        f"VERIFIED TRACK RECORD: {pp.get('badge', 'none')}\n\nPROPOSAL:\n{json.dumps({k: p.get(k) for k in ('summary', 'approach', 'claimed_improvement', 'cost', 'timeline_days', 'integrations', 'evidence', 'data_handling')})}\n\n"
        "Return JSON: summary (2 sentences), strengths (list), weaknesses (list), missing_evidence (list), "
        f"suggested_scores (object with keys {CRITERIA}, each 1-10).",
    )
    used = False
    if llm:
        for k in ("strengths", "weaknesses", "missing_evidence"):
            v = _str_list(llm.get(k))
            if v is not None:
                local[k] = v
                used = True
        if isinstance(llm.get("summary"), str) and llm["summary"].strip():
            local["summary"] = llm["summary"].strip()[:800]
        sc = llm.get("suggested_scores")
        if isinstance(sc, dict):
            for c in CRITERIA:
                v = _num(sc.get(c), 1, 10)
                if v is not None:  # blend LLM judgement with deterministic score for stability
                    local["suggested_scores"][c] = round((local["suggested_scores"][c] + v) / 2, 1)
            local["overall_score"] = round(sum(local["suggested_scores"].values()) / len(CRITERIA), 1)
    local["engine"] = _engine_name(used)
    return local


# ----------------------------------------------------------------------------------------------
# 4. Risk Copilot + AI Red-Team
# ----------------------------------------------------------------------------------------------
def _risk(category, level, finding, mitigation):
    return {"category": category, "level": level, "finding": finding, "mitigation": mitigation}


def _local_risk(ch: dict, p: dict, s: dict) -> dict:
    text = " ".join([p.get("summary", ""), p.get("approach", ""), p.get("integrations", ""), p.get("data_handling", "")]).lower()
    risks = []
    personal = any(w in text + ch.get("description", "").lower() for w in ["aadhaar", "patient", "citizen", "personal", "biometric", "face", "health record"])
    if not s.get("security_certified"):
        risks.append(_risk("Cybersecurity", "high" if personal else "medium",
                           "Vendor has no verified security certification" + (" and the solution processes personal data" if personal else ""),
                           "Require VAPT report / ISO 27001 or CERT-In empanelled audit before go-live"))
    if personal and "encrypt" not in text:
        risks.append(_risk("Data privacy", "high", "Personal data involved but encryption/anonymisation is not described",
                           "Mandate encryption at rest & in transit, data minimisation and DPDP Act 2023 compliance"))
    if "cloud" in text and not any(w in text for w in ["india", "meity", "on-prem", "on prem", "local"]):
        risks.append(_risk("Data residency", "medium", "Cloud hosting mentioned without data-residency commitment",
                           "Require hosting in India / MeitY-empanelled cloud"))
    if any(w in text for w in ["proprietary", "exclusive", "subscription", "licence", "license", "closed"]) and not any(w in text for w in ["open api", "export", "open standard", "open-source", "open source"]):
        risks.append(_risk("Vendor lock-in", "medium", "Proprietary/subscription model without data-export or open-API commitment",
                           "Contract clause for data export in open formats and API access; escrow for critical code"))
    target = ch.get("target_value") or 25
    claim = p.get("claimed_improvement") or 0
    if claim > max(2 * target, 60):
        risks.append(_risk("Unrealistic claims", "high", f"Claimed {claim:g}% improvement is more than double the {target:g}% target",
                           "Insist on baseline measurement and staged milestones; pay on verified outcomes"))
    elif claim > 1.5 * target:
        risks.append(_risk("Unrealistic claims", "medium", f"Claimed {claim:g}% is well above the {target:g}% target",
                           "Request evidence from comparable deployments"))
    days = ch.get("pilot_days") or 60
    if p.get("timeline_days", 0) < days * 0.4:
        risks.append(_risk("Implementation", "medium", "Very aggressive timeline may skip integration/testing",
                           "Ask for a detailed week-by-week plan with acceptance tests"))
    if s.get("readiness") in ("prototype", "mvp"):
        risks.append(_risk("Implementation", "medium" if s.get("readiness") == "mvp" else "high",
                           f"Solution maturity is '{s.get('readiness')}'", "Limit pilot scope to one site; require rollback plan"))
    if p.get("integrations", "").strip() and len(p["integrations"].split(",")) >= 3:
        risks.append(_risk("Implementation", "medium", "Multiple system integrations required", "Integration test environment and owner per interface"))
    bmax = ch.get("budget_max") or 0
    if bmax and p.get("cost", 0) > bmax:
        risks.append(_risk("Financial", "high", "Pilot cost exceeds approved budget", "Negotiate scope or phase payments"))
    if s.get("team_size", 5) < 4:
        risks.append(_risk("Financial", "medium", "Small vendor team — continuity risk", "Require support SLA and key-person backup"))
    weights = {"low": 8, "medium": 18, "high": 32}
    score = min(100, sum(weights[r["level"]] for r in risks))
    overall = "high" if score >= 60 or any(r["level"] == "high" for r in risks) and score >= 40 else "medium" if score >= 25 else "low"
    red_team = [
        f"What happens to the {ch.get('target_metric', 'KPI').lower()} if the system is down for a full day?",
        "Show the improvement on a site with poor connectivity / legacy hardware.",
        "Which part of the claimed gain comes from process change versus the technology itself?",
        "How does accuracy degrade on data unlike your training/previous customers?",
        "Who owns the data and models at the end of the contract?",
    ]
    if personal:
        red_team.append("Walk us through a data-breach scenario: detection time, notification and containment.")
    return {"overall": overall, "score": score, "risks": risks, "red_team": red_team}


def assess_risk(ch: dict, p: dict, s: dict) -> dict:
    local = _local_risk(ch, p, s)
    llm = complete_json(
        "You are INNOVEX Risk Copilot and AI Red-Team. Find cybersecurity, data privacy, vendor lock-in, unrealistic-claim, "
        "implementation and financial risks in a startup proposal for an Indian organization. Be concrete.",
        f"CHALLENGE: {ch.get('title')} — {ch.get('description', '')[:800]}\nTarget {ch.get('target_value')}%, budget ₹{ch.get('budget_min')}-{ch.get('budget_max')}L, {ch.get('pilot_days')} days.\n"
        f"STARTUP: {s.get('name')} readiness={s.get('readiness')} team={s.get('team_size')} security_certified={s.get('security_certified')}\n"
        f"PROPOSAL: {json.dumps({k: p.get(k) for k in ('summary', 'approach', 'claimed_improvement', 'cost', 'timeline_days', 'integrations', 'data_handling')})}\n\n"
        "Return JSON: risks (list of {category, level: low|medium|high, finding, mitigation}, max 6) and red_team (list of 4-6 adversarial test questions).",
    )
    used = False
    if llm:
        extra = []
        for r in llm.get("risks", []) if isinstance(llm.get("risks"), list) else []:
            if isinstance(r, dict) and r.get("level") in ("low", "medium", "high") and r.get("finding"):
                extra.append(_risk(str(r.get("category", "General"))[:40], r["level"], str(r["finding"])[:300], str(r.get("mitigation", ""))[:300]))
        known = {(r["category"].lower(), r["finding"][:30].lower()) for r in local["risks"]}
        for r in extra:
            if (r["category"].lower(), r["finding"][:30].lower()) not in known:
                r["source"] = "llm"
                local["risks"].append(r)
                used = True
        rt = _str_list(llm.get("red_team"))
        if rt:
            local["red_team"] = rt
            used = True
        weights = {"low": 8, "medium": 18, "high": 32}
        local["score"] = min(100, sum(weights[r["level"]] for r in local["risks"]))
        local["overall"] = "high" if local["score"] >= 60 else "medium" if local["score"] >= 25 else "low"
    local["engine"] = _engine_name(used)
    return local


# ----------------------------------------------------------------------------------------------
# 5. Pilot Analyst
# ----------------------------------------------------------------------------------------------
def _linreg(xs, ys):
    n = len(xs)
    if n < 2:
        return 0.0, ys[0] if ys else 0.0
    mx, my = sum(xs) / n, sum(ys) / n
    den = sum((x - mx) ** 2 for x in xs) or 1
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den
    return slope, my - slope * mx


def analyze_pilot(pl: dict) -> dict:
    ms = sorted(pl.get("measurements", []), key=lambda m: m["day"])
    evs = pl.get("events", [])
    base, direction, dur = pl["baseline"], pl["direction"], pl["duration_days"]
    series = [{"day": m["day"], "value": m["value"], "improvement": round(improvement_pct(base, m["value"], direction), 1)} for m in ms]
    latest = series[-1] if series else None
    current = latest["improvement"] if latest else 0.0
    last_day = latest["day"] if latest else 0
    recent = series[-6:]
    slope, icpt = _linreg([p["day"] for p in recent], [p["improvement"] for p in recent]) if len(recent) >= 2 else (0.0, current)
    projected = round(min(95.0, max(-50.0, current + max(slope, -5) * max(0, dur - last_day) * 0.6)), 1) if series else 0.0
    target = pl["target_pct"]
    incidents = [e for e in evs if e["kind"] == "incident"]
    high = sum(1 for e in incidents if e.get("severity") == "high")
    ratings = [e["rating"] for e in evs if e["kind"] == "feedback" and e.get("rating")]
    satisfaction = round(sum(ratings) / len(ratings) / 5 * 100) if ratings else None
    spent = ms[-1]["cost_spent"] if ms else 0
    progress = last_day / dur if dur else 0
    burn = (spent / pl["budget"]) if pl.get("budget") else 0
    alerts = []
    if series and projected < target:
        alerts.append(f"Projected end result {projected:g}% is below the {target:g}% target")
    if high:
        alerts.append(f"{high} high-severity incident(s) recorded")
    if burn > progress + 0.2:
        alerts.append(f"Budget burn {round(burn * 100)}% ahead of time elapsed {round(progress * 100)}%")
    if satisfaction is not None and satisfaction < 60:
        alerts.append(f"User satisfaction low ({satisfaction}%)")
    if len(series) >= 3 and slope < 0:
        alerts.append("Improvement trend is declining over recent measurements")
    if not series:
        status = "awaiting-data"
    elif current >= target:
        status = "target-met"
    elif projected >= target:
        status = "on-track"
    elif projected >= target * 0.7:
        status = "at-risk"
    else:
        status = "off-track"
    return {
        "status": status, "current_improvement_pct": current, "projected_improvement_pct": projected, "target_pct": target,
        "promised_pct": pl.get("promised_pct"), "trend_per_day": round(slope, 3), "days_elapsed": last_day, "progress_pct": round(progress * 100),
        "budget_spent": spent, "budget_burn_pct": round(burn * 100), "incidents": {"total": len(incidents), "high": high,
        "medium": sum(1 for e in incidents if e.get("severity") == "medium"), "low": sum(1 for e in incidents if e.get("severity") == "low")},
        "satisfaction_pct": satisfaction, "feedback_count": len(ratings),
        "milestones": [e["title"] for e in evs if e["kind"] == "milestone"],
        "evidence_items": sum(1 for e in evs if e["kind"] == "evidence"),
        "series": series, "alerts": alerts, "engine": "local",
    }


# ----------------------------------------------------------------------------------------------
# 6. Impact Calculator
# ----------------------------------------------------------------------------------------------
def calculate_impact(pl: dict, analysis: dict, challenge: dict) -> dict:
    achieved = analysis["current_improvement_pct"]
    annual_cost = challenge.get("annual_process_cost") or 0
    savings = round(annual_cost * achieved / 100, 1) if annual_cost and achieved > 0 and pl["direction"] == "decrease" else 0.0
    if pl["direction"] == "increase" and annual_cost and achieved > 0:
        savings = round(annual_cost * achieved / 100 * 0.5, 1)  # value of extra output, conservatively 50%
    pilot_cost = analysis["budget_spent"] or pl.get("budget", 0)
    scale_cost = round(pilot_cost * 3.0, 1)
    roi = round((3 * savings - scale_cost) / scale_cost * 100) if scale_cost and savings else None  # 3-year horizon
    payback = round(scale_cost / savings * 12, 1) if savings else None
    unit = pl.get("metric_unit", "")
    abs_change = round(abs(pl["baseline"] * achieved / 100), 2)
    co2 = None
    if challenge.get("category") == "Resource Efficiency" and achieved > 0:
        co2 = round(annual_cost * achieved / 100 * 0.8, 1)  # tCO2e/yr proxy for energy spend
    vs_promise = round(achieved - (pl.get("promised_pct") or 0), 1)
    verified = bool(pl.get("validated")) and pl["status"] in ("completed", "active") and achieved > 0
    headline = []
    if achieved:
        headline.append(f"{achieved:g}% {pl['metric_name'].lower()} {'reduction' if pl['direction'] == 'decrease' else 'increase'}")
    if savings:
        headline.append(f"₹{savings:g}L projected annual savings")
    if analysis.get("satisfaction_pct") is not None:
        headline.append(f"{analysis['satisfaction_pct']}% user satisfaction")
    return {
        "achieved_pct": achieved, "target_pct": pl["target_pct"], "promised_pct": pl.get("promised_pct"), "vs_promise_pct": vs_promise,
        "absolute_change": f"{abs_change:g} {unit}".strip(), "annual_savings_lakh": savings, "pilot_cost_lakh": pilot_cost,
        "estimated_scale_cost_lakh": scale_cost, "roi_pct": roi, "payback_months": payback, "co2_avoided_t": co2,
        "satisfaction_pct": analysis.get("satisfaction_pct"), "verified": verified,
        "verification_label": "VERIFIED IMPACT" if verified else "UNVERIFIED — awaiting independent validation",
        "headline": headline,
        "impact_ledger": [
            {"claim": f"{pl.get('promised_pct', 0):g}% improvement promised", "evidence": f"{len(analysis['series'])} measurements, latest {achieved:g}%",
             "status": "met" if achieved >= (pl.get("promised_pct") or 0) else "not met"},
            {"claim": f"Target {pl['target_pct']:g}%", "evidence": f"Measured {achieved:g}% vs baseline {pl['baseline']:g} {unit}", "status": "met" if achieved >= pl["target_pct"] else "not met"},
            {"claim": "Within budget", "evidence": f"Spent ₹{pilot_cost:g}L of ₹{pl.get('budget', 0):g}L", "status": "met" if pilot_cost <= (pl.get("budget") or pilot_cost) else "not met"},
            {"claim": "Safe operation", "evidence": f"{analysis['incidents']['high']} high-severity incidents", "status": "met" if analysis["incidents"]["high"] == 0 else "not met"},
        ],
        "engine": "local",
    }


# ----------------------------------------------------------------------------------------------
# 7. Scale Advisor
# ----------------------------------------------------------------------------------------------
def scale_advice(pl: dict, analysis: dict, impact: dict, challenge: dict, startup: dict, similar_orgs: int) -> dict:
    a, t = analysis["current_improvement_pct"], pl["target_pct"]
    proj = analysis["projected_improvement_pct"]
    sat = analysis.get("satisfaction_pct")
    high = analysis["incidents"]["high"]
    finished = analysis["progress_pct"] >= 100
    reasons = []
    if a >= t and high == 0 and (sat is None or sat >= 70):
        rec, conf = "scale", 0.75 + min(0.2, (a - t) / 100)
        reasons += [f"Achieved {a:g}% vs {t:g}% target", "No high-severity incidents"]
        if sat is not None:
            reasons.append(f"User satisfaction {sat}%")
    elif a >= t and (high > 0 or (sat is not None and sat < 70)):
        rec, conf = "modify", 0.65
        reasons += [f"Target met ({a:g}%) but operational issues remain", f"{high} high-severity incidents" if high else f"Satisfaction only {sat}%"]
    elif a >= 0.7 * t and (not finished or proj >= t):
        rec, conf = "extend", 0.6
        reasons += [f"At {a:g}% of {t:g}% target with positive trend", f"Projected {proj:g}% if extended"]
    elif a >= 0.5 * t:
        rec, conf = "modify", 0.55
        reasons += [f"Partial result ({a:g}% vs {t:g}%)", "Scope or approach change needed before scaling"]
    else:
        rec, conf = "stop", 0.7
        reasons += [f"Result {a:g}% far below {t:g}% target", "Little evidence the trend will recover"]
    if impact.get("roi_pct") is not None:
        reasons.append(f"Projected 3-year ROI {impact['roi_pct']}% (payback {impact['payback_months']} months)")
    if not pl.get("validated"):
        reasons.append("Results not yet independently validated — validate before procurement")
        conf -= 0.1
    sites = max(3, min(25, similar_orgs + 3))
    pilot_cost = impact["pilot_cost_lakh"] or pl.get("budget", 0)
    plan = None
    if rec in ("scale", "extend", "modify"):
        weeks = {"scale": 16, "extend": 8, "modify": 10}[rec]
        plan = {
            "rollout_plan": [
                {"phase": "Phase 1 — Hardening", "weeks": "1–4", "scope": "Fix pilot issues, security audit, SOPs, integration with production systems"},
                {"phase": "Phase 2 — Expansion", "weeks": f"5–{weeks // 2 + 4}", "scope": f"Roll out to {max(2, sites // 3)} additional sites with on-site champions"},
                {"phase": "Phase 3 — Full scale", "weeks": f"{weeks // 2 + 5}–{weeks + 8}", "scope": f"Remaining sites (≈{sites} total), central monitoring dashboard"},
            ] if rec == "scale" else [
                {"phase": "Extension" if rec == "extend" else "Redesign", "weeks": f"1–{weeks}",
                 "scope": "Continue pilot with same KPIs for another cycle" if rec == "extend" else "Address weaknesses, re-baseline, rerun a scoped pilot"},
            ],
            "estimated_cost_lakh": round(pilot_cost * (sites * 0.6 if rec == "scale" else 0.6), 1),
            "timeline_weeks": weeks + (8 if rec == "scale" else 0),
            "infrastructure": ["Production hosting (India region / MeitY-empanelled)", "Hardware at each site" if "IoT" in startup.get("technologies", []) or "Computer Vision" in startup.get("technologies", []) else "Integration middleware", "Monitoring & backup"],
            "training": [f"{sites * 4} frontline users (2-hour sessions)", f"{max(2, sites // 4)} administrators", "Train-the-trainer for site champions"],
            "risks": ["Change resistance at new sites", "Data quality varies across sites", "Vendor capacity to support multiple sites"],
            "expected_roi_pct": impact.get("roi_pct"),
            "sites": sites,
        }
    out = {
        "recommendation": rec, "confidence": round(_clamp(conf), 2), "reasons": reasons, "plan": plan,
        "cross_org_reuse": f"{similar_orgs} other organization(s) have similar problems" if similar_orgs else None,
        "human_approval_required": True,
        "narrative": f"Recommended: {rec.upper()}. " + "; ".join(reasons) + ".",
    }
    llm = complete_json(
        "You are INNOVEX Scale Advisor. Write a short, explainable recommendation for decision-makers. Do NOT change the recommendation.",
        f"Pilot: {challenge.get('title')} with {startup.get('name')}. Recommendation: {rec}. Facts: {json.dumps(reasons)}. "
        f"Impact: {json.dumps({k: impact.get(k) for k in ('achieved_pct', 'annual_savings_lakh', 'roi_pct', 'payback_months')})}.\n"
        "Return JSON: narrative (3-4 sentences for a government/corporate committee).",
        max_tokens=500,
    )
    if llm and isinstance(llm.get("narrative"), str) and llm["narrative"].strip():
        out["narrative"] = llm["narrative"].strip()[:1500]
        out["engine"] = _engine_name(True)
    else:
        out["engine"] = "local"
    return out


# ----------------------------------------------------------------------------------------------
# Pilot Simulator / Innovation Digital Twin
# ----------------------------------------------------------------------------------------------
def simulate_pilot(challenge: dict, startup: dict, pp: dict, claimed: float | None, cost: float | None,
                   horizons=(30, 60, 90), runs: int = 400, seed: int = 7) -> dict:
    rnd = random.Random(seed + int(startup.get("id", 0)))
    target = challenge.get("target_value") or 25
    claimed = claimed or target
    factor = READINESS_FACTOR.get(startup.get("readiness", "mvp"), 0.75)
    if pp.get("verified_pilots") and pp.get("average_impact_pct") is not None:
        # calibrate the claim with the startup's own verified history
        factor = 0.5 * factor + 0.5 * _clamp(pp["average_impact_pct"] / max(claimed, 1), 0.4, 1.2)
    cost = cost or challenge.get("budget_max") or 5
    pilot_days = challenge.get("pilot_days") or 60
    tau = pilot_days / 3
    results = []
    for h in horizons:
        outcomes = []
        for _ in range(runs):
            ceiling = claimed * factor * rnd.gauss(1.0, 0.22)
            ramp = 1 - math.exp(-h / (tau * rnd.uniform(0.7, 1.4)))
            outcomes.append(ceiling * ramp)
        outcomes.sort()
        p = lambda q: round(outcomes[int(q * (runs - 1))], 1)
        results.append({
            "days": h, "p10": p(0.1), "p50": p(0.5), "p90": p(0.9),
            "probability_meet_target": round(sum(1 for o in outcomes if o >= target) / runs * 100),
            "estimated_cost_lakh": round(cost * h / pilot_days, 1),
        })
    best = max(results, key=lambda r: (r["probability_meet_target"] - r["days"] / 10, -r["days"]))
    curve = [{"day": d, "expected": round(claimed * factor * (1 - math.exp(-d / tau)), 1)} for d in range(0, max(horizons) + 1, 5)]
    return {"target_pct": target, "claimed_pct": claimed, "calibration_factor": round(factor, 2), "horizons": results, "curve": curve,
            "recommended_duration": best["days"],
            "explanation": f"Monte-Carlo simulation ({runs} runs) of a saturating adoption curve. The claim of {claimed:g}% is calibrated by "
                           f"solution maturity ({startup.get('readiness')}) and verified history ({pp.get('badge', 'none')}).",
            "engine": "local"}


# ----------------------------------------------------------------------------------------------
# Cross-organization reuse
# ----------------------------------------------------------------------------------------------
def similar_challenges(ch: dict, others: list[dict], threshold: float = 0.12, top: int = 8) -> list[dict]:
    others = [o for o in others if o["id"] != ch["id"]]
    if not others:
        return []
    sims = TfIdf([_challenge_doc(o) for o in others]).query(_challenge_doc(ch))
    out = []
    for o, s in zip(others, sims):
        bonus = 0.1 if o.get("category") == ch.get("category") else 0
        score = s + bonus
        if score >= threshold:
            out.append({"challenge_id": o["id"], "title": o["title"], "organization": o.get("org_name"), "organization_id": o.get("organization_id"),
                        "sector": o.get("sector"), "status": o.get("status"), "similarity": round(min(1, score) * 100)})
    out.sort(key=lambda r: -r["similarity"])
    return out[:top]


# ----------------------------------------------------------------------------------------------
# Pilot-to-Procurement converter
# ----------------------------------------------------------------------------------------------
def procurement_package(pl: dict, ch: dict, st: dict, org: dict, analysis: dict, impact: dict, advice: dict, pp: dict, proposal: dict | None) -> str:
    L = []
    L.append(f"# Procurement Decision Package — {ch['title']}")
    L.append(f"*Generated by INNOVEX on {date.today().isoformat()} · Pilot #{pl['id']} · {org['name']}*\n")
    L.append("## 1. Executive summary")
    L.append(f"- **Recommendation:** {advice['recommendation'].upper()} (confidence {round(advice['confidence'] * 100)}%) — *requires human approval*")
    L.append(f"- **Vendor:** {st['name']} ({st.get('kind', 'Startup')}, {st.get('readiness')}) — {pp.get('badge')}")
    L.append(f"- **Verified result:** {impact['achieved_pct']:g}% vs target {impact['target_pct']:g}% (promised {impact.get('promised_pct') or 0:g}%)")
    L.append(f"- **Status:** {impact['verification_label']}\n")
    L.append(advice.get("narrative", "") + "\n")
    L.append("## 2. Problem & challenge")
    L.append(f"{ch.get('description', '')}\n")
    L.append(f"| Item | Value |\n|---|---|\n| Sector | {ch.get('sector')} |\n| Primary KPI | {ch.get('target_metric')} ({pl.get('direction')}) |"
             f"\n| Target | {ch.get('target_value'):g}% |\n| Pilot duration | {pl['duration_days']} days |\n| Pilot budget | ₹{pl.get('budget', 0):g} lakh |\n")
    L.append("## 3. Selection record")
    if proposal:
        L.append(f"- Proposal #{proposal['id']} — {proposal.get('summary', '')[:300]}")
        if proposal.get("evaluation_avg") is not None:
            L.append(f"- Average expert evaluation score: **{proposal['evaluation_avg']}/10** from {proposal.get('evaluation_count', 0)} evaluator(s)")
        rr = proposal.get("risk_report") or {}
        if rr:
            L.append(f"- Risk assessment at selection: **{rr.get('overall', 'n/a')}** ({len(rr.get('risks', []))} risks logged)")
    L.append("")
    L.append("## 4. Pilot evidence")
    L.append(f"| Metric | Value |\n|---|---|\n| Baseline | {pl['baseline']:g} {pl.get('metric_unit', '')} |\n| Measurements | {len(analysis['series'])} |"
             f"\n| Achieved improvement | {impact['achieved_pct']:g}% |\n| Absolute change | {impact['absolute_change']} |\n| Incidents (high/med/low) | {analysis['incidents']['high']}/{analysis['incidents']['medium']}/{analysis['incidents']['low']} |"
             f"\n| User satisfaction | {analysis.get('satisfaction_pct') if analysis.get('satisfaction_pct') is not None else 'n/a'}% |\n| Budget used | ₹{impact['pilot_cost_lakh']:g}L of ₹{pl.get('budget', 0):g}L |\n")
    L.append("### Impact ledger")
    L.append("| Claim | Evidence | Status |\n|---|---|---|")
    for r in impact["impact_ledger"]:
        L.append(f"| {r['claim']} | {r['evidence']} | {r['status']} |")
    L.append("")
    L.append(f"Independent validation: {'**Yes** — ' + (pl.get('validation_notes') or '') if pl.get('validated') else '**Pending**'}\n")
    L.append("## 5. Financial case")
    L.append(f"- Projected annual savings: ₹{impact['annual_savings_lakh']:g} lakh")
    L.append(f"- Estimated scale-up cost: ₹{(advice.get('plan') or {}).get('estimated_cost_lakh', impact['estimated_scale_cost_lakh']):g} lakh")
    L.append(f"- 3-year ROI: {impact['roi_pct'] if impact['roi_pct'] is not None else 'n/a'}% · Payback: {impact['payback_months'] or 'n/a'} months\n")
    plan = advice.get("plan")
    if plan:
        L.append("## 6. Rollout plan")
        for ph in plan["rollout_plan"]:
            L.append(f"- **{ph['phase']}** (weeks {ph['weeks']}): {ph['scope']}")
        L.append(f"- Infrastructure: {', '.join(plan['infrastructure'])}")
        L.append(f"- Training: {', '.join(plan['training'])}")
        L.append(f"- Key risks: {', '.join(plan['risks'])}\n")
    L.append("## 7. Recommended next procurement step")
    if advice["recommendation"] == "scale":
        L.append("Proceed to procurement through the applicable route (e.g. GeM / limited tender / Startup India relaxation as per policy), "
                 "using this verified pilot as technical qualification evidence, with outcome-linked payment milestones.")
    elif advice["recommendation"] == "stop":
        L.append("Do not proceed. Record learnings in the INNOVEX Failure Vault.")
    else:
        L.append(f"{advice['recommendation'].title()} the pilot before any procurement commitment.")
    L.append("\n## 8. Approvals\n| Role | Name | Decision | Date |\n|---|---|---|---|\n| Challenge owner | | | |\n| Finance | | | |\n| Technical / IT security | | | |\n| Competent authority | | | |")
    return "\n".join(L)
