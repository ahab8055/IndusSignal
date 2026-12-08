import { useCallback, useEffect, useState } from "react";

export type Action = "BUY" | "HOLD" | "SELL";
export type Horizon = "short" | "long";

export interface Signal {
  date?: string;
  symbol: string;
  horizon: Horizon;
  action: Action;
  confidence: string;
  score: number | null;
  price: number | null;
  stop: number | null;
  target: number | null;
  shares: number | null;
  reasons: string[];
  factor_scores: Record<string, number | null>;
}

export interface Candle {
  time: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  sma50: number | null;
  sma200: number | null;
}

interface PressurePart {
  buy_pct: number;
  sell_pct: number;
  buy_volume: number;
  sell_volume: number;
}
export interface Pressure extends PressurePart {
  days: number;
  last: PressurePart;
}

export interface Plan {
  action: Action;
  score: number;
  sell_when: string[];
  buy_when: string[];
  typical: { trades: number; median_days: number; exits: Record<string, number> } | null;
}

export interface Stock {
  symbol: string;
  horizon: Horizon;
  in_watchlist: boolean;
  candles: Candle[];
  markers: Signal[];
  signal: Signal | null;
  pressure: Pressure | null;
  plan: Plan | null;
  headlines: { published_at: string; source: string | null; title: string; score: number | null; link: string }[];
}

export interface Symbols {
  symbols: { symbol: string }[];
  watchlist: string[];
}

/** JSON request to the local API; throws Error with the server's message. */
export async function api<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const r = await fetch(path, {
    method,
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!r.ok) {
    const d = (await r.json().catch(() => null))?.detail;
    const msg = Array.isArray(d) ? d.map((e) => e.msg).join("; ") : d;
    throw new Error(msg || `Request failed (${r.status})`);
  }
  return r.json();
}

export function useApi<T>(path: string | null) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tick, setTick] = useState(0);
  useEffect(() => {
    if (!path) return;
    let live = true; // ignore a slow reply for a path the user already left
    setError(null);
    api<T>(path)
      .then((d) => live && setData(d))
      .catch((e: Error) => live && setError(e.message));
    return () => {
      live = false;
    };
  }, [path, tick]);
  const reload = useCallback(() => setTick((t) => t + 1), []);
  return { data, error, reload };
}

export const num = (x: number | null | undefined, digits = 2) =>
  x == null ? "–" : x.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits });
export const pct = (x: number | null | undefined, digits = 1) =>
  x == null ? "–" : `${(100 * x).toFixed(digits)}%`;
export const signed = (x: number | null | undefined) =>
  x == null ? "–" : `${x >= 0 ? "+" : ""}${x.toFixed(2)}`;
