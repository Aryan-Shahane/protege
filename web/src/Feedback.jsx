// S9 · Session feedback from the evaluator.
import { useEffect, useState } from "react";
import { Link, Navigate, useParams } from "react-router-dom";
import { api } from "./api.js";
import { useCourse } from "./Shell.jsx";
import ChallengeDialog from "./ChallengeDialog.jsx";
import { KidChip, useRoster } from "./Classmate.jsx";
import { Dims, HeadBar, Loading } from "./ui.jsx";

const MARK = { shown: ["Shown", "ok"], partial: ["Partial", "warn"], not_yet: ["Not yet", ""] };
const CHALLENGE = { under_review: "Under review", upheld: "Upheld", changed: "Changed" };

// /feedback with no session: open the most recent one.
export function LatestFeedback() {
  const { course } = useCourse();
  const [id, setId] = useState(undefined);
  useEffect(() => {
    api(`/courses/${course.id}/feedback/latest`).then((r) => setId(r.session_id));
  }, [course.id]);
  if (id === undefined) return <Loading />;
  if (id) return <Navigate to={`/c/${course.id}/feedback/${id}`} replace />;
  return (
    <main className="page" style={{ maxWidth: 880 }}>
      <HeadBar title="Feedback" />
      <div className="empty">
        Feedback appears here after your first teaching session. <Link to={`/c/${course.id}/teach`}>Teach the class</Link>
      </div>
    </main>
  );
}

export function NextCard({ next, courseId }) {
  if (!next) return null;
  return (
    <div className="card-accent">
      <p className="mono" style={{ marginTop: 0 }}>Next{next.targets ? ` · targets ${next.targets}` : ""}</p>
      <p className="h-display" style={{ fontSize: 30, lineHeight: 1.08 }}>{next.title}</p>
      <p style={{ margin: "12px 0 20px" }}>{next.body}</p>
      <Link className="btn btn-dark" to={next.href.replace(":course", courseId)}>{next.cta} <span aria-hidden="true">→</span></Link>
    </div>
  );
}

export default function Feedback() {
  const { course } = useCourse();
  const { sessionId } = useParams();
  const [fb, setFb] = useState(null);
  const [error, setError] = useState("");
  const [challenging, setChallenging] = useState(null);
  const { roster } = useRoster();
  const askerOf = (dim) => roster.find((r) => r.dimension === dim);

  const load = () => api(`/sessions/${sessionId}/feedback`).then(setFb).catch((e) => setError(e.message));

  useEffect(() => {
    setFb(null);
    load();
  }, [sessionId]);

  if (error) return <main className="page"><div className="empty">{error}</div></main>;
  if (!fb) return <Loading />;

  return (
    <main className="page">
      <HeadBar
        title={<>Feedback on <span className="acc">{fb.concept.name}</span></>}
        meta={`Session ${String(fb.number).padStart(2, "0")} · ${fb.shown} of 4 shown`}
      >
        <Dims marks={fb.marks} size="lg" />
      </HeadBar>

      <div className="grid-main">
        <section>
          {fb.dimensions.map((d, i) => {
            const [label, tone] = MARK[d.mark];
            return (
              <article key={d.key} className="fb-row">
                <span className="mono">{String(i + 1).padStart(2, "0")}</span>
                <div>
                  <h2 className="h1" style={{ fontSize: 24 }}>{d.name}</h2>
                  {askerOf(d.key) && (
                    <div className="row asker-row">
                      <KidChip student={askerOf(d.key)} size={26} mood={d.mark === "shown" ? "happy" : d.mark === "partial" ? "confused" : "idle"} />
                      <span className="small muted">{askerOf(d.key).name}{d.mark === "shown" ? " got it" : d.mark === "partial" ? " half gets it" : " is still lost"}</span>
                    </div>
                  )}
                  <div className="row" style={{ marginTop: 10, gap: 8 }}>
                    <span className={`chip ${tone}`}>{label}</span>
                    <span className="mono">Confidence · {d.confidence}</span>
                  </div>
                </div>
                <div>
                  <p className="muted" style={{ marginTop: 0 }}>{d.rationale}</p>
                  {d.evidence && <blockquote className="quote">“{d.evidence}”</blockquote>}
                  {fb.challenges[d.key] ? (
                    <div className="challenge-note">
                      <span className={`chip ${fb.challenges[d.key].status === "changed" ? "ok" : ""}`}>{CHALLENGE[fb.challenges[d.key].status]}</span>
                      <span className="muted small">{fb.challenges[d.key].note}</span>
                    </div>
                  ) : (
                    d.mark !== "shown" && (
                      <button className="btn-link" onClick={() => setChallenging(d)}>Think this is wrong? Challenge it</button>
                    )
                  )}
                </div>
              </article>
            );
          })}
        </section>

        <aside className="stack">
          <NextCard next={fb.next} courseId={course.id} />
          {fb.misconceptions.length > 0 && (
            <div className="card">
              <p className="mono" style={{ marginTop: 0 }}>Misconceptions</p>
              {fb.misconceptions.map((m) => (
                <div key={m.key} className="row" style={{ alignItems: "flex-start", marginTop: 12 }}>
                  <span className={`chip ${m.status === "open" ? "warn" : ""}`}>{m.status === "open" ? "Open" : "Fixed"}</span>
                  <span className={m.status === "fixed" ? "struck" : ""}>“{m.label}”</span>
                </div>
              ))}
            </div>
          )}
          {fb.recheck_due && (
            <p className="muted small" style={{ margin: 0 }}>
              Retention recheck scheduled for {new Date(fb.recheck_due).toLocaleDateString(undefined, { weekday: "long", month: "short", day: "numeric" })}.
            </p>
          )}
          <div className="row" style={{ gap: 10, flexWrap: "wrap" }}>
            <Link className="btn btn-ghost" to={`/c/${course.id}/teach?concept=${fb.concept.id}&kind=retry`}>Retry session</Link>
            <Link className="btn btn-ghost" to={`/c/${course.id}/teach?session=${fb.session_id}`}>Read the transcript</Link>
            <Link className="btn btn-ghost" to={`/c/${course.id}/map`}>Back to map</Link>
          </div>
          <p className="mono" style={{ lineHeight: 1.8 }}>
            Scored separately from the class · Rubric {fb.rubric_version}
            <br />
            Practice feedback, not a grade
          </p>
        </aside>
      </div>
      {challenging && (
        <ChallengeDialog
          sessionId={fb.session_id}
          dim={challenging}
          onClose={() => setChallenging(null)}
          onDone={() => {
            setChallenging(null);
            load();
          }}
        />
      )}
    </main>
  );
}
