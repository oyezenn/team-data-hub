import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import VARCHAR, TypeDecorator

from app.database import Base

UUID = Uuid


class JSONBType(TypeDecorator):
    """JSONB type that works with both PostgreSQL and SQLite."""

    impl = VARCHAR
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(JSONB())
        else:
            return dialect.type_descriptor(JSON())


class Organisation(Base):
    __tablename__ = "organisations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    teams: Mapped[list["Team"]] = relationship(
        "Team", back_populates="organisation", cascade="all, delete-orphan"
    )
    users: Mapped[list["User"]] = relationship(
        "User", back_populates="organisation", cascade="all, delete-orphan"
    )
    processed_items: Mapped[list["ProcessedItem"]] = relationship(
        "ProcessedItem", back_populates="organisation", cascade="all, delete-orphan"
    )


class Team(Base):
    __tablename__ = "teams"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organisations.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    tracked_repo: Mapped[str] = mapped_column(String(255), nullable=True)
    tracked_package: Mapped[str] = mapped_column(String(255), nullable=True)
    tracked_keyword: Mapped[str] = mapped_column(String(255), nullable=True)

    organisation: Mapped["Organisation"] = relationship("Organisation", back_populates="teams")
    users: Mapped[list["User"]] = relationship("User", back_populates="team")
    raw_ingestions: Mapped[list["RawIngestion"]] = relationship(
        "RawIngestion", back_populates="team", cascade="all, delete-orphan"
    )
    processed_items: Mapped[list["ProcessedItem"]] = relationship(
        "ProcessedItem", back_populates="team", cascade="all, delete-orphan"
    )


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    org_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organisations.id", ondelete="CASCADE"), nullable=False
    )
    team_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("teams.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    organisation: Mapped["Organisation"] = relationship("Organisation", back_populates="users")
    team: Mapped["Team"] = relationship("Team", back_populates="users")

    __table_args__ = (
        CheckConstraint("role IN ('Admin', 'Manager', 'Member')", name="check_user_role"),
    )


class RawIngestion(Base):
    __tablename__ = "raw_ingestions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    provider: Mapped[str] = mapped_column(String(50), nullable=False)
    team_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("teams.id", ondelete="CASCADE"), nullable=False
    )
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    raw_payload: Mapped[dict] = mapped_column(JSONBType, nullable=False)

    team: Mapped["Team"] = relationship("Team", back_populates="raw_ingestions")
    processed_items: Mapped[list["ProcessedItem"]] = relationship(
        "ProcessedItem", back_populates="raw_ingestion", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("idx_raw_ingestions_team_provider_fetched", "team_id", "provider", "fetched_at"),
    )


class ProcessedItem(Base):
    __tablename__ = "processed_items"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    raw_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("raw_ingestions.id", ondelete="CASCADE"), nullable=False
    )
    org_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organisations.id", ondelete="CASCADE"), nullable=False
    )
    team_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("teams.id", ondelete="CASCADE"), nullable=False
    )
    provider: Mapped[str] = mapped_column(String(50), nullable=False)
    metric_type: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    numeric_value: Mapped[float] = mapped_column(nullable=True)
    source_url: Mapped[str] = mapped_column(Text, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    raw_ingestion: Mapped["RawIngestion"] = relationship(
        "RawIngestion", back_populates="processed_items"
    )
    organisation: Mapped["Organisation"] = relationship(
        "Organisation", back_populates="processed_items"
    )
    team: Mapped["Team"] = relationship("Team", back_populates="processed_items")

    __table_args__ = (
        Index("idx_processed_items_org_team_recorded", "org_id", "team_id", "recorded_at"),
    )
