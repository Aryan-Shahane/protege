// The signed-in app frame: top navigation plus the current course screen.
import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { NavLink, Outlet, useNavigate, useParams } from "react-router-dom";
import { api } from "./api.js";
import { PlanBadge } from "./Plans.jsx";
import { useSession } from "./session.jsx";
import { Loading, ThemeToggle, Wordmark } from "./ui.jsx";

const CourseContext = createContext(null);
export const useCourse = () => useContext(CourseContext);

const TABS = [
  ["map", "01", "Map"],
  ["class", "02", "Class"],
  ["teach", "03", "Teach"],
  ["feedback", "04", "Feedback"],
  ["exam", "05", "Exam plan"],
  ["calendar", "06", "Calendar"],
  ["progress", "07", "Progress"],
];

function initials(name = "") {
  return name.split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0].toUpperCase()).join("") || "?";
}

export default function Shell() {
  const { courseId } = useParams();
  const { user } = useSession();
  const navigate = useNavigate();
  const [course, setCourse] = useState(null);
  const [courses, setCourses] = useState([]);

  const reload = useCallback(() => {
    return Promise.all([api(`/courses/${courseId}`), api("/courses")])
      .then(([c, all]) => {
        setCourse(c);
        setCourses(all);
      })
      .catch(() => navigate("/"));
  }, [courseId, navigate]);

  useEffect(() => {
    reload();
  }, [reload]);

  if (!course) return <Loading />;

  return (
    <CourseContext.Provider value={{ course, setCourse, reload }}>
      <header className="nav">
        <Wordmark />
        <nav className="navpills" aria-label="Main">
          {TABS.map(([path, num, label]) => (
            <NavLink key={path} to={`/c/${course.id}/${path}`} className={({ isActive }) => (isActive ? "active" : "")}>
              <span className="num">{num}</span>
              {path === "exam" && course.mode === "self" ? "Plan" : label}
            </NavLink>
          ))}
        </nav>
        <div className="row">
          <label className="sr-only" htmlFor="course-switch">Course</label>
          <select
            id="course-switch"
            className="pill mono course-switch"
            value={course.id}
            onChange={(e) => (e.target.value === "new" ? navigate("/courses/new") : navigate(`/c/${e.target.value}/map`))}
          >
            {courses.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
                {c.unit ? ` · ${c.unit}` : ""}
              </option>
            ))}
            <option value="new">+ New course</option>
          </select>
          <PlanBadge />
          <ThemeToggle />
          <NavLink to={`/c/${course.id}/settings`} className="avatar" aria-label="Settings">
            {initials(user?.name)}
          </NavLink>
        </div>
      </header>
      <Outlet />
    </CourseContext.Provider>
  );
}
