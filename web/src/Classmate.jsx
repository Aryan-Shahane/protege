// The four AI students: original avatar art, moods, and a shared roster.
import { useEffect, useState } from "react";
import { api } from "./api.js";

export const COLORS = { lime: "#d6f36b", sky: "#93d2ff", coral: "#ff9f85", violet: "#c3b2ff" };
const INK = "#141412";

export const DEFAULT_ROSTER = [
  { key: "sam", name: "Sam", dimension: "C", dim_name: "Comprehension", role: "The curious one", color: "lime" },
  { key: "juno", name: "Juno", dimension: "A", dim_name: "Application", role: "The hands-on one", color: "sky" },
  { key: "rafa", name: "Rafa", dimension: "R", dim_name: "Reasoning", role: "The skeptic", color: "coral" },
  { key: "wren", name: "Wren", dimension: "T", dim_name: "Transfer", role: "The big-picture one", color: "violet" },
];

let cache = null;
const listeners = new Set();

export function useRoster() {
  const [roster, setRoster] = useState(cache || DEFAULT_ROSTER);
  useEffect(() => {
    listeners.add(setRoster);
    if (!cache) {
      api("/classroom")
        .then((r) => {
          cache = r;
          listeners.forEach((l) => l(r));
        })
        .catch(() => {});
    }
    return () => listeners.delete(setRoster);
  }, []);
  const byKey = Object.fromEntries(roster.map((s) => [s.key, s]));
  return { roster, byKey };
}

export async function renameStudent(key, name) {
  cache = await api(`/classroom/students/${key}`, { method: "PATCH", body: { name } });
  listeners.forEach((l) => l(cache));
  return cache;
}

function Eyes({ mood }) {
  if (mood === "happy")
    return (
      <g fill="none" stroke={INK} strokeWidth="3.2" strokeLinecap="round">
        <path d="M33 56 q5 -7 10 0" />
        <path d="M57 56 q5 -7 10 0" />
      </g>
    );
  if (mood === "fuzzy")
    return (
      <g stroke={INK} strokeWidth="3.2" strokeLinecap="round">
        <path d="M33 55 h10" />
        <path d="M57 55 h10" />
      </g>
    );
  if (mood === "confused")
    return (
      <g>
        <circle cx="38" cy="54" r="4.2" fill={INK} />
        <path d="M57 52 l9 4" stroke={INK} strokeWidth="3.2" strokeLinecap="round" />
        <path d="M31 44 l10 -3" stroke={INK} strokeWidth="2.6" strokeLinecap="round" />
      </g>
    );
  const r = mood === "asking" ? 5 : 4.2;
  return (
    <g fill={INK}>
      <circle cx="38" cy="54" r={r} />
      <circle cx="62" cy="54" r={r} />
      {mood === "asking" && (
        <g stroke={INK} strokeWidth="2.6" strokeLinecap="round">
          <path d="M32 43 l10 -2" />
          <path d="M58 41 l10 2" />
        </g>
      )}
    </g>
  );
}

function Mouth({ mood }) {
  const common = { fill: "none", stroke: INK, strokeWidth: 3.2, strokeLinecap: "round" };
  if (mood === "asking") return <ellipse cx="50" cy="72" rx="4.5" ry="5.5" fill={INK} />;
  if (mood === "happy") return <path d="M39 68 q11 12 22 0" {...common} />;
  if (mood === "confused") return <path d="M40 72 q5 -4 10 0 t10 0" {...common} />;
  if (mood === "fuzzy") return <path d="M43 72 h14" {...common} />;
  return <path d="M44 71 q6 4 12 0" {...common} />;
}

function Accessory({ kid, color }) {
  if (kid === "sam")
    return (
      <g stroke={INK} strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
        <path d="M50 25 q-2 -9 2 -15" fill="none" />
        <path d="M52 12 q9 -6 14 1 q-8 5 -14 -1z" fill={color} />
      </g>
    );
  if (kid === "juno")
    return (
      <g stroke={INK} strokeWidth="3" strokeLinejoin="round">
        <path d="M18 50 a32 32 0 0 1 64 0 z" fill={INK} />
        <rect x="15" y="44" width="70" height="10" rx="5" fill={color} />
      </g>
    );
  if (kid === "rafa")
    return (
      <g fill="none" stroke={INK} strokeWidth="2.8">
        <circle cx="38" cy="54" r="10" />
        <circle cx="62" cy="54" r="10" />
        <path d="M48 53 h4" />
      </g>
    );
  if (kid === "wren")
    return (
      <path
        d="M73 22 l3.2 6.6 7.2 1 -5.2 5 1.2 7.2 -6.4 -3.4 -6.4 3.4 1.2 -7.2 -5.2 -5 7.2 -1z"
        fill={INK}
        stroke={INK}
        strokeWidth="1.5"
        strokeLinejoin="round"
      />
    );
  return null;
}

// mood: idle | asking | happy | confused | fuzzy
export function Kid({ kid, color = "lime", mood = "idle", hand = false, size = 72, title }) {
  const fill = COLORS[color] || COLORS.lime;
  return (
    <svg
      className={`kid ${mood} ${hand ? "hand-up" : ""}`}
      width={size}
      height={size * 1.1}
      viewBox="0 0 104 110"
      role="img"
      aria-label={title || kid}
    >
      <g className="kid-body">
        <circle cx="50" cy="60" r="34" fill={fill} stroke={INK} strokeWidth="3.2" />
        <Accessory kid={kid} color={fill} />
        <Eyes mood={mood} />
        <Mouth mood={mood} />
        {mood === "fuzzy" && (
          <text x="76" y="30" fontSize="14" fontFamily="JetBrains Mono, monospace" fill="currentColor" className="kid-z">z</text>
        )}
      </g>
      {hand && (
        <g className="kid-hand">
          <path d="M82 70 Q92 52 90 24" fill="none" stroke={INK} strokeWidth="9" strokeLinecap="round" />
          <path d="M82 70 Q92 52 90 24" fill="none" stroke={fill} strokeWidth="4.5" strokeLinecap="round" />
          <circle cx="90" cy="18" r="8.5" fill={fill} stroke={INK} strokeWidth="3" />
        </g>
      )}
    </svg>
  );
}

// A small face for chat bubbles and lists.
export function KidChip({ student, size = 30, mood = "idle" }) {
  if (!student) return null;
  return <Kid kid={student.key} color={student.color} mood={mood} size={size} title={student.name} />;
}
