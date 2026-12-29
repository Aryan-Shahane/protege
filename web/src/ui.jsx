// Small shared pieces used across screens.
import { useState } from "react";
import { getTheme, setTheme } from "./theme.js";

export function Mark({ size = 28 }) {
  return (
    <svg width={size} height={size * 0.64} viewBox="0 0 50 32" aria-hidden="true">
      <circle cx="16" cy="16" r="13" fill="none" stroke="var(--ink)" strokeWidth="3" />
      <circle cx="34" cy="16" r="13" fill="none" stroke="currentColor" strokeWidth="3" />
    </svg>
  );
}

export function Wordmark() {
  return (
    <a className="wordmark" href="/" aria-label="protégé home">
      <Mark />
      <span>protégé</span>
    </a>
  );
}

export function ThemeToggle() {
  const [theme, set] = useState(getTheme());
  const next = theme === "dark" ? "light" : "dark";
  return (
    <button
      className="theme-toggle mono"
      onClick={() => {
        setTheme(next);
        set(next);
      }}
      aria-label={`Switch to ${next} theme`}
    >
      <svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true">
        <circle cx="6" cy="6" r="5" fill="none" stroke="currentColor" strokeWidth="1.5" />
        <path d="M6 1a5 5 0 0 1 0 10z" fill="currentColor" />
      </svg>
      <span className="tt-label">{next === "light" ? "Light" : "Dark"}</span>
    </button>
  );
}

export function HeadBar({ title, meta, children }) {
  return (
    <div className="headbar">
      <div className="row" style={{ alignItems: "baseline", gap: 0 }}>
        <h1 className="h1">{title}</h1>
        {meta && <span className="mono meta">{meta}</span>}
      </div>
      {children && <div className="row">{children}</div>}
    </div>
  );
}

export function Loading() {
  return (
    <div className="center-screen">
      <span className="mono">Loading…</span>
    </div>
  );
}

const DIM_ORDER = ["C", "A", "R", "T"];

// The four dimension marks, C A R T, as small squares.
export function Dims({ marks, size }) {
  return (
    <span className="dims" aria-label={DIM_ORDER.map((d) => `${d}: ${(marks?.[d] || "not_yet").replace("_", " ")}`).join(", ")}>
      {DIM_ORDER.map((d) => (
        <span key={d} className={`dim ${marks?.[d] || "not_yet"} ${size === "lg" ? "lg" : ""}`}>{d}</span>
      ))}
    </span>
  );
}

// Whole days from today until an ISO date (yyyy-mm-dd), or null.
export function daysUntil(iso) {
  if (!iso) return null;
  const [y, m, d] = iso.split("-").map(Number);
  const today = new Date();
  const start = new Date(today.getFullYear(), today.getMonth(), today.getDate());
  return Math.round((new Date(y, m - 1, d) - start) / 86400000);
}

// Practice links for a concept from a starter course. Opens the site in a new tab.
export function PracticeLinks({ links }) {
  if (!links?.length) return null;
  return (
    <div className="practice-links">
      <p className="mono" style={{ marginTop: 0 }}>Practice it</p>
      <ul>
        {links.map((l) => (
          <li key={l.url}>
            <a href={l.url} target="_blank" rel="noopener noreferrer">{l.title}</a> <span className="faint small">{l.site} ↗</span>
          </li>
        ))}
      </ul>
      <p className="faint small" style={{ marginBottom: 0 }}>Teach the pattern here first, then solve one there.</p>
    </div>
  );
}
