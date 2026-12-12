from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def now() -> datetime:
    return datetime.now(timezone.utc)


ROLES = ("org_admin", "innovator", "evaluator", "admin")
READINESS = ("prototype", "mvp", "production", "enterprise")
CRITERIA = ("innovation", "feasibility", "cost", "security", "scalability", "team", "impact")


class Organization(Base):
    __tablename__ = "organizations"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True)
    org_type: Mapped[str] = mapped_column(String(50), default="Corporate")  # Government, Corporate, Hospital ...
    sector: Mapped[str] = mapped_column(String(80), default="Corporate")
    city: Mapped[str] = mapped_column(String(80), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Startup(Base):
    __tablename__ = "startups"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True)
    kind: Mapped[str] = mapped_column(String(50), default="Startup")  # Startup, MSME, Research Lab, Solution Provider
    tagline: Mapped[str] = mapped_column(String(300), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    sectors: Mapped[list] = mapped_column(JSON, default=list)
    technologies: Mapped[list] = mapped_column(JSON, default=list)
    deployments: Mapped[int] = mapped_column(Integer, default=0)
    readiness: Mapped[str] = mapped_column(String(20), default="mvp")
    team_size: Mapped[int] = mapped_column(Integer, default=5)
    price_min: Mapped[float] = mapped_column(Float, default=0)  # INR lakh
    price_max: Mapped[float] = mapped_column(Float, default=0)
    security_certified: Mapped[bool] = mapped_column(Boolean, default=False)
    city: Mapped[str] = mapped_column(String(80), default="")
    website: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(20))
    organization_id: Mapped[int | None] = mapped_column(ForeignKey("organizations.id"), nullable=True)
    startup_id: Mapped[int | None] = mapped_column(ForeignKey("startups.id"), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

    organization: Mapped[Organization | None] = relationship()
    startup: Mapped[Startup | None] = relationship()


class Challenge(Base):
    __tablename__ = "challenges"
    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"), index=True)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(200))
    raw_problem: Mapped[str] = mapped_column(Text, default="")
    description: Mapped[str] = mapped_column(Text, default="")
    sector: Mapped[str] = mapped_column(String(80), default="")
    category: Mapped[str] = mapped_column(String(80), default="")
    target_metric: Mapped[str] = mapped_column(String(120), default="")
    metric_direction: Mapped[str] = mapped_column(String(10), default="decrease")
    target_value: Mapped[float] = mapped_column(Float, default=25)  # % improvement
    pilot_days: Mapped[int] = mapped_column(Integer, default=60)
    budget_min: Mapped[float] = mapped_column(Float, default=0)
    budget_max: Mapped[float] = mapped_column(Float, default=0)
    annual_process_cost: Mapped[float] = mapped_column(Float, default=0)  # INR lakh/yr, used for ROI
    kpis: Mapped[list] = mapped_column(JSON, default=list)
    required_tech: Mapped[list] = mapped_column(JSON, default=list)
    success_criteria: Mapped[list] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(20), default="open")  # draft, open, evaluating, piloting, closed
    deadline: Mapped[str] = mapped_column(String(20), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

    organization: Mapped[Organization] = relationship()


class Proposal(Base):
    __tablename__ = "proposals"
    id: Mapped[int] = mapped_column(primary_key=True)
    challenge_id: Mapped[int] = mapped_column(ForeignKey("challenges.id"), index=True)
    startup_id: Mapped[int] = mapped_column(ForeignKey("startups.id"), index=True)
    summary: Mapped[str] = mapped_column(Text)
    approach: Mapped[str] = mapped_column(Text, default="")
    claimed_improvement: Mapped[float] = mapped_column(Float, default=0)
    cost: Mapped[float] = mapped_column(Float, default=0)  # INR lakh for the pilot
    timeline_days: Mapped[int] = mapped_column(Integer, default=60)
    integrations: Mapped[str] = mapped_column(Text, default="")
    evidence: Mapped[str] = mapped_column(Text, default="")
    data_handling: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(20), default="submitted")  # submitted, shortlisted, selected, rejected
    ai_analysis: Mapped[dict] = mapped_column(JSON, default=dict)
    risk_report: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

    challenge: Mapped[Challenge] = relationship()
    startup: Mapped[Startup] = relationship()


class Evaluation(Base):
    __tablename__ = "evaluations"
    id: Mapped[int] = mapped_column(primary_key=True)
    proposal_id: Mapped[int] = mapped_column(ForeignKey("proposals.id"), index=True)
    evaluator_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    scores: Mapped[dict] = mapped_column(JSON, default=dict)
    comments: Mapped[str] = mapped_column(Text, default="")
    recommendation: Mapped[str] = mapped_column(String(20), default="")  # select, shortlist, reject
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

    evaluator: Mapped[User] = relationship()


class Pilot(Base):
    __tablename__ = "pilots"
    id: Mapped[int] = mapped_column(primary_key=True)
    challenge_id: Mapped[int] = mapped_column(ForeignKey("challenges.id"), index=True)
    proposal_id: Mapped[int | None] = mapped_column(ForeignKey("proposals.id"), nullable=True)
    startup_id: Mapped[int] = mapped_column(ForeignKey("startups.id"), index=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"), index=True)
    status: Mapped[str] = mapped_column(String(20), default="active")  # active, completed, failed
    start_date: Mapped[str] = mapped_column(String(20), default="")
    duration_days: Mapped[int] = mapped_column(Integer, default=60)
    budget: Mapped[float] = mapped_column(Float, default=0)
    metric_name: Mapped[str] = mapped_column(String(120), default="")
    metric_unit: Mapped[str] = mapped_column(String(30), default="")
    direction: Mapped[str] = mapped_column(String(10), default="decrease")
    baseline: Mapped[float] = mapped_column(Float, default=0)
    target_pct: Mapped[float] = mapped_column(Float, default=25)
    promised_pct: Mapped[float] = mapped_column(Float, default=25)
    decision: Mapped[str | None] = mapped_column(String(20), nullable=True)  # scale, extend, modify, stop
    decision_notes: Mapped[str] = mapped_column(Text, default="")
    decided_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    failure_reason: Mapped[str] = mapped_column(Text, default="")
    validated: Mapped[bool] = mapped_column(Boolean, default=False)
    validated_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    validation_notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

    challenge: Mapped[Challenge] = relationship()
    startup: Mapped[Startup] = relationship()
    organization: Mapped[Organization] = relationship()
    measurements: Mapped[list["Measurement"]] = relationship(order_by="Measurement.day", cascade="all, delete-orphan")
    events: Mapped[list["PilotEvent"]] = relationship(order_by="PilotEvent.day", cascade="all, delete-orphan")


class Measurement(Base):
    __tablename__ = "measurements"
    id: Mapped[int] = mapped_column(primary_key=True)
    pilot_id: Mapped[int] = mapped_column(ForeignKey("pilots.id"), index=True)
    day: Mapped[int] = mapped_column(Integer)
    value: Mapped[float] = mapped_column(Float)
    cost_spent: Mapped[float] = mapped_column(Float, default=0)  # cumulative INR lakh
    note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class PilotEvent(Base):
    __tablename__ = "pilot_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    pilot_id: Mapped[int] = mapped_column(ForeignKey("pilots.id"), index=True)
    kind: Mapped[str] = mapped_column(String(20))  # incident, feedback, milestone, evidence
    title: Mapped[str] = mapped_column(String(200))
    detail: Mapped[str] = mapped_column(Text, default="")
    severity: Mapped[str] = mapped_column(String(10), default="low")  # incidents: low, medium, high
    rating: Mapped[int | None] = mapped_column(Integer, nullable=True)  # feedback 1-5
    day: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    action: Mapped[str] = mapped_column(String(60))
    entity: Mapped[str] = mapped_column(String(40))
    entity_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    detail: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

    user: Mapped[User | None] = relationship()
