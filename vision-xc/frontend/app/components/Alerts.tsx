"use client";

import { AlertTriangle, AlertCircle, Info, Bell } from "lucide-react";
import { Alert } from "../lib/api";

interface AlertsProps {
  alerts: Alert[];
}

const severityConfig = {
  critical: {
    icon: <AlertCircle size={14} />,
    color: "text-red-400",
    bg: "bg-red-900/15",
    border: "border-red-800/50",
    label: "CRITICAL",
  },
  warning: {
    icon: <AlertTriangle size={14} />,
    color: "text-amber-400",
    bg: "bg-amber-900/15",
    border: "border-amber-800/50",
    label: "WARNING",
  },
  info: {
    icon: <Info size={14} />,
    color: "text-cyan-400",
    bg: "bg-cyan-900/10",
    border: "border-cyan-800/30",
    label: "INFO",
  },
};

function formatTime(isoString: string): string {
  try {
    const d = new Date(isoString);
    return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
  } catch {
    return isoString;
  }
}

function AlertItem({ alert }: { alert: Alert }) {
  const sev = severityConfig[alert.severity] ?? severityConfig.info;

  return (
    <div className={`flex gap-3 p-3 rounded-lg border ${sev.bg} ${sev.border} transition-all`}>
      <div className={`mt-0.5 shrink-0 ${sev.color}`}>{sev.icon}</div>
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 mb-0.5">
          <span className={`text-xs font-mono font-semibold ${sev.color}`}>{sev.label}</span>
          <span className="text-xs text-[var(--text-dim)] font-mono">{formatTime(alert.timestamp)}</span>
        </div>
        <p className="text-xs text-[var(--text-primary)] leading-relaxed">{alert.message}</p>
      </div>
    </div>
  );
}

export default function AlertsFeed({ alerts }: AlertsProps) {
  return (
    <div className="sentinel-card flex flex-col h-full overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between p-4 border-b border-[var(--border)]">
        <div className="flex items-center gap-2">
          <Bell size={15} className="text-amber-400" />
          <span className="font-display text-xs tracking-widest text-[var(--text-muted)] uppercase">
            Alert Feed
          </span>
        </div>
        {alerts.length > 0 && (
          <span className="text-xs font-mono bg-amber-900/30 text-amber-400 px-2 py-0.5 rounded-full">
            {alerts.length}
          </span>
        )}
      </div>

      {/* Alert list */}
      <div className="flex-1 overflow-y-auto p-3 space-y-2">
        {alerts.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-32 text-[var(--text-dim)] gap-2">
            <Bell size={24} className="opacity-20" />
            <p className="text-xs">No alerts yet</p>
          </div>
        ) : (
          alerts.map((a) => <AlertItem key={a.id} alert={a} />)
        )}
      </div>
    </div>
  );
}
