// S1 · Sign up / sign in. Split editorial layout.
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "./api.js";
import { useSession } from "./session.jsx";
import { ThemeToggle, Wordmark } from "./ui.jsx";

export default function AuthPage({ mode }) {
  const isSignUp = mode === "signup";
  const { signIn } = useSession();
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const body = isSignUp ? form : { email: form.email, password: form.password };
      const res = await api(isSignUp ? "/auth/signup" : "/auth/signin", { method: "POST", body });
      signIn(res);
      navigate("/");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth">
      <section className="auth-story">
        <div className="row" style={{ justifyContent: "space-between" }}>
          <Wordmark />
          <ThemeToggle />
        </div>
        <div>
          <p className="mono">For your classes, and for everything you learn on your own</p>
          <h1 className="h-display">
            Learn it by <span className="acc">teaching</span> it.
          </h1>
          <p className="muted" style={{ maxWidth: 460, fontSize: 17, marginTop: 20 }}>
            Bring your course materials, or pick something to learn with no class at all, like coding interview prep.
            Teach each concept to a class of AI students who ask the questions a curious classmate would, and see exactly
            what you understand.
          </p>
        </div>
        <ol className="auth-steps">
          <li><span className="mono">01</span> Upload your slides and notes</li>
          <li><span className="mono">02</span> Teach your class one concept at a time</li>
          <li><span className="mono">03</span> Get feedback with your own words as evidence</li>
        </ol>
      </section>

      <section className="auth-form">
        <form onSubmit={submit} style={{ width: "100%", maxWidth: 380 }}>
          <h2 className="h1" style={{ marginBottom: 8 }}>
            {isSignUp ? "Create your account" : "Welcome back"}
          </h2>
          <p className="muted" style={{ marginTop: 0, marginBottom: 28 }}>
            {isSignUp ? "Free to start. Two teaching sessions a week on the free plan." : "Sign in to keep studying."}
          </p>
          {isSignUp && (
            <div className="field">
              <label className="label mono" htmlFor="name">Name</label>
              <input id="name" className="input" value={form.name} onChange={set("name")} autoComplete="name" required />
            </div>
          )}
          <div className="field">
            <label className="label mono" htmlFor="email">Email</label>
            <input id="email" type="email" className="input" value={form.email} onChange={set("email")} autoComplete="email" required />
          </div>
          <div className="field">
            <label className="label mono" htmlFor="password">Password</label>
            <input
              id="password"
              type="password"
              className="input"
              value={form.password}
              onChange={set("password")}
              autoComplete={isSignUp ? "new-password" : "current-password"}
              minLength={isSignUp ? 8 : undefined}
              required
            />
            {isSignUp && <p className="faint small" style={{ margin: "6px 0 0" }}>At least 8 characters.</p>}
          </div>
          {error && <p className="error" role="alert">{error}</p>}
          <button className="btn btn-primary" type="submit" disabled={busy} style={{ width: "100%", justifyContent: "center", marginTop: 8 }}>
            {busy ? "One moment…" : isSignUp ? "Create account" : "Sign in"} <span aria-hidden="true">→</span>
          </button>
          <p className="muted small" style={{ marginTop: 20 }}>
            {isSignUp ? (
              <>Already have an account? <Link to="/signin">Sign in</Link></>
            ) : (
              <>New here? <Link to="/signup">Create an account</Link></>
            )}
          </p>
        </form>
      </section>
    </div>
  );
}
