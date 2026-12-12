"""Demo data: organizations, innovators, challenges, proposals, evaluations and pilots (incl. history for passports)."""
import random
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from .ai import engine as ai
from .models import Challenge, Evaluation, Measurement, Organization, Pilot, PilotEvent, Proposal, Startup, User
from .security import hash_password
from .services import challenge_dict, passport_for, proposal_dict, startup_dict

DEMO_PASSWORD = "Demo@1234"

ORGS = [
    ("Govt. of Maharashtra — Innovation Cell (Demo)", "Government", "Government", "Mumbai"),
    ("Konkan Logistics Pvt Ltd", "Corporate", "Logistics", "Navi Mumbai"),
    ("Pune Smart City Corporation (Demo)", "Smart City", "Smart City", "Pune"),
    ("Sahyadri Care Hospitals", "Hospital", "Healthcare", "Pune"),
    ("Vidarbha Agri Producers Co-op", "NGO", "Agriculture", "Nagpur"),
    ("Deccan Institute of Technology", "University", "University", "Aurangabad"),
    ("Nashik Precision Components", "Enterprise", "Manufacturing", "Nashik"),
]

STARTUPS = [
    # name, kind, tagline, description, sectors, tech, deployments, readiness, team, pmin, pmax, cert, city
    ("VisionAI", "Startup", "Computer vision that sees every box, part and defect",
     "Edge computer-vision platform for warehouses and factories: automatic inbound scanning, label/damage detection and defect inspection on existing CCTV cameras. REST APIs integrate with SAP, Tally and WMS systems.",
     ["Logistics", "Manufacturing", "Government"], ["Computer Vision", "AI/ML", "Automation", "Edge Computing"], 14, "production", 22, 4, 9, True, "Pune"),
    ("RoboFlux", "Startup", "Autonomous mobile robots for intralogistics",
     "Goods-to-person robots and automated sortation for warehouses; proprietary fleet software with subscription licensing.",
     ["Logistics", "Manufacturing"], ["Robotics", "Automation", "IoT"], 6, "production", 18, 8, 20, False, "Bengaluru"),
    ("TrackX", "Startup", "Real-time asset and fleet tracking",
     "IoT trackers with GPS/RFID and a GIS dashboard to monitor vehicles, containers and municipal assets; open API and data export.",
     ["Logistics", "Smart City", "Agriculture"], ["IoT", "Analytics", "GIS", "Cloud"], 9, "production", 12, 3, 7, True, "Mumbai"),
    ("AgroSense", "Startup", "Soil-to-market intelligence for farmers",
     "Low-cost soil moisture and nutrient sensors with Marathi voice advisories on mobile; pest prediction models for cotton and soybean.",
     ["Agriculture", "Sustainability"], ["IoT", "AI/ML", "Mobile", "Drones"], 5, "mvp", 9, 2, 6, False, "Nagpur"),
    ("MediQueue", "Startup", "Patient flow optimisation for hospitals",
     "Predicts OPD load, issues token slots via SMS/WhatsApp and balances doctor queues. HL7/FHIR integration with HIS; encrypted, hosted in India.",
     ["Healthcare"], ["AI/ML", "Mobile", "Analytics", "Chatbot"], 8, "production", 15, 5, 12, True, "Pune"),
    ("CivicBot", "Solution Provider", "Multilingual citizen-service assistant",
     "Marathi/Hindi/English chatbot and grievance-routing engine on WhatsApp and web. Auto-classifies complaints, routes to departments and tracks SLA. Integrates with Aaple Sarkar style portals via APIs.",
     ["Government", "Smart City"], ["NLP", "Chatbot", "Mobile", "Analytics"], 11, "enterprise", 30, 6, 15, True, "Mumbai"),
    ("GreenGrid", "Startup", "Energy intelligence for campuses and plants",
     "Smart meters and AI analytics that find energy waste, schedule loads and size rooftop solar.",
     ["Sustainability", "Manufacturing", "University"], ["IoT", "Analytics", "Renewable Energy", "AI/ML"], 7, "production", 14, 4, 10, False, "Pune"),
    ("FloodWatch Labs", "Research Lab", "Hyper-local flood early warning",
     "University research lab spin-off using water-level sensors, rainfall nowcasting and GIS to warn wards of flooding.",
     ["Smart City", "Government"], ["IoT", "GIS", "AI/ML", "Drones"], 3, "mvp", 6, 5, 15, False, "Mumbai"),
    ("EduPulse", "Startup", "Student engagement analytics",
     "Attendance, LMS and assessment analytics to predict dropout risk and nudge students via mobile.",
     ["University"], ["Analytics", "AI/ML", "Mobile"], 4, "mvp", 7, 2, 5, False, "Aurangabad"),
    ("LedgerTrust", "Startup", "Tamper-proof document trails",
     "Blockchain-anchored certificates and approvals for government departments. Proprietary platform, cloud hosted.",
     ["Government", "Corporate"], ["Blockchain", "Cybersecurity", "Cloud"], 2, "prototype", 4, 3, 8, False, "Thane"),
    ("DroneKrishi", "MSME", "Precision drone spraying",
     "DGCA-certified drone spraying and crop health mapping as a service for farmer producer organisations.",
     ["Agriculture"], ["Drones", "AI/ML", "GIS"], 6, "production", 20, 6, 14, False, "Nashik"),
    ("WasteWise", "Startup", "Smart bins and collection routing",
     "Fill-level sensors and camera-based overflow detection with optimised collection routes for municipal garbage vehicles.",
     ["Smart City", "Sustainability"], ["IoT", "Computer Vision", "Analytics"], 5, "mvp", 10, 4, 9, False, "Pune"),
    ("DocuMind", "MSME", "Document automation for public services",
     "OCR + NLP that reads application forms and supporting documents in Marathi and English, auto-verifies fields and pre-fills workflows. Automation APIs for e-office systems; data stays on MeitY-empanelled cloud.",
     ["Government", "Corporate"], ["NLP", "Automation", "AI/ML", "Cloud"], 9, "production", 16, 3, 8, True, "Pune"),
]


def _ch(db, org, title, sector, category, metric, unit, direction, target, days, bmin, bmax, annual, kpis, tech, status, desc, raw=""):
    c = Challenge(organization_id=org.id, title=title, raw_problem=raw or desc, description=desc, sector=sector, category=category,
                  target_metric=metric, metric_direction=direction, target_value=target, pilot_days=days, budget_min=bmin, budget_max=bmax,
                  annual_process_cost=annual, kpis=kpis, required_tech=tech, status=status,
                  success_criteria=[f"≥{target:g}% improvement in {metric.lower()}", "No high-severity incidents", "≥70% positive user feedback"],
                  deadline=(date.today() + timedelta(days=30)).isoformat())
    c._unit = unit
    db.add(c)
    db.flush()
    return c


def _series(baseline, achieved_pct, direction, days, n, rnd, until=None):
    until = until or days
    pts = []
    for i in range(n + 1):
        d = round(until * i / n)
        frac = 1 - pow(2.718, -3 * (d / days)) if days else 1
        frac = frac / (1 - pow(2.718, -3 * (until / days)))
        pct = achieved_pct * frac + (rnd.uniform(-1.5, 1.5) if i else 0)
        val = baseline * (1 - pct / 100) if direction == "decrease" else baseline * (1 + pct / 100)
        pts.append((d, round(val, 2)))
    return pts


def _pilot(db, rnd, c, st, prop, baseline, unit, achieved, promised, status, *, decision=None, reason="", validated=True, until=None, budget=None,
           events=()):
    p = Pilot(challenge_id=c.id, proposal_id=prop.id if prop else None, startup_id=st.id, organization_id=c.organization_id, status=status,
              start_date=(date.today() - timedelta(days=(until or c.pilot_days) + 5)).isoformat(), duration_days=c.pilot_days,
              budget=budget or c.budget_max, metric_name=c.target_metric, metric_unit=unit, direction=c.metric_direction, baseline=baseline,
              target_pct=c.target_value, promised_pct=promised, decision=decision, failure_reason=reason, validated=validated,
              validation_notes="Measurements cross-checked against system logs by INNOVEX evaluator" if validated else "")
    db.add(p)
    db.flush()
    pts = _series(baseline, achieved, c.metric_direction, c.pilot_days, 6, rnd, until)
    total = p.budget * (0.92 if status != "active" else (until or c.pilot_days) / c.pilot_days * 0.95)
    for i, (d, v) in enumerate(pts):
        db.add(Measurement(pilot_id=p.id, day=d, value=v, cost_spent=round(total * i / (len(pts) - 1), 2), note="Baseline" if i == 0 else ""))
    for e in events:
        db.add(PilotEvent(pilot_id=p.id, **e))
    if status != "active" and not events:
        for r in (5, 4, 4, 5) if status == "completed" else (3, 2, 3):
            db.add(PilotEvent(pilot_id=p.id, kind="feedback", title="End-user survey", rating=r, day=c.pilot_days - 5))
    return p


def _proposal(db, c, st, summary, approach, claim, cost, days, integ, evidence, data, status="submitted"):
    p = Proposal(challenge_id=c.id, startup_id=st.id, summary=summary, approach=approach, claimed_improvement=claim, cost=cost,
                 timeline_days=days, integrations=integ, evidence=evidence, data_handling=data, status=status)
    db.add(p)
    db.flush()
    return p


def seed(db: Session) -> None:
    if db.scalar(select(User).limit(1)):
        return
    rnd = random.Random(42)
    orgs = {}
    for name, typ, sector, city in ORGS:
        o = Organization(name=name, org_type=typ, sector=sector, city=city)
        db.add(o)
        orgs[sector] = o
    sts = {}
    for row in STARTUPS:
        name, kind, tag, desc, sectors, tech, dep, ready, team, pmin, pmax, cert, city = row
        s = Startup(name=name, kind=kind, tagline=tag, description=desc, sectors=sectors, technologies=tech, deployments=dep, readiness=ready,
                    team_size=team, price_min=pmin, price_max=pmax, security_certified=cert, city=city, website=f"https://{name.lower().replace(' ', '')}.example")
        db.add(s)
        sts[name] = s
    db.flush()

    pw = hash_password(DEMO_PASSWORD)
    users = [
        ("Platform Admin", "admin@innovex.in", "admin", None, None),
        ("Anita Deshmukh (Gov)", "gov@innovex.in", "org_admin", orgs["Government"], None),
        ("Rahul Patil (Logistics)", "logistics@innovex.in", "org_admin", orgs["Logistics"], None),
        ("Sneha Kulkarni (Smart City)", "city@innovex.in", "org_admin", orgs["Smart City"], None),
        ("Dr. Meera Joshi (Hospital)", "hospital@innovex.in", "org_admin", orgs["Healthcare"], None),
        ("Arjun Rao (VisionAI)", "visionai@innovex.in", "innovator", None, sts["VisionAI"]),
        ("Fatima Shaikh (CivicBot)", "civicbot@innovex.in", "innovator", None, sts["CivicBot"]),
        ("Vikram Iyer (DocuMind)", "documind@innovex.in", "innovator", None, sts["DocuMind"]),
        ("Prof. S. Gokhale (Evaluator)", "evaluator@innovex.in", "evaluator", None, None),
    ]
    um = {}
    for name, email, role, org, st in users:
        u = User(name=name, email=email, role=role, password_hash=pw, organization_id=org.id if org else None, startup_id=st.id if st else None)
        db.add(u)
        um[email] = u
    db.flush()

    # ---------- historical pilots (build Innovation Passports) ----------
    hist = [
        ("Logistics", "VisionAI", "Inbound Parcel Scanning Automation", "Process Efficiency", "Processing time", "min/truck", "decrease", 25, 48, 28, "completed"),
        ("Manufacturing", "VisionAI", "Casting Surface Defect Detection", "Quality & Accuracy", "Error rate", "%", "decrease", 30, 6.2, 34, "completed"),
        ("Government", "VisionAI", "Ration Shop Stock Verification", "Quality & Accuracy", "Error rate", "%", "decrease", 20, 9.0, 24, "completed"),
        ("Government", "VisionAI", "RTO Document Counter Automation", "Process Efficiency", "Processing time", "minutes", "decrease", 25, 35, 22, "completed"),
        ("Logistics", "VisionAI", "Pallet Damage Detection at Dock", "Quality & Accuracy", "Error rate", "%", "decrease", 25, 4.0, 26, "completed"),
        ("Manufacturing", "VisionAI", "Night-shift Visual Inspection", "Quality & Accuracy", "Error rate", "%", "decrease", 25, 5.5, 9, "failed"),
        ("Government", "CivicBot", "Grievance Auto-Routing for Ward Offices", "Service Delivery", "Resolution time", "hours", "decrease", 30, 96, 38, "completed"),
        ("Smart City", "CivicBot", "Property Tax Helpdesk Assistant", "Service Delivery", "Resolution time", "hours", "decrease", 25, 30, 33, "completed"),
        ("Government", "CivicBot", "Scheme Eligibility Assistant", "Engagement", "Engagement rate", "%", "increase", 20, 18, 27, "completed"),
        ("Logistics", "TrackX", "Container Yard Visibility", "Process Efficiency", "Processing time", "minutes", "decrease", 20, 55, 23, "completed"),
        ("Smart City", "TrackX", "Municipal Vehicle Utilisation", "Cost Reduction", "Operating cost", "INR lakh", "decrease", 15, 40, 18, "completed"),
        ("Agriculture", "TrackX", "Cold-chain Spoilage Monitoring", "Resource Efficiency", "Resource consumption", "%", "decrease", 20, 12, 7, "failed"),
        ("Healthcare", "MediQueue", "Diagnostics Queue Balancing", "Process Efficiency", "Processing time", "minutes", "decrease", 25, 70, 29, "completed"),
        ("Healthcare", "MediQueue", "Pharmacy Wait-time Reduction", "Process Efficiency", "Processing time", "minutes", "decrease", 20, 25, 21, "completed"),
        ("University", "GreenGrid", "Hostel Energy Optimisation", "Resource Efficiency", "Resource consumption", "kWh/day", "decrease", 15, 2400, 19, "completed"),
        ("Smart City", "FloodWatch Labs", "Ward-level Flood Early Warning", "Safety & Risk", "Incident rate", "incidents", "decrease", 30, 14, 8, "failed"),
    ]
    reasons = {
        "Night-shift Visual Inspection": "Model accuracy dropped in low-light night shifts; existing cameras lacked IR. Hardware upgrade not budgeted.",
        "Cold-chain Spoilage Monitoring": "Poor connectivity at rural collection centres caused data gaps; low user adoption by drivers.",
        "Ward-level Flood Early Warning": "Sensor hardware reliability issues during monsoon and integration with the disaster-control room system failed; data quality too low for nowcasting.",
    }
    for sector, sname, title, cat, metric, unit, direction, target, base, achieved, status in hist:
        c = _ch(db, orgs[sector], title, sector, cat, metric, unit, direction, target, 60, 4, 10, 60, [metric], sts[sname].technologies[:2], "closed",
                f"Historical pilot: {title.lower()} — target {target}% improvement in {metric.lower()}.")
        _pilot(db, rnd, c, sts[sname], None, base, unit, achieved, target + 2, status,
               decision="scale" if status == "completed" else "stop", reason=reasons.get(title, ""), validated=status == "completed" or rnd.random() > 0.5)

    # ---------- flagship: Maharashtra Government challenge ----------
    gov = orgs["Government"]
    c1 = _ch(db, gov, "Citizen Certificate Processing Optimization", "Government", "Process Efficiency", "Processing time", "days", "decrease",
             40, 60, 10, 25, 180, ["Processing time", "Applications cleared per day", "Rejection/rework rate", "Citizen satisfaction"],
             ["NLP", "Automation", "AI/ML", "Chatbot"], "open",
             "Income, domicile and caste certificate applications at tehsil offices take 12–15 days on average because supporting documents are "
             "verified manually and citizens are not told what is missing. We want to cut end-to-end processing time by at least 40% in a 60-day "
             "pilot across 3 tehsils, without increasing staff. Solutions must support Marathi and integrate with the existing e-services portal.",
             raw="Certificate applications at our tehsil offices take too long (12-15 days). Manual document checks, lots of rework, citizens keep coming back. Want 40% faster within 60 days, budget 10-25 lakh.")
    c1._unit = "days"
    p11 = _proposal(db, c1, sts["DocuMind"], "AI document verification that reads Marathi/English forms and certificates, flags missing documents instantly and pre-fills the officer workflow.",
                    "Week 1-2: baseline measurement on 3 tehsils and integration with the e-services portal APIs. Week 3-4: OCR/NLP models fine-tuned on 5,000 anonymised past applications. "
                    "Week 5-8: live assisted verification with officer-in-the-loop, SMS alerts to citizens for missing documents, daily dashboard of pending files. Week 9: evaluation.",
                    45, 18, 60, "e-services portal API, SMS gateway", "Deployed at 9 sites incl. 2 municipal corporations; measured 38% reduction in processing time at Thane pilot (2025). ISO 27001 certified.",
                    "All data encrypted at rest and in transit, hosted on MeitY-empanelled cloud in India, personal data masked for model training, DPDP Act compliant.")
    p12 = _proposal(db, c1, sts["CivicBot"], "WhatsApp-based citizen assistant in Marathi that checks document completeness before submission and gives live status updates.",
                    "Citizen-facing chatbot to pre-check documents and book counter slots; back-office SLA tracker for officers. Pilot in 3 tehsils with weekly reviews.",
                    35, 14, 45, "WhatsApp Business API, e-services portal, SMS gateway", "11 deployments; INNOVEX-verified pilots in grievance routing (38% faster).",
                    "Encrypted; hosted in India.")
    p13 = _proposal(db, c1, sts["LedgerTrust"], "Blockchain-based certificate issuance making every approval step tamper-proof and instantly verifiable.",
                    "Deploy our proprietary ledger platform on cloud.", 80, 28, 30, "", "", "")
    for p in (p11, p12, p13):
        db.refresh(p)
        _analyse_seed(db, c1, p)
    ev = um["evaluator@innovex.in"]
    db.add(Evaluation(proposal_id=p11.id, evaluator_id=ev.id, scores={"innovation": 8, "feasibility": 8.5, "cost": 7.5, "security": 9, "scalability": 8, "team": 8, "impact": 8.5},
                      comments="Strong evidence and Marathi support. Ask for officer training plan.", recommendation="select"))
    db.add(Evaluation(proposal_id=p12.id, evaluator_id=ev.id, scores={"innovation": 7, "feasibility": 8, "cost": 8, "security": 7.5, "scalability": 8.5, "team": 8, "impact": 7},
                      comments="Good citizen-side fix but back-office bottleneck remains.", recommendation="shortlist"))
    p11.status = "shortlisted"

    # ---------- verified-impact story: warehouse ----------
    lg = orgs["Logistics"]
    c2 = _ch(db, lg, "Warehouse Processing Optimization", "Logistics", "Process Efficiency", "Processing time", "min/truck", "decrease", 25, 60, 5, 10, 46,
             ["Processing time", "Cost per order", "Error rate"], ["Computer Vision", "Automation", "IoT"], "closed",
             "Our warehouses are taking too long to process incoming goods. Reduce inbound processing time per truck by 25% in a 60-day pilot at the Bhiwandi DC.")
    p21 = _proposal(db, c2, sts["VisionAI"], "Camera-based automatic inbound scanning of cartons with damage detection, integrated with the WMS.",
                    "Install 6 edge cameras at 2 docks, integrate with WMS via REST, auto-capture barcodes/labels and damage, measure baseline for 1 week, then 7 weeks live.",
                    25, 8.5, 60, "WMS (REST), SAP", "14 deployments; 28% faster inbound at a 3PL in 2025.", "Video processed at edge; no personal data stored.", "selected")
    _proposal(db, c2, sts["RoboFlux"], "Autonomous mobile robots to move cartons from dock to staging.", "Deploy 4 AMRs with proprietary fleet manager on subscription.",
              35, 19, 75, "WMS", "6 deployments", "", "rejected")
    _proposal(db, c2, sts["TrackX"], "RFID gates to track pallets from dock to rack.", "RFID gates and dashboard.", 20, 6, 50, "WMS", "9 deployments", "Encrypted cloud", "rejected")
    for p in db.scalars(select(Proposal).where(Proposal.challenge_id == c2.id)).all():
        _analyse_seed(db, c2, p)
    _pilot(db, rnd, c2, sts["VisionAI"], p21, 46, "min/truck", 31, 25, "completed", decision="scale", validated=True, budget=8.5,
           events=[dict(kind="milestone", title="Cameras installed & WMS integrated", day=7), dict(kind="milestone", title="Go-live on both docks", day=14),
                   dict(kind="incident", title="Camera 3 lens fogging", severity="low", detail="Cleaned; added hood", day=22),
                   dict(kind="evidence", title="WMS export of inbound timestamps", detail="Day 0-60 timestamps exported for audit", day=60),
                   *[dict(kind="feedback", title="Dock supervisor survey", rating=r, day=55) for r in (5, 5, 4, 5, 4, 5)]])

    # ---------- active pilot: Smart City garbage ----------
    sc = orgs["Smart City"]
    c3 = _ch(db, sc, "Garbage Overflow Complaint Reduction", "Smart City", "Service Delivery", "Overflow complaints", "per week", "decrease", 30, 60, 4, 9, 85,
             ["Overflow complaints", "Collection trips", "Fuel cost"], ["IoT", "Computer Vision", "Analytics"], "piloting",
             "Citizens file hundreds of complaints about overflowing garbage bins every week in Kothrud and Aundh wards. Reduce overflow complaints by 30% in 60 days.")
    p31 = _proposal(db, c3, sts["WasteWise"], "Fill-level sensors on 120 bins with route optimisation for collection vehicles.",
                    "Install sensors on 120 bins, integrate with the vehicle tracking system, daily optimised routes for 14 vehicles, dashboard for ward officers.",
                    35, 8, 60, "Vehicle tracking, Grievance portal", "Pilot with a housing township (2025)", "No personal data; India-hosted cloud", "selected")
    _analyse_seed(db, c3, p31)
    _pilot(db, rnd, c3, sts["WasteWise"], p31, 410, "per week", 24, 35, "active", validated=False, until=35, budget=8,
           events=[dict(kind="milestone", title="120 sensors installed", day=10), dict(kind="milestone", title="Route optimisation live", day=18),
                   dict(kind="incident", title="12 sensors offline after heavy rain", severity="medium", detail="Firmware patch deployed", day=27),
                   dict(kind="feedback", title="Driver feedback", rating=4, day=30), dict(kind="feedback", title="Ward officer feedback", rating=4, day=31),
                   dict(kind="feedback", title="Citizen survey", rating=3, day=33)])

    # ---------- other open challenges ----------
    hs = orgs["Healthcare"]
    c4 = _ch(db, hs, "OPD Waiting Time Reduction", "Healthcare", "Process Efficiency", "Waiting time", "minutes", "decrease", 30, 60, 6, 15, 120,
             ["Average OPD waiting time", "Patients seen per doctor-hour", "Patient satisfaction"], ["AI/ML", "Mobile", "Analytics"], "open",
             "Patients wait 90+ minutes in our OPD. We want to reduce average waiting time by 30% in a 60-day pilot without adding doctors.")
    p41 = _proposal(db, c4, sts["MediQueue"], "Predictive token scheduling with SMS/WhatsApp slot allocation and live doctor queue balancing.",
                    "Integrate with HIS via HL7/FHIR in week 1-2, measure baseline, then predictive slotting across 6 OPD departments with daily review. Front-desk staff trained in week 2.",
                    32, 11, 60, "HIS (HL7/FHIR), SMS gateway", "8 deployments; INNOVEX-verified 25% average reduction across 2 pilots", "Patient data encrypted, India-hosted, role-based access, DPDP compliant")
    _analyse_seed(db, c4, p41)
    _ch(db, orgs["Agriculture"], "Cotton Pest Early Detection", "Agriculture", "Productivity", "Yield per acre", "quintal", "increase", 15, 90, 5, 12, 300,
        ["Yield per acre", "Pesticide cost", "Farmer adoption"], ["IoT", "AI/ML", "Drones", "Mobile"], "open",
        "Pink bollworm attacks cut cotton yields for 2,000 member farmers every season. Detect pests early and raise yield per acre by 15% over one season.")
    _ch(db, orgs["University"], "Campus Energy Bill Reduction", "University", "Resource Efficiency", "Electricity consumption", "kWh/month", "decrease", 20, 90, 5, 12, 140,
        ["Electricity consumption", "Peak demand", "CO2 emissions"], ["IoT", "Analytics", "Renewable Energy"], "open",
        "Our campus electricity bill has risen 35% in two years. Reduce consumption by 20% in a 90-day pilot across hostels and labs.")
    c7 = _ch(db, orgs["Manufacturing"], "Assembly Line Defect Detection", "Manufacturing", "Quality & Accuracy", "Defect escape rate", "%", "decrease", 40, 60, 6, 14, 90,
             ["Defect escape rate", "Inspection time", "Rework cost"], ["Computer Vision", "AI/ML", "Edge Computing"], "evaluating",
             "Manual visual inspection misses defects on our CNC-machined components, leading to customer returns. Cut defect escapes by 40%.")
    p71 = _proposal(db, c7, sts["VisionAI"], "Edge computer-vision inspection station at end of line with 99% detection on surface defects.",
                    "Install 2 inspection stations with lighting rigs, train on 3,000 labelled parts in week 1-3, run shadow mode for 2 weeks to measure baseline, then live rejection with operator confirmation.",
                    45, 12, 60, "MES, PLC", "Verified 34% defect reduction in casting inspection pilot; 14 deployments.", "Images stay on-premise; no personal data.")
    _analyse_seed(db, c7, p71)
    _ch(db, sc, "Ward Grievance Resolution Time", "Smart City", "Service Delivery", "Resolution time", "hours", "decrease", 30, 60, 5, 12, 70,
        ["Resolution time", "Re-opened complaints", "Citizen satisfaction"], ["NLP", "Chatbot", "Analytics"], "open",
        "Citizen grievances about roads, water and streetlights take 6 days on average to resolve because complaints are routed manually. Cut resolution time by 30%.")
    db.commit()


def _analyse_seed(db: Session, c: Challenge, p: Proposal) -> None:
    db.flush()
    db.refresh(p)
    pp = passport_for(db, p.startup)
    cd, sd, pd = challenge_dict(c), startup_dict(p.startup), proposal_dict(p, include_evals=False)
    p.ai_analysis = ai._local_proposal(cd, pd, sd, pp) | {"engine": "local"}
    p.risk_report = ai._local_risk(cd, pd, sd) | {"engine": "local"}
