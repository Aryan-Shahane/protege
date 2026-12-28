// Study tools · progress bar, concept checklist, achievements and a share card.
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "./api.js";
import { COLORS } from "./Classmate.jsx";
import { useCourse } from "./Shell.jsx";
import { Dims, HeadBar, Loading } from "./ui.jsx";

const STATUS = { shown: "Understood", in_progress: "Started", available: "Ready to teach", locked: "Locked" };

export default function Progress() {
  const { course } = useCourse();
  const [p, setP] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api(`/courses/${course.id}/progress`).then(setP).catch((e) => setError(e.message));
  }, [course.id]);

  if (error) return <main className="page"><div className="empty">{error}</div></main>;
  if (!p) return <Loading />;

  return (
    <main className="page">
      <HeadBar
        title={<>Your <span className="acc">progress</span></>}
        meta={`${p.classes} ${p.classes === 1 ? "class" : "classes"} · ${p.streak}-day streak · ${p.unlocked}/${p.achievements.length} achievements`}
      />
      <div className="grid-main">
        <section className="stack">
          <div className="card">
            <div className="spread">
              <p className="mono" style={{ margin: 0 }}>Course progress</p>
              <span className="mono">{p.checks} / {p.max_checks} checks</span>
            </div>
            <p className="progress-big">{p.percent}%</p>
            <div className="progress-track" role="progressbar" aria-valuenow={p.percent} aria-valuemin={0} aria-valuemax={100} aria-label="Course progress">
              <span style={{ width: `${p.percent}%` }} />
            </div>
            <p className="faint small" style={{ marginBottom: 0 }}>
              Each concept has four checks: your class can explain it, apply it, reason about it and spot it somewhere new. {p.shown} of {p.total} concepts fully understood.
            </p>
          </div>

          <div className="card">
            <p className="mono" style={{ marginTop: 0 }}>Checklist</p>
            {p.checklist.map((c) => (
              <Link key={c.id} to={`/c/${course.id}/concept/${c.id}`} className="check-row">
                <span className={`check-box ${c.status === "shown" ? "done" : ""}`} aria-hidden="true">{c.status === "shown" ? "✓" : ""}</span>
                <span className={c.status === "locked" ? "faint" : ""}>{c.name}</span>
                <span className="faint small" style={{ marginLeft: "auto" }}>{STATUS[c.status]}</span>
                <Dims marks={c.dims} />
              </Link>
            ))}
          </div>

          <div className="card">
            <p className="mono" style={{ marginTop: 0 }}>Achievements</p>
            <div className="badge-grid">
              {p.achievements.map((a) => (
                <div key={a.key} className={`badge ${a.unlocked ? "on" : ""}`}>
                  <span className="badge-icon" aria-hidden="true">{a.unlocked ? "★" : "☆"}</span>
                  <div>
                    <p className="badge-title">{a.title}</p>
                    <p className="faint small" style={{ margin: 0 }}>{a.description}</p>
                    <p className="mono badge-meta">{a.unlocked ? (a.when ? `Unlocked ${new Date(a.when + "T00:00").toLocaleDateString(undefined, { month: "short", day: "numeric" })}` : "Unlocked") : a.goal || "Locked"}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </section>

        <aside className="stack">
          <ShareCard course={course} p={p} />
        </aside>
      </div>
    </main>
  );
}

// ------------------------------------------------------------------ share card

const W = 1080;
const H = 1350;

function drawCard(canvas, course, p, dark) {
  const g = canvas.getContext("2d");
  const bg = dark ? "#0e0e0c" : "#f4f2ec";
  const fg = dark ? "#f1efe8" : "#121210";
  const faint = dark ? "#8f8d84" : "#6b6960";
  const accent = "#d7ff3f";
  g.fillStyle = bg;
  g.fillRect(0, 0, W, H);

  // Wordmark: two linked rings and the name.
  g.strokeStyle = accent;
  g.lineWidth = 7;
  for (const x of [96, 128]) {
    g.beginPath();
    g.arc(x, 110, 22, 0, Math.PI * 2);
    g.stroke();
  }
  g.fillStyle = fg;
  g.font = "italic 500 52px Georgia, serif";
  g.fillText("protégé", 172, 128);

  g.fillStyle = faint;
  g.font = "500 30px ui-monospace, monospace";
  g.fillText(`${course.name}${course.unit ? " · " + course.unit : ""}`.toUpperCase().slice(0, 48), 80, 250);

  g.fillStyle = fg;
  g.font = "600 64px system-ui, sans-serif";
  g.fillText("I taught my class", 80, 340);
  g.fillStyle = dark ? accent : "#4a6100";
  g.font = "italic 64px Georgia, serif";
  g.fillText(`${p.shown} of ${p.total} concepts`, 80, 420);

  // Grade.
  g.fillStyle = dark ? accent : "#4a6100";
  g.font = "600 300px system-ui, sans-serif";
  g.fillText(p.grade, 72, 740);
  g.fillStyle = faint;
  g.font = "500 30px ui-monospace, monospace";
  g.fillText("CLASS AVERAGE", 86, 800);

  // Students and their grades.
  p.students.forEach((s, i) => {
    const x = 640 + (i % 2) * 200;
    const y = 520 + Math.floor(i / 2) * 210;
    g.fillStyle = COLORS[s.color] || accent;
    g.beginPath();
    g.arc(x, y, 62, 0, Math.PI * 2);
    g.fill();
    g.fillStyle = "#121210";
    g.beginPath();
    g.arc(x - 20, y - 8, 7, 0, Math.PI * 2);
    g.arc(x + 20, y - 8, 7, 0, Math.PI * 2);
    g.fill();
    g.lineWidth = 6;
    g.strokeStyle = "#121210";
    g.beginPath();
    g.arc(x, y + 10, 20, 0.15 * Math.PI, 0.85 * Math.PI);
    g.stroke();
    g.fillStyle = fg;
    g.font = "600 34px system-ui, sans-serif";
    g.textAlign = "center";
    g.fillText(`${s.name} · ${s.grade}`, x, y + 110);
    g.textAlign = "left";
  });

  // Progress bar.
  g.fillStyle = faint;
  g.font = "500 30px ui-monospace, monospace";
  g.fillText(`COURSE PROGRESS · ${p.percent}%`, 80, 950);
  g.fillStyle = dark ? "#2c2c28" : "#dedbd2";
  g.fillRect(80, 980, W - 160, 22);
  g.fillStyle = accent;
  g.fillRect(80, 980, ((W - 160) * p.percent) / 100, 22);

  // Stats.
  const stats = [
    [`${p.streak}`, p.streak === 1 ? "day streak" : "days streak"],
    [`${p.classes}`, p.classes === 1 ? "class taught" : "classes taught"],
    [`${p.unlocked}`, p.unlocked === 1 ? "achievement" : "achievements"],
  ];
  stats.forEach(([n, label], i) => {
    const x = 80 + i * 320;
    g.fillStyle = fg;
    g.font = "600 84px system-ui, sans-serif";
    g.fillText(n, x, 1150);
    g.fillStyle = faint;
    g.font = "500 28px ui-monospace, monospace";
    g.fillText(label.toUpperCase(), x, 1195);
  });

  g.fillStyle = faint;
  g.font = "italic 34px Georgia, serif";
  g.fillText("Learn it by teaching it.", 80, 1280);
}

function ShareCard({ course, p }) {
  const ref = useRef(null);
  const [dark, setDark] = useState(true);
  const [note, setNote] = useState("");

  useEffect(() => {
    if (ref.current) drawCard(ref.current, course, p, dark);
  }, [course, p, dark]);

  const blob = () => new Promise((res) => ref.current.toBlob(res, "image/png"));
  const fileName = `${(course.name || "protege").replace(/[^\w-]+/g, "-")}-progress.png`;

  async function download() {
    const url = URL.createObjectURL(await blob());
    const a = document.createElement("a");
    a.href = url;
    a.download = fileName;
    a.click();
    URL.revokeObjectURL(url);
  }

  async function share() {
    const file = new File([await blob()], fileName, { type: "image/png" });
    if (navigator.canShare?.({ files: [file] })) {
      try {
        await navigator.share({ files: [file], title: "My class on protégé", text: `My class is at ${p.grade} in ${course.name}.` });
      } catch {
        /* closed the share sheet */
      }
    } else {
      setNote("Sharing isn't available in this browser, so it was downloaded instead.");
      download();
    }
  }

  return (
    <div className="card">
      <p className="mono" style={{ marginTop: 0 }}>Share card</p>
      <canvas ref={ref} width={W} height={H} className="share-canvas" aria-label={`Share card: class average ${p.grade}, ${p.percent}% progress`} />
      <div className="row" style={{ marginTop: 14, flexWrap: "wrap" }}>
        <button className="btn btn-primary" onClick={share}>Share</button>
        <button className="btn btn-ghost" onClick={download}>Download PNG</button>
        <button className="btn btn-ghost" onClick={() => setDark(!dark)} aria-pressed={!dark}>{dark ? "Light card" : "Dark card"}</button>
      </div>
      {note && <p className="faint small">{note}</p>}
      <p className="faint small" style={{ marginBottom: 0 }}>Only your course name, grades and counts are on the card: nothing from your notes or answers.</p>
    </div>
  );
}
