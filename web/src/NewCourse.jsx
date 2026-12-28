// S2 · New course.
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "./api.js";
import { LimitNotice } from "./Plans.jsx";
import { ThemeToggle, Wordmark } from "./ui.jsx";

const SUBJECTS = ["Statistics", "Computer science", "Calculus", "Physics", "Chemistry", "Biology", "Other"];

export default function NewCourse() {
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: "", subject: "Statistics", unit: "", exam_name: "", exam_date: "" });
  const [error, setError] = useState("");
  const [limited, setLimited] = useState(false);
  const [busy, setBusy] = useState(false);
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const body = { ...form, exam_date: form.exam_date || null };
      const course = await api("/courses", { method: "POST", body });
      navigate(`/c/${course.id}/upload`);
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
          What are you <span className="acc">studying?</span>
        </h1>
        <form onSubmit={submit} className="card" style={{ marginTop: 32 }}>
          <div className="field">
            <label className="label mono" htmlFor="name">Course</label>
            <input id="name" className="input" placeholder="STAT 350" value={form.name} onChange={set("name")} required />
          </div>
          <div className="field">
            <span className="label mono">Subject</span>
            <div className="row" style={{ flexWrap: "wrap", gap: 8 }}>
              {SUBJECTS.map((s) => (
                <button
                  type="button"
                  key={s}
                  className={`pill ${form.subject === s ? "pill-on" : ""}`}
                  onClick={() => setForm({ ...form, subject: s })}
                  aria-pressed={form.subject === s}
                >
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
          {error && (limited ? <LimitNotice message={error} /> : <p className="error" role="alert">{error}</p>)}
          <div className="spread" style={{ marginTop: 8 }}>
            <span className="faint small">Next: upload your materials.</span>
            <button className="btn btn-primary" disabled={busy}>
              Continue <span aria-hidden="true">→</span>
            </button>
          </div>
        </form>
      </main>
    </>
  );
}
