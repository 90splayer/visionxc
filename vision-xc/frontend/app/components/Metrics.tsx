"use client";

import { Users, Car, ArrowDownLeft, ArrowUpRight, AlertTriangle } from "lucide-react";
import { Metrics } from "../lib/api";

interface MetricCardProps {
  label: string;
  value: number | string;
  icon: React.ReactNode;
  accentClass?: string;
  sublabel?: string;
}

function MetricCard({ label, value, icon, accentClass = "text-cyan-400", sublabel }: MetricCardProps) {
  return (
    <div className="sentinel-card p-4 flex flex-col gap-2 glow-cyan hover:bg-[var(--bg-card-hover)] transition-colors">
      <div className="flex items-center justify-between">
        <span className="text-xs text-[var(--text-muted)] uppercase tracking-widest font-medium">{label}</span>
        <span className={accentClass}>{icon}</span>
      </div>
      <div className={`metric-value text-3xl ${accentClass}`}>{value}</div>
      {sublabel && <div className="text-xs text-[var(--text-dim)]">{sublabel}</div>}
    </div>
  );
}

interface MetricsPanelProps {
  metrics: Metrics | null;
  streaming: boolean;
}

export default function MetricsPanel({ metrics, streaming }: MetricsPanelProps) {
  const m = metrics;

  return (
    <div className="flex flex-col gap-3">
      {/* Section header */}
      <div className="flex items-center gap-2">
        <div className="w-2 h-2 rounded-full bg-cyan-500" />
        <span className="font-display text-xs tracking-widest text-[var(--text-muted)] uppercase">
          Live Metrics
        </span>
      </div>

      {/* Cards */}
      <div className="grid grid-cols-1 gap-3">
        <MetricCard
          label="People Now"
          value={m ? m.people_now : "—"}
          icon={<Users size={18} />}
          accentClass="text-cyan-400"
          sublabel={streaming ? "Active detections" : "Stream offline"}
        />
        <MetricCard
          label="Vehicles Now"
          value={m ? m.vehicles_now : "—"}
          icon={<Car size={18} />}
          accentClass="text-sky-400"
          sublabel={streaming ? "Active detections" : "Stream offline"}
        />

        {/* Entries / Exits side by side */}
        <div className="grid grid-cols-2 gap-3">
          <div className="sentinel-card p-4 flex flex-col gap-1">
            <div className="flex items-center justify-between">
              <span className="text-xs text-[var(--text-muted)] uppercase tracking-widest">In</span>
              <ArrowDownLeft size={14} className="text-green-400" />
            </div>
            <div className="metric-value text-2xl text-green-400">{m ? m.entries : "—"}</div>
          </div>
          <div className="sentinel-card p-4 flex flex-col gap-1">
            <div className="flex items-center justify-between">
              <span className="text-xs text-[var(--text-muted)] uppercase tracking-widest">Out</span>
              <ArrowUpRight size={14} className="text-orange-400" />
            </div>
            <div className="metric-value text-2xl text-orange-400">{m ? m.exits : "—"}</div>
          </div>
        </div>

        <MetricCard
          label="Alerts Today"
          value={m ? m.alerts_today : "—"}
          icon={<AlertTriangle size={18} />}
          accentClass={m && m.alerts_today > 0 ? "text-amber-400" : "text-[var(--text-muted)]"}
        />
      </div>

      {/* FPS indicator */}
      {streaming && m && (
        <div className="sentinel-card p-3 flex items-center justify-between">
          <span className="text-xs text-[var(--text-muted)]">Processing speed</span>
          <div className="flex items-center gap-2">
            <div className="h-1.5 w-20 bg-[var(--bg-secondary)] rounded-full overflow-hidden">
              <div
                className="h-full bg-gradient-to-r from-cyan-600 to-cyan-400 rounded-full transition-all duration-500"
                style={{ width: `${Math.min((m.fps / 30) * 100, 100)}%` }}
              />
            </div>
            <span className="font-mono text-xs text-cyan-400">{m.fps.toFixed(1)} fps</span>
          </div>
        </div>
      )}
    </div>
  );
}
