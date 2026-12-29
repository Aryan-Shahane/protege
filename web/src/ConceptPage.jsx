// S7 · Concept page: a short explanation from your materials, then teach it.
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "./api.js";
import { useCourse } from "./Shell.jsx";
import { Dims, HeadBar, Loading } from "./ui.jsx";

const DIM_NAMES = { C: "Comprehension", A: "Application", R: "Reasoning", T: "Transfer" };
const MARK = { shown: "Shown", partial: "Partial", not_yet: "Not yet" };

export default function ConceptPage() {
  const { course } = useCourse();
  const { conceptId } = useParams();
  const [c, setC] = useState(null);

  useEffect(() => {
    setC(null);
    api(`/concepts/${conceptId}`).then(setC);
  }, [conceptId]);

  if (!c) return <Loading />;
  const locked = c.status === "locked";
  const ex = c.explanation;

  return (
    <main className="page">
      <HeadBar title={<>{c.name}</>} meta={c.group_label}>
        <Dims marks={c.dims} size="lg" />
      </HeadBar>

      <div className="grid-main">
        <section className="stack">
          <div className="card">
            <p className="mono" style={{ marginTop: 0 }}>In short</p>
            <p style={{ fontSize: 19, lineHeight: 1.45, margin: 0 }}>{ex.text}</p>
            {ex.quote && (
              <>
                <hr className="divider" />
                <p className="mono" style={{ marginTop: 0 }}>From your materials</p>
                <blockquote className="quote">“{ex.quote}”</blockquote>
                {(ex.source.material || ex.source.page) && (
                  <p className="faint small" style={{ margin: 0 }}>
                    {ex.source.material}{ex.source.page ? ` · p. ${ex.source.page}` : ""}
                  </p>
                )}
              </>
            )}
          </div>

          <div className="card">
            <p className="mono" style={{ marginTop: 0 }}>Where you stand</p>
            <div className="dim-table">
              {Object.entries(c.dims).map(([d, v]) => (
                <div key={d} className="spread dim-row">
                  <span className="row"><span className={`dim ${v}`}>{d}</span> {DIM_NAMES[d]}</span>
                  <span className="mono">{MARK[v]}</span>
                </div>
              ))}
            </div>
          </div>
        </section>

        <aside className="stack">
          <div className="card-accent">
            <p className="mono" style={{ marginTop: 0 }}>{locked ? "Locked" : "Teach it"}</p>
            {locked ? (
              <p className="h2">First explain: {c.prereqs.map((p) => p.name).join(", ")}.</p>
            ) : (
              <>
                <p className="h2" style={{ marginBottom: 18 }}>Teach {c.name} to your class. They'll ask about:</p>
                <ol className="ask-list">
                  {c.questions.map((q) => <li key={q.key}>{q.label}</li>)}
                </ol>
                <Link className="btn btn-dark" to={`/c/${course.id}/teach?concept=${c.id}`}>Teach the class <span aria-hidden="true">→</span></Link>
              </>
            )}
          </div>
          {c.prereqs.length > 0 && (
            <div className="card">
              <p className="mono" style={{ marginTop: 0 }}>Builds on</p>
              {c.prereqs.map((p) => (
                <p key={p.id} style={{ margin: "6px 0" }}><Link to={`/c/${course.id}/concept/${p.id}`}>{p.name}</Link></p>
              ))}
            </div>
          )}
          {c.sessions.length > 0 && (
            <div className="card">
              <p className="mono" style={{ marginTop: 0 }}>Your sessions</p>
              {c.sessions.map((s) => (
                <p key={s.id} style={{ margin: "6px 0" }} className="small">
                  <Link to={s.status === "active" ? `/c/${course.id}/teach?session=${s.id}` : `/c/${course.id}/feedback/${s.id}`}>
                    {new Date(s.started_at).toLocaleDateString()} · {s.kind}{s.status === "active" ? " · in progress" : ""}
                  </Link>
                </p>
              ))}
            </div>
          )}
        </aside>
      </div>
    </main>
  );
}
