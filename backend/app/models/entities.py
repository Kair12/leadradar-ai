import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    String,
    Text,
    Boolean,
    Integer,
    Float,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    JSON,
    Uuid,
    CheckConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


def now():
    return datetime.now(timezone.utc)


Json = JSON().with_variant(JSONB(), "postgresql")


class Record:
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class User(Record, Base):
    __tablename__ = "users"
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(512))
    full_name: Mapped[str] = mapped_column(String(200))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class RefreshSession(Record, Base):
    __tablename__ = "refresh_sessions"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)


class Workspace(Record, Base):
    __tablename__ = "workspaces"
    name: Mapped[str] = mapped_column(String(200))
    owner_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))


class WorkspaceMember(Record, Base):
    __tablename__ = "workspace_members"
    __table_args__ = (
        UniqueConstraint("workspace_id", "user_id"),
        CheckConstraint("role in ('OWNER','MEMBER')"),
    )
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    role: Mapped[str] = mapped_column(String(20), default="MEMBER")


class Project(Record, Base):
    __tablename__ = "projects"
    __table_args__ = (CheckConstraint("status in ('ACTIVE','PAUSED','ARCHIVED')"),)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    industry: Mapped[str] = mapped_column(String(200), default="")
    target_audience: Mapped[str] = mapped_column(Text, default="")
    location: Mapped[str] = mapped_column(String(200), default="")
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE")


class ProjectService(Record, Base):
    __tablename__ = "project_services"
    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    keywords: Mapped[list] = mapped_column(Json, default=list)


class Source(Record, Base):
    __tablename__ = "sources"
    __table_args__ = (UniqueConstraint("project_id", "platform", "external_id"),)
    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    platform: Mapped[str] = mapped_column(String(20))
    external_id: Mapped[str] = mapped_column(String(500))
    name: Mapped[str] = mapped_column(String(200))
    url: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE")
    meta: Mapped[dict] = mapped_column("metadata", Json, default=dict)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Post(Record, Base):
    __tablename__ = "posts"
    __table_args__ = (UniqueConstraint("source_id", "external_id"),)
    source_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("sources.id", ondelete="CASCADE"), index=True
    )
    external_id: Mapped[str] = mapped_column(String(500))
    url: Mapped[str] = mapped_column(Text, default="")
    title: Mapped[str] = mapped_column(Text, default="")
    content: Mapped[str] = mapped_column(Text, default="")
    author: Mapped[str] = mapped_column(String(200), default="")
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    meta: Mapped[dict] = mapped_column("metadata", Json, default=dict)


class Comment(Record, Base):
    __tablename__ = "comments"
    __table_args__ = (UniqueConstraint("post_id", "external_id"),)
    post_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("posts.id", ondelete="CASCADE"), index=True
    )
    external_id: Mapped[str] = mapped_column(String(500))
    author_username: Mapped[str] = mapped_column(String(200), default="")
    author_name: Mapped[str] = mapped_column(String(200), default="")
    author_profile_url: Mapped[str] = mapped_column(Text, default="")
    url: Mapped[str] = mapped_column(Text, default="", server_default="")
    text: Mapped[str] = mapped_column(Text)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    meta: Mapped[dict] = mapped_column("metadata", Json, default=dict)
    processing_status: Mapped[str] = mapped_column(String(20), default="NEW", index=True)


class CommentAnalysis(Record, Base):
    __tablename__ = "comment_analysis"
    __table_args__ = (CheckConstraint("lead_score >= 0 AND lead_score <= 100"),)
    comment_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("comments.id", ondelete="CASCADE"), unique=True
    )
    language: Mapped[str] = mapped_column(String(20))
    is_spam: Mapped[bool] = mapped_column(Boolean)
    is_relevant: Mapped[bool] = mapped_column(Boolean)
    is_lead: Mapped[bool] = mapped_column(Boolean)
    intent: Mapped[str] = mapped_column(String(40))
    intent_confidence: Mapped[float] = mapped_column(Float)
    lead_score: Mapped[int] = mapped_column(Integer)
    urgency: Mapped[str] = mapped_column(String(20))
    product: Mapped[str | None] = mapped_column(String(500))
    location: Mapped[str | None] = mapped_column(String(200))
    budget_text: Mapped[str | None] = mapped_column(String(500))
    sentiment: Mapped[str] = mapped_column(String(30))
    reason: Mapped[str] = mapped_column(Text)
    raw_ai_response: Mapped[dict] = mapped_column(Json)
    model_name: Mapped[str] = mapped_column(String(200))
    prompt_version: Mapped[str] = mapped_column(String(20), default="1.0")


class Lead(Record, Base):
    __tablename__ = "leads"
    __table_args__ = (CheckConstraint("lead_score >= 0 AND lead_score <= 100"),)
    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    comment_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("comments.id", ondelete="CASCADE"), unique=True
    )
    status: Mapped[str] = mapped_column(String(20), default="NEW", index=True)
    temperature: Mapped[str] = mapped_column(String(10), index=True)
    lead_score: Mapped[int] = mapped_column(Integer, index=True)
    assigned_to: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    notes: Mapped[str] = mapped_column(Text, default="")
    crm_provider: Mapped[str | None] = mapped_column(String(40))
    crm_external_id: Mapped[str | None] = mapped_column(String(200))
    crm_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Integration(Record, Base):
    __tablename__ = "integrations"
    __table_args__ = (UniqueConstraint("workspace_id", "type", "provider"),)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), index=True
    )
    type: Mapped[str] = mapped_column(String(20))
    provider: Mapped[str] = mapped_column(String(40))
    credentials_encrypted: Mapped[dict] = mapped_column(Json)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class AutomationRule(Record, Base):
    __tablename__ = "automation_rules"
    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(200))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    min_lead_score: Mapped[int] = mapped_column(Integer)
    temperature: Mapped[str | None] = mapped_column(String(10))
    intent: Mapped[str | None] = mapped_column(String(40))
    action_type: Mapped[str] = mapped_column(String(30))
    action_config: Mapped[dict] = mapped_column(Json, default=dict)


class Job(Record, Base):
    __tablename__ = "jobs"
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), index=True
    )
    kind: Mapped[str] = mapped_column(String(40))
    target_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    status: Mapped[str] = mapped_column(String(20), default="QUEUED")
    error: Mapped[str | None] = mapped_column(Text)


class AutomationExecution(Record, Base):
    __tablename__ = "automation_executions"
    __table_args__ = (UniqueConstraint("rule_id", "lead_id"),)
    rule_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("automation_rules.id", ondelete="CASCADE")
    )
    lead_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("leads.id", ondelete="CASCADE"))
    status: Mapped[str] = mapped_column(String(20), default="PENDING")
