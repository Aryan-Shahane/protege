// Your class: the four AI students, what each remembers, and how the class is doing.
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "./api.js";
import { COLORS, Kid, KidChip, renameStudent } from "./Classmate.jsx";
import { useCourse } from "./Shell.jsx";
import { HeadBar, Loading } from "./ui.jsx";

const MEMORY = { solid: ["Remembers", "ok"], shaky: ["Shaky", "warn"], fuzzy: ["Getting fuzzy", "warn"] };

function moodFor(s) {
  if (s.memories.some((m) => m.state === "fuzzy")) return "fuzzy";
  if (s.knows > 0) return "happy";
  if (s.shaky > 0) return "confused";
  return "idle";
}

function NameEditor({ s, onSaved }) {
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState(s.name);
  if (!editing)
    return (
      <div className="row" style={{ gap: 8 }}>
        <h2 className="h1" style={{ fontSize: 28, margin: 0 }}>{s.name}</h2>
        <button className="btn-link" onClick={() => setEditing(true)} aria-label={`Rename ${s.name}`}>Rename</button>
      </div>
    );
  return (
    <form
      className="row"
      style={{ gap: 8 }}
      onSubmit={async (e) => {
        e.preventDefault();
        if (name.trim()) await renameStudent(s.key, name.trim());
        setEditing(false);
        onSaved();
      }}
    >
      <input className="input" style={{ padding: "6px 10px", maxWidth: 160 }} value={name} maxLength={24} autoFocus onChange={(e) => setName(e.target.value)} />
      <button className="btn-link">Save</button>
    </form>
  );
}

export function ClassCard({ courseId }) {
  const [room, setRoom] = useState(null);
  useEffect(() => {
    api(`/courses/${courseId}/classroom`).then(setRoom).catch(() => setRoom(null));
  }, [courseId]);
  if (!room) return null;
  return (
    <Link to={`/c/${courseId}/class`} className="card class-card">
      <div className="spread">
        <p className="mono" style={{ margin: 0 }}>Your class</p>
        <span className="mono">Lv {room.level}</span>
      </div>
      <div className="class-faces">
        {room.students.map((s) => (
          <KidChip key={s.key} student={s} size={44} mood={moodFor(s)} />
        ))}
      </div>
      <p className="small muted" style={{ margin: 0 }}>{room.title}{room.fuzzy.length > 0 ? ` · ${room.fuzzy.length} getting fuzzy` : ""}</p>
    </Link>
  );
}

export default function Classroom() {
  const { course } = useCourse();
  const [room, setRoom] = useState(null);
  const load = () => api(`/courses/${course.id}/classroom`).then(setRoom);

  useEffect(() => {
    load();
  }, [course.id]);

  if (!room) return <Loading />;
  const pct = room.max_xp ? Math.round((100 * room.xp) / room.max_xp) : 0;
  const levelStart = (room.level - 1) * 50;
  const toNext = Math.min(100, Math.round((100 * (room.xp - levelStart)) / 50));

  return (
    <main className="page">
      <HeadBar title={<>Your <span className="acc">class</span></>} meta={`Level ${room.level} · ${room.title}`}>
        <span className="mono"><b className="stat">{pct}%</b> of the course understood</span>
      </HeadBar>

      <div className="grid-main">
        <section className="stack">
          <div className="card">
            <div className="spread">
              <span className="mono">Class level {room.level}</span>
              <span className="mono">{room.xp - levelStart} / 50 xp to level {room.level + 1}</span>
            </div>
            <div className="bar xp-bar"><span style={{ width: `${toNext}%` }} /></div>
            <p className="faint small" style={{ marginBottom: 0 }}>
              A student gains 10 xp when they really get a concept from you, and 4 when it's still shaky. Nothing here is a grade.
            </p>
          </div>

          <div className="student-grid">
            {room.students.map((s) => (
              <article key={s.key} className="card student-card" style={{ "--kid": COLORS[s.color] }}>
                <div className="row" style={{ alignItems: "flex-start", gap: 16 }}>
                  <Kid kid={s.key} color={s.color} mood={moodFor(s)} size={84} title={s.name} />
                  <div style={{ minWidth: 0 }}>
                    <NameEditor s={s} onSaved={load} />
                    <p className="mono" style={{ margin: "6px 0" }}>{s.role} · asks about {s.dim_name}</p>
                    <p className="muted small" style={{ margin: 0 }}>{s.line}</p>
                  </div>
                </div>
                <p className="mono" style={{ margin: "18px 0 8px" }}>
                  Knows {s.knows} of {room.total}{s.shaky ? ` · ${s.shaky} shaky` : ""}
                </p>
                {s.memories.length === 0 ? (
                  <p className="faint small" style={{ margin: 0 }}>Hasn't learned anything from you yet.</p>
                ) : (
                  <ul className="memories">
                    {s.memories.slice(0, 3).map((m) => (
                      <li key={m.concept_id}>
                        <div className="spread">
                          <span className="small" style={{ fontWeight: 500 }}>{m.concept}</span>
                          <span className={`chip ${MEMORY[m.state][1]}`}>{MEMORY[m.state][0]}</span>
                        </div>
                        <p className="serif memory-quote">You said: “{m.quote}”</p>
                      </li>
                    ))}
                  </ul>
                )}
              </article>
            ))}
          </div>
        </section>

        <aside className="stack">
          <div className="card">
            <p className="mono" style={{ marginTop: 0 }}>Needs a refresher</p>
            {room.fuzzy.length === 0 ? (
              <p className="faint small" style={{ marginBottom: 0 }}>Nobody's fuzzy. A week after the class gets a concept, they'll need a quick review.</p>
            ) : (
              room.fuzzy.map((f) => (
                <div key={f.concept_id} className="spread" style={{ marginTop: 10 }}>
                  <span>{f.concept}</span>
                  <Link className="btn-link" to={`/c/${course.id}/teach?concept=${f.concept_id}&kind=recheck`}>Review with class</Link>
                </div>
              ))
            )}
          </div>
          <div className="card">
            <p className="mono" style={{ marginTop: 0 }}>Class mix-ups</p>
            {room.confusions.length === 0 ? (
              <p className="faint small" style={{ marginBottom: 0 }}>No mix-ups right now.</p>
            ) : (
              room.confusions.map((m) => (
                <div key={m.label} style={{ marginTop: 10 }}>
                  <p style={{ margin: 0 }}>The class thinks “{m.label}”</p>
                  <Link className="btn-link" to={`/c/${course.id}/teach?concept=${m.concept_id}&kind=retry`}>Teach {m.concept} again</Link>
                </div>
              ))
            )}
          </div>
          <div className="card">
            <p className="mono" style={{ marginTop: 0 }}>How your class works</p>
            <p className="small muted" style={{ margin: 0 }}>
              You teach from the front. Each student asks one kind of question, raises a hand when it's their turn, and remembers what you told them. Scores come from a separate evaluator, never from the class.
            </p>
          </div>
        </aside>
      </div>
    </main>
  );
}
