"use client";

import { useRef, useState } from "react";
import { Camera, Upload, Wifi, Play, Square } from "lucide-react";
import { api } from "../lib/api";

type SourceType = "webcam" | "file" | "rtsp";

interface CameraFormProps {
  streaming: boolean;
  onStreamChange: (running: boolean) => void;
}

export default function CameraForm({ streaming, onStreamChange }: CameraFormProps) {
  const [sourceType, setSourceType] = useState<SourceType>("webcam");
  const [webcamIndex, setWebcamIndex] = useState("0");
  const [rtspUrl, setRtspUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  const handleStart = async () => {
    setLoading(true);
    setError(null);
    try {
      if (sourceType === "webcam") {
        await api.startCamera("webcam", webcamIndex);
      } else if (sourceType === "rtsp") {
        if (!rtspUrl.trim()) throw new Error("Please enter an RTSP URL.");
        await api.startCamera("rtsp", rtspUrl.trim());
      } else if (sourceType === "file") {
        const file = fileRef.current?.files?.[0];
        if (!file) throw new Error("Please select a video file.");
        await api.uploadVideo(file);
      }
      onStreamChange(true);
    } catch (e: any) {
      setError(e.message || "Failed to start stream.");
      onStreamChange(false);
    } finally {
      setLoading(false);
    }
  };

  const handleStop = async () => {
    setLoading(true);
    try {
      await api.stopCamera();
      onStreamChange(false);
    } catch {}
    finally { setLoading(false); }
  };

  return (
    <div className="sentinel-card p-5 space-y-4">
      {/* Title */}
      <div className="flex items-center gap-2 mb-1">
        <Camera size={16} className="text-cyan-400" />
        <span className="font-display text-xs tracking-widest text-cyan-400 uppercase">
          Camera Source
        </span>
      </div>

      {/* Source Type Tabs */}
      <div className="grid grid-cols-3 gap-2">
        {(["webcam", "file", "rtsp"] as SourceType[]).map((t) => {
          const Icon = t === "webcam" ? Camera : t === "file" ? Upload : Wifi;
          const labels: Record<SourceType, string> = { webcam: "Webcam", file: "Upload", rtsp: "RTSP" };
          return (
            <button
              key={t}
              onClick={() => setSourceType(t)}
              className={`flex flex-col items-center gap-1 py-3 px-2 rounded-lg border text-xs font-medium transition-all ${
                sourceType === t
                  ? "border-cyan-500 bg-cyan-900/20 text-cyan-400"
                  : "border-[var(--border)] text-[var(--text-muted)] hover:border-[var(--border-bright)] hover:text-[var(--text-primary)]"
              }`}
            >
              <Icon size={16} />
              {labels[t]}
            </button>
          );
        })}
      </div>

      {/* Source Inputs */}
      <div>
        {sourceType === "webcam" && (
          <div>
            <label className="block text-xs text-[var(--text-muted)] mb-1">Device Index</label>
            <input
              className="sentinel-input"
              value={webcamIndex}
              onChange={(e) => setWebcamIndex(e.target.value)}
              placeholder="0"
            />
            <p className="text-xs text-[var(--text-dim)] mt-1">0 = default camera</p>
          </div>
        )}
        {sourceType === "rtsp" && (
          <div>
            <label className="block text-xs text-[var(--text-muted)] mb-1">RTSP Stream URL</label>
            <input
              className="sentinel-input font-mono text-sm"
              value={rtspUrl}
              onChange={(e) => setRtspUrl(e.target.value)}
              placeholder="rtsp://user:pass@192.168.1.10:554/stream"
            />
          </div>
        )}
        {sourceType === "file" && (
          <div>
            <label className="block text-xs text-[var(--text-muted)] mb-1">Video File (MP4/AVI)</label>
            <label className="flex items-center gap-3 p-3 rounded-lg border border-dashed border-[var(--border)] cursor-pointer hover:border-cyan-500 transition-colors">
              <Upload size={16} className="text-[var(--text-muted)] shrink-0" />
              <span className="text-sm text-[var(--text-muted)]">
                {fileRef.current?.files?.[0]?.name || "Click to choose file…"}
              </span>
              <input
                ref={fileRef}
                type="file"
                accept="video/*"
                className="hidden"
                onChange={() => {/* trigger re-render */}}
              />
            </label>
          </div>
        )}
      </div>

      {/* Error */}
      {error && (
        <div className="p-3 rounded-lg bg-red-900/20 border border-red-800 text-red-400 text-sm">
          ⚠ {error}
        </div>
      )}

      {/* Actions */}
      <div className="flex gap-3">
        {!streaming ? (
          <button
            className="btn-primary flex-1 flex items-center justify-center gap-2"
            onClick={handleStart}
            disabled={loading}
          >
            <Play size={15} />
            {loading ? "Starting…" : "Start Stream"}
          </button>
        ) : (
          <button
            className="btn-danger flex-1 flex items-center justify-center gap-2"
            onClick={handleStop}
            disabled={loading}
          >
            <Square size={15} />
            {loading ? "Stopping…" : "Stop Stream"}
          </button>
        )}
      </div>
    </div>
  );
}
