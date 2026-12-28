// S8 · Teaching session: explain the concept to Sam.
import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { api } from "./api.js";
import { LimitNotice } from "./Plans.jsx";
import { useCourse } from "./Shell.jsx";
import { HeadBar, Loading } from "./ui.jsx";

function useElapsed(startIso) {
  const [now, setNow] = useState(Date.now());
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, []);
  if (!startIso) return "00:00";
  const secs = Math.max(0, Math.floor((now - new Date(startIso).getTime()) / 1000));
  return `${String(Math.floor(secs / 60)).padStart(2, "0")}:${String(secs % 60).padStart(2, "0")}`;
}

// Shown when no concept is chosen yet.
function PickConcept({ course }) {
  const [map, setMap] = useState(null);
  useEffect(() => {
    api(`/courses/${course.id}/concepts`).then(setMap);
  }, [course.id]);
  if (!map) return <Loading />;
  const open = map.concepts.filter((c) => c.status !== "locked");
  return (
    <main className="page" style={{ maxWidth: 880 }}>
      <HeadBar title={<>Teach <span className="acc">Sam</span></>} meta="Pick a concept" />
      {open.length === 0 ? (
        <div className="empty">
          No concepts yet. <Link to={`/c/${course.id}/upload`}>Upload materials</Link> to build your map.
        </div>
      ) : (
        <div className="stack">
          {open.map((c) => (
            <Link key={c.id} className="card spread pick-row" to={`/c/${course.id}/teach?concept=${c.id}`}>
              <span className="h2">{c.name}</span>
              <span className="mono">{c.up_next ? "Up next" : c.status === "shown" ? "Shown · practice again" : "Ready"} →</span>
            </Link>
          ))}
        </div>
      )}
    </main>
  );
}

export default function Teach() {
  const { course } = useCourse();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const conceptId = params.get("concept");
  const sessionId = params.get("session");
  const kind = params.get("kind") || "teach";

  const [s, setS] = useState(null);
  const [checked, setChecked] = useState(false);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [limited, setLimited] = useState(false);
  const bottomRef = useRef(null);
  const elapsed = useElapsed(s?.started_at);

  useEffect(() => {
    setS(null);
    setError("");
    setChecked(false);
    const load = sessionId
      ? api(`/sessions/${sessionId}`)
      : conceptId
        ? api(`/concepts/${conceptId}/sessions`, { method: "POST", body: { kind } })
        : api(`/courses/${course.id}/sessions/active`);
    load
      .then((res) => setS(res))
      .catch((err) => {
        setError(err.message);
        setLimited(err.data?.code === "plan_limit");
      })
      .finally(() => setChecked(true));
  }, [conceptId, sessionId, kind, course.id]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [s?.messages?.length]);

  async function act(fn) {
    setBusy(true);
    setError("");
    try {
      setS(await fn());
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  function send(e) {
    e?.preventDefault();
    const text = draft.trim();
    if (!text || busy) return;
    setDraft("");
    act(() => api(`/sessions/${s.id}/messages`, { method: "POST", body: { text } }));
  }

  async function end() {
    setBusy(true);
    try {
      await api(`/sessions/${s.id}/end`, { method: "POST" });
      navigate(`/c/${course.id}/feedback/${s.id}`);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  if (!checked) return <Loading />;
  if (!s && !conceptId && !sessionId) return <PickConcept course={course} />;
  if (!s) {
    return (
      <main className="page" style={{ maxWidth: 880 }}>
        <HeadBar title="Teach Sam" />
        {limited ? (
          <LimitNotice message={error} />
        ) : (
          <div className="empty">{error || "Couldn't open this session."} <Link to={`/c/${course.id}/map`}>Back to the map</Link></div>
        )}
      </main>
    );
  }

  const active = s.status === "active";
  const lastSam = active && !s.sam_done ? [...s.messages].reverse().find((m) => m.role === "sam")?.id : null;

  return (
    <main className="page" style={{ maxWidth: 1180 }}>
      <HeadBar title={<>Teaching Sam <span className="acc">{s.concept.name}</span></>} meta={elapsed}>
        {active ? (
          <button className="btn btn-ghost" onClick={end} disabled={busy}>End & see feedback</button>
        ) : (
          <Link className="btn btn-ghost" to={`/c/${course.id}/feedback/${s.id}`}>See feedback</Link>
        )}
      </HeadBar>

      <div className="grid-main">
        <section className="card chat">
          <div className="chat-log" aria-live="polite">
            {s.messages.map((m) => (
              <div key={m.id} className={`say ${m.role} ${m.id === lastSam ? "now" : ""}`}>
                <span className="mono who">{m.role === "sam" ? "Sam" : m.role === "hint" ? "Hint" : "You"}</span>
                <div className="bubble">{m.text}</div>
              </div>
            ))}
            {s.sam_done && active && (
              <div className="done-note">Sam has asked everything. End the session to see your feedback.</div>
            )}
            <div ref={bottomRef} />
          </div>

          {active ? (
            <form className="composer" onSubmit={send}>
              <label className="sr-only" htmlFor="answer">Your explanation</label>
              <textarea
                id="answer"
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) send(e);
                }}
                placeholder="Explain it in your own words…"
                rows={3}
              />
              <div className="spread">
                <button type="button" className="btn-link" disabled={busy} onClick={() => act(() => api(`/sessions/${s.id}/hint`, { method: "POST" }))}>
                  Need a hint?
                </button>
                <button className="btn btn-primary" disabled={busy || !draft.trim()}>Send <span aria-hidden="true">→</span></button>
              </div>
              {error && <p className="error" role="alert">{error}</p>}
            </form>
          ) : (
            <div className="composer faint small">This session has ended.</div>
          )}
        </section>

        <aside className="card stack">
          {s.source.quote && (
            <div>
              <p className="mono" style={{ marginTop: 0 }}>From your slides</p>
              <p className="serif" style={{ fontSize: 21, lineHeight: 1.3, margin: 0 }}>“{s.source.quote}”</p>
              {(s.source.material || s.source.page) && (
                <p className="mono" style={{ marginBottom: 0 }}>{s.source.page ? `p. ${s.source.page}` : s.source.material}</p>
              )}
            </div>
          )}
          {s.source.quote && <hr className="divider" style={{ margin: 0 }} />}
          <div>
            <div className="spread">
              <span className="mono">Sam has asked about</span>
              <span className="mono">{s.asked} / {s.progress.length}</span>
            </div>
            <div className="segments">
              {s.progress.map((p) => <span key={p.key} className={p.status} />)}
            </div>
            <ul className="ask-progress">
              {s.progress.map((p) => (
                <li key={p.key} className={p.status}>
                  <span aria-hidden="true">{p.status === "done" ? "✓" : p.status === "current" ? "●" : "○"}</span> {p.label}
                </li>
              ))}
            </ul>
          </div>
          <p className="faint small" style={{ margin: 0 }}>Sam never grades you. A separate evaluator scores the session at the end.</p>
        </aside>
      </div>
    </main>
  );
}
