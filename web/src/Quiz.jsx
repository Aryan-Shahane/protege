// Professor mode: a quiz or unit test for you and your classmates.
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "./api.js";
import { KidChip, useRoster } from "./Classmate.jsx";
import { useCourse } from "./Shell.jsx";
import { HeadBar, Loading } from "./ui.jsx";
import { SlideViewer } from "./Slides.jsx";

const MARK = { right: ["Right", "ok"], half: ["Half", "warn"], wrong: ["Wrong", "bad"] };
const ORDINAL = ["", "1st", "2nd", "3rd", "4th", "5th"];

export default function Quiz() {
  const { course } = useCourse();
  const { quizId } = useParams();
  const { byKey } = useRoster();
  const [q, setQ] = useState(null);
  const [answers, setAnswers] = useState({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [viewer, setViewer] = useState(null);
  const [allFiles, setAllFiles] = useState(null);
  useEffect(() => {
    api(`/courses/${course.id}/materials`).then((f) => setAllFiles(f.filter((m) => m.page_count > 0))).catch(() => setAllFiles([]));
  }, [course.id]);

  useEffect(() => {
    api(`/quizzes/${quizId}`).then(setQ).catch((e) => setError(e.message));
  }, [quizId]);

  if (error) return <main className="page"><div className="empty">{error}</div></main>;
  if (!q) return <Loading />;

  const left = q.questions.filter((x) => !(answers[x.id] || "").trim()).length;

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    try {
      setQ(await api(`/quizzes/${q.id}/submit`, { method: "POST", body: { answers } }));
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  const result = q.submitted ? Object.fromEntries(q.results.map((r) => [r.id, r])) : {};
  const board = q.submitted
    ? [{ key: "you", name: "You", score: q.score }, ...q.classmates].sort((a, b) => b.score - a.score)
    : [];

  return (
    <main className="page" style={{ maxWidth: 900 }}>
      {viewer && <SlideViewer courseId={course.id} start={viewer} files={allFiles} onClose={() => setViewer(null)} />}
      <HeadBar title={<>{q.kind === "test" ? "Unit" : "Pop"} <span className="acc">{q.kind === "test" ? "test" : "quiz"}</span></>} meta={q.title}>
        <Link className="btn btn-ghost" to={`/c/${course.id}/lecture`}>All lectures</Link>
      </HeadBar>

      {q.submitted && (
        <section className="card quiz-score">
          <div>
            <p className="mono" style={{ margin: 0 }}>Your score</p>
            <p className="quiz-big">{q.score}%</p>
            <p className="faint" style={{ margin: 0 }}>You placed {ORDINAL[q.rank]} of 5 in the class.</p>
          </div>
          <div className="scoreboard">
            {board.map((r) => {
              const st = byKey[r.key];
              return (
                <div key={r.key} className={`score-row ${r.key === "you" ? "me" : ""}`}>
                  {st ? <KidChip student={st} size={28} mood={r.score >= 70 ? "happy" : "confused"} /> : <span className="you-dot">You</span>}
                  <span className="score-name">{r.name}</span>
                  <span className="score-bar"><span style={{ width: `${r.score}%` }} /></span>
                  <span className="mono">{r.score}%</span>
                </div>
              );
            })}
          </div>
        </section>
      )}

      <form className="stack" onSubmit={submit}>
        {q.questions.map((x, i) => {
          const r = result[x.id];
          return (
            <fieldset key={x.id} className={`card quiz-q ${r ? r.mark : ""}`} disabled={q.submitted}>
              <legend className="sr-only">Question {i + 1}</legend>
              <div className="spread">
                <span className="mono">{i + 1} · {x.concept}</span>
                {r && <span className={`chip ${MARK[r.mark][1]}`}>{MARK[r.mark][0]}</span>}
              </div>
              {x.source && (
                <p className="mono quiz-source">
                  From your past exam · {x.source}
                  {x.material_id && <> · <button type="button" className="btn-link" onClick={() => setViewer({ materialId: x.material_id, page: x.page })}>see the original page</button></>}
                </p>
              )}
              <p className="quiz-prompt">{x.prompt}</p>
              {x.type === "mc" ? (
                <div className="quiz-options">
                  {x.options.map((o) => {
                    const picked = q.submitted ? r.given === o : answers[x.id] === o;
                    const correct = q.submitted && r.answer === o;
                    return (
                      <label key={o} className={`quiz-option ${picked ? "picked" : ""} ${correct ? "correct" : ""}`}>
                        <input type="radio" name={`q${x.id}`} value={o} checked={picked} onChange={() => setAnswers({ ...answers, [x.id]: o })} />
                        <span>{o}</span>
                      </label>
                    );
                  })}
                </div>
              ) : (
                <textarea className="input" rows={3} value={q.submitted ? r.given : answers[x.id] || ""} onChange={(e) => setAnswers({ ...answers, [x.id]: e.target.value })} placeholder="Answer in your own words…" />
              )}
              {r && <p className="faint small" style={{ marginBottom: 0 }}>{r.explain}</p>}
            </fieldset>
          );
        })}
        {!q.submitted ? (
          <div className="row" style={{ justifyContent: "flex-end", alignItems: "center", gap: 12 }}>
            {left > 0 && <span className="faint small">{left} unanswered</span>}
            <button className="btn btn-primary" disabled={busy}>Hand it in</button>
          </div>
        ) : (
          q.concept_id && (
            <div className="row" style={{ justifyContent: "flex-end", gap: 8 }}>
              <Link className="btn btn-ghost" to={`/c/${course.id}/lecture?concept=${q.concept_id}`}>Sit in again</Link>
              <Link className="btn btn-primary" to={`/c/${course.id}/teach?concept=${q.concept_id}`}>Swap back and teach it</Link>
            </div>
          )
        )}
      </form>
    </main>
  );
}
