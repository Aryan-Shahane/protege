import { useEffect, useState } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { api } from "./api.js";
import AuthPage from "./AuthPage.jsx";
import ConceptPage from "./ConceptPage.jsx";
import Feedback, { LatestFeedback } from "./Feedback.jsx";
import ExamPlan from "./ExamPlan.jsx";
import Lecture from "./Lecture.jsx";
import Quiz from "./Quiz.jsx";
import Calendar from "./Calendar.jsx";
import Progress from "./Progress.jsx";
import Plans from "./Plans.jsx";
import Classroom from "./Classroom.jsx";
import MapPage from "./MapPage.jsx";
import NewCourse from "./NewCourse.jsx";
import ReviewMap from "./ReviewMap.jsx";
import Settings from "./Settings.jsx";
import Shell from "./Shell.jsx";
import Teach from "./Teach.jsx";
import { SessionProvider, useSession } from "./session.jsx";
import Upload from "./Upload.jsx";
import { HeadBar, Loading } from "./ui.jsx";

// Sends a signed-in student to their most recent course, or to course setup.
function Home() {
  const [target, setTarget] = useState(null);
  useEffect(() => {
    api("/courses").then((courses) => {
      const last = courses[courses.length - 1];
      setTarget(last ? `/c/${last.id}/map` : "/courses/new");
    });
  }, []);
  return target ? <Navigate to={target} replace /> : <Loading />;
}

function RequireUser({ children }) {
  const { user } = useSession();
  if (user === undefined) return <Loading />;
  if (!user) return <Navigate to="/signin" replace />;
  return children;
}

function GuestOnly({ children }) {
  const { user } = useSession();
  if (user === undefined) return <Loading />;
  if (user) return <Navigate to="/" replace />;
  return children;
}

function ComingSoon({ title }) {
  return (
    <main className="page">
      <HeadBar title={title} />
      <div className="empty">This screen arrives with a later feature.</div>
    </main>
  );
}

export default function App() {
  return (
    <SessionProvider>
      <Routes>
        <Route path="/signin" element={<GuestOnly><AuthPage mode="signin" /></GuestOnly>} />
        <Route path="/signup" element={<GuestOnly><AuthPage mode="signup" /></GuestOnly>} />
        <Route path="/" element={<RequireUser><Home /></RequireUser>} />
        <Route path="/courses/new" element={<RequireUser><NewCourse /></RequireUser>} />
        <Route path="/plans" element={<RequireUser><Plans /></RequireUser>} />
        <Route path="/c/:courseId" element={<RequireUser><Shell /></RequireUser>}>
          <Route index element={<Navigate to="map" replace />} />
          <Route path="map" element={<MapPage />} />
          <Route path="upload" element={<Upload />} />
          <Route path="review" element={<ReviewMap />} />
          <Route path="concept/:conceptId" element={<ConceptPage />} />
          <Route path="class" element={<Classroom />} />
          <Route path="teach" element={<Teach />} />
          <Route path="feedback" element={<LatestFeedback />} />
          <Route path="feedback/:sessionId" element={<Feedback />} />
          <Route path="exam" element={<ExamPlan />} />
          <Route path="lecture" element={<Lecture />} />
          <Route path="quiz/:quizId" element={<Quiz />} />
          <Route path="calendar" element={<Calendar />} />
          <Route path="progress" element={<Progress />} />
          <Route path="settings" element={<Settings />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </SessionProvider>
  );
}
