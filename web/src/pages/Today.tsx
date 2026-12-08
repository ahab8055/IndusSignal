import { useState } from "react";
import { api, num, signed, useApi, type Signal } from "../api";
import { Badge, Note } from "../ui";

export function Today({ open }: { open: (symbol: string) => void }) {
  const { data, error, reload } = useApi<{ date: string | null; signals: Signal[] }>("/api/signals/today");
  const [busy, setBusy] = useState(false);
  const [runError, setRunError] = useState<string | null>(null);

  const run = async () => {
    setBusy(true);
    setRunError(null);
    try {
      await api("/api/analyze", "POST", {});
      reload();
    } catch (e) {
      setRunError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-xl font-semibold">Today{data?.date ? ` · signals for ${data.date}` : ""}</h2>
        <button type="button" className="btn btn-primary" onClick={run} disabled={busy}>
          {busy ? "Analyzing watchlist… (can take a few minutes)" : "Analyze watchlist now"}
        </button>
      </div>
      {error && <Note error>{error}</Note>}
      {runError && <Note error>Analysis failed: {runError}</Note>}
      {data && !data.signals.length && <Note>No signals yet. Press “Analyze watchlist now”.</Note>}
      {!!data?.signals.length && (
        <div className="card overflow-x-auto">
          <table className="tbl">
            <thead>
              <tr>
                <th>Stock</th>
                <th>Horizon</th>
                <th>Signal</th>
                <th>Confidence</th>
                <th className="num">Score</th>
                <th className="num">Price</th>
                <th className="num">Stop</th>
                <th className="num">Target</th>
                <th className="num">Shares</th>
                <th>Why</th>
              </tr>
            </thead>
            <tbody>
              {data.signals.map((s) => (
                <tr key={s.symbol + s.horizon}>
                  <td>
                    <button type="button" className="font-semibold text-accent underline" onClick={() => open(s.symbol)}>
                      {s.symbol}
                    </button>
                  </td>
                  <td>{s.horizon}</td>
                  <td>
                    <Badge action={s.action} />
                  </td>
                  <td>{s.confidence}</td>
                  <td className="num">{signed(s.score)}</td>
                  <td className="num">{num(s.price)}</td>
                  <td className="num">{num(s.stop)}</td>
                  <td className="num">{num(s.target)}</td>
                  <td className="num">{num(s.shares, 0)}</td>
                  <td className="text-muted">{s.reasons.join("; ")}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
