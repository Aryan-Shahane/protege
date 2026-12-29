// S6 · Course map: where you stand on every concept, and what to do next.
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "./api.js";
import { useCourse } from "./Shell.jsx";
import { ClassCard } from "./Classroom.jsx";
import { NextCard } from "./Feedback.jsx";
import { Dims, HeadBar, Loading, daysUntil } from "./ui.jsx";

const STATUS_LABEL = { shown: "Shown", in_progress: "In progress", available: "Ready", locked: "Locked", recheck: "Recheck" };

function ConceptCard({ c, courseId }) {
  const cls = ["concept-card", c.up_next && "up-next", c.status === "locked" && "locked"].filter(Boolean).join(" ");
  const label = c.up_next ? "Up next" : STATUS_LABEL[c.status];
  return (
    <Link to={`/c/${courseId}/concept/${c.id}`} className={cls}>
      <span className={`status-tag ${c.up_next ? "on" : ""} ${c.status === "recheck" ? "warn" : ""}`}>{label}</span>
      <div className="concept-name">{c.name}</div>
      <Dims marks={c.dims} />
    </Link>
  );
}

export default function MapPage() {
  const { course } = useCourse();
  const [map, setMap] = useState(null);
  const [plan, setPlan] = useState(null);

  useEffect(() => {
    api(`/courses/${course.id}/concepts`).then(setMap);
    api(`/courses/${course.id}/next`).then(setPlan).catch(() => setPlan(null));
  }, [course.id]);

  if (!map) return <Loading />;

  if (!map.total) {
    return (
      <main className="page">
        <HeadBar title={<>Your understanding <span className="acc">map</span></>} meta={course.unit || course.name} />
        <div className="empty">
          <p className="h2" style={{ color: "var(--text)" }}>No concepts yet</p>
          <p>Upload your slides or notes and we'll build the map from them.</p>
          <Link className="btn btn-primary" to={`/c/${course.id}/upload`}>Upload materials</Link>
        </div>
      </main>
    );
  }

  const next = map.concepts.find((c) => c.up_next);
  const due = new Set((plan?.rechecks_due || []).map((r) => r.concept_id));
  const concepts = map.concepts.map((c) => (due.has(c.id) && c.status === "shown" ? { ...c, status: "recheck" } : c));
  const days = daysUntil(course.exam_date);

  return (
    <main className="page">
      <HeadBar title={<>Your understanding <span className="acc">map</span></>} meta={course.unit || course.name}>
        <span className="mono"><b className="stat">{String(map.explained).padStart(2, "0")}/{String(map.total).padStart(2, "0")}</b> explained</span>
        {plan?.retained > 0 && <span className="mono"><b className="stat">{String(plan.retained).padStart(2, "0")}</b> retained</span>}
        {days !== null && <span className="mono"><b className="stat">{String(days).padStart(2, "0")}</b> days to {course.exam_name || "exam"}</span>}
      </HeadBar>

      {!map.map_confirmed && (
        <div className="notice">
          You haven't reviewed this map yet. <Link to={`/c/${course.id}/review`}>Review it</Link> to rename or remove concepts.
        </div>
      )}

      <div className="grid-main">
        <section className="card">
          <div className="spread" style={{ marginBottom: 20 }}>
            <h2 className="h2">Concept map</h2>
            <div className="row legend">
              <span><i className="dim shown sm" /> Shown</span>
              <span><i className="dim partial sm" /> Partial</span>
              <span><i className="dim not_yet sm" /> Not yet</span>
            </div>
          </div>
          <div className="map-cols">
            {map.groups.map((g) => (
              <div key={g.index} className="map-col">
                <p className="mono"><span className="acc-mono">{String(g.index + 1).padStart(2, "0")}</span> {g.label}</p>
                {concepts.filter((c) => c.group_index === g.index).map((c) => (
                  <ConceptCard key={c.id} c={c} courseId={course.id} />
                ))}
              </div>
            ))}
          </div>
          <p className="faint small" style={{ marginTop: 20, marginBottom: 0 }}>
            Left to right in prerequisite order. A concept unlocks when you can explain and apply the ones before it. C·A·R·T = Comprehension, Application, Reasoning, Transfer.
          </p>
        </section>

        <aside className="stack">
          {plan?.next && plan.next.kind !== "teach" ? (
            <NextCard next={plan.next} courseId={course.id} />
          ) : next ? (
            <div className="card-accent">
              <p className="mono" style={{ marginTop: 0 }}>Up next</p>
              <p className="h-display" style={{ fontSize: 40 }}>{next.name}</p>
              {next.summary && <p className="serif" style={{ fontSize: 19, lineHeight: 1.3 }}>{next.summary}</p>}
              <Link className="btn btn-dark" to={`/c/${course.id}/teach?concept=${next.id}`}>Teach the class <span aria-hidden="true">→</span></Link>
            </div>
          ) : (
            <div className="card-accent">
              <p className="mono" style={{ marginTop: 0 }}>All explained</p>
              <p className="h2">Every concept on this map is shown. Rechecks will keep it fresh.</p>
            </div>
          )}
          <ClassCard courseId={course.id} />
          {plan?.rechecks_due?.length > 0 && (
            <div className="card">
              <p className="mono" style={{ marginTop: 0 }}>Rechecks due</p>
              {plan.rechecks_due.map((r) => (
                <div key={r.concept_id} className="spread" style={{ marginTop: 12 }}>
                  <span>{r.concept} <span className="faint small">· {r.days_since} days ago</span></span>
                  <Link className="btn-link" to={`/c/${course.id}/teach?concept=${r.concept_id}&kind=recheck`}>Start</Link>
                </div>
              ))}
            </div>
          )}
          <div className="card">
            <p className="mono" style={{ marginTop: 0 }}>By dimension</p>
            {Object.entries(map.by_dimension).map(([d, v]) => (
              <div key={d} className="bar-row">
                <div className="spread"><span>{v.name}</span><span className="mono">{String(v.shown).padStart(2, "0")} / {String(map.total).padStart(2, "0")}</span></div>
                <div className="bar"><span style={{ width: `${(100 * v.shown) / map.total}%` }} /></div>
              </div>
            ))}
          </div>
        </aside>
      </div>
    </main>
  );
}
