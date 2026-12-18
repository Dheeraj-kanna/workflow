from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.user import new_uuid, utcnow


class ProviderDefinition(Base):
    __tablename__ = "provider_definitions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    slug: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)  # openai | gemini | anthropic | ollama | openrouter
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    auth_type: Mapped[str] = mapped_column(String(32), nullable=False)  # api_key | oauth | local | unsupported
    is_supported: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    docs_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    models: Mapped[list["AIModel"]] = relationship(
        "AIModel", back_populates="provider", cascade="all, delete-orphan"
    )
    connections: Mapped[list["ProviderConnection"]] = relationship(
        "ProviderConnection", back_populates="provider"
    )


class ProviderConnection(Base):
    __tablename__ = "provider_connections"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    provider_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("provider_definitions.id", ondelete="CASCADE"), nullable=False
    )
    label: Mapped[str] = mapped_column(String(128), default="Default", nullable=False)
    connection_type: Mapped[str] = mapped_column(String(32), default="api_key", nullable=False)
    encrypted_credentials: Mapped[str] = mapped_column(Text, nullable=False)
    masked_key: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="connected", nullable=False)  # connected | invalid | error | disconnected
    last_validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="provider_connections")
    provider: Mapped["ProviderDefinition"] = relationship("ProviderDefinition", back_populates="connections")

    __table_args__ = (
        UniqueConstraint("user_id", "provider_id", "label", name="uq_user_provider_label"),
        Index("ix_provider_conn_user_provider", "user_id", "provider_id"),
    )


class AIModel(Base):
    __tablename__ = "models"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    provider_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("provider_definitions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    model_id: Mapped[str] = mapped_column(String(128), nullable=False)  # e.g. gpt-4o, gemini-2.5-flash, claude-3-5-sonnet-latest
    display_name: Mapped[str] = mapped_column(String(128), nullable=False)
    context_window: Mapped[int] = mapped_column(Integer, default=128000, nullable=False)
    max_output_tokens: Mapped[int] = mapped_column(Integer, default=8192, nullable=False)
    input_cost_per_1m_usd: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    output_cost_per_1m_usd: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    pricing_updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    tier: Mapped[str] = mapped_column(String(32), default="balanced", nullable=False)  # fast | balanced | flagship
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    provider: Mapped["ProviderDefinition"] = relationship("ProviderDefinition", back_populates="models")
    capabilities: Mapped[list["ModelCapability"]] = relationship(
        "ModelCapability", back_populates="model", cascade="all, delete-orphan"
    )

    __table_args__ = (
        UniqueConstraint("provider_id", "model_id", name="uq_provider_model_id"),
    )


class ModelCapability(Base):
    __tablename__ = "model_capabilities"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    model_db_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("models.id", ondelete="CASCADE"), nullable=False, index=True
    )
    capability: Mapped[str] = mapped_column(String(64), nullable=False)  # streaming | vision | coding | reasoning | tools | json_mode
    supported: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    model: Mapped["AIModel"] = relationship("AIModel", back_populates="capabilities")

    __table_args__ = (
        UniqueConstraint("model_db_id", "capability", name="uq_model_capability"),
    )
