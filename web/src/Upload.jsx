// S3 · Upload materials.
import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "./api.js";
import { useCourse } from "./Shell.jsx";
import { HeadBar } from "./ui.jsx";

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

  const load = () => api(`/courses/${course.id}/materials`).then(setFiles);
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
    run("upload", () => api(`/courses/${course.id}/materials`, { method: "POST", form }));
  }

  const readable = files.some((f) => f.status === "ready");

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
            <p className="h2" style={{ marginBottom: 6 }}>Drop slides, notes or a study guide</p>
            <p className="muted small" style={{ marginTop: 0 }}>PDF, .txt or .md, up to 20 MB each. Photos of notes are stored, but reading them needs a service that isn't connected yet.</p>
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
                  api(`/courses/${course.id}/materials/text`, { method: "POST", body: { title: paste.title || "Pasted notes", text: paste.text } })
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
                      <div className="faint small">{f.page_count ? `${f.page_count} page${f.page_count === 1 ? "" : "s"}` : f.kind}</div>
                    </div>
                    <div className="row">
                      <span className={`chip ${tone}`}>{label}</span>
                      <button className="btn-link" onClick={() => run("delete", () => api(`/materials/${f.id}`, { method: "DELETE" }))} aria-label={`Remove ${f.filename}`}>
                        Remove
                      </button>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </section>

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
