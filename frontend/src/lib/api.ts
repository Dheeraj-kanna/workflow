export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000";

const AUTH_TOKEN_KEY = "workflow_session_token";

export function getAuthToken(): string | null {
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage.getItem(AUTH_TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setAuthToken(token: string): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(AUTH_TOKEN_KEY, token);
  } catch {
    // ignore storage errors
  }
}

export function clearAuthToken(): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.removeItem(AUTH_TOKEN_KEY);
  } catch {
    // ignore storage errors
  }
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getAuthToken();
  const res = await fetch(`${API_BASE}/api/v1${path}`, {
    ...options,
    credentials: "include",
    headers: {
      ...(options.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {}),
    },
  });

  if (!res.ok) {
    if (res.status === 401) {
      clearAuthToken();
    }
    let msg = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.detail) msg = String(data.detail);
    } catch {
      // ignore json parse error
    }
    throw new ApiError(msg, res.status);
  }

  return (await res.json()) as T;
}

export interface StreamEvent {
  type: "user_message_saved" | "context_prepared" | "delta" | "fallback" | "done" | "error";
  text?: string;
  content?: string;
  provider?: string;
  model?: string;
  from_provider?: string;
  from_model?: string;
  to_provider?: string;
  to_model?: string;
  reason?: string;
  message?: string;
  error_type?: string;
  input_tokens?: number;
  output_tokens?: number;
  estimated_input_tokens?: number;
  included_files?: string[];
  included_instructions?: number;
  included_memories?: number;
  was_fallback?: boolean;
  duration_ms?: number;
  message_id?: string;
}

export async function streamChat(
  payload: {
    conversation_id: string;
    prompt: string;
    provider_slug?: string;
    model_id?: string;
    attached_file_ids?: string[];
  },
  onEvent: (ev: StreamEvent) => void,
  signal?: AbortSignal
): Promise<void> {
  const token = getAuthToken();
  const res = await fetch(`${API_BASE}/api/v1/chat/stream`, {
    method: "POST",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(payload),
    signal,
  });

  if (!res.ok || !res.body) {
    let msg = `Stream failed (${res.status})`;
    try {
      const d = await res.json();
      if (d?.detail) msg = String(d.detail);
    } catch {
      // ignore
    }
    throw new ApiError(msg, res.status);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n\n");
    buffer = lines.pop() || "";

    for (const block of lines) {
      for (const line of block.split("\n")) {
        if (line.startsWith("data: ")) {
          const jsonStr = line.slice(6).trim();
          if (!jsonStr) continue;
          try {
            onEvent(JSON.parse(jsonStr) as StreamEvent);
          } catch {
            // ignore malformed chunk
          }
        }
      }
    }
  }
}
