import type {
  AuditEvent,
  HealthResponse,
  QueueResponse,
  WorkerRunResponse,
} from "../types/api";

const API_BASE =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, "") || "http://127.0.0.1:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `Request failed: ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export function getHealth() {
  return request<HealthResponse>("/health");
}

export function getQueue() {
  return request<QueueResponse>("/queue");
}

export function getEvents() {
  return request<AuditEvent[]>("/events");
}

export function runWorker() {
  return request<WorkerRunResponse>("/worker/run", {
    method: "POST",
  });
}
