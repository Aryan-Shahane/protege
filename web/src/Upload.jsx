// S3 · Upload materials.
import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "./api.js";
import { useCourse } from "./Shell.jsx";
import { HeadBar } from "./ui.jsx";
import { SlideViewer } from "./Slides.jsx";

const STATUS = {
  ready: ["Ready", "ok"],
  needs_ocr: ["Photo · text reading not connected yet", "warn"],
  empty: ["No readable text", "warn"],
};

export default function Upload() {
  const { course } = useCourse();
  const navigate = useNavigate();
  const inputRef = useRef(null);
  const [files, setFiles] = useState([]);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [dragging, setDragging] = useState(false);
  const [paste, setPaste] = useState({ open: false, title: "", text: "" });
  const [role, setRole] = useState("slides"); // what the next upload is
  const [questions, setQuestions] = useState([]);
  const [concepts, setConcepts] = useState([]);
  const [viewer, setViewer] = useState(null);

  const load = () =>
    Promise.all([
      api(`/courses/${course.id}/materials`).then(setFiles),
      api(`/courses/${course.id}/past-questions`).then(setQuestions),
      api(`/courses/${course.id}/concepts`).then((m) => setConcepts(m.concepts || [])).catch(() => setConcepts([])),
    ]);
  useEffect(() => {
    load();
  }, [course.id]);

  async function run(label, fn) {
    setBusy(label);
    setError("");
    try {
      await fn();
      await load();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy("");
    }
  }

  function upload(list) {
    if (!list?.length) return;
    const form = new FormData();
    [...list].forEach((f) => form.append("files", f));
    form.append("role", role);
    run("upload", () => api(`/courses/${course.id}/materials`, { method: "POST", form }));
  }

  const readable = files.some((f) => f.status === "ready" && f.role !== "exam");
  const exam = role === "exam";

  return (
    <main className="page" style={{ maxWidth: 980 }}>
      <HeadBar title={<>Upload your <span className="acc">materials</span></>} meta={`${course.name} · Step 2 of 3`} />

      <div className="grid-main">
        <section className="stack">
          <div
            className={`dropzone ${dragging ? "dragging" : ""}`}
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragging(false);
              upload(e.dataTransfer.files);
            }}
          >
            <div className="seg role-seg" role="group" aria-label="What you're adding">
              <button type="button" className={!exam ? "on" : ""} onClick={() => setRole("slides")}>Slides & notes</button>
              <button type="button" className={exam ? "on" : ""} onClick={() => setRole("exam")}>Past exam or quiz</button>
            </div>
            <p className="h2" style={{ marginBottom: 6 }}>{exam ? "Drop a past exam, practice test or quiz" : "Drop slides, notes or a study guide"}</p>
            <p className="muted small" style={{ marginTop: 0 }}>
              {exam
                ? "We split it into questions and link each to a concept. Real questions come first in your quizzes, and the professor works through one in the lecture. Include the answer key if you have it. Only upload what your course allows you to use."
                : "PDF, .txt or .md, up to 20 MB each. Photos of notes are stored, but reading them needs a service that isn't connected yet."}
            </p>
            <div className="row" style={{ justifyContent: "center", marginTop: 16 }}>
              <button className="btn btn-primary" onClick={() => inputRef.current?.click()} disabled={!!busy}>
                {busy === "upload" ? "Uploading…" : "Choose files"}
              </button>
              <button className="btn btn-ghost" onClick={() => setPaste({ ...paste, open: !paste.open })}>Paste text</button>
            </div>
            <input
              ref={inputRef}
              type="file"
              multiple
              accept=".pdf,.txt,.md,.png,.jpg,.jpeg,.heic,.webp"
              hidden
              onChange={(e) => {
                upload(e.target.files);
                e.target.value = "";
              }}
            />
          </div>

          {paste.open && (
            <form
              className="card"
              onSubmit={(e) => {
                e.preventDefault();
                run("paste", () =>
                  api(`/courses/${course.id}/materials/text`, { method: "POST", body: { title: paste.title || (exam ? "Pasted quiz" : "Pasted notes"), text: paste.text, role } })
                ).then(() => setPaste({ open: false, title: "", text: "" }));
              }}
            >
              <div className="field">
                <label className="label mono" htmlFor="ptitle">Title</label>
                <input id="ptitle" className="input" placeholder="Week 7 notes" value={paste.title} onChange={(e) => setPaste({ ...paste, title: e.target.value })} />
              </div>
              <div className="field">
                <label className="label mono" htmlFor="ptext">Text</label>
                <textarea id="ptext" className="input" rows={8} value={paste.text} onChange={(e) => setPaste({ ...paste, text: e.target.value })} required minLength={20} />
              </div>
              <button className="btn btn-primary" disabled={!!busy}>Add text</button>
            </form>
          )}

          {error && <p className="error" role="alert">{error}</p>}

          <div className="card" style={{ padding: 0 }}>
            <div className="spread" style={{ padding: "18px 24px", borderBottom: "1px solid var(--line)" }}>
              <span className="mono">Your files · {files.length}</span>
              {!files.length && (
                <button className="btn-link" onClick={() => run("sample", () => api(`/courses/${course.id}/materials/sample`, { method: "POST" }))}>
                  No files handy? Use sample statistics notes
                </button>
              )}
            </div>
            {files.length === 0 ? (
              <p className="muted" style={{ padding: "24px" }}>Nothing yet.</p>
            ) : (
              files.map((f) => {
                const [label, tone] = STATUS[f.status] || [f.status, ""];
                return (
                  <div key={f.id} className="file-row">
                    <div>
                      <div>{f.filename}</div>
                      <div className="faint small">
                        {f.page_count ? `${f.page_count} page${f.page_count === 1 ? "" : "s"}` : f.kind}
                        {f.page_count > 0 && (
                          <>
                            {" · "}
                            <button className="btn-link small" onClick={() => run("role", () => api(`/materials/${f.id}`, { method: "PATCH", body: { role: f.role === "exam" ? "slides" : "exam" } }))}>
                              {f.role === "exam" ? "It's slides, not an exam" : "It's a past exam"}
                            </button>
                          </>
                        )}
                      </div>
                    </div>
                    <div className="row">
                      {f.role === "exam" ? (
                        <span className="chip exam-chip">Past exam · {f.question_count || 0} question{f.question_count === 1 ? "" : "s"}</span>
                      ) : (
                        <span className={`chip ${tone}`}>{label}</span>
                      )}
                      {f.role !== "exam" && f.page_count > 0 && (
                        <button className="btn-link" onClick={() => setViewer({ materialId: f.id, page: 1 })}>View</button>
                      )}
                      <button className="btn-link" onClick={() => run("delete", () => api(`/materials/${f.id}`, { method: "DELETE" }))} aria-label={`Remove ${f.filename}`}>
                        Remove
                      </button>
                    </div>
                  </div>
                );
              })
            )}
          </div>
          {questions.length > 0 && <PastQuestions questions={questions} concepts={concepts} onLink={(id, cid) => run("link", () => api(`/past-questions/${id}`, { method: "PATCH", body: { concept_id: cid } }))} />}
        </section>
        {viewer && <SlideViewer courseId={course.id} start={viewer} onClose={() => setViewer(null)} />}

        <aside className="card stack">
          <p className="mono" style={{ margin: 0 }}>What happens next</p>
          <p style={{ margin: 0 }}>We read your files and pull out the concepts, in the order they build on each other. You'll review the map before you start.</p>
          <p className="faint small" style={{ margin: 0 }}>Your files stay private to your account and are only used to build your map and quote your materials back to you.</p>
          <button
            className="btn btn-primary"
            disabled={!readable || !!busy}
            onClick={() =>
              run("build", () => api(`/courses/${course.id}/concepts/extract`, { method: "POST" })).then(() => navigate(`/c/${course.id}/review`))
            }
          >
            {busy === "build" ? "Building your map…" : "Build my concept map"} <span aria-hidden="true">→</span>
          </button>
        </aside>
      </div>
    </main>
  );
}


function PastQuestions({ questions, concepts, onLink }) {
  const linked = questions.filter((q) => q.concept_id).length;
  return (
    <div className="card" style={{ padding: 0 }}>
      <div className="spread" style={{ padding: "18px 24px", borderBottom: "1px solid var(--line)" }}>
        <span className="mono">Past exam questions · {questions.length}</span>
        <span className="faint small">{linked} linked to a concept{concepts.length ? "" : " · build your map to link them"}</span>
      </div>
      {questions.map((q) => (
        <div key={q.id} className="pq-row">
          <div className="pq-meta mono">Q{q.number}{q.section ? ` · ${q.section}` : ""} · p. {q.page}{q.options.length ? ` · ${q.options.length} choices` : " · written"}{q.has_answer ? " · has answer" : ""}</div>
          <div className="pq-text">{q.text}</div>
          {concepts.length > 0 && (
            <select className="input pq-select" value={q.concept_id || ""} onChange={(e) => onLink(q.id, e.target.value ? Number(e.target.value) : null)} aria-label={`Concept for question ${q.number}`}>
              <option value="">Not linked</option>
              {concepts.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
          )}
        </div>
      ))}
    </div>
  );
}
