"""
ORM models for BORIS Web.

Schema hierarchy:
    teams → users
    teams → projects → behaviors, subjects, independent_variable_defs, converters
    projects → media_files
    projects → observations → observation_media, observation_variables
    observations → events   ← hot table, indexed on (observation_id, time_s)
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid.uuid4())


# ---------------------------------------------------------------------------
# Teams & Users
# ---------------------------------------------------------------------------


class Team(Base):
    __tablename__ = "teams"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    members: Mapped[list["User"]] = relationship("User", back_populates="team")
    projects: Mapped[list["Project"]] = relationship("Project", back_populates="team")


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    username: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    team_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("teams.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    team: Mapped["Team | None"] = relationship("Team", back_populates="members")


# ---------------------------------------------------------------------------
# Projects
# ---------------------------------------------------------------------------


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    team_id: Mapped[str] = mapped_column(String(36), ForeignKey("teams.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    date: Mapped[str] = mapped_column(String(50), default="")
    # Raw BORIS project format version stored for export fidelity
    format_version: Mapped[str] = mapped_column(String(20), default="7.0")
    # Time format: "hh:mm:ss" or "s" (seconds)
    time_format: Mapped[str] = mapped_column(String(20), default="hh:mm:ss")
    # JSON blob for rarely-accessed fields (coding maps, converters raw data, etc.)
    extra_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)

    team: Mapped["Team"] = relationship("Team", back_populates="projects")
    behaviors: Mapped[list["Behavior"]] = relationship("Behavior", back_populates="project", cascade="all, delete-orphan")
    subjects: Mapped[list["Subject"]] = relationship("Subject", back_populates="project", cascade="all, delete-orphan")
    independent_vars: Mapped[list["IndependentVariableDef"]] = relationship(
        "IndependentVariableDef", back_populates="project", cascade="all, delete-orphan"
    )
    converters: Mapped[list["Converter"]] = relationship("Converter", back_populates="project", cascade="all, delete-orphan")
    media_files: Mapped[list["MediaFile"]] = relationship("MediaFile", back_populates="project", cascade="all, delete-orphan")
    observations: Mapped[list["Observation"]] = relationship("Observation", back_populates="project", cascade="all, delete-orphan")


# ---------------------------------------------------------------------------
# Ethogram (Behaviors)
# ---------------------------------------------------------------------------


class Behavior(Base):
    __tablename__ = "behaviors"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id"), nullable=False, index=True)
    # BORIS behavior_code — the short key typed by the observer
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    # "STATE EVENT" or "POINT EVENT"
    behavior_type: Mapped[str] = mapped_column(String(50), default="POINT EVENT")
    description: Mapped[str] = mapped_column(Text, default="")
    category: Mapped[str] = mapped_column(String(255), default="")
    color: Mapped[str] = mapped_column(String(50), default="")
    # Modifiers definition — stored as JSON string (BORIS internal format)
    modifiers: Mapped[str] = mapped_column(Text, default="{}")
    # Exclusion list — pipe-separated behavior codes that this behavior excludes
    excluded: Mapped[str] = mapped_column(Text, default="")
    sort_index: Mapped[int] = mapped_column(Integer, default=0)

    project: Mapped["Project"] = relationship("Project", back_populates="behaviors")
    __table_args__ = (UniqueConstraint("project_id", "code", name="uq_behavior_code_per_project"),)


# ---------------------------------------------------------------------------
# Subjects
# ---------------------------------------------------------------------------


class Subject(Base):
    __tablename__ = "subjects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    # Key shortcut for behavior pad
    key: Mapped[str] = mapped_column(String(10), default="")
    sort_index: Mapped[int] = mapped_column(Integer, default=0)

    project: Mapped["Project"] = relationship("Project", back_populates="subjects")
    __table_args__ = (UniqueConstraint("project_id", "name", name="uq_subject_name_per_project"),)


# ---------------------------------------------------------------------------
# Independent variables
# ---------------------------------------------------------------------------


class IndependentVariableDef(Base):
    __tablename__ = "independent_variable_defs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id"), nullable=False, index=True)
    label: Mapped[str] = mapped_column(String(255), nullable=False)
    var_type: Mapped[str] = mapped_column(String(50), default="text")  # text, numeric, boolean, timestamp, set
    default_value: Mapped[str] = mapped_column(Text, default="")
    possible_values: Mapped[str] = mapped_column(Text, default="")  # pipe-separated for set type

    project: Mapped["Project"] = relationship("Project", back_populates="independent_vars")


# ---------------------------------------------------------------------------
# Converters
# ---------------------------------------------------------------------------


class Converter(Base):
    __tablename__ = "converters"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    code: Mapped[str] = mapped_column(Text, default="")

    project: Mapped["Project"] = relationship("Project", back_populates="converters")


# ---------------------------------------------------------------------------
# Media files
# ---------------------------------------------------------------------------


class MediaFile(Base):
    __tablename__ = "media_files"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id"), nullable=False, index=True)
    filename: Mapped[str] = mapped_column(String(500), nullable=False)
    # Relative path on server; NULL for client-local files
    server_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    # Duration in seconds (NUMERIC for precision)
    duration: Mapped[float | None] = mapped_column(Numeric(18, 6), nullable=True)
    # ffprobe metadata JSON
    media_info: Mapped[str] = mapped_column(Text, default="{}")
    # HLS master playlist path (relative to hls_dir)
    hls_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_local: Mapped[bool] = mapped_column(Boolean, default=False)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    project: Mapped["Project"] = relationship("Project", back_populates="media_files")


# ---------------------------------------------------------------------------
# Observations
# ---------------------------------------------------------------------------


class Observation(Base):
    __tablename__ = "observations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id"), nullable=False, index=True)
    # Human-readable BORIS observation ID — unique per project
    obs_key: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    # "MEDIA" or "LIVE" or "IMAGES"
    obs_type: Mapped[str] = mapped_column(String(50), default="MEDIA")
    # Time offset applied to all events in this observation (seconds)
    time_offset: Mapped[float] = mapped_column(Numeric(18, 6), default=0)
    # Independent variable values as JSON: {"label": "value", ...}
    independent_variables: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)

    project: Mapped["Project"] = relationship("Project", back_populates="observations")
    media_links: Mapped[list["ObservationMedia"]] = relationship(
        "ObservationMedia", back_populates="observation", cascade="all, delete-orphan"
    )
    events: Mapped[list["Event"]] = relationship("Event", back_populates="observation", cascade="all, delete-orphan")

    __table_args__ = (UniqueConstraint("project_id", "obs_key", name="uq_obs_key_per_project"),)


class ObservationMedia(Base):
    """Links an observation to one or more media files (BORIS supports multi-video)."""

    __tablename__ = "observation_media"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    observation_id: Mapped[str] = mapped_column(String(36), ForeignKey("observations.id"), nullable=False, index=True)
    media_file_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("media_files.id"), nullable=True)
    # For client-local files: original filename stored for display
    local_filename: Mapped[str | None] = mapped_column(String(500), nullable=True)
    # Player slot (BORIS supports N_PLAYER=8 simultaneous players)
    player_index: Mapped[int] = mapped_column(Integer, default=0)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    observation: Mapped["Observation"] = relationship("Observation", back_populates="media_links")
    media_file: Mapped["MediaFile | None"] = relationship("MediaFile")


# ---------------------------------------------------------------------------
# Events — hot table
# ---------------------------------------------------------------------------


class Event(Base):
    """
    Core annotation event. Matches BORIS internal event format:
        [time, subject_name, behavior_code, modifiers, comment]

    IMPORTANT: modifiers stored as pipe-separated string — exact BORIS format —
    so export_observation.py and db_functions.py work without modification.

    time_s stored as NUMERIC(18,6) for sub-millisecond precision.
    server_ts (microsecond epoch) enables last-write-wins conflict resolution.
    """

    __tablename__ = "events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    observation_id: Mapped[str] = mapped_column(String(36), ForeignKey("observations.id"), nullable=False)
    # Time in seconds as exact decimal
    time_s: Mapped[float] = mapped_column(Numeric(18, 6), nullable=False)
    subject_name: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    behavior_code: Mapped[str] = mapped_column(String(50), nullable=False)
    # Pipe-separated modifier string — exact BORIS internal format
    modifiers: Mapped[str] = mapped_column(Text, default="")
    comment: Mapped[str] = mapped_column(Text, default="")
    # Last-write-wins: microsecond epoch UTC
    server_ts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # Soft-delete for WebSocket sync (hard-delete removes rows)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False)

    observation: Mapped["Observation"] = relationship("Observation", back_populates="events")

    __table_args__ = (
        Index("ix_events_observation_time", "observation_id", "time_s"),
        Index("ix_events_observation_server_ts", "observation_id", "server_ts"),
    )
