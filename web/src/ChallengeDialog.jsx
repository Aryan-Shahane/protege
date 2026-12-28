// S11 · Challenge a result.
import { useState } from "react";
import { api } from "./api.js";

const MARK = { shown: "Shown", partial: "Partial", not_yet: "Not yet" };

export default function ChallengeDialog({ sessionId, dim, onClose, onDone }) {
  const [reason, setReason] = useState("");
  const [quote, setQuote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api(`/sessions/${sessionId}/challenges`, { method: "POST", body: { dimension: dim.key, reason, quote } });
      onDone();
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <div className="overlay" role="dialog" aria-modal="true" aria-labelledby="challenge-title" onClick={onClose}>
      <form className="dialog" onSubmit={submit} onClick={(e) => e.stopPropagation()}>
        <p className="mono" style={{ marginTop: 0 }}>Challenge a result</p>
        <h2 id="challenge-title" className="h1" style={{ fontSize: 28 }}>
          {dim.name} · <span className="acc">{MARK[dim.mark]}</span>
        </h2>
        <p className="muted">{dim.rationale}</p>
        <div className="field">
          <label className="label mono" htmlFor="ch-reason">What did the evaluator miss?</label>
          <textarea
            id="ch-reason"
            className="input"
            rows={4}
            required
            minLength={10}
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            placeholder="For example: I explained what happens with a bigger sample in my second answer."
          />
        </div>
        <div className="field">
          <label className="label mono" htmlFor="ch-quote">Point to your words (optional)</label>
          <input id="ch-quote" className="input" value={quote} onChange={(e) => setQuote(e.target.value)} placeholder="Paste the part of your answer" />
        </div>
        {error && <p className="error" role="alert">{error}</p>}
        <p className="faint small">A second, independent check reads your whole session. Some challenges are also reviewed by a person on our team.</p>
        <div className="row" style={{ justifyContent: "flex-end" }}>
          <button type="button" className="btn btn-ghost" onClick={onClose}>Cancel</button>
          <button className="btn btn-primary" disabled={busy || reason.trim().length < 10}>{busy ? "Checking…" : "Send challenge"}</button>
        </div>
      </form>
    </div>
  );
}
