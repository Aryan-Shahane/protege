// S15 · Settings and privacy.
import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "./api.js";
import { useSession } from "./session.jsx";
import { HeadBar } from "./ui.jsx";

export default function Settings() {
  const { user, signOut, refreshUser } = useSession();
  const navigate = useNavigate();
  const [plan, setPlan] = useState(null);

  useEffect(() => {
    api("/plans/me").then(setPlan);
  }, []);

  async function cancel() {
    setPlan(await api("/plans/cancel", { method: "POST" }));
    refreshUser();
  }

  return (
    <main className="page" style={{ maxWidth: 880 }}>
      <HeadBar title={<>Settings</>} meta={user?.email} />
      <section className="card stack">
        <div className="spread">
          <div>
            <p className="mono" style={{ margin: 0 }}>Account</p>
            <p style={{ margin: "6px 0 0" }}>{user?.name}</p>
            <p className="muted small" style={{ margin: 0 }}>{user?.email}</p>
          </div>
          <button
            className="btn btn-ghost"
            onClick={async () => {
              await signOut();
              navigate("/signin");
            }}
          >
            Sign out
          </button>
        </div>
      </section>
      {plan && (
        <section className="card" style={{ marginTop: 16 }}>
          <div className="spread">
            <div>
              <p className="mono" style={{ margin: 0 }}>Plan</p>
              <p style={{ margin: "6px 0 0" }}>{plan.plan === "free" ? "Free" : plan.plan === "exam_pass" ? "Exam pass" : "Monthly"}</p>
              {plan.sessions_limit !== null && (
                <p className="muted small" style={{ margin: 0 }}>{plan.sessions_used} of {plan.sessions_limit} sessions used this week</p>
              )}
            </div>
            {plan.plan === "free" ? (
              <Link className="btn btn-primary" to="/plans">Upgrade</Link>
            ) : (
              <button className="btn btn-ghost" onClick={cancel}>Cancel plan</button>
            )}
          </div>
        </section>
      )}
    </main>
  );
}
