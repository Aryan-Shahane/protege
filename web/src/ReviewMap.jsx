// S4 · Review the concept map before studying.
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "./api.js";
import { useCourse } from "./Shell.jsx";
import { HeadBar, Loading } from "./ui.jsx";

export default function ReviewMap() {
  const { course, reload } = useCourse();
  const navigate = useNavigate();
  const [map, setMap] = useState(null);
  const [editing, setEditing] = useState(null); // concept id
  const [draft, setDraft] = useState("");
  const [adding, setAdding] = useState(null); // group index
  const [error, setError] = useState("");

  const load = () => api(`/courses/${course.id}/concepts`).then(setMap);
  useEffect(() => {
    load();
  }, [course.id]);

  async function act(fn) {
    setError("");
    try {
      await fn();
      await load();
    } catch (err) {
      setError(err.message);
    }
  }

  if (!map) return <Loading />;
  const byId = Object.fromEntries(map.concepts.map((c) => [c.id, c]));

  return (
    <main className="page">
      <HeadBar title={<>Review your <span className="acc">map</span></>} meta={`${map.total} concepts · Step 3 of 3`}>
        <button className="btn btn-ghost" onClick={() => navigate(`/c/${course.id}/upload`)}>{course.mode === "self" ? "Add notes" : "Back to files"}</button>
        <button
          className="btn btn-primary"
          disabled={!map.total}
          onClick={() =>
            act(async () => {
              await api(`/courses/${course.id}/concepts/confirm`, { method: "POST" });
              await reload();
              navigate(`/c/${course.id}/map`);
            })
          }
        >
          Looks right <span aria-hidden="true">→</span>
        </button>
      </HeadBar>

      <p className="muted" style={{ marginTop: -8, marginBottom: 24, maxWidth: 680 }}>
        Concepts are ordered left to right by what builds on what. {course.mode === "self"
          ? "Rename anything, remove what you already know, or add what's missing. Add notes or articles any time and your class will teach from them."
          : "Rename anything that doesn't match how your course says it, remove what's not on your exam, or add what's missing."}
      </p>
      {error && <p className="error" role="alert">{error}</p>}

      <div className="map-cols">
        {map.groups.map((g) => (
          <section key={g.index} className="map-col">
            <p className="mono"><span className="acc-mono">{String(g.index + 1).padStart(2, "0")}</span> {g.label}</p>
            {map.concepts
              .filter((c) => c.group_index === g.index)
              .map((c) => (
                <div key={c.id} className="concept-card">
                  {editing === c.id ? (
                    <form
                      onSubmit={(e) => {
                        e.preventDefault();
                        act(() => api(`/concepts/${c.id}`, { method: "PATCH", body: { name: draft } })).then(() => setEditing(null));
                      }}
                    >
                      <input className="input" value={draft} onChange={(e) => setDraft(e.target.value)} autoFocus aria-label="Concept name" />
                      <div className="row" style={{ marginTop: 8 }}>
                        <button className="btn-link">Save</button>
                        <button type="button" className="btn-link" onClick={() => setEditing(null)}>Cancel</button>
                      </div>
                    </form>
                  ) : (
                    <>
                      <div className="concept-name">{c.name}</div>
                      {c.prereq_ids.length > 0 && (
                        <div className="faint small" style={{ marginTop: 6 }}>
                          Needs: {c.prereq_ids.map((id) => byId[id]?.name).filter(Boolean).join(", ")}
                        </div>
                      )}
                      {c.source_page && <div className="faint small">From your materials, p. {c.source_page}</div>}
                      <div className="row" style={{ marginTop: 10 }}>
                        <button className="btn-link" onClick={() => { setEditing(c.id); setDraft(c.name); }}>Rename</button>
                        <button className="btn-link" onClick={() => act(() => api(`/concepts/${c.id}`, { method: "DELETE" }))}>Remove</button>
                      </div>
                    </>
                  )}
                </div>
              ))}
            {adding === g.index ? (
              <form
                className="concept-card"
                onSubmit={(e) => {
                  e.preventDefault();
                  act(() => api(`/courses/${course.id}/concepts`, { method: "POST", body: { name: draft, group_index: g.index } })).then(() => setAdding(null));
                }}
              >
                <input className="input" placeholder="Concept name" value={draft} onChange={(e) => setDraft(e.target.value)} autoFocus aria-label="New concept name" />
                <div className="row" style={{ marginTop: 8 }}>
                  <button className="btn-link">Add</button>
                  <button type="button" className="btn-link" onClick={() => setAdding(null)}>Cancel</button>
                </div>
              </form>
            ) : (
              <button className="add-concept" onClick={() => { setAdding(g.index); setDraft(""); }}>+ Add concept</button>
            )}
          </section>
        ))}
      </div>
    </main>
  );
}
