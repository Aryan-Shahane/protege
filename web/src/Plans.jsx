// S14 · Plans and upgrade. Pricing is still being tested, so prices are placeholders.
import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { api } from "./api.js";
import { useSession } from "./session.jsx";
import { Loading, ThemeToggle, Wordmark } from "./ui.jsx";

const FREE = ["1 course", "teaching sessions each week", "Concept map", "Feedback with evidence and confidence", "Challenge any result"];
const PAID = ["Unlimited courses and sessions", "Exam plan, day by day", "Retention rechecks", "Larger uploads, priority speed"];

const FAQ = [
  ["What does “per exam” mean?", "One payment that lasts until the exam date you set. Students think in exam cycles, so you only pay when it counts."],
  ["Do retries cost a session?", "A retry is a new session, so on the free plan it counts. Retrying never lowers anything: the latest evidence counts, not the average."],
  ["Can I cancel?", "Yes, anytime from Settings. Your map, sessions and feedback stay."],
];

export function PlanBadge() {
  const [p, setP] = useState(null);
  useEffect(() => {
    api("/plans/me").then(setP).catch(() => setP(null));
  }, []);
  if (!p || p.paid) return null;
  return (
    <Link to="/plans" className="pill mono plan-badge">
      {p.sessions_left} left · <span className="acc-mono">Upgrade</span>
    </Link>
  );
}

// Shown where a free-plan limit stops an action.
export function LimitNotice({ message }) {
  return (
    <div className="notice row" style={{ justifyContent: "space-between" }}>
      <span>{message}</span>
      <Link className="btn btn-primary" to="/plans">Upgrade</Link>
    </div>
  );
}

export default function Plans() {
  const { refreshUser } = useSession();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [p, setP] = useState(null);
  const [busy, setBusy] = useState("");

  useEffect(() => {
    api("/plans/me").then(setP);
  }, []);

  async function choose(option) {
    setBusy(option);
    const r = await api("/plans/checkout", { method: "POST", body: { option } });
    setP(r);
    await refreshUser();
    setBusy("");
    if (params.get("back")) navigate(params.get("back"));
  }

  if (!p) return <Loading />;

  return (
    <>
      <header className="nav">
        <Wordmark />
        <div className="row">
          <button className="btn-link" onClick={() => navigate(-1)}>Back</button>
          <ThemeToggle />
        </div>
      </header>
      <main className="page" style={{ maxWidth: 1040 }}>
        <p className="mono">Plans</p>
        <h1 className="h-display" style={{ fontSize: 48 }}>
          Study for free. <span className="acc">Upgrade for exam week.</span>
        </h1>

        <div className="plan-cards">
          <section className="card">
            <p className="mono" style={{ marginTop: 0 }}>Free</p>
            <p className="h-display" style={{ fontSize: 40 }}>$0</p>
            <ul className="plan-list">
              {FREE.map((f, i) => (
                <li key={f}>{i === 1 ? `${p.sessions_limit ?? 5} ${f}` : f}</li>
              ))}
            </ul>
            {p.plan === "free" ? <span className="chip">Your plan</span> : null}
          </section>

          <section className="card-accent">
            <p className="mono" style={{ marginTop: 0 }}>Paid</p>
            <p className="h-display" style={{ fontSize: 40 }}>
              [PRICE]<span style={{ fontSize: 18, letterSpacing: 0 }}> / month or per exam</span>
            </p>
            <ul className="plan-list">
              {PAID.map((f) => (
                <li key={f}>{f}</li>
              ))}
            </ul>
            {p.paid && p.plan !== "free" ? (
              <span className="chip" style={{ borderColor: "currentColor", color: "inherit" }}>
                Your plan · {p.plan === "exam_pass" ? "Exam pass" : "Monthly"}
              </span>
            ) : (
              <div className="row" style={{ flexWrap: "wrap" }}>
                <button className="btn btn-dark" disabled={!!busy} onClick={() => choose("exam_pass")}>
                  {busy === "exam_pass" ? "Upgrading…" : "Get an exam pass"}
                </button>
                <button className="btn btn-ghost" style={{ borderColor: "currentColor", color: "inherit" }} disabled={!!busy} onClick={() => choose("monthly")}>
                  {busy === "monthly" ? "Upgrading…" : "Monthly"}
                </button>
              </div>
            )}
          </section>
        </div>

        {p.test_mode && (
          <p className="faint small">
            Test mode: upgrading switches your plan right away and nothing is charged. Real checkout will be a hosted payment page; protégé never stores card details.
          </p>
        )}

        <section style={{ marginTop: 40 }}>
          <p className="mono">Questions</p>
          {FAQ.map(([q, a]) => (
            <div key={q} className="faq-row">
              <p className="h2" style={{ margin: 0, fontSize: 19 }}>{q}</p>
              <p className="muted" style={{ margin: 0 }}>{a}</p>
            </div>
          ))}
        </section>
      </main>
    </>
  );
}
