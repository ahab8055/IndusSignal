import {
  CandlestickSeries,
  createChart,
  createSeriesMarkers,
  LineSeries,
  LineStyle,
  type SeriesMarker,
  type Time,
} from "lightweight-charts";
import { useEffect, useRef, type ReactNode } from "react";
import type { Action, Candle } from "./api";

export function Badge({ action }: { action: Action }) {
  const tone =
    action === "BUY" ? "bg-buy/15 text-buy" : action === "SELL" ? "bg-sell/15 text-sell" : "bg-line text-muted";
  return <span className={`rounded-md px-2 py-0.5 text-xs font-bold ${tone}`}>{action}</span>;
}

export function Note({ error, children }: { error?: boolean; children: ReactNode }) {
  return (
    <p role={error ? "alert" : "status"} className={`card text-sm ${error ? "border-sell text-sell" : "text-muted"}`}>
      {children}
    </p>
  );
}

export function Meter({ value, max, label }: { value: number; max: number; label: string }) {
  return (
    <label className="block text-sm">
      <span className="mb-1 block font-medium">{label}</span>
      <progress className="h-2 w-full accent-accent" value={Math.min(value, max)} max={max || 1} />
    </label>
  );
}

export interface ChartLine {
  name: string;
  color: string;
  data: { time: string; value: number | null }[];
}
interface ChartProps {
  candles?: Candle[];
  lines?: ChartLine[];
  markers?: { time: string; action: Action }[];
  levels?: { price: number; title: string; color: string }[];
  height?: number;
  label: string;
}

/** TradingView lightweight-charts wrapper: candles and/or lines, signal markers, price levels. */
export function Chart({ candles, lines = [], markers = [], levels = [], height = 420, label }: ChartProps) {
  const el = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!el.current) return;
    const css = getComputedStyle(document.documentElement);
    const v = (name: string) => css.getPropertyValue(name).trim();
    const chart = createChart(el.current, {
      autoSize: true,
      layout: { background: { color: "transparent" }, textColor: v("--muted") },
      grid: { vertLines: { color: v("--line") }, horzLines: { color: v("--line") } },
      rightPriceScale: { borderColor: v("--line") },
      timeScale: { borderColor: v("--line") },
    });
    if (candles?.length) {
      const s = chart.addSeries(CandlestickSeries, {
        upColor: v("--buy"), downColor: v("--sell"), wickUpColor: v("--buy"), wickDownColor: v("--sell"),
        borderVisible: false,
      });
      s.setData(candles);
      const first = candles[0].time;
      createSeriesMarkers(
        s,
        markers
          .filter((m) => m.time >= first)
          .map((m): SeriesMarker<Time> => ({
            time: m.time,
            position: m.action === "BUY" ? "belowBar" : "aboveBar",
            shape: m.action === "BUY" ? "arrowUp" : "arrowDown",
            color: m.action === "BUY" ? v("--buy") : v("--sell"),
            text: m.action,
          })),
      );
      for (const l of levels)
        s.createPriceLine({ price: l.price, title: l.title, color: l.color, lineStyle: LineStyle.Dashed, lineWidth: 1 });
    }
    for (const l of lines) {
      const s = chart.addSeries(LineSeries, { color: l.color, lineWidth: 2, title: l.name, priceLineVisible: false });
      s.setData(l.data.filter((d): d is { time: string; value: number } => d.value != null));
    }
    chart.timeScale().fitContent();
    return () => chart.remove();
  }, [candles, lines, markers, levels]);
  return <div ref={el} role="img" aria-label={label} style={{ height }} />;
}
