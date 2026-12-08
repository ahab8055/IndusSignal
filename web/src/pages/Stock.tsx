import { useMemo, useState } from "react";
import { api, num, pct, signed, useApi, type Horizon, type Stock, type Symbols } from "../api";
import { Badge, Chart, Note } from "../ui";

interface Props {
  symbol: string;
  setSymbol: (s: string) => void;
}

/** Text box over every PSX symbol (native datalist search); calls onPick only for a known symbol. */
export function SymbolPicker({ symbol, setSymbol, symbols }: Props & { symbols: Symbols | null }) {
  const [text, setText] = useState(symbol);
  const known = useMemo(() => new Set(symbols?.symbols.map((s) => s.symbol)), [symbols]);
  const change = (raw: string) => {
    const v = raw.toUpperCase().trim();
    setText(v);
    if (known.has(v)) setSymbol(v);
  };
  return (
    <label className="text-sm font-medium">
      Stock{" "}
      <input
        className="field ml-1 w-36 uppercase placeholder:normal-case"
        list="psx-symbols"
        value={text}
        onChange={(e) => change(e.target.value)}
        placeholder="Search symbol"
        autoComplete="off"
        spellCheck={false}
      />
      <datalist id="psx-symbols">
        {symbols?.symbols.map((s) => <option key={s.symbol} value={s.symbol} />)}
      </datalist>
    </label>
  );
}

export function StockPage({ symbol, setSymbol }: Props) {
  const symbols = useApi<Symbols>("/api/symbols");
  const sym = symbol || symbols.data?.watchlist[0] || "";
  const [horizon, setHorizon] = useState<Horizon>("short");
  const { data, error, reload } = useApi<Stock>(sym ? `/api/stocks/${sym}?horizon=${horizon}` : null);
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  const act = async (fn: () => Promise<unknown>) => {
    setBusy(true);
    setActionError(null);
    try {
      await fn();
      reload();
      symbols.reload();
    } catch (e) {
      setActionError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  const analyze = () => act(() => api("/api/analyze", "POST", { symbols: [sym] }));
  const toggleWatch = () => {
    const list = symbols.data?.watchlist ?? [];
    const next = list.includes(sym) ? list.filter((s) => s !== sym) : [...list, sym];
    return act(() => api("/api/watchlist", "PUT", { symbols: next }));
  };

  const sig = data?.symbol === sym ? data.signal : null;
  const shown = data?.symbol === sym ? data : null;
  const levels = useMemo(
    () =>
      sig?.action === "BUY" && sig.stop != null && sig.target != null
        ? [
            { price: sig.stop, title: "stop", color: "#c4302b" },
            { price: sig.target, title: "target", color: "#0a7d4b" },
          ]
        : [],
    [sig],
  );
  const lines = useMemo(
    () =>
      shown
        ? [
            { name: "SMA50", color: "#e69f00", data: shown.candles.map((c) => ({ time: c.time, value: c.sma50 })) },
            { name: "SMA200", color: "#7b61ff", data: shown.candles.map((c) => ({ time: c.time, value: c.sma200 })) },
          ]
        : [],
    [shown],
  );
  const markers = useMemo(() => shown?.markers.map((m) => ({ time: m.date!, action: m.action })) ?? [], [shown]);
  const inWatch = symbols.data?.watchlist.includes(sym);

  return (
    <>
      <div className="flex flex-wrap items-center gap-3">
        <SymbolPicker key={sym} symbol={sym} setSymbol={setSymbol} symbols={symbols.data} />
        <fieldset className="flex gap-1">
          <legend className="sr-only">Horizon</legend>
          {(["short", "long"] as const).map((h) => (
            <button
              key={h}
              type="button"
              aria-pressed={h === horizon}
              className={`btn ${h === horizon ? "btn-primary" : ""}`}
              onClick={() => setHorizon(h)}
            >
              {h === "short" ? "Short term" : "Long term"}
            </button>
          ))}
        </fieldset>
        <button type="button" className="btn btn-primary" onClick={analyze} disabled={busy || !sym}>
          {busy ? "Working… (up to a minute)" : `Analyze ${sym} now`}
        </button>
        <button
          type="button"
          className="btn"
          onClick={toggleWatch}
          disabled={busy || !sym || (inWatch && symbols.data?.watchlist.length === 1)}
        >
          {inWatch ? "Remove from watchlist" : "Add to watchlist"}
        </button>
      </div>
      {(error || symbols.error) && <Note error>{error || symbols.error}</Note>}
      {actionError && <Note error>{actionError}</Note>}
      {shown && !shown.candles.length && (
        <Note>
          No data for {sym} yet. Press “Analyze {sym} now” to download prices and compute its signal.
        </Note>
      )}

      {shown && !!shown.candles.length && (
        <>
          <div className="grid gap-4 md:grid-cols-3">
            <section className="card" aria-labelledby="h-signal">
              <h3 id="h-signal" className="mb-2 text-sm font-semibold text-muted">
                Signal{sig?.date ? ` · ${sig.date}` : ""}
              </h3>
              {sig ? (
                <>
                  <p className="flex items-center gap-2 text-lg font-semibold">
                    <Badge action={sig.action} /> {sig.confidence} confidence
                  </p>
                  <dl className="mt-2 grid grid-cols-2 gap-x-3 gap-y-1 text-sm">
                    <dt className="text-muted">Score</dt>
                    <dd className="num">{signed(sig.score)}</dd>
                    <dt className="text-muted">Price</dt>
                    <dd className="num">{num(sig.price)}</dd>
                    <dt className="text-muted">Stop</dt>
                    <dd className="num">{num(sig.stop)}</dd>
                    <dt className="text-muted">Target</dt>
                    <dd className="num">{num(sig.target)}</dd>
                    <dt className="text-muted">Shares</dt>
                    <dd className="num">{num(sig.shares, 0)}</dd>
                  </dl>
                  <ul className="mt-2 list-disc pl-4 text-xs text-muted">
                    {sig.reasons.map((r) => <li key={r}>{r}</li>)}
                  </ul>
                </>
              ) : (
                <p className="text-sm text-muted">No signal stored. Press Analyze.</p>
              )}
            </section>

            <section className="card" aria-labelledby="h-pressure">
              <h3 id="h-pressure" className="mb-2 text-sm font-semibold text-muted">
                Buy vs sell pressure
              </h3>
              {shown.pressure && (
                <>
                  <PressureBar label={`Last ${shown.pressure.days} trading days`} buy={shown.pressure.buy_pct} />
                  <PressureBar label="Latest day" buy={shown.pressure.last.buy_pct} />
                  <p className="mt-2 text-xs text-muted">
                    Estimate from daily price and volume: a close near the day’s high counts as buying, near the low as
                    selling. Not a count of real buyers and sellers.
                  </p>
                </>
              )}
            </section>

            <section className="card" aria-labelledby="h-plan">
              <h3 id="h-plan" className="mb-2 text-sm font-semibold text-muted">
                When to sell, when to buy
              </h3>
              {shown.plan ? (
                <div className="text-sm">
                  <h4 className="font-semibold text-sell">Sell when</h4>
                  <ul className="mb-2 list-disc pl-4">{shown.plan.sell_when.map((s) => <li key={s}>{s}</li>)}</ul>
                  <h4 className="font-semibold text-buy">Buy{shown.plan.action === "BUY" ? " again" : ""} when</h4>
                  <ul className="list-disc pl-4">{shown.plan.buy_when.map((s) => <li key={s}>{s}</li>)}</ul>
                  {shown.plan.typical && (
                    <p className="mt-2 text-xs text-muted">
                      Past trades of this strategy on {sym}: {shown.plan.typical.trades}, typically held{" "}
                      {num(shown.plan.typical.median_days, 0)} calendar days. Ended by:{" "}
                      {Object.entries(shown.plan.typical.exits)
                        .map(([k, v]) => `${k} ${pct(v, 0)}`)
                        .join(", ")}
                      . Conditions, not date predictions.
                    </p>
                  )}
                </div>
              ) : (
                <p className="text-sm text-muted">Needs a signal first. Press Analyze.</p>
              )}
            </section>
          </div>

          <section className="card">
            <Chart
              candles={shown.candles}
              lines={lines}
              markers={markers}
              levels={levels}
              label={`${sym} daily candlesticks with SMA50, SMA200 and buy/sell signal markers`}
            />
          </section>

          <section className="card overflow-x-auto" aria-labelledby="h-news">
            <h3 id="h-news" className="mb-2 text-sm font-semibold text-muted">
              Recent headlines
            </h3>
            {shown.headlines.length ? (
              <table className="tbl">
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Headline</th>
                    <th className="num">Score</th>
                  </tr>
                </thead>
                <tbody>
                  {shown.headlines.map((h) => (
                    <tr key={h.link}>
                      <td className="whitespace-nowrap">{h.published_at?.slice(0, 10)}</td>
                      <td>
                        {/^https?:\/\//.test(h.link) ? (
                          <a className="text-accent underline" href={h.link} target="_blank" rel="noreferrer noopener">
                            {h.title}
                          </a>
                        ) : (
                          h.title
                        )}
                      </td>
                      <td className="num">{signed(h.score)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <p className="text-sm text-muted">No headlines stored for this stock.</p>
            )}
          </section>
        </>
      )}
    </>
  );
}

function PressureBar({ label, buy }: { label: string; buy: number }) {
  return (
    <div className="mb-2 text-sm">
      <div className="flex justify-between">
        <span>{label}</span>
        <span className="tabular-nums">
          <span className="text-buy">{pct(buy, 0)} buy</span> · <span className="text-sell">{pct(1 - buy, 0)} sell</span>
        </span>
      </div>
      <div
        className="mt-1 flex h-3 overflow-hidden rounded-full bg-sell"
        role="img"
        aria-label={`${label}: ${pct(buy, 0)} buying, ${pct(1 - buy, 0)} selling`}
      >
        <div className="bg-buy" style={{ width: `${100 * buy}%` }} />
      </div>
    </div>
  );
}
