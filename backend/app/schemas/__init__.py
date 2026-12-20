from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    name: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class GoogleAuthRequest(BaseModel):
    credential: str = Field(min_length=10, max_length=8192)


class OAuthExchangeRequest(BaseModel):
    code: str = Field(min_length=10, max_length=4096)


class UserSettingsOut(BaseModel):
    theme: str
    default_provider_slug: str | None
    default_model_id: str | None
    routing_mode: str
    auto_fallback_enabled: bool
    require_fallback_confirmation: bool
    preferred_fallback_providers: list[str]
    max_estimated_request_cost_usd: float | None


class UserOut(BaseModel):
    id: str
    email: str
    name: str
    avatar_url: str | None
    auth_provider: str
    created_at: datetime
    settings: UserSettingsOut | None = None


class UserProfileUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    avatar_url: str | None = None


class UserSettingsUpdate(BaseModel):
    theme: str | None = None
    default_provider_slug: str | None = None
    default_model_id: str | None = None
    routing_mode: str | None = None
    auto_fallback_enabled: bool | None = None
    require_fallback_confirmation: bool | None = None
    preferred_fallback_providers: list[str] | None = None
    max_estimated_request_cost_usd: float | None = None


class ProviderDefOut(BaseModel):
    id: str
    slug: str
    name: str
    auth_type: str
    is_supported: bool
    description: str
    docs_url: str | None


class ProviderConnectRequest(BaseModel):
    provider_slug: str
    api_key: str = Field(min_length=8, max_length=512)
    label: str = Field(default="Default", min_length=1, max_length=64)
    validate_live: bool = True


class ProviderConnectionOut(BaseModel):
    id: str
    provider_slug: str
    provider_name: str
    label: str
    connection_type: str
    masked_key: str
    status: str
    last_validated_at: datetime | None
    last_error: str | None
    is_default: bool
    created_at: datetime


class AIModelOut(BaseModel):
    id: str
    provider_slug: str
    provider_name: str
    model_id: str
    display_name: str
    context_window: int
    max_output_tokens: int
    input_cost_per_1m_usd: float
    output_cost_per_1m_usd: float
    pricing_updated_at: datetime
    tier: str
    capabilities: list[str]


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = ""
    default_provider_slug: str | None = None
    default_model_id: str | None = None


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = None
    default_provider_slug: str | None = None
    default_model_id: str | None = None


class ProjectOut(BaseModel):
    id: str
    name: str
    description: str
    default_provider_slug: str | None
    default_model_id: str | None
    created_at: datetime
    updated_at: datetime


class InstructionCreate(BaseModel):
    title: str = Field(default="System Instruction", min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=20000)
    is_active: bool = True


class InstructionUpdate(BaseModel):
    title: str | None = None
    content: str | None = None
    is_active: bool | None = None


class MemoryCreate(BaseModel):
    memory_type: str = Field(default="decision")
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=20000)
    is_pinned: bool = False


class ConversationCreate(BaseModel):
    project_id: str
    title: str = Field(default="New Conversation", min_length=1, max_length=200)
    provider_slug: str | None = None
    model_id: str | None = None


class ConversationRename(BaseModel):
    title: str = Field(min_length=1, max_length=200)


class ChatStreamRequest(BaseModel):
    conversation_id: str
    prompt: str = Field(min_length=1, max_length=100000)
    provider_slug: str | None = None
    model_id: str | None = None
    attached_file_ids: list[str] = Field(default_factory=list)


class FileSaveRequest(BaseModel):
    path: str = Field(min_length=1, max_length=512)
    content: str = ""


class FileRenameRequest(BaseModel):
    new_path: str = Field(min_length=1, max_length=512)


class CodeProposalRequest(BaseModel):
    file_path: str = Field(min_length=1, max_length=512)
    original_content: str = ""
    instruction: str = Field(min_length=1, max_length=10000)
    provider_slug: str
    model_id: str
    file_id: str | None = None


class CodeProposalResolveRequest(BaseModel):
    accept: bool
