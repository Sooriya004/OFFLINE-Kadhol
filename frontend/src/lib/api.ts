const RAW_API_BASE = import.meta.env.VITE_API_BASE_URL || "/api";
export const API_BASE = RAW_API_BASE.replace(/\/+$/, "");

const TOKEN_STORAGE_KEY = "offline_access_token";

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

export function resolveMediaUrl(path?: string | null): string {
  if (!path) return "";
  if (path.startsWith("http://") || path.startsWith("https://")) {
    return path;
  }
  if (API_BASE.startsWith("http")) {
    const origin = API_BASE.replace(/\/api$/, "");
    return `${origin}${path.startsWith("/") ? "" : "/"}${path}`;
  }
  return path;
}

export function buildWsUrl(conversationId: string, token: string): string {
  const configured = import.meta.env.VITE_WS_BASE_URL;
  if (configured) {
    return `${configured.replace(/\/+$/, "")}/ws/conversations/${conversationId}?token=${encodeURIComponent(token)}`;
  }
  if (API_BASE.startsWith("http")) {
    const wsBase = API_BASE.replace(/^http/, "ws");
    return `${wsBase}/ws/conversations/${conversationId}?token=${encodeURIComponent(token)}`;
  }
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  return `${proto}//${window.location.host}/api/ws/conversations/${conversationId}?token=${encodeURIComponent(token)}`;
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(options.headers || {});
  if (token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  const isFormData = options.body instanceof FormData;
  if (!isFormData && options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const data = await response.json();
      if (typeof data?.detail === "string") {
        message = data.detail;
      } else if (Array.isArray(data?.detail) && data.detail[0]?.msg) {
        message = data.detail[0].msg;
      }
    } catch {
      // keep fallback message
    }
    throw new ApiError(message, response.status);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return response.json() as Promise<T>;
}

export const api = {
  get: <T>(path: string, headers?: HeadersInit) => request<T>(path, { headers }),
  post: <T>(path: string, body?: unknown, headers?: HeadersInit) =>
    request<T>(path, {
      method: "POST",
      headers,
      body: body instanceof FormData ? body : body !== undefined ? JSON.stringify(body) : undefined,
    }),
  put: <T>(path: string, body?: unknown, headers?: HeadersInit) =>
    request<T>(path, {
      method: "PUT",
      headers,
      body: JSON.stringify(body),
    }),
  patch: <T>(path: string, body?: unknown, headers?: HeadersInit) =>
    request<T>(path, {
      method: "PATCH",
      headers,
      body: JSON.stringify(body),
    }),
  del: <T>(path: string, body?: unknown, headers?: HeadersInit) =>
    request<T>(path, {
      method: "DELETE",
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    }),
};

export const INTENTION_LABELS: Record<string, string> = {
  serious_relationship: "Long-term & intentional",
  long_term_open: "Long-term, open to pace",
  meaningful_dating: "Meaningful dating",
  figuring_it_out: "Exploring connections",
};

export const ACTIVITY_TYPE_LABELS: Record<string, string> = {
  badminton: "Badminton",
  photography: "Photography Walk",
  cafe_hopping: "Café Hopping",
  concert: "Concert & Live Music",
  cycling: "Weekend Cycling",
  board_games: "Board Games",
  running: "Running Club",
  book_club: "Book Club",
  other: "Other Meetup",
};
