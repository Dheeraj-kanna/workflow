export interface UserSettings {
  theme: "dark" | "light";
  default_provider_slug: string | null;
  default_model_id: string | null;
  routing_mode: string;
  auto_fallback_enabled: boolean;
  require_fallback_confirmation: boolean;
  preferred_fallback_providers: string[];
  max_estimated_request_cost_usd: number | null;
}

export interface User {
  id: string;
  email: string;
  name: string;
  avatar_url: string | null;
  auth_provider: string;
  created_at: string;
  settings?: UserSettings;
}

export interface ProviderDefinition {
  id: string;
  slug: string;
  name: string;
  auth_type: string;
  is_supported: boolean;
  description: string;
  docs_url: string | null;
}

export interface ProviderConnection {
  id: string;
  provider_slug: string;
  provider_name: string;
  label: string;
  connection_type: string;
  masked_key: string;
  status: string;
  last_error: string | null;
}

export interface AIModel {
  id: string;
  provider_slug: string;
  provider_name: string;
  model_id: string;
  display_name: string;
  context_window: number;
  max_output_tokens: number;
  input_cost_per_1m_usd: number;
  output_cost_per_1m_usd: number;
  tier: string;
  capabilities: string[];
}

export interface Project {
  id: string;
  name: string;
  description: string;
  default_provider_slug: string | null;
  default_model_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface Conversation {
  id: string;
  project_id: string;
  title: string;
  active_provider_slug: string | null;
  active_model_id: string | null;
}

export interface ChatMessage {
  id: string;
  role: string;
  content: string;
  provider_slug: string | null;
  model_id: string | null;
  status: string;
  input_tokens: number;
  output_tokens: number;
  error_message?: string | null;
}

export interface ProjectFile {
  id: string;
  path: string;
  name: string;
  language: string;
  content?: string;
}

export interface FileProposal {
  id: string;
  file_path: string;
  diff_text: string;
  explanation: string;
  status: string;
  provider_slug: string | null;
  model_id: string | null;
}
