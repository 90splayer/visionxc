"use client";

import { Shield, Activity, Server, Cpu } from "lucide-react";
import { Metrics } from "../lib/api";

interface StatusBarProps {
  connected: boolean;
  modelLoaded: boolean;
  streaming: boolean;
  metrics: Metrics | null;
  sourceType: string;
}

export default function StatusBar({ connected, modelLoaded, streaming, metrics, sourceType }: StatusBarProps) {
  const sourceLabel: Record<string, string> = {
    webcam: "Webcam",
    file: "Video File",
    rtsp: "RTSP Stream",
  };

  return (
    <header className="border-b border-[var(--border)] bg-[var(--bg-secondary)]/80 backdrop-blur-sm sticky top-0 z-50">
      <div className="max-w-screen-2xl mx-auto px-6 py-3 flex items-center justify-between">
        {/* Logo */}
        <div className="flex items-center gap-3">
          <div className="relative">
            <Shield size={26} className="text-cyan-400" />
            <div className="absolute inset-0 blur-md bg-cyan-500/20 rounded-full" />
          </div>
          <div>
            <h1 className="font-display text-base font-bold text-white tracking-widest">
              VISION XC
            </h1>
            <p className="text-xs text-[var(--text-muted)] tracking-wide">Smart Surveillance</p>
          </div>
        </div>

        {/* Status pills */}
        <div className="flex items-center gap-4">
          {/* Backend */}
          <div className="flex items-center gap-2 bg-[var(--bg-card)] rounded-full px-4 py-1.5 border border-[var(--border)]">
            <Server size={13} className={connected ? "text-green-400" : "text-red-400"} />
            <span className="text-xs font-medium">
              {connected ? (
                <span className="text-green-400">Backend Online</span>
              ) : (
                <span className="text-red-400">Backend Offline</span>
              )}
            </span>
          </div>

          {/* Model */}
          <div className="flex items-center gap-2 bg-[var(--bg-card)] rounded-full px-4 py-1.5 border border-[var(--border)]">
            <Cpu size={13} className={modelLoaded ? "text-cyan-400" : "text-amber-400"} />
            <span className="text-xs font-medium">
              {modelLoaded ? (
                <span className="text-cyan-400">YOLOv8 Ready</span>
              ) : (
                <span className="text-amber-400">Model Loading…</span>
              )}
            </span>
          </div>

          {/* Stream */}
          <div className="flex items-center gap-2 bg-[var(--bg-card)] rounded-full px-4 py-1.5 border border-[var(--border)]">
            <span className={`status-dot ${streaming ? "live" : "idle"}`} />
            <span className="text-xs font-medium">
              {streaming ? (
                <span className="text-green-400">{sourceLabel[sourceType] || "Streaming"}</span>
              ) : (
                <span className="text-[var(--text-muted)]">No Stream</span>
              )}
            </span>
          </div>

          {/* FPS when active */}
          {streaming && metrics && (
            <div className="flex items-center gap-2">
              <Activity size={13} className="text-cyan-400" />
              <span className="font-mono text-xs text-cyan-400">{metrics.fps.toFixed(1)} fps</span>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
