<p align="center"><img src="docs/logo.png" alt="protégé logo" width="420"></p>

# protégé

**Learn it by teaching it.** protégé is a study app where you prove you understand something by teaching it to a class of AI students. Bring the materials from a course you're taking, or pick something to learn with no class at all, like coding interview prep. Your classmates ask the questions a curious classmate would, and a separate evaluator shows you, with quotes from your own explanations, what you've really got and what you don't yet.

> "protégé" is a working name. Everything below runs today with a rule-based stand-in for the AI; Azure OpenAI comes next.

![The classroom: Sam just got your answer, and every student with a question left has a hand up](docs/screens/classroom-hands-up.png)

---

## Why

Flashcards and AI answers feel productive, but they don't show you what you don't understand. You find out on the exam, or in the interview. protégé finds the gap while there's still time to fix it.

- **Teaching shows understanding.** If you can explain a concept to a class that keeps asking "why?", you understand it. If you can't, you see exactly where you get stuck.
- **The scorer is separate from the class.** Your classmates never grade you. A separate evaluator scores the transcript against a rubric, so being friendly to the class can't raise your score.
- **Every score comes with evidence.** Feedback quotes what you said and gives a confidence level, so you can check it and challenge it.

## Who it's for

- **Students in a class.** An intro STEM course (stats, CS, calculus, physics) with an exam coming up. Upload your slides, notes and past exams.
- **People learning on their own.** Interview prep, a language, a certification, a framework for work: anything without a class. Start from a ready-made course or list the topics you want to learn.

Learners pay directly, with a free tier. No university purchase or instructor setup is needed.

## How it works

1. **Start a course.** Upload your materials, or pick a ready-made course or your own list of topics.
2. **Get a concept map.** The app pulls out the concepts and orders them by what builds on what.
3. **Teach the class.** Four students each ask about one part of understanding. They raise their hands, you call on them, and they build on what you've already told them.
4. **Get feedback** on four dimensions of understanding, each with quotes and a confidence level:

   | | Dimension | What it checks | Who asks |
   | --- | --- | --- | --- |
   | **C** | Comprehension | Can you explain it correctly in your own words? | Sam |
   | **A** | Application | Can you use it on a problem you haven't seen? | Juno |
   | **R** | Reasoning | Can you explain why it works and predict what changes? | Rafa |
   | **T** | Transfer | Can you carry it to a different context? | Wren |

5. **Not ready to teach it yet? Swap seats.** Professor Hale lectures from your slides while you sit in the class, then everyone takes a quiz.
6. **Follow the next step.** The app picks what to do next: fix a misconception, try a harder case, or move on. A concept unlocks once you've shown Comprehension and Application on the ones before it.
7. **Keep it.** Reviews a week later confirm it stuck, the calendar and exam plan fit everything into the days you have left, and your streak and achievements keep you going.

## What's in it

### The classroom

You teach from the front of a class of four. Students raise their hands and build on your earlier answers. They bring back mix-ups they picked up from you and argue with each other about common mistakes, and a mix-up board pins every mistake a student says out loud. Each student has a letter grade, and the class forgets what you haven't reviewed. Speak your answers or type them. **[Classroom guide](docs/classroom.md)**

![Rafa and Wren disagree, and you settle it](docs/screens/classroom-debate.png)

### Professor mode, quizzes and past exams

Hit **⇄ Swap seats** and Professor Hale teaches. He writes your slide's key points on the board with the original slide pinned beside them, and your classmates ask their usual questions. Afterwards everyone takes a quiz, and unit tests cover several concepts at once. Upload past exams or quizzes and their questions are split out, linked to concepts, and used first in quizzes. **[Professor mode guide](docs/professor-mode.md)**

![Professor Hale writes your slide's key points on the board, with the original slide in the corner](docs/screens/professor-board-slide.png)

### Your slides while you learn

Open the original slides next to any lesson. PDF pages are drawn as they are, and arrow keys flip pages. Progress bars show how far along a lesson or lecture is. (Also in the professor mode guide.)

### Study tools

A study calendar with reminders you can add to Google, Apple or Outlook. A progress bar and checklist with four checks per concept, a streak, and eleven achievements for teaching well. Exam week brings a practice exam your class sits, plus a share card. **[Study tools guide](docs/study-tools.md)**

![Progress: the course progress bar, the concept checklist and the share card](docs/screens/study-progress.png)

### Learn on your own

New course starts with a choice: *for a class I'm taking* or *on my own*. The first ready-made course is **coding interview patterns**: Big-O, hash maps, two pointers, sliding windows, binary search, BFS and DFS, and dynamic programming. It has original notes and practice problems, plus links to related LeetCode problems. Or list your own topics and they become your map. **[Learn on your own guide](docs/learn-on-your-own.md)**

![Professor Hale lectures on two pointers, with LeetCode practice links on the right](docs/screens/coding-course-lecture.png)

## Features

The original MVP specification is in [MVP.md](MVP.md).

| ID | Feature |
| --- | --- |
| F1 | Account and course workspace |
| F2 | Upload materials (PDF slides, notes, study guides, photos of notes) |
| F3 | Concept map with prerequisites |
| F4 | Short concept explanations grounded in your own materials |
| F5 | Teaching session: the classroom of four students |
| F6 | Separate rubric-based evaluator (4 dimensions, with evidence) |
| F7 | Misconception tracking, the mix-up board and class debates |
| F8 | Adaptive next step |
| F9 | Retention rechecks, and the class forgetting what you don't review |
| F10 | Exam plan |
| F11 | Challenge a result, and retry with no penalty |
| F12 | Free and paid plans |
| F13 | Class grades, the Class page and speech input |
| F14 | Professor mode: lectures, quizzes and unit tests |
| F15 | Past exams and quizzes as course material |
| F16 | Original slides alongside lessons, with progress bars |
| F17 | Calendar, reminders, progress, streak, achievements, exam week and share card |
| F18 | Learn on your own: ready-made courses and your own topics |

## Design mockups

The first design, with sample data from an intro statistics unit on hypothesis testing.

| Course map | Teaching session |
| --- | --- |
| ![Course map](docs/screens/main.png) | ![Teaching session](docs/screens/teach.png) |
| **Feedback** | **Exam plan** |
| ![Session feedback](docs/screens/feedback.png) | ![Exam plan](docs/screens/exam.png) |

<details>
<summary>More screens: light mode, getting started, everything else</summary>

| Course map | Teaching session |
| --- | --- |
| ![Course map, light](docs/screens/main-light.png) | ![Teaching session, light](docs/screens/teach-light.png) |
| **Feedback** | **Exam plan** |
| ![Feedback, light](docs/screens/feedback-light.png) | ![Exam plan, light](docs/screens/exam-light.png) |

| Sign up | New course | Upload materials |
| --- | --- | --- |
| ![Sign up](docs/screens/sign-up.png) | ![New course](docs/screens/new-course.png) | ![Upload](docs/screens/upload.png) |
| **Review concept map** | **Quick diagnostic** | |
| ![Review concept map](docs/screens/review-map.png) | ![Diagnostic](docs/screens/diagnostic.png) | |

| Concept page | Session history | Challenge a result |
| --- | --- | --- |
| ![Concept page](docs/screens/concept.png) | ![History](docs/screens/history.png) | ![Challenge dialog](docs/screens/challenge.png) |
| **Exam setup** | **Plans** | **Settings** |
| ![Exam setup dialog](docs/screens/exam-setup.png) | ![Plans](docs/screens/plans.png) | ![Settings](docs/screens/settings.png) |

</details>

## Architecture

Planned to run on Azure. The full plan covers the AI services, security, a threat model and the migration phases: **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**.

```mermaid
flowchart LR
    U[Web app] --> API[Backend API]
    API --> ING[Ingestion]
    ING --> DOC[Document Intelligence]
    ING --> BLOB[(Blob Storage)]
    ING --> SEARCH[AI Search index]
    API --> CLASS[AI classmates and professor]
    API --> EVAL[Evaluator]
    CLASS --> AOAI[Azure OpenAI]
    EVAL --> AOAI
    CLASS --> SEARCH
    EVAL --> SEARCH
    EVAL --> DB[(PostgreSQL)]
    API --> DB
    FN[Functions: reviews, reminders, plan updates] --> DB
    API --> CS[Content Safety]
    API --> SPEECH[Azure Speech]
    API --> AI[Application Insights]
```

| Layer | Technology |
| --- | --- |
| Frontend | React (Vite) on Azure Static Web Apps |
| Backend API | FastAPI on Azure Container Apps |
| AI | Azure OpenAI (classmates, professor, evaluator, concept extraction), Azure AI Search, Document Intelligence, Content Safety, Azure Speech |
| Data | Azure Database for PostgreSQL, Blob Storage |
| Background jobs | Azure Functions (reviews, reminders, plan updates) |
| Operations | Application Insights, Key Vault |

## Run it locally

Everything runs with a **mock AI** by default, so no Azure keys are needed. The classmates, the professor and the evaluator use scripted, rule-based behavior until Azure OpenAI is connected.

You need Python 3.11+ and Node 20+.

**API** (FastAPI, port 8000):

```bash
cd api
python -m venv .venv
.venv/Scripts/activate        # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

**Web app** (Vite + React, port 5173), in a second terminal:

```bash
cd web
npm install
npm run dev
```

Open http://localhost:5173. The web app forwards `/api` calls to the API.

**Try it fast:**
- **A class:** create an account, start a course *for a class I'm taking*, and choose **Use sample statistics notes** on the upload step. Then teach **Sampling distributions**.
- **On your own:** start a course *on my own* and pick **Coding interview patterns**.

**Plans:** free-plan limits are on by default (1 course, 5 sessions a week; the exam plan and rechecks are paid). Upgrading is a test-mode switch with no payment. Set `PROTEGE_PLAN_LIMITS=off` to turn the limits off.

**Tests:** `cd api && pytest`

### Repository layout

| Path | What's there |
| --- | --- |
| `api/` | FastAPI backend: data model, mock AI (`mock_ai.py` for the classmates, `mock_professor.py` for Professor Hale, `mock_eval.py` for the evaluator), course packs, the classroom, past exams, study tools, ready-made courses, scheduling and plans |
| `web/` | Vite + React frontend |
| `docs/` | Feature guides, the Azure architecture plan and screenshots |
| `MVP.md` | The original product specification |

## What it has to prove

1. **The evaluator is trustworthy.** Its scores agree with expert human graders about as well as the graders agree with each other.
2. **Learners value it.** They come back before their exam or interview, and some pay.
3. **It helps.** People who use it do better on new problems than people who study with active recall alone.

## Status

| | |
| --- | --- |
| Product spec | Done: [MVP.md](MVP.md) |
| Build | F1–F18 built and tested with a mock AI (59 API tests) |
| Next | Connect Azure OpenAI, Document Intelligence and Azure Speech; real checkout; deploy to Azure |
| Target | Microsoft Imagine Cup 2027, Student Startup category (deadline Feb 28, 2027) |
