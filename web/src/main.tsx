import { StrictMode, useState } from "react";
import { createRoot } from "react-dom/client";
import "./index.css";
import { Backtest } from "./pages/Backtest";
import { Settings } from "./pages/Settings";
import { StockPage } from "./pages/Stock";
import { Today } from "./pages/Today";
import { Tracking } from "./pages/Tracking";

const PAGES = ["Today", "Stock", "Backtest", "Paper tracking", "Settings"] as const;
type Page = (typeof PAGES)[number];

function App() {
  const [page, setPage] = useState<Page>("Today");
  const [symbol, setSymbol] = useState("");
  const open = (s: string) => {
    setSymbol(s);
    setPage("Stock");
  };
  return (
    <div className="mx-auto flex min-h-screen max-w-6xl flex-col gap-4 p-4">
      <header className="flex flex-wrap items-center gap-4">
        <h1 className="text-lg font-bold">IndusSignal</h1>
        <nav aria-label="Pages" className="flex flex-wrap gap-1">
          {PAGES.map((p) => (
            <button
              key={p}
              type="button"
              aria-current={p === page ? "page" : undefined}
              onClick={() => setPage(p)}
              className={`btn ${p === page ? "btn-primary" : "border-transparent bg-transparent"}`}
            >
              {p}
            </button>
          ))}
        </nav>
      </header>
      <main className="flex flex-1 flex-col gap-4">
        {page === "Today" && <Today open={open} />}
        {page === "Stock" && <StockPage symbol={symbol} setSymbol={setSymbol} />}
        {page === "Backtest" && <Backtest symbol={symbol} setSymbol={setSymbol} />}
        {page === "Paper tracking" && <Tracking />}
        {page === "Settings" && <Settings />}
      </main>
      <footer className="text-xs text-muted">
        Signals only, no orders are ever placed. Not financial advice. Runs on this computer only.
      </footer>
    </div>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
