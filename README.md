# protégé

**Learn it by teaching it.** protégé is a study app for college STEM students. You upload your own course materials, then prove you understand each concept by teaching it to Sam, an AI learner who asks the follow-up questions a curious classmate would. A separate evaluator reads the session and shows you, with quotes from your own explanation, what you've really got and what you don't yet.

> "protégé" is a working name. The app is in the design and MVP stage.

![Course map](docs/screens/main.png)

---

## Why

Flashcards and AI answers feel productive, but they don't show you what you don't understand. You find out on the exam. protégé finds the gap while there's still time to fix it.

- **Teaching shows understanding.** If you can explain a concept to someone who keeps asking "why?", you understand it. If you can't, you see exactly where you get stuck.
- **The scorer is separate from the tutor.** Sam never grades you. A separate evaluator scores the transcript against a rubric, so being friendly to Sam can't raise your score.
- **Every score comes with evidence.** Feedback quotes what you said and gives a confidence level, so you can check it and challenge it.

## Who it's for

A college student in an intro STEM course (stats, CS, calculus, physics) with an exam in 1–3 weeks. Students pay directly, with a free tier. No university purchase or instructor setup is needed.

## How it works

1. **Upload** your slides, notes, study guide or photos of notes.
2. **Get a concept map.** The app pulls out the course's concepts and orders them by prerequisites.
3. **Teach Sam.** Explain a concept in your own words. Sam asks follow-ups that test whether you can define it, use it, reason with it and carry it to a new situation.
4. **Get feedback** on four dimensions of understanding, each with quotes and a confidence level:

   | | Dimension | What it checks |
   | --- | --- | --- |
   | **C** | Comprehension | Can you explain it correctly in your own words? |
   | **A** | Application | Can you use it on a problem you haven't seen? |
   | **R** | Reasoning | Can you explain why it works and predict what changes? |
   | **T** | Transfer | Can you carry it to a different context? |

5. **Follow the next step.** The app picks what to do next: fix a misconception, try a harder case, or move on. A concept unlocks once you've shown Comprehension and Application on the ones before it.
6. **Keep it.** Short rechecks a week later confirm it stuck, and the exam plan fits everything into the days you have left.

## Screens

These are design mockups with sample data from an intro statistics unit on hypothesis testing.

### The core loop

| Course map | Teaching session |
| --- | --- |
| ![Course map](docs/screens/main.png) | ![Teaching session with Sam](docs/screens/teach.png) |
| **Feedback** | **Exam plan** |
| ![Session feedback](docs/screens/feedback.png) | ![Exam plan](docs/screens/exam.png) |

### Light mode

| Course map | Teaching session |
| --- | --- |
| ![Course map, light](docs/screens/main-light.png) | ![Teaching session, light](docs/screens/teach-light.png) |
| **Feedback** | **Exam plan** |
| ![Feedback, light](docs/screens/feedback-light.png) | ![Exam plan, light](docs/screens/exam-light.png) |

### Getting started

| Sign up | New course | Upload materials |
| --- | --- | --- |
| ![Sign up](docs/screens/sign-up.png) | ![New course](docs/screens/new-course.png) | ![Upload](docs/screens/upload.png) |
| **Review concept map** | **Quick diagnostic** | |
| ![Review concept map](docs/screens/review-map.png) | ![Diagnostic](docs/screens/diagnostic.png) | |

### Everything else

| Concept page | Session history | Challenge a result |
| --- | --- | --- |
| ![Concept page](docs/screens/concept.png) | ![History](docs/screens/history.png) | ![Challenge dialog](docs/screens/challenge.png) |
| **Exam setup** | **Plans** | **Settings** |
| ![Exam setup dialog](docs/screens/exam-setup.png) | ![Plans](docs/screens/plans.png) | ![Settings](docs/screens/settings.png) |

## MVP features

The full specification is in [MVP.md](MVP.md).

| ID | Feature |
| --- | --- |
| F1 | Account and course workspace |
| F2 | Upload materials (PDF slides, notes, study guides, photos of notes) |
| F3 | Concept map with prerequisites |
| F4 | Short concept explanations grounded in your own materials |
| F5 | Teaching session with Sam |
| F6 | Separate rubric-based evaluator (4 dimensions, with evidence) |
| F7 | Misconception tracking |
| F8 | Adaptive next step |
| F9 | Retention rechecks |
| F10 | Exam plan |
| F11 | Challenge a result, and retry with no penalty |
| F12 | Free and paid plans |

## Architecture

Planned to run on Azure:

```mermaid
flowchart LR
    U[Student web app] --> API[Backend API]
    API --> ING[Ingestion]
    ING --> DOC[Document Intelligence]
    ING --> BLOB[(Blob Storage)]
    ING --> SEARCH[AI Search index]
    API --> SAM[AI learner - Sam]
    API --> EVAL[Evaluator]
    SAM --> AOAI[Azure OpenAI]
    EVAL --> AOAI
    SAM --> SEARCH
    EVAL --> SEARCH
    EVAL --> DB[(PostgreSQL)]
    API --> DB
    FN[Functions: rechecks and plan updates] --> DB
    API --> CS[Content Safety]
    API --> AI[Application Insights]
```

| Layer | Technology |
| --- | --- |
| Frontend | React (Vite) on Azure Static Web Apps |
| Backend API | FastAPI on Azure Container Apps |
| AI | Azure OpenAI (Sam, evaluator, concept extraction), Azure AI Search, Document Intelligence, Content Safety |
| Data | Azure Database for PostgreSQL, Blob Storage |
| Background jobs | Azure Functions (rechecks, plan updates) |
| Operations | Application Insights, Key Vault |

## Run it locally

The MVP runs with a **mock AI** by default, so no Azure keys are needed. Sam and the evaluator use scripted, rule-based behavior until Azure OpenAI is connected.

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

**Try it fast:** create an account, start a course, and choose **Use sample statistics notes** on the upload step. That loads a set of hypothesis-testing lecture notes, which match the built-in statistics course pack.

**Plans:** free-plan limits are on by default (1 course, 5 sessions a week; the exam plan and rechecks are paid). Upgrading is a test-mode switch with no payment. Set `PROTEGE_PLAN_LIMITS=off` to turn the limits off.

**Tests:** `cd api && pytest`

### Repository layout

| Path | What's there |
| --- | --- |
| `api/` | FastAPI backend: data model, mock AI (`mock_ai.py` for Sam, `mock_eval.py` for the evaluator), course packs, scheduling, plans |
| `web/` | Vite + React frontend |
| `docs/screens/` | Mockup screenshots |
| `MVP.md` | Product specification |

## What the MVP has to prove

1. **The evaluator is trustworthy.** Its scores agree with expert human graders about as well as the graders agree with each other.
2. **Students value it.** They come back before their exam, and some pay.
3. **It helps.** Students who use it do better on new problems than students who study with active recall alone.

## Status

| | |
| --- | --- |
| Product spec | Done: [MVP.md](MVP.md) |
| UI design | Done: 15 screens, dark and light themes |
| MVP build | F1–F12 built and tested with a mock AI. Next: connect Azure OpenAI, real checkout, deploy to Azure |
| Target | Microsoft Imagine Cup 2027, Student Startup category (deadline Feb 28, 2027) |
