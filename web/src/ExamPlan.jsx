// S12 · Exam plan: day-by-day sessions until the exam, weakest first.
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "./api.js";
import { LimitNotice } from "./Plans.jsx";
import { useCourse } from "./Shell.jsx";
import { Dims, HeadBar, Loading } from "./ui.jsx";

const KIND = { teach: "Teach", retry: "Retry", recheck: "Recheck" };
const HOURS = [0.25, 0.5, 1, 1.5, 2, 3];

function dayLabel(iso, i) {
  if (i === 0) return "Today";
  if (i === 1) return "Tomorrow";
  return new Date(iso + "T00:00").toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric" });
}

function hoursLabel(h) {
  return h < 1 ? `${h * 60} min` : `${h} h`;
}

export default function ExamPlan() {
  const { course, setCourse } = useCourse();
  const [plan, setPlan] = useState(null);
  const [error, setError] = useState("");
  const [limited, setLimited] = useState(false);

  const load = () =>
    api(`/courses/${course.id}/exam-plan`)
      .then((p) => {
        setPlan(p);
        setError("");
      })
      .catch((e) => {
        setError(e.message);
        setLimited(e.data?.code === "plan_limit");
      });

  useEffect(() => {
    load();
  }, [course.id, course.exam_date, course.hours_per_day]);

  const save = async (patch) => setCourse(await api(`/courses/${course.id}`, { method: "PATCH", body: patch }));

  if (error) {
    return (
      <main className="page" style={{ maxWidth: 880 }}>
        <HeadBar title={<>Exam <span className="acc">plan</span></>} />
        {limited ? (
          <LimitNotice message={error} />
        ) : (
          <div className="empty">
            {error} <Link to={`/c/${course.id}/upload`}>Upload materials</Link>
          </div>
        )}
      </main>
    );
  }
  if (!plan) return <Loading />;

  const href = (it) => `/c/${course.id}/teach?concept=${it.concept_id}${it.kind === "teach" ? "" : `&kind=${it.kind}`}`;

  return (
    <main className="page">
      <HeadBar
        title={<>Plan for <span className="acc">{plan.exam_name || "your exam"}</span></>}
        meta={plan.days_left !== null ? `${plan.days_left} days left · ${plan.shown} of ${plan.total} shown` : `${plan.shown} of ${plan.total} shown`}
      />

      <div className="grid-main">
        <section>
          {plan.days.every((d) => !d.items.length) ? (
            <div className="empty">Nothing left to plan. Every concept is shown and no rechecks are due.</div>
          ) : (
            plan.days.map((d, i) => (
              <article key={d.date} className="plan-day">
                <div>
                  <p className="h2" style={{ margin: 0 }}>{dayLabel(d.date, i)}</p>
                  <p className="mono" style={{ marginTop: 6 }}>{d.minutes} min</p>
                </div>
                <div className="stack" style={{ gap: 8 }}>
                  {d.items.length === 0 && <p className="faint" style={{ margin: 0 }}>Rest day</p>}
                  {d.items.map((it) => (
                    <Link key={it.concept_id + it.kind} to={href(it)} className={`plan-item ${i === 0 ? "today" : ""}`}>
                      <span className={`chip ${it.kind === "recheck" ? "warn" : ""}`}>{KIND[it.kind]}</span>
                      <span className="plan-name">{it.concept}</span>
                      {it.focus?.length > 0 && it.kind === "retry" && <span className="faint small">Focus · {it.focus.join(", ")}</span>}
                      <span className="mono" style={{ marginLeft: "auto" }}>{it.minutes} min</span>
                    </Link>
                  ))}
                </div>
              </article>
            ))
          )}
          {!plan.fits && (
            <div className="notice" style={{ marginTop: 20 }}>
              {plan.unscheduled.length} {plan.unscheduled.length === 1 ? "session doesn't" : "sessions don't"} fit before the exam. Add time per day, or start with what's planned.
            </div>
          )}
        </section>

        <aside className="stack">
          <div className="card">
            <p className="mono" style={{ marginTop: 0 }}>Your schedule</p>
            <label className="label mono" htmlFor="exam-date">Exam date</label>
            <input
              id="exam-date"
              type="date"
              className="input"
              value={course.exam_date || ""}
              onChange={(e) => e.target.value && save({ exam_date: e.target.value })}
            />
            <p className="label mono" style={{ marginTop: 18 }}>Time per day</p>
            <div className="hour-pick">
              {HOURS.map((h) => (
                <button key={h} className={course.hours_per_day === h ? "on" : ""} onClick={() => save({ hours_per_day: h })}>
                  {hoursLabel(h)}
                </button>
              ))}
            </div>
            <p className="faint small" style={{ marginBottom: 0 }}>
              {plan.total_minutes} min of work left. Concepts come in prerequisite order; rechecks go first on the day they're due.
            </p>
          </div>
          <div className="card">
            <p className="mono" style={{ marginTop: 0 }}>Where you stand</p>
            {plan.concepts.map((c) => (
              <div key={c.id} className="spread" style={{ padding: "8px 0", borderTop: "1px solid var(--line)" }}>
                <span className={c.status === "locked" ? "faint" : ""}>{c.name}</span>
                <Dims marks={c.dims} />
              </div>
            ))}
          </div>
        </aside>
      </div>
    </main>
  );
}
