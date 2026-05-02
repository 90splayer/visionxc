"use client";

import { useState } from "react";
import StatusBar from "./StatusBar";
import VideoFeed from "./VideoFeed";
import MetricsPanel from "./Metrics";
import AlertsFeed from "./Alerts";
import CameraForm from "./CameraForm";
import ConfigPanel from "./ConfigPanel";
import { useVision } from "../hooks/useVision";

export default function Dashboard() {
  const { metrics, alerts, connected, modelLoaded } = useVision();
  const [streaming, setStreaming] = useState(false);

  // Sync streaming state with backend
  const isStreaming = streaming || (metrics?.stream_running ?? false);

  return (
    <div className="min-h-screen flex flex-col relative z-10">
      <StatusBar
        connected={connected}
        modelLoaded={modelLoaded}
        streaming={isStreaming}
        metrics={metrics}
        sourceType={metrics?.source_type ?? ""}
      />

      <main className="flex-1 max-w-screen-2xl mx-auto w-full px-4 py-5 gap-4 grid grid-cols-12 grid-rows-[auto_1fr] content-start">

        {/* ── Left sidebar: camera controls + config ── */}
        <aside className="col-span-12 lg:col-span-3 flex flex-col gap-4">
          <CameraForm
            streaming={isStreaming}
            onStreamChange={setStreaming}
          />
          <ConfigPanel />

          {/* Backend offline hint */}
          {!connected && (
            <div className="sentinel-card p-4 border-amber-800/40 bg-amber-900/10">
              <p className="text-amber-400 text-xs font-semibold mb-1">⚠ Backend Offline</p>
              <p className="text-[var(--text-dim)] text-xs leading-relaxed">
                Start the Python backend:<br />
                <code className="font-mono text-cyan-400">cd backend && uvicorn main:app --reload</code>
              </p>
            </div>
          )}
        </aside>

        {/* ── Centre: video feed + alerts ── */}
        <section className="col-span-12 lg:col-span-6 flex flex-col gap-4">
          <VideoFeed streaming={isStreaming} fps={metrics?.fps ?? 0} />

          {/* Error from backend */}
          {metrics?.error && (
            <div className="p-3 rounded-lg bg-red-900/20 border border-red-800/40 text-red-400 text-sm">
              ⚠ {metrics.error}
            </div>
          )}

          {/* Alerts feed — full width below video */}
          <div style={{ maxHeight: 320 }}>
            <AlertsFeed alerts={alerts} />
          </div>
        </section>

        {/* ── Right sidebar: metrics ── */}
        <aside className="col-span-12 lg:col-span-3 flex flex-col gap-4">
          <MetricsPanel metrics={metrics} streaming={isStreaming} />
        </aside>

      </main>

      {/* Footer */}
      <footer className="border-t border-[var(--border)] py-3 px-6 text-center">
        <p className="font-mono text-xs text-[var(--text-dim)]">
          VISION XC · Real-Time Surveillance · Powered by YOLOv8 + ByteTrack
        </p>
      </footer>
    </div>
  );
}
