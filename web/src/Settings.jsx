// S15 · Settings and privacy.
import { useNavigate } from "react-router-dom";
import { useSession } from "./session.jsx";
import { HeadBar } from "./ui.jsx";

export default function Settings() {
  const { user, signOut } = useSession();
  const navigate = useNavigate();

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
    </main>
  );
}
