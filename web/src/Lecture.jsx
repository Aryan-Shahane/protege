// Professor mode: swap seats. The professor lectures, you sit in the class
// with your classmates, ask questions, then take a quiz.
import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { api } from "./api.js";
import { COLORS, Kid, KidChip, useRoster } from "./Classmate.jsx";
import { useCourse } from "./Shell.jsx";
import { HeadBar, Loading } from "./ui.jsx";
import { PracticeLinks } from "./ui.jsx";
import { SlidePage, SlideViewer, useSlideFiles } from "./Slides.jsx";

const INK = "#141412";

// The professor: original art from simple shapes.
export function Professor({ talking = false, size = 96 }) {
  return (
    <svg className={`prof ${talking ? "talking" : ""}`} width={size} height={size * 1.05} viewBox="0 0 100 105" role="img" aria-label="Professor Hale">
      <rect x="18" y="22" width="64" height="70" rx="26" fill="#e9e3d2" stroke={INK} strokeWidth="3.2" />
      <path d="M22 44 Q24 14 50 14 Q76 14 78 44 Q70 28 50 30 Q30 28 22 44 Z" fill="#9b9686" stroke={INK} strokeWidth="3" strokeLinejoin="round" />
      <circle cx="38" cy="56" r="9" fill="none" stroke={INK} strokeWidth="3" />
      <circle cx="62" cy="56" r="9" fill="none" stroke={INK} strokeWidth="3" />
      <path d="M47 56 h6" stroke={INK} strokeWidth="3" />
      <circle cx="38" cy="57" r="2.6" fill={INK} />
      <circle cx="62" cy="57" r="2.6" fill={INK} />
      {talking ? (
        <ellipse className="prof-mouth" cx="50" cy="76" rx="7" ry="4.5" fill={INK} />
      ) : (
        <path d="M42 75 Q50 80 58 75" fill="none" stroke={INK} strokeWidth="3" strokeLinecap="round" />
      )}
      <path d="M38 95 L50 90 L62 95 L62 103 L50 98 L38 103 Z" fill="#d7ff3f" stroke={INK} strokeWidth="2.6" strokeLinejoin="round" />
    </svg>
  );
}

function YouFace({ size = 78 }) {
  return (
    <svg className="kid" width={size} height={size * 1.1} viewBox="0 0 104 110" role="img" aria-label="You">
      <circle cx="50" cy="60" r="34" fill="var(--s2)" stroke="var(--ink)" strokeWidth="3.2" strokeDasharray="6 5" />
      <text x="50" y="68" textAnchor="middle" fontSize="22" fontWeight="700" fill="var(--ink)" fontFamily="Inter Tight, sans-serif">You</text>
    </svg>
  );
}

function PickLecture({ course }) {
  const navigate = useNavigate();
  const [map, setMap] = useState(null);
  const [history, setHistory] = useState([]);
  const [error, setError] = useState("");
  useEffect(() => {
    api(`/courses/${course.id}/concepts`).then(setMap);
    api(`/courses/${course.id}/quizzes`).then(setHistory).catch(() => {});
  }, [course.id]);
  if (!map) return <Loading />;
  const open = map.concepts.filter((c) => c.status !== "locked");

  async function unitTest() {
    try {
      const t = await api(`/courses/${course.id}/unit-test`, { method: "POST" });
      navigate(`/c/${course.id}/quiz/${t.id}`);
    } catch (e) {
      setError(e.message);
    }
  }

  return (
    <main className="page" style={{ maxWidth: 880 }}>
      <HeadBar title={<>Swap <span className="acc">seats</span></>} meta="The professor teaches · you're in the class">
        <Link className="btn btn-ghost" to={`/c/${course.id}/teach`}>Swap back</Link>
      </HeadBar>
      <p className="faint" style={{ marginTop: 0 }}>Sit in on a lecture with Sam, Juno, Rafa and Wren. Ask anything, then take the quiz. The whole class takes it too.</p>
      {open.length === 0 ? (
        <div className="empty">No concepts yet. <Link to={`/c/${course.id}/upload`}>Upload materials</Link> to build your map.</div>
      ) : (
        <div className="stack">
          {open.map((c) => (
            <Link key={c.id} className="card spread pick-row" to={`/c/${course.id}/lecture?concept=${c.id}`}>
              <span className="h2">{c.name}</span>
              <span className="mono">Sit in →</span>
            </Link>
          ))}
          <div className="card spread" style={{ flexWrap: "wrap", gap: 12 }}>
            <div>
              <p className="h2" style={{ margin: 0 }}>Unit test</p>
              <p className="faint small" style={{ margin: "6px 0 0" }}>Questions across the concepts you can reach, for you and your classmates.</p>
            </div>
            <button className="btn btn-primary" onClick={unitTest}>Take the unit test</button>
          </div>
          {error && <div className="notice">{error}</div>}
          {history.length > 0 && (
            <div className="card">
              <p className="mono" style={{ marginTop: 0 }}>Your scores</p>
              {history.map((h) => (
                <Link key={h.id} to={`/c/${course.id}/quiz/${h.id}`} className="score-link">
                  <span>{h.title}</span>
                  <span className="mono" style={{ marginLeft: "auto" }}>{h.score}%</span>
                </Link>
              ))}
            </div>
          )}
        </div>
      )}
    </main>
  );
}

export default function Lecture() {
  const { course } = useCourse();
  const [params, setParams] = useSearchParams();
  const conceptId = params.get("concept");
  const lectureId = params.get("lecture");
  const [lec, setLec] = useState(null);
  const [error, setError] = useState("");
  const starting = useRef(null); // don't start the same lecture twice

  useEffect(() => {
    setError("");
    if (lectureId) {
      api(`/lectures/${lectureId}`).then(setLec).catch((e) => setError(e.message));
    } else if (conceptId && starting.current !== conceptId) {
      starting.current = conceptId;
      api(`/concepts/${conceptId}/lecture`, { method: "POST" })
        .then((l) => {
          setLec(l);
          setParams({ lecture: String(l.id) }, { replace: true });
        })
        .catch((e) => setError(e.message));
    } else {
      setLec(null);
    }
  }, [conceptId, lectureId]);

  if (!conceptId && !lectureId) return <PickLecture course={course} />;
  if (error) return <main className="page"><div className="empty">{error}</div></main>;
  if (!lec) return <Loading />;
  return <LectureHall course={course} lec={lec} setLec={setLec} />;
}

function LectureHall({ course, lec, setLec }) {
  const navigate = useNavigate();
  const { roster, byKey } = useRoster();
  const key = `protege-lecture-${lec.id}`;
  const [shown, setShown] = useState(() => Math.min(Number(sessionStorage.getItem(key)) || 1, lec.script.length));
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);
  const [viewer, setViewer] = useState(null);
  const files = useSlideFiles(course.id);
  const bottomRef = useRef(null);

  useEffect(() => {
    sessionStorage.setItem(key, String(shown));
  }, [shown]);
  useEffect(() => {
    const log = bottomRef.current?.parentElement;
    if (log) log.scrollTo({ top: log.scrollHeight, behavior: "smooth" });
  }, [shown, lec.asked.length]);

  const done = shown >= lec.script.length;
  const current = lec.script[shown - 1];
  const asking = current?.kind === "question" ? current.speaker : null;
  const next = lec.script[shown];
  const raised = next?.kind === "question" ? next.speaker : null;
  const lastProf = [...lec.script.slice(0, shown)].reverse().find((s) => s.speaker === "professor");
  const lastAsk = lec.asked.at(-1);
  const answering = !!(lastAsk && lastAsk.at >= shown - 1);
  const board = answering ? lastAsk.answer : asking ? current.text : lastProf?.text;
  // What's on the board: the professor's notes for the slide being taught,
  // and the slide itself, pulled up on the side.
  const sofar = lec.script.slice(0, shown);
  const notes = !answering && !asking ? [...sofar].reverse().find((st) => st.speaker === "professor")?.board : null;
  const slideStep = [...sofar].reverse().find((st) => st.slide);
  const slideFile = slideStep && files?.find((f) => f.id === slideStep.slide.material_id);
  const pct = Math.round((100 * Math.min(shown, lec.script.length)) / lec.script.length);
  const label = (st) => (st.speaker === "professor" ? { teach: "Introduction", answer: "Answer", mistake: "Common mistake", exam: "Past exam question", wrap: "Wrap-up" }[st.kind] : `${byKey[st.speaker]?.name || st.speaker} asks`);

  // Script lines and your questions, in the order they happened.
  const log = useMemo(() => {
    const out = [];
    lec.script.slice(0, shown).forEach((s, i) => {
      out.push({ ...s, id: `s${i}` });
      lec.asked.forEach((a, j) => {
        if (Math.min(a.at, shown - 1) === i) {
          out.push({ speaker: "you", text: a.question, id: `q${j}` });
          out.push({ speaker: "professor", kind: "reply", text: a.answer, id: `a${j}` });
        }
      });
    });
    return out;
  }, [lec, shown]);

  async function ask(e) {
    e.preventDefault();
    if (!question.trim()) return;
    setBusy(true);
    try {
      setLec(await api(`/lectures/${lec.id}/ask`, { method: "POST", body: { text: question, at: shown - 1 } }));
      setQuestion("");
    } finally {
      setBusy(false);
    }
  }

  async function quiz() {
    setBusy(true);
    try {
      const q = await api(`/lectures/${lec.id}/quiz`, { method: "POST" });
      navigate(`/c/${course.id}/quiz/${q.id}`);
    } finally {
      setBusy(false);
    }
  }

  const seats = [...roster.slice(0, 2), { key: "you" }, ...roster.slice(2)];

  return (
    <main className="page" style={{ maxWidth: 1180 }}>
      <HeadBar title={<>Lecture <span className="acc">{lec.concept.name}</span></>} meta={`${lec.professor} · ${Math.min(shown, lec.script.length)}/${lec.script.length}`}>
        <button className="btn btn-ghost" onClick={() => setViewer({ materialId: lec.concept.source_material_id, page: lec.concept.source_page })}>Slides</button>
        <Link className="btn btn-ghost" to={`/c/${course.id}/teach?concept=${lec.concept.id}`}>Swap back and teach it</Link>
      </HeadBar>
      <div className="learn-progress" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct} aria-label="Lecture progress">
        <div className="learn-progress-bar"><span style={{ width: `${pct}%` }} /></div>
        <span className="mono">{done ? "Lecture done · quiz next" : `Step ${shown} of ${lec.script.length} · next: ${label(next)}`}</span>
      </div>

      <div className="grid-main">
        <div className="stack">
          <section className="classroom lecture-hall">
            <div className="lecture-front">
              <Professor talking={current?.speaker === "professor" || !!(lastAsk && lastAsk.at >= shown - 1)} />
              <div className={`board ${slideFile ? "with-slide" : ""}`} style={{ flex: 1 }}>
              {slideFile && (
                <button className="slide-thumb" onClick={() => setViewer({ materialId: slideFile.id, page: slideStep.slide.page })} title="Open this slide">
                  <SlidePage material={slideFile} page={slideStep.slide.page} width={150} />
                  <span className="mono">p. {slideStep.slide.page} · open ↗</span>
                </button>
              )}
                <span className="board-label">{lec.professor} · {lec.concept.name}</span>
                {notes ? (
                  <div className="chalk" key={`${shown}-${notes.title}`}>
                    <p className="chalk-title">{notes.title}</p>
                    {notes.lines.map((l, i) => (
                      <p key={i} className={`chalk-line ${notes.struck === i ? "struck" : ""}`} style={{ animationDelay: `${0.25 + i * 0.45}s` }}>{l}</p>
                    ))}
                  </div>
                ) : (
                  <p className="board-text" key={board}>{board}</p>
                )}
              </div>
            </div>
            <div className="desks five">
              {seats.map((st) =>
                st.key === "you" ? (
                  <div key="you" className="desk you-desk" role="group" aria-label="Your desk">
                    <YouFace size={70} />
                    <span className="desk-top" />
                    <span className="desk-name">You</span>
                    <span className="desk-state mono">{busy ? "Asking" : "Listening"}</span>
                  </div>
                ) : (
                  <div key={st.key} className={`desk ${asking === st.key ? "speaking" : ""}`} role="group" aria-label={st.name}>
                    <Kid kid={st.key} color={st.color} mood={asking === st.key ? "confused" : done ? "happy" : "idle"} hand={raised === st.key} size={70} title={st.name} />
                    <span className="desk-top" />
                    <span className="desk-name">{st.name}</span>
                    <span className="desk-state mono">{asking === st.key ? "Asking" : raised === st.key ? "Hand up" : "Listening"}</span>
                  </div>
                ),
              )}
            </div>
            <div className="teacher-spot mono">You · in the class</div>
          </section>

          <section className="card chat">
            <div className="chat-log" aria-live="polite">
              {log.map((m) => {
                const st = byKey[m.speaker];
                const isProf = m.speaker === "professor";
                return (
                  <div key={m.id} className={`say ${m.speaker === "you" ? "student" : "sam"} ${isProf ? "prof-say" : ""} ${m.kind === "mistake" || m.kind === "exam" ? "mistake" : ""}`} style={st ? { "--kid": COLORS[st.color] } : undefined}>
                    <span className="mono who">{isProf ? (m.kind === "mistake" ? `${lec.professor} · common mistake` : m.kind === "exam" ? `${lec.professor} · past exam` : lec.professor) : m.speaker === "you" ? "You" : st?.name}</span>
                    <div className="say-row">
                      {isProf ? <Professor size={30} /> : st ? <KidChip student={st} size={30} /> : null}
                      <div className="bubble">{m.text}</div>
                    </div>
                  </div>
                );
              })}
              <div ref={bottomRef} />
            </div>
            <form className="composer" onSubmit={ask}>
              <label className="sr-only" htmlFor="ask">Ask the professor</label>
              <textarea id="ask" rows={2} value={question} onChange={(e) => setQuestion(e.target.value)} placeholder={`Raise your hand: ask ${lec.professor} anything…`}
                onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) ask(e); }} />
              <div className="row" style={{ justifyContent: "flex-end", gap: 8 }}>
                <button className="btn btn-ghost" type="submit" disabled={busy || !question.trim()}>Ask</button>
                {done ? (
                  <button className="btn btn-primary" type="button" onClick={quiz} disabled={busy}>Take the quiz</button>
                ) : (
                  <button className="btn btn-primary" type="button" onClick={() => setShown(shown + 1)}>Continue</button>
                )}
              </div>
            </form>
          </section>
        </div>

        {viewer && <SlideViewer courseId={course.id} start={viewer} files={files} onClose={() => setViewer(null)} />}
        <aside className="card stack">
          {lec.concept.links?.length > 0 && <PracticeLinks links={lec.concept.links} />}
          <div>
            <p className="mono" style={{ marginTop: 0 }}>Swapped seats</p>
            <p className="faint small" style={{ margin: 0 }}>
              {lec.professor} teaches this one. Your classmates ask what they always ask; you can raise your hand any time. After the lecture, everyone takes the same quiz.
            </p>
          </div>
          <div>
            <p className="mono">Lecture</p>
            {lec.script.map((s, i) => (
              <div key={i} className={`lec-step ${i < shown ? "done" : ""} ${i === shown - 1 ? "now" : ""}`}>
                <span>{i < shown ? "✓" : "○"}</span>
                <span>{label(s)}</span>
              </div>
            ))}
          </div>
          <p className="faint small" style={{ margin: 0 }}>Quizzes don't change your C·A·R·T marks. Those come from teaching.</p>
        </aside>
      </div>
    </main>
  );
}
