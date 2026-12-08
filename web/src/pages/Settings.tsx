import { useState } from "react";
import { api, useApi, type Symbols } from "../api";
import { Meter, Note } from "../ui";

interface SettingsData {
  news_llm: string;
  options: string[];
  keys: Record<string, boolean>;
  spend_usd: number;
  cap_usd: number;
  watchlist: string[];
}

export function Settings() {
  const { data, error, reload } = useApi<SettingsData>("/api/settings");
  const symbols = useApi<Symbols>("/api/symbols");
  const [pick, setPick] = useState<string | null>(null);
  const [add, setAdd] = useState("");
  const [msg, setMsg] = useState<{ error: boolean; text: string } | null>(null);

  const save = async (fn: () => Promise<unknown>, done: string) => {
    try {
      await fn();
      setMsg({ error: false, text: done });
      reload();
    } catch (e) {
      setMsg({ error: true, text: (e as Error).message });
    }
  };
  const setWatchlist = (list: string[]) =>
    save(() => api("/api/watchlist", "PUT", { symbols: list }), "Watchlist saved. The next daily run uses it.");

  if (error) return <Note error>{error}</Note>;
  if (!data) return null;
  const choice = pick ?? data.news_llm;
  const addSym = add.toUpperCase().trim();
  const canAdd = !!symbols.data?.symbols.some((s) => s.symbol === addSym) && !data.watchlist.includes(addSym);

  return (
    <>
      <h2 className="text-xl font-semibold">Settings</h2>
      {msg && <Note error={msg.error}>{msg.text}</Note>}

      <section className="card">
        <h3 className="mb-2 text-sm font-semibold text-muted">Watchlist (analysed every trading day)</h3>
        <ul className="mb-3 flex flex-wrap gap-2">
          {data.watchlist.map((s) => (
            <li key={s} className="flex items-center gap-1 rounded-lg border border-line px-2 py-1 text-sm">
              {s}
              <button
                type="button"
                aria-label={`Remove ${s} from watchlist`}
                className="px-1 text-muted hover:text-sell disabled:opacity-40"
                disabled={data.watchlist.length === 1}
                onClick={() => setWatchlist(data.watchlist.filter((x) => x !== s))}
              >
                ×
              </button>
            </li>
          ))}
        </ul>
        <form
          className="flex items-end gap-2 text-sm"
          onSubmit={(e) => {
            e.preventDefault();
            setAdd("");
            void setWatchlist([...data.watchlist, addSym]);
          }}
        >
          <label>
            Add stock
            <input
              className="field mt-1 block w-36 uppercase placeholder:normal-case"
              list="settings-symbols"
              value={add}
              onChange={(e) => setAdd(e.target.value)}
              placeholder="Search symbol"
              autoComplete="off"
            />
          </label>
          <datalist id="settings-symbols">
            {symbols.data?.symbols.map((s) => <option key={s.symbol} value={s.symbol} />)}
          </datalist>
          <button type="submit" className="btn" disabled={!canAdd}>
            Add
          </button>
        </form>
        <p className="mt-2 text-xs text-muted">
          Stocks added here get market-wide news only until their company keywords are added to config.yaml.
        </p>
      </section>

      <section className="card">
        <h3 className="mb-2 text-sm font-semibold text-muted">News scoring model</h3>
        <div className="flex flex-wrap items-end gap-2 text-sm">
          <label>
            Provider / model
            <select className="field mt-1 block" value={choice} onChange={(e) => setPick(e.target.value)}>
              {data.options.map((o) => <option key={o}>{o}</option>)}
            </select>
          </label>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => save(() => api("/api/settings/news-llm", "PUT", { choice }), `Saved ${choice}.`)}
          >
            Save
          </button>
        </div>
      </section>

      <section className="card">
        <h3 className="mb-2 text-sm font-semibold text-muted">API keys (.env)</h3>
        <table className="tbl max-w-sm">
          <tbody>
            {Object.entries(data.keys).map(([p, ok]) => (
              <tr key={p}>
                <th scope="row" className="normal-case">{p}</th>
                <td className={ok ? "text-buy" : "text-muted"}>{ok ? "set" : "not set"}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="mt-2 text-xs text-muted">Keys are read from .env only. This app never shows or accepts them.</p>
      </section>

      <section className="card">
        <Meter
          value={data.spend_usd}
          max={data.cap_usd}
          label={`LLM spend this month: $${data.spend_usd.toFixed(2)} of $${data.cap_usd.toFixed(2)}`}
        />
        <p className="mt-2 text-xs text-muted">Ollama is free and counts $0. At the cap, news falls back to keywords.</p>
      </section>
    </>
  );
}
