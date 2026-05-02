"use client";

import { useEffect, useRef, useState } from "react";
import { VideoOff, Loader2, Maximize2 } from "lucide-react";
import { api } from "../lib/api";

interface VideoFeedProps {
  streaming: boolean;
  fps: number;
}

export default function VideoFeed({ streaming, fps }: VideoFeedProps) {
  const imgRef = useRef<HTMLImageElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState(false);
  const retryTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    if (!streaming) {
      setLoaded(false);
      setError(false);
      if (imgRef.current) imgRef.current.src = "";
      return;
    }

    const img = imgRef.current;
    if (!img) return;

    setError(false);
    setLoaded(false);

    // Small delay so backend has time to buffer first frame
    const t = setTimeout(() => {
      if (img) {
        img.src = `${api.streamUrl()}?t=${Date.now()}`;
      }
    }, 600);

    return () => {
      clearTimeout(t);
      if (retryTimer.current) clearTimeout(retryTimer.current);
    };
  }, [streaming]);

  const handleLoad = () => setLoaded(true);
  const handleError = () => {
    setError(true);
    // Retry after 2s
    retryTimer.current = setTimeout(() => {
      if (imgRef.current && streaming) {
        setError(false);
        imgRef.current.src = `${api.streamUrl()}?t=${Date.now()}`;
      }
    }, 2000);
  };

  const handleFullscreen = () => {
    if (containerRef.current) {
      containerRef.current.requestFullscreen?.();
    }
  };

  return (
    <div
      ref={containerRef}
      className="relative w-full rounded-xl overflow-hidden bg-[#050d1a] border border-[var(--border)]"
      style={{ aspectRatio: "16/9", minHeight: 280 }}
    >
      {/* Stream image */}
      <img
        ref={imgRef}
        className={`w-full h-full object-contain transition-opacity duration-300 ${
          loaded && !error ? "opacity-100" : "opacity-0"
        }`}
        style={{ display: "block" }}
        onLoad={handleLoad}
        onError={handleError}
        alt="Live surveillance feed"
      />

      {/* Overlay: not streaming */}
      {!streaming && (
        <div className="absolute inset-0 flex flex-col items-center justify-center gap-3 text-[var(--text-muted)]">
          <VideoOff size={40} className="opacity-30" />
          <p className="font-display text-sm tracking-widest opacity-50">NO FEED</p>
          <p className="text-xs opacity-30">Select a source and click Start Stream</p>
        </div>
      )}

      {/* Overlay: loading */}
      {streaming && !loaded && !error && (
        <div className="absolute inset-0 flex flex-col items-center justify-center gap-3">
          <Loader2 size={32} className="text-cyan-500 animate-spin" />
          <p className="text-cyan-400 text-sm font-medium">Initializing stream…</p>
        </div>
      )}

      {/* Overlay: error */}
      {streaming && error && (
        <div className="absolute inset-0 flex flex-col items-center justify-center gap-3">
          <VideoOff size={36} className="text-red-400 opacity-60" />
          <p className="text-red-400 text-sm font-medium">Camera unavailable</p>
          <p className="text-[var(--text-dim)] text-xs">Retrying…</p>
        </div>
      )}

      {/* HUD badges */}
      {streaming && loaded && (
        <>
          {/* LIVE badge */}
          <div className="absolute top-3 left-3 flex items-center gap-2 bg-black/60 backdrop-blur-sm rounded-full px-3 py-1">
            <span className="status-dot live" />
            <span className="text-xs font-mono text-green-400 font-semibold">LIVE</span>
          </div>

          {/* FPS badge */}
          {fps > 0 && (
            <div className="absolute top-3 right-10 bg-black/60 backdrop-blur-sm rounded-full px-3 py-1">
              <span className="text-xs font-mono text-cyan-400">{fps.toFixed(1)} fps</span>
            </div>
          )}

          {/* Fullscreen */}
          <button
            onClick={handleFullscreen}
            className="absolute top-2.5 right-2.5 p-1.5 rounded-lg bg-black/50 hover:bg-black/70 text-[var(--text-muted)] hover:text-white transition-colors"
            title="Fullscreen"
          >
            <Maximize2 size={14} />
          </button>

          {/* Corner brackets */}
          <div className="absolute top-0 left-0 w-5 h-5 border-t-2 border-l-2 border-cyan-500/50" />
          <div className="absolute top-0 right-0 w-5 h-5 border-t-2 border-r-2 border-cyan-500/50" />
          <div className="absolute bottom-0 left-0 w-5 h-5 border-b-2 border-l-2 border-cyan-500/50" />
          <div className="absolute bottom-0 right-0 w-5 h-5 border-b-2 border-r-2 border-cyan-500/50" />
        </>
      )}
    </div>
  );
}
