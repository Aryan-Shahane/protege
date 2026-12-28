// Teach out loud: the browser's speech recognition types what you say into
// the answer box. You can still edit the text before sending it.
import { useEffect, useRef, useState } from "react";

const Recognition = typeof window !== "undefined" ? window.SpeechRecognition || window.webkitSpeechRecognition : null;

const ERRORS = {
  "not-allowed": "Microphone access is blocked. Allow it in your browser to teach out loud.",
  "service-not-allowed": "Microphone access is blocked. Allow it in your browser to teach out loud.",
  "audio-capture": "No microphone found.",
  network: "Speech recognition needs an internet connection.",
};

export function useDictation(setText) {
  const [listening, setListening] = useState(false);
  const [error, setError] = useState("");
  const rec = useRef(null);
  const before = useRef("");

  useEffect(() => () => rec.current?.abort(), []);

  function start(current) {
    if (!Recognition || listening) return;
    const r = new Recognition();
    r.lang = navigator.language || "en-US";
    r.continuous = true;
    r.interimResults = true;
    before.current = current.trim() ? current.trimEnd() + " " : "";
    r.onresult = (e) => {
      let said = "";
      for (let i = 0; i < e.results.length; i++) said += e.results[i][0].transcript;
      setText(before.current + said.trimStart());
    };
    r.onerror = (e) => {
      if (e.error !== "no-speech" && e.error !== "aborted") setError(ERRORS[e.error] || "Couldn't hear that. Try again, or type instead.");
    };
    r.onend = () => setListening(false);
    rec.current = r;
    setError("");
    r.start();
    setListening(true);
  }

  function stop() {
    rec.current?.stop();
    setListening(false);
  }

  return { supported: Boolean(Recognition), listening, error, start, stop };
}
