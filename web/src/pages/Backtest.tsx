import { useMemo } from "react";
import { num, pct, useApi, type Symbols } from "../api";
import { Chart, Note } from "../ui";
import { SymbolPicker } from "./Stock";

interface Curve {
  total_return: number;
  cagr: number;
  max_drawdown: number;
}
interface Result {
  symbol: string;
  enough: boolean;
  stats?: Curve & { trades: number; win_rate: number; total_costs: number; start: string; end: string };
  buy_and_hold?: Curve;
  equity?: { time: string; strategy: number; buy_and_hold: number }[];
  saved_runs: { run_at: string; costs_version: string; stats: { strategy: Curve & { trades: number } } }[];
}

export function Backtest({ symbol, setSymbol }: { symbol: string; setSymbol: (s: string) => void }) {
  const symbols = useApi<Symbols>("/api/symbols");
  const sym = symbol || symbols.data?.watchlist[0] || "";
  const { data, error } = useApi<Result>(sym ? `/api/backtest/${sym}` : null);
  const res = data?.symbol === sym ? data : null;
  const lines = useMemo(
    () =>
      res?.equity
        ? [
            { name: "Strategy", color: "#1d5fd1", data: res.equity.map((e) => ({ time: e.time, value: e.strategy })) },
            { name: "Buy and hold", color: "#e69f00", data: res.equity.map((e) => ({ time: e.time, value: e.buy_and_hold })) },
          ]
        : [],
    [res],
  );
  const s = res?.stats;
  const bh = res?.buy_and_hold;
  return (
    <>
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="text-xl font-semibold">Backtest</h2>
        <SymbolPicker key={sym} symbol={sym} setSymbol={setSymbol} symbols={symbols.data} />
      </div>
      {error && <Note error>{error}</Note>}
      {res && !res.enough && <Note>Not enough prices for {sym} yet. Analyze it on the Stock page first.</Note>}
      {s && bh && (
        <>
          <p className="text-sm text-muted">
            Short-term technical strategy, {s.start} → {s.end}, after trading costs, before tax. Past results do not
            promise future results.
          </p>
          <section className="card">
            <Chart lines={lines} height={340} label={`${sym} account value: strategy against buy and hold`} />
          </section>
          <section className="card overflow-x-auto">
            <table className="tbl">
              <thead>
                <tr>
                  <th />
                  <th className="num">Strategy</th>
                  <th className="num">Buy and hold</th>
                </tr>
              </thead>
              <tbody>
                {(["total_return", "cagr", "max_drawdown"] as const).map((k) => (
                  <tr key={k}>
                    <th scope="row">{{ total_return: "Total return", cagr: "Yearly return", max_drawdown: "Worst drop" }[k]}</th>
                    <td className="num">{pct(s[k], 2)}</td>
                    <td className="num">{pct(bh[k], 2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="mt-3 text-sm">
              {s.trades} trades · win rate {pct(s.win_rate)} · costs paid Rs {num(s.total_costs, 0)}
            </p>
          </section>
        </>
      )}
      {!!res?.saved_runs.length && (
        <section className="card overflow-x-auto">
          <h3 className="mb-2 text-sm font-semibold text-muted">Saved runs (main.py backtest)</h3>
          <table className="tbl">
            <thead>
              <tr>
                <th>Run at</th>
                <th className="num">Total return</th>
                <th className="num">Trades</th>
                <th>Costs version</th>
              </tr>
            </thead>
            <tbody>
              {res.saved_runs.map((r) => (
                <tr key={r.run_at}>
                  <td>{r.run_at}</td>
                  <td className="num">{pct(r.stats.strategy.total_return, 2)}</td>
                  <td className="num">{r.stats.strategy.trades}</td>
                  <td>{r.costs_version}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
    </>
  );
}
