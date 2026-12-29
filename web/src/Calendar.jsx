// Study tools · calendar of classes, reviews and the exam, with exam week
// and the class's practice exam.
import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { api, getToken } from "./api.js";
import { KidChip, useRoster } from "./Classmate.jsx";
import { useCourse } from "./Shell.jsx";
import { HeadBar, Loading } from "./ui.jsx";

const KIND = {
  taught: ["Taught", "ok"],
  review: ["Review", "warn"],
  forgetting: ["Forgetting", "bad"],
  exam: ["Exam", "exam"],
  plan: ["Plan", ""],
};
const ORDER = { wrong: 0, half: 1, right: 2 };
const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;

function monthGrid(year, month) {
  const first = new Date(year, month, 1);
  const start = new Date(year, month, 1 - ((first.getDay() + 6) % 7));
  return Array.from({ length: 42 }, (_, i) => new Date(start.getFullYear(), start.getMonth(), start.getDate() + i));
}

async function downloadIcs(course) {
  const res = await fetch(`/api/courses/${course.id}/calendar.ics`, { headers: { Authorization: `Bearer ${getToken()}` } });
  const url = URL.createObjectURL(await res.blob());
  const a = document.createElement("a");
  a.href = url;
  a.download = `${(course.name || "course").replace(/[^\w-]+/g, "-")}-study-calendar.ics`;
  a.click();
  URL.revokeObjectURL(url);
}

export default function Calendar() {
  const { course, setCourse } = useCourse();
  const [cal, setCal] = useState(null);
  const [week, setWeek] = useState(null);
  const [error, setError] = useState("");
  const today = iso(new Date());
  const [cursor, setCursor] = useState(() => {
    const d = new Date();
    return { y: d.getFullYear(), m: d.getMonth() };
  });
  const [picked, setPicked] = useState(today);

  const load = () =>
    Promise.all([api(`/courses/${course.id}/calendar`), api(`/courses/${course.id}/exam-week`)])
      .then(([c, w]) => {
        setCal(c);
        setWeek(w);
      })
      .catch((e) => setError(e.message));

  useEffect(() => {
    load();
  }, [course.id, course.exam_date]);

  const byDay = useMemo(() => {
    const m = {};
    for (const e of cal?.events || []) (m[e.date] ||= []).push(e);
    return m;
  }, [cal]);

  if (error) return <main className="page"><div className="empty">{error}</div></main>;
  if (!cal) return <Loading />;

  const days = monthGrid(cursor.y, cursor.m);
  const title = new Date(cursor.y, cursor.m, 1).toLocaleDateString(undefined, { month: "long", year: "numeric" });
  const move = (n) => {
    const d = new Date(cursor.y, cursor.m + n, 1);
    setCursor({ y: d.getFullYear(), m: d.getMonth() });
  };
  const pickedEvents = byDay[picked] || [];

  return (
    <main className="page">
      <HeadBar
        title={<>Study <span className="acc">calendar</span></>}
        meta={week.days_left !== null ? `${week.exam_name} in ${week.days_left} ${week.days_left === 1 ? "day" : "days"}` : "No exam date yet"}
      >
        <button className="btn btn-ghost" onClick={() => downloadIcs(course)}>Add to my calendar</button>
      </HeadBar>

      {week.active && <ExamWeek course={course} week={week} onTaken={load} />}

      <div className="grid-main">
        <section className="card">
          <div className="spread" style={{ marginBottom: 14 }}>
            <button className="btn btn-ghost" onClick={() => move(-1)} aria-label="Previous month">←</button>
            <p className="h2" style={{ margin: 0 }}>{title}</p>
            <button className="btn btn-ghost" onClick={() => move(1)} aria-label="Next month">→</button>
          </div>
          <div className="cal-grid" role="grid" aria-label={title}>
            {WEEKDAYS.map((w) => <span key={w} className="cal-head mono">{w}</span>)}
            {days.map((d) => {
              const k = iso(d);
              const evs = byDay[k] || [];
              const kinds = [...new Set(evs.map((e) => e.kind))];
              return (
                <button
                  key={k}
                  role="gridcell"
                  className={`cal-day ${d.getMonth() !== cursor.m ? "out" : ""} ${k === today ? "today" : ""} ${k === picked ? "picked" : ""} ${kinds.includes("exam") ? "exam" : ""}`}
                  onClick={() => setPicked(k)}
                  aria-label={`${d.toDateString()}${evs.length ? `, ${evs.length} ${evs.length === 1 ? "item" : "items"}` : ""}`}
                >
                  <span>{d.getDate()}</span>
                  <span className="cal-dots">{kinds.map((kd) => <i key={kd} className={`dot ${kd}`} />)}</span>
                </button>
              );
            })}
          </div>
          <div className="row cal-legend">
            {Object.entries(KIND).map(([k, [label]]) => (
              <span key={k} className="faint small"><i className={`dot ${k}`} /> {label}</span>
            ))}
          </div>
        </section>

        <aside className="stack">
          <div className="card">
            <p className="mono" style={{ marginTop: 0 }}>
              {picked === today ? "Today" : new Date(picked + "T00:00").toLocaleDateString(undefined, { weekday: "long", month: "short", day: "numeric" })}
            </p>
            {pickedEvents.length === 0 && <p className="faint" style={{ marginBottom: 0 }}>Nothing on this day.</p>}
            {pickedEvents.map((e, i) => (
              <div key={i} className="cal-event">
                <span className={`chip ${KIND[e.kind][1]}`}>{KIND[e.kind][0]}</span>
                {e.concept_id && e.kind !== "taught" ? (
                  <Link to={`/c/${course.id}/teach?concept=${e.concept_id}${e.kind === "review" || e.kind === "forgetting" ? "&kind=recheck" : ""}`}>{e.title}</Link>
                ) : e.session_id ? (
                  <Link to={`/c/${course.id}/feedback/${e.session_id}`}>{e.title}</Link>
                ) : (
                  <span>{e.title}</span>
                )}
              </div>
            ))}
          </div>
          <div className="card">
            <p className="mono" style={{ marginTop: 0 }}>Reminders</p>
            <label className="label mono" htmlFor="cal-exam">Exam date</label>
            <input
              id="cal-exam"
              type="date"
              className="input"
              value={course.exam_date || ""}
              onChange={async (e) => e.target.value && setCourse(await api(`/courses/${course.id}`, { method: "PATCH", body: { exam_date: e.target.value } }))}
            />
            <p className="faint small" style={{ marginBottom: 0 }}>
              "Add to my calendar" downloads a file for Google, Apple or Outlook calendar with your reviews, study plan and exam. Reviews and the exam get a 9am reminder.
              {week.plan_locked && " Study plan days come with the paid plan."}
            </p>
          </div>
        </aside>
      </div>
    </main>
  );
}

function ExamWeek({ course, week, onTaken }) {
  const { byKey } = useRoster();
  const [exam, setExam] = useState(null);
  const [busy, setBusy] = useState(false);
  const last = week.practice.at(-1);

  async function take() {
    setBusy(true);
    try {
      setExam(await api(`/courses/${course.id}/practice-exam`, { method: "POST" }));
      onTaken();
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="card exam-week">
      <div className="spread" style={{ flexWrap: "wrap", gap: 12 }}>
        <div>
          <p className="mono" style={{ margin: 0 }}>Exam week</p>
          <p className="h2" style={{ margin: "6px 0 0" }}>
            {week.days_left === 0 ? `${week.exam_name} is today. Good luck!` : `${week.exam_name} in ${week.days_left} ${week.days_left === 1 ? "day" : "days"}`}
          </p>
          <p className="faint small" style={{ margin: "6px 0 0" }}>
            {week.today.length ? `Today: ${week.today.map((t) => t.concept).join(", ")}.` : "Reviews first, then anything your class missed."}
            {last && ` Last practice exam: ${last.score}%.`}
          </p>
        </div>
        <button className="btn btn-primary" onClick={take} disabled={busy}>{busy ? "Class is writing…" : exam ? "Give another practice exam" : "Give the class a practice exam"}</button>
      </div>

      {exam && (
        <div className="exam-result">
          <div className="row" style={{ alignItems: "baseline", gap: 12 }}>
            <span className="progress-big" style={{ margin: 0 }}>{exam.score}%</span>
            <span className="faint">{exam.questions} questions. Each student answers from what you taught them.</span>
          </div>
          {exam.weak.length > 0 && (
            <div className="notice" style={{ margin: "12px 0" }}>
              Teach these again: {exam.weak.map((w, i) => (
                <span key={w.concept_id}>
                  {i > 0 && ", "}
                  <Link to={`/c/${course.id}/teach?concept=${w.concept_id}`}>{w.concept}</Link> ({w.missed.join(", ")})
                </span>
              ))}
            </div>
          )}
          <div className="stack" style={{ gap: 8 }}>
            {[...exam.items].sort((a, b) => ORDER[a.result] - ORDER[b.result]).slice(0, 12).map((it, i) => {
              const st = byKey[it.student];
              return (
                <div key={i} className={`exam-item ${it.result}`}>
                  {st && <KidChip student={st} size={26} mood={it.result === "wrong" ? "confused" : "happy"} />}
                  <div style={{ minWidth: 0 }}>
                    <p className="small" style={{ margin: 0 }}><b>{it.concept}</b> · {it.question}</p>
                    <p className="faint small" style={{ margin: "2px 0 0" }}>{it.student_name}: “{it.answer}”</p>
                  </div>
                  <span className={`chip ${it.result === "right" ? "ok" : it.result === "half" ? "warn" : "bad"}`}>{it.result === "right" ? "Right" : it.result === "half" ? "Half" : "Wrong"}</span>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </section>
  );
}
