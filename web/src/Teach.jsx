// S8 · Teaching session: you teach at the front of the class.
import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { api } from "./api.js";
import { COLORS, Kid, KidChip, useRoster } from "./Classmate.jsx";
import { LimitNotice } from "./Plans.jsx";
import { useCourse } from "./Shell.jsx";
import { HeadBar, Loading } from "./ui.jsx";
import { PracticeLinks } from "./ui.jsx";
import { SlideViewer } from "./Slides.jsx";
import { useDictation } from "./useDictation.js";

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
      <HeadBar title={<>Teach the <span className="acc">class</span></>} meta="Pick today's lesson">
        <Link className="btn btn-ghost swap-btn" to={`/c/${course.id}/lecture`}>⇄ Swap seats</Link>
      </HeadBar>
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
  const [viewer, setViewer] = useState(null);
  const bottomRef = useRef(null);
  const elapsed = useElapsed(s?.started_at);
  const { roster, byKey } = useRoster();
  const mic = useDictation(setDraft);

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
    // Scroll the chat panel only, so the classroom stays in view.
    const log = bottomRef.current?.parentElement;
    if (log) log.scrollTo({ top: log.scrollHeight, behavior: "smooth" });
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
    mic.stop();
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
        <HeadBar title="Teach the class" />
        {limited ? (
          <LimitNotice message={error} />
        ) : (
          <div className="empty">{error || "Couldn't open this session."} <Link to={`/c/${course.id}/map`}>Back to the map</Link></div>
        )}
      </main>
    );
  }

  const active = s.status === "active";
  const waiting = active && !s.sam_done && !s.current && s.hands.length > 0;
  const hands = new Set(s.hands.map((h) => h.student));
  const last = [...s.messages].reverse().find((m) => m.role === "sam");
  const currentQ = s.progress.find((p) => p.status === "current");
  const askCount = currentQ ? s.messages.filter((m) => m.role === "sam" && m.target === currentQ.key).length : 0;
  const lastAck = waiting && last && last.speaker !== "class" ? last.speaker : null;

  const debating = currentQ?.key === "debate" && s.debate;

  function moodOf(key) {
    if (s.sam_done) return "happy";
    if (debating && key === s.debate.claimer) return "confused";
    if (s.current === key) return askCount > 1 ? "confused" : "asking";
    if (lastAck === key) return "happy";
    const mine = s.progress.filter((p) => p.student === key);
    if (mine.length && mine.every((p) => p.status === "done")) return "happy";
    return "idle";
  }

  function stateLabel(key) {
    if (s.sam_done) return "Got it";
    if (debating && key === s.debate.claimer) return "Disagrees";
    if (s.current === key) return askCount > 1 ? "Still confused" : "Asking";
    if (hands.has(key)) return "Call on me";
    const mine = s.progress.filter((p) => p.student === key);
    if (!mine.length) return "Listening";
    return mine.every((p) => p.status === "done") ? "Got it" : "Listening";
  }

  const call = (student) => act(() => api(`/sessions/${s.id}/call`, { method: "POST", body: { student } }));
  const who = (m) => (m.speaker && m.speaker !== "class" ? byKey[m.speaker] : null);
  const boardText = currentQ && last?.target === currentQ.key ? last.text : waiting ? "Hands up! Who goes next?" : s.sam_done ? "Class dismissed. Nice teaching." : "";

  return (
    <main className="page" style={{ maxWidth: 1180 }}>
      <HeadBar title={<>Teaching <span className="acc">{s.concept.name}</span></>} meta={`${s.kind === "recheck" ? "Review · " : ""}${elapsed}`}>
        <button className="btn btn-ghost" onClick={() => setViewer({ materialId: s.source.material_id, page: s.source.page })}>Slides</button>
        <Link className="btn btn-ghost swap-btn" to={`/c/${course.id}/lecture?concept=${s.concept.id}`} title="The professor teaches this concept and you sit in the class">⇄ Swap seats</Link>
        {active ? (
          <button className="btn btn-ghost" onClick={end} disabled={busy}>End class & see feedback</button>
        ) : (
          <Link className="btn btn-ghost" to={`/c/${course.id}/feedback/${s.id}`}>See feedback</Link>
        )}
      </HeadBar>
      <div className="learn-progress" role="progressbar" aria-valuemin={0} aria-valuemax={s.progress.length} aria-valuenow={s.asked} aria-label="Class progress">
        <div className="learn-progress-bar"><span style={{ width: `${Math.round((100 * s.asked) / Math.max(1, s.progress.length))}%` }} /></div>
        <span className="mono">{s.sam_done ? "Everyone's asked · end the class for feedback" : `${s.asked} of ${s.progress.length} questions answered`}</span>
      </div>
      {viewer && <SlideViewer courseId={course.id} start={viewer} onClose={() => setViewer(null)} />}

      <div className="grid-main">
        <div className="stack">
          <section className="classroom">
            <div className="board">
              <span className="board-label">Today's lesson · {s.concept.name}</span>
              <p className="board-text" key={boardText}>{boardText}</p>
            </div>
            <div className="desks">
              {roster.map((st) => {
                const up = active && hands.has(st.key);
                const speaking = s.current === st.key;
                const inner = (
                  <>
                    {lastAck === st.key && <span className="aha">Got it!</span>}
                    <Kid kid={st.key} color={st.color} mood={moodOf(st.key)} hand={up} size={78} title={st.name} />
                    <span className="desk-top" />
                    <span className="desk-name">{st.name}</span>
                    <span className={`desk-state mono ${up ? "on" : ""}`}>{stateLabel(st.key)}</span>
                  </>
                );
                return up ? (
                  <button key={st.key} className="desk can-call" onClick={() => call(st.key)} disabled={busy} aria-label={`Call on ${st.name}`}>
                    {inner}
                  </button>
                ) : (
                  <div key={st.key} className={`desk ${speaking ? "speaking" : ""}`} role="group" aria-label={`${st.name}: ${stateLabel(st.key)}`}>{inner}</div>
                );
              })}
            </div>
            <div className="teacher-spot mono">You · at the front</div>
          </section>

          <section className="card chat">
            <div className="chat-log" aria-live="polite">
              {s.messages.map((m) => {
                const st = who(m);
                const isNow = active && last && m.id === last.id && s.current;
                return (
                  <div key={m.id} className={`say ${m.role} ${isNow ? "now" : ""}`} style={st ? { "--kid": COLORS[st.color] } : undefined}>
                    <span className="mono who">
                      {m.role === "sam" ? (st ? st.name : "The class") : m.role === "hint" ? "Hint" : "You"}
                    </span>
                    <div className="say-row">
                      {m.role === "sam" && (st ? <KidChip student={st} size={30} /> : <span className="class-dot" />)}
                      <div className="bubble">{m.text}</div>
                    </div>
                  </div>
                );
              })}
              {s.sam_done && active && <div className="done-note">Everyone's asked their questions. End the class to see your feedback.</div>}
              <div ref={bottomRef} />
            </div>

            {active ? (
              waiting ? (
                <div className="composer call-bar">
                  <span>Hands are up. Click a student to call on them.</span>
                  <button className="btn btn-primary" disabled={busy} onClick={() => call(s.hands[0].student)}>
                    Pick for me
                  </button>
                </div>
              ) : (
                <form className="composer" onSubmit={send}>
                  <label className="sr-only" htmlFor="answer">Your explanation</label>
                  <textarea
                    id="answer"
                    value={draft}
                    onChange={(e) => setDraft(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" && !e.shiftKey) send(e);
                    }}
                    placeholder={
                      mic.listening
                        ? "Listening… explain it out loud, like you're at the board."
                        : s.current
                          ? `Answer ${byKey[s.current]?.name || "the class"} in your own words…`
                          : "Explain it in your own words…"
                    }
                    rows={3}
                  />
                  <div className="spread">
                    <button type="button" className="btn-link" disabled={busy} onClick={() => act(() => api(`/sessions/${s.id}/hint`, { method: "POST" }))}>
                      Need a hint?
                    </button>
                    <div className="row" style={{ gap: 8 }}>
                      {mic.supported && (
                        <button
                          type="button"
                          className={`btn btn-ghost mic ${mic.listening ? "on" : ""}`}
                          aria-pressed={mic.listening}
                          onClick={() => (mic.listening ? mic.stop() : mic.start(draft))}
                          title={mic.listening ? "Stop listening" : "Teach out loud: your browser types what you say"}
                        >
                          <span className="mic-dot" aria-hidden="true" />
                          {mic.listening ? "Stop" : "Speak"}
                        </button>
                      )}
                      <button className="btn btn-primary" disabled={busy || !draft.trim()}>Send <span aria-hidden="true">→</span></button>
                    </div>
                  </div>
                  {(error || mic.error) && <p className="error" role="alert">{error || mic.error}</p>}
                </form>
              )
            ) : (
              <div className="composer faint small">This class has ended.</div>
            )}
          </section>
        </div>

        <aside className="card stack">
          {s.source.quote && (
            <div>
              <p className="mono" style={{ marginTop: 0 }}>{course.mode === "self" ? "From your notes" : "From your slides"}</p>
              <p className="serif" style={{ fontSize: 21, lineHeight: 1.3, margin: 0 }}>“{s.source.quote}”</p>
              {(s.source.material || s.source.page) && (
                <p className="mono" style={{ marginBottom: 0 }}>{s.source.page ? `p. ${s.source.page}` : s.source.material}</p>
              )}
            </div>
          )}
          {s.source.quote && <hr className="divider" style={{ margin: 0 }} />}
          {s.links?.length > 0 && (
            <>
              <PracticeLinks links={s.links} />
              <hr className="divider" style={{ margin: 0 }} />
            </>
          )}
          <div>
            <div className="spread">
              <span className="mono">Questions asked</span>
              <span className="mono">{s.asked} / {s.progress.length}</span>
            </div>
            <div className="segments">
              {s.progress.map((p) => <span key={p.key} className={p.status} />)}
            </div>
            <ul className="ask-progress">
              {s.progress.map((p) => (
                <li key={p.key} className={p.status}>
                  <span aria-hidden="true">{p.status === "done" ? "✓" : p.status === "current" ? "●" : "○"}</span>{" "}
                  <b className="asker" style={{ color: "var(--text)" }}>{byKey[p.student]?.name}</b> · {p.label}
                </li>
              ))}
            </ul>
          </div>
          <MixupBoard board={s.board || []} watch={s.watch || []} byKey={byKey} />
          <p className="faint small" style={{ margin: 0 }}>Your students never grade you. A separate evaluator scores the class at the end.</p>
        </aside>
      </div>
    </main>
  );
}


const BOARD_STATUS = {
  open: ["Not settled", "warn"],
  cleared: ["Cleared up", "ok"],
  kept: ["They believe it", "bad"],
};
const BOARD_SOURCE = { answer: "asked about your answer", notes: "read it from the notes", debate: "believes it" };

// Common mix-ups for this concept. When a student says one out loud, it's
// pinned to the top with who said it, until you clear it up.
function MixupBoard({ board, watch, byKey }) {
  if (!board.length && !watch.length) return null;
  return (
    <section className="mixup-board" aria-label="Mix-up board" aria-live="polite">
      <div className="spread">
        <span className="mono">Mix-up board</span>
        {board.length > 0 && <span className="mono">{board.filter((e) => e.status === "cleared").length}/{board.length} cleared</span>}
      </div>
      {board.map((e) => {
        const st = byKey[e.student];
        const [label, tone] = BOARD_STATUS[e.status] || BOARD_STATUS.open;
        return (
          <div key={e.key} className={`mixup-pin ${e.status}`}>
            <KidChip student={st} size={40} mood={e.status === "cleared" ? "happy" : "confused"} />
            <div style={{ minWidth: 0 }}>
              <p className={`mixup-claim ${e.status === "cleared" ? "struck" : ""}`}>“{e.label}”</p>
              <div className="mixup-meta">
                <span className="faint small">{st?.name || "A student"} {BOARD_SOURCE[e.source] || "said it"}</span>
                <span className={`chip ${tone}`}>{label}</span>
              </div>
            </div>
          </div>
        );
      })}
      {watch.length > 0 && (
        <>
          <p className="faint small mixup-watch-head">{board.length ? "Also watch for" : "Common mix-ups to watch for. If a student says one, it goes up here."}</p>
          {watch.map((w) => (
            <p key={w.key} className="mixup-watch">“{w.label}”</p>
          ))}
        </>
      )}
    </section>
  );
}
