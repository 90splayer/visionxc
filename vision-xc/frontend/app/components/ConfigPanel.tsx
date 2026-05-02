"use client";

import { useEffect, useState } from "react";
import { Settings2 } from "lucide-react";
import { api, BackendConfig } from "../lib/api";

export default function ConfigPanel() {
  const [config, setConfig] = useState<BackendConfig | null>(null);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    if (open && !config) {
      api.config().then(setConfig).catch(() => {});
    }
  }, [open, config]);

  const rows: [string, string | number][] = config
    ? [
        ["Model", config.yolo_model],
        ["Confidence", `${(config.confidence_threshold * 100).toFixed(0)}%`],
        ["Loitering", `${config.loitering_seconds}s`],
        ["Crowd threshold", `${config.crowd_threshold} people`],
        ["Stopped vehicle", `${config.stopped_vehicle_seconds}s`],
        ["Count line", `${(config.crossing_line_position * 100).toFixed(0)}% of height`],
        ["Off-hours", `${config.off_hours_start}:00 – ${config.off_hours_end}:00`],
        ["Target FPS", config.stream_fps],
      ]
    : [];

  return (
    <div className="sentinel-card overflow-hidden">
      <button
        onClick={() => setOpen(!open)}
        className="w-full flex items-center justify-between p-4 text-left hover:bg-[var(--bg-card-hover)] transition-colors"
      >
        <div className="flex items-center gap-2">
          <Settings2 size={15} className="text-[var(--text-muted)]" />
          <span className="font-display text-xs tracking-widest text-[var(--text-muted)] uppercase">
            Configuration
          </span>
        </div>
        <span className="text-xs text-[var(--text-dim)]">{open ? "▲" : "▼"}</span>
      </button>

      {open && (
        <div className="border-t border-[var(--border)] p-4 space-y-2">
          {rows.map(([k, v]) => (
            <div key={k} className="flex items-center justify-between">
              <span className="text-xs text-[var(--text-muted)]">{k}</span>
              <span className="font-mono text-xs text-cyan-400">{v}</span>
            </div>
          ))}
          <p className="text-xs text-[var(--text-dim)] pt-1">
            Edit backend/.env to change values
          </p>
        </div>
      )}
    </div>
  );
}
