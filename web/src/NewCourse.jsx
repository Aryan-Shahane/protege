// S2 · New course: for a class you're taking, or something you're learning on your own.
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "./api.js";
import { LimitNotice } from "./Plans.jsx";
import { ThemeToggle, Wordmark } from "./ui.jsx";

const SUBJECTS = ["Statistics", "Computer science", "Calculus", "Physics", "Chemistry", "Biology", "Other"];

function topicsFrom(text) {
  return text.split("\n").map((t) => t.trim()).filter(Boolean);
}

export default function NewCourse() {
  const navigate = useNavigate();
  const [mode, setMode] = useState("class");
  const [form, setForm] = useState({ name: "", subject: "Statistics", unit: "", exam_name: "", exam_date: "" });
  const [starters, setStarters] = useState([]);
  const [pick, setPick] = useState("own"); // a starter's key, or "own"
  const [topics, setTopics] = useState("");
  const [error, setError] = useState("");
  const [limited, setLimited] = useState(false);
  const [busy, setBusy] = useState(false);
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  useEffect(() => {
    api("/starters").then((list) => {
      setStarters(list);
      if (list.length) setPick(list[0].key);
    }).catch(() => {});
  }, []);

  const starter = starters.find((s) => s.key === pick);
  const self = mode === "self";

  async function submit(e) {
    e.preventDefault();
    if (self && !starter && topicsFrom(topics).length === 0) {
      setError("List at least one topic you want to learn.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const body = { ...form, mode, exam_date: form.exam_date || null };
      if (self) {
        body.name = form.name || starter?.title || "My course";
        body.subject = starter ? starter.subject : "Other";
        body.unit = starter ? starter.unit : body.name;
        body.exam_name = form.exam_date ? "Goal" : "";
      }
      const course = await api("/courses", { method: "POST", body });
      if (!self) return navigate(`/c/${course.id}/upload`);
      if (starter) await api(`/courses/${course.id}/starter`, { method: "POST", body: { key: starter.key } });
      else await api(`/courses/${course.id}/outline`, { method: "POST", body: { topics: topicsFrom(topics) } });
      navigate(`/c/${course.id}/review`);
    } catch (err) {
      setError(err.message);
      setLimited(err.data?.code === "plan_limit");
      setBusy(false);
    }
  }

  return (
    <>
      <header className="nav">
        <Wordmark />
        <div className="row">
          <span className="mono">Step 1 of 3 · Course</span>
          <ThemeToggle />
        </div>
      </header>
      <main className="page-narrow">
        <p className="mono">New course</p>
        <h1 className="h-display" style={{ fontSize: 44 }}>
          What are you <span className="acc">learning?</span>
        </h1>

        <div className="mode-cards" role="group" aria-label="What kind of course">
          <button type="button" className="mode-card" aria-pressed={!self} onClick={() => setMode("class")}>
            <strong>For a class I'm taking</strong>
            <span className="muted small">Upload your slides, notes and past exams. Your class follows your course.</span>
          </button>
          <button type="button" className="mode-card" aria-pressed={self} onClick={() => setMode("self")}>
            <strong>On my own</strong>
            <span className="muted small">No class needed. Start from a ready-made course, or list the topics you want to learn.</span>
          </button>
        </div>

        <form onSubmit={submit} className="card" style={{ marginTop: 16 }}>
          {!self && (
            <>
              <div className="field">
                <label className="label mono" htmlFor="name">Course</label>
                <input id="name" className="input" placeholder="STAT 350" value={form.name} onChange={set("name")} required />
              </div>
              <div className="field">
                <span className="label mono">Subject</span>
                <div className="row" style={{ flexWrap: "wrap", gap: 8 }}>
                  {SUBJECTS.map((s) => (
                    <button type="button" key={s} className={`pill ${form.subject === s ? "pill-on" : ""}`}
                      onClick={() => setForm({ ...form, subject: s })} aria-pressed={form.subject === s}>
                      {s}
                    </button>
                  ))}
                </div>
              </div>
              <div className="field">
                <label className="label mono" htmlFor="unit">Unit or topic you're studying now</label>
                <input id="unit" className="input" placeholder="Hypothesis testing" value={form.unit} onChange={set("unit")} />
              </div>
              <div className="row" style={{ gap: 16, alignItems: "flex-start" }}>
                <div className="field" style={{ flex: 1 }}>
                  <label className="label mono" htmlFor="exam">Next exam (optional)</label>
                  <input id="exam" className="input" placeholder="Midterm 2" value={form.exam_name} onChange={set("exam_name")} />
                </div>
                <div className="field" style={{ flex: 1 }}>
                  <label className="label mono" htmlFor="date">Exam date</label>
                  <input id="date" type="date" className="input" value={form.exam_date} onChange={set("exam_date")} />
                </div>
              </div>
            </>
          )}

          {self && (
            <>
              <div className="field">
                <span className="label mono">Start from</span>
                <div className="starter-list">
                  {starters.map((s) => (
                    <button type="button" key={s.key} className="starter" aria-pressed={pick === s.key} onClick={() => setPick(s.key)}>
                      <span className="mono">{s.for} · sample course</span>
                      <strong style={{ display: "block", fontSize: 18, margin: "4px 0 6px" }}>{s.title}</strong>
                      <span className="muted small">{s.blurb}</span>
                      <span className="starter-tags">{s.concepts.map((c) => <span key={c}>{c}</span>)}</span>
                    </button>
                  ))}
                  <button type="button" className="starter" aria-pressed={pick === "own"} onClick={() => setPick("own")}>
                    <span className="mono">Anything else</span>
                    <strong style={{ display: "block", fontSize: 18, margin: "4px 0 6px" }}>Your own topic</strong>
                    <span className="muted small">A language, music theory, a certification, a framework for work. List what you want to learn, then add any notes or articles you're learning from.</span>
                  </button>
                </div>
              </div>
              {!starter && (
                <>
                  <div className="field">
                    <label className="label mono" htmlFor="name">What you're learning</label>
                    <input id="name" className="input" placeholder="Spanish for travel" value={form.name} onChange={set("name")} required />
                  </div>
                  <div className="field">
                    <label className="label mono" htmlFor="topics">Topics, in the order you want to learn them</label>
                    <textarea id="topics" className="input topic-box" placeholder={"Present tense\nSer vs estar\nPast tense\nOrdering food"} value={topics} onChange={(e) => setTopics(e.target.value)} />
                    <span className="faint small">One per line. Each builds on the one before; you can change that on the next page.</span>
                  </div>
                </>
              )}
              <div className="field">
                <label className="label mono" htmlFor="date">Finish by (optional)</label>
                <input id="date" type="date" className="input" value={form.exam_date} onChange={set("exam_date")} />
              </div>
            </>
          )}

          {error && (limited ? <LimitNotice message={error} /> : <p className="error" role="alert">{error}</p>)}
          <div className="spread" style={{ marginTop: 8 }}>
            <span className="faint small">
              {!self ? "Next: upload your materials." : starter ? "Next: check the course map." : "Next: check your map, then add notes if you have them."}
            </span>
            <button className="btn btn-primary" disabled={busy}>
              {self && starter ? "Start this course" : "Continue"} <span aria-hidden="true">→</span>
            </button>
          </div>
        </form>
      </main>
    </>
  );
}
