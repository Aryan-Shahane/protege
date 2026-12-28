import { useEffect, useState } from "react";
import { Route, Routes } from "react-router-dom";
import { api } from "./api.js";
import { ThemeToggle, Wordmark } from "./ui.jsx";

function Home() {
  const [health, setHealth] = useState(null);
  useEffect(() => {
    api("/health").then(setHealth).catch(() => setHealth({ ok: false }));
  }, []);
  return (
    <>
      <header className="nav">
        <Wordmark />
        <ThemeToggle />
      </header>
      <main className="page-narrow">
        <p className="mono">Scaffold</p>
        <h1 className="h-display">
          Learn it by <span className="acc">teaching</span> it.
        </h1>
        <p className="muted">
          API: {health === null ? "checking…" : health.ok ? `connected (AI: ${health.ai_provider})` : "not reachable"}
        </p>
      </main>
    </>
  );
}

export default function App() {
  return (
    <Routes>
      <Route path="*" element={<Home />} />
    </Routes>
  );
}
