"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { api, Alert, Metrics } from "../lib/api";

const METRICS_INTERVAL =
  parseInt(process.env.NEXT_PUBLIC_METRICS_INTERVAL_MS || "1500");
const ALERTS_INTERVAL =
  parseInt(process.env.NEXT_PUBLIC_ALERTS_INTERVAL_MS || "3000");

export interface SentinelState {
  metrics: Metrics | null;
  alerts: Alert[];
  connected: boolean;
  modelLoaded: boolean;
  loading: boolean;
  error: string | null;
}

export function useVision() {
  const [state, setState] = useState<SentinelState>({
    metrics: null,
    alerts: [],
    connected: false,
    modelLoaded: false,
    loading: true,
    error: null,
  });

  const metricsTimer = useRef<ReturnType<typeof setInterval> | null>(null);
  const alertsTimer  = useRef<ReturnType<typeof setInterval> | null>(null);

  const fetchHealth = useCallback(async () => {
    try {
      const h = await api.health();
      setState(s => ({
        ...s,
        connected: h.status === "ok",
        modelLoaded: h.model_loaded,
        loading: false,
        error: null,
      }));
    } catch {
      setState(s => ({ ...s, connected: false, loading: false, error: "Backend unreachable" }));
    }
  }, []);

  const fetchMetrics = useCallback(async () => {
    try {
      const m = await api.metrics();
      setState(s => ({ ...s, metrics: m, error: m.error ?? null }));
    } catch {}
  }, []);

  const fetchAlerts = useCallback(async () => {
    try {
      const { alerts } = await api.alerts(60);
      setState(s => ({ ...s, alerts }));
    } catch {}
  }, []);

  useEffect(() => {
    fetchHealth();
    fetchMetrics();
    fetchAlerts();

    metricsTimer.current = setInterval(fetchMetrics, METRICS_INTERVAL);
    alertsTimer.current  = setInterval(fetchAlerts,  ALERTS_INTERVAL);
    const healthTimer    = setInterval(fetchHealth, 10_000);

    return () => {
      clearInterval(metricsTimer.current!);
      clearInterval(alertsTimer.current!);
      clearInterval(healthTimer);
    };
  }, [fetchHealth, fetchMetrics, fetchAlerts]);

  return state;
}
