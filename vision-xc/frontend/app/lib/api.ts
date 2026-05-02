/**
 * Sentinel AI — API Client
 * Typed wrappers around the FastAPI backend endpoints.
 */

const BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ||
  (typeof window !== "undefined" ? "http://localhost:8000" : "http://localhost:8000");

export interface Metrics {
  people_now: number;
  vehicles_now: number;
  entries: number;
  exits: number;
  alerts_today: number;
  fps: number;
  stream_running: boolean;
  source_type: string;
  error: string | null;
}

export interface Alert {
  id: number;
  type: string;
  message: string;
  severity: "info" | "warning" | "critical";
  timestamp: string;
}

export interface HealthStatus {
  status: string;
  model_loaded: boolean;
  stream_running: boolean;
}

export interface BackendConfig {
  confidence_threshold: number;
  loitering_seconds: number;
  crowd_threshold: number;
  stopped_vehicle_seconds: number;
  crossing_line_position: number;
  off_hours_start: number;
  off_hours_end: number;
  stream_fps: number;
  yolo_model: string;
}

async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch {}
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => apiFetch<HealthStatus>("/health"),

  startCamera: (sourceType: "webcam" | "file" | "rtsp", source: string) =>
    apiFetch<{ status: string; message: string }>("/camera/start", {
      method: "POST",
      body: JSON.stringify({ source_type: sourceType, source }),
    }),

  stopCamera: () =>
    apiFetch<{ status: string; message: string }>("/camera/stop", {
      method: "POST",
    }),

  uploadVideo: async (file: File): Promise<{ status: string; file: string }> => {
    const form = new FormData();
    form.append("file", file);
    const res = await fetch(`${BASE_URL}/camera/upload`, {
      method: "POST",
      body: form,
    });
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new Error(body.detail || res.statusText);
    }
    return res.json();
  },

  metrics: () => apiFetch<Metrics>("/metrics"),

  alerts: (limit = 50) => apiFetch<{ alerts: Alert[] }>(`/alerts?limit=${limit}`),

  config: () => apiFetch<BackendConfig>("/config"),

  streamUrl: () => `${BASE_URL}/stream`,
};
