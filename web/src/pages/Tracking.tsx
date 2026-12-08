import { useMemo, useState, type FormEvent } from "react";
import { api, num, pct, useApi, type Symbols } from "../api";
import { Chart, Meter, Note } from "../ui";

interface TrackingData {
  days: number;
  gate: number;
  evaluation: {
    horizon: string;
    action: string;
    signals: number;
    hit_rate?: number | null;
    avg_return?: number | null;
    after_costs?: number | null;
    benchmark?: number | null;
    excess?: number | null;
  }[];
  hit_curve: { time: string; short?: number | null; long?: number | null }[];
}
interface Trade {
  id: number;
  date: string;
  symbol: string;
  action: string;
  shares: number;
  price: number;
  signal_id: number | null;
  note: string | null;
}

export function Tracking() {
  const { data, error } = useApi<TrackingData>("/api/tracking");
  const trades = useApi<{ trades: Trade[] }>("/api/trades");
  const symbols = useApi<Symbols>("/api/symbols");
  const [msg, setMsg] = useState<{ error: boolean; text: string } | null>(null);

  const lines = useMemo(
    () =>
      data
        ? [
            { name: "Short", color: "#1d5fd1", data: data.hit_curve.map((p) => ({ time: p.time, value: p.short ?? null })) },
            { name: "Long", color: "#e69f00", data: data.hit_curve.map((p) => ({ time: p.time, value: p.long ?? null })) },
          ]
        : [],
    [data],
  );

  const save = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const form = e.currentTarget;
    const f = new FormData(form);
    try {
      await api("/api/trades", "POST", {
        symbol: f.get("symbol"),
        date: f.get("date"),
        action: f.get("action"),
        shares: Number(f.get("shares")),
        price: Number(f.get("price")),
        note: f.get("note") || null,
      });
      setMsg({ error: false, text: `Saved ${f.get("action")} ${f.get("shares")} ${f.get("symbol")}.` });
      form.reset();
      trades.reload();
    } catch (err) {
      setMsg({ error: true, text: (err as Error).message });
    }
  };

  return (
    <>
      <h2 className="text-xl font-semibold">Paper tracking</h2>
      {(error || trades.error) && <Note error>{error || trades.error}</Note>}
      {data && (
        <>
          <section className="card">
            <Meter value={data.days} max={data.gate} label={`Trading days logged: ${data.days} of ${data.gate}`} />
          </section>
          <section className="card overflow-x-auto">
            <h3 className="mb-2 text-sm font-semibold text-muted">Hit rate and returns against the benchmark (after costs)</h3>
            <table className="tbl">
              <thead>
                <tr>
                  <th>Horizon</th>
                  <th>Signal</th>
                  <th className="num">Signals</th>
                  <th className="num">Hit rate</th>
                  <th className="num">Avg return</th>
                  <th className="num">After costs</th>
                  <th className="num">Benchmark</th>
                  <th className="num">Excess</th>
                </tr>
              </thead>
              <tbody>
                {data.evaluation.map((r) => (
                  <tr key={r.horizon + r.action}>
                    <td>{r.horizon}</td>
                    <td>{r.action}</td>
                    <td className="num">{r.signals}</td>
                    <td className="num">{pct(r.hit_rate)}</td>
                    <td className="num">{pct(r.avg_return, 2)}</td>
                    <td className="num">{pct(r.after_costs, 2)}</td>
                    <td className="num">{pct(r.benchmark, 2)}</td>
                    <td className="num">{pct(r.excess, 2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
          <section className="card">
            <h3 className="mb-2 text-sm font-semibold text-muted">Cumulative hit rate (0 to 1)</h3>
            {data.hit_curve.length ? (
              <Chart lines={lines} height={260} label="Cumulative hit rate over time for short and long signals" />
            ) : (
              <p className="text-sm text-muted">No realised returns yet (short needs 5 trading days, long 20).</p>
            )}
          </section>
        </>
      )}

      <section className="card">
        <h3 className="mb-1 text-sm font-semibold text-muted">Record my trade</h3>
        <p className="mb-3 text-xs text-muted">A note of a trade you made at your broker. This app never sends orders.</p>
        <form onSubmit={save} className="flex flex-wrap items-end gap-3 text-sm">
          <label>
            Stock
            <select name="symbol" className="field mt-1 block" required>
              {symbols.data?.watchlist.map((s) => <option key={s}>{s}</option>)}
            </select>
          </label>
          <label>
            Date
            <input name="date" type="date" className="field mt-1 block" required defaultValue={new Date().toLocaleDateString("en-CA")} />
          </label>
          <label>
            Action
            <select name="action" className="field mt-1 block">
              <option>BUY</option>
              <option>SELL</option>
            </select>
          </label>
          <label>
            Shares
            <input name="shares" type="number" min={1} step={1} className="field mt-1 block w-28" required />
          </label>
          <label>
            Price (Rs)
            <input name="price" type="number" min={0.01} step={0.01} className="field mt-1 block w-28" required />
          </label>
          <label className="grow">
            Note
            <input name="note" maxLength={200} className="field mt-1 block w-full" />
          </label>
          <button type="submit" className="btn btn-primary">
            Save trade
          </button>
        </form>
        {msg && (
          <p role={msg.error ? "alert" : "status"} className={`mt-2 text-sm ${msg.error ? "text-sell" : "text-buy"}`}>
            {msg.text}
          </p>
        )}
      </section>

      {!!trades.data?.trades.length && (
        <section className="card overflow-x-auto">
          <table className="tbl">
            <thead>
              <tr>
                <th>Date</th>
                <th>Stock</th>
                <th>Action</th>
                <th className="num">Shares</th>
                <th className="num">Price</th>
                <th>Note</th>
              </tr>
            </thead>
            <tbody>
              {trades.data.trades.map((t) => (
                <tr key={t.id}>
                  <td>{t.date}</td>
                  <td>{t.symbol}</td>
                  <td>{t.action}</td>
                  <td className="num">{num(t.shares, 0)}</td>
                  <td className="num">{num(t.price)}</td>
                  <td>{t.note}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
    </>
  );
}
