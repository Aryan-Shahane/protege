# [Product name]: MVP specification

**Teach-to-advance study app for college students** · Draft v0.4 · December 28, 2026

> In the age of AI, anyone can produce the right answer. We show students whether they actually understand it, before the exam does.

---

## 1. Summary

A consumer study app for college STEM students. A student uploads their own course materials. The app turns them into a map of concepts. The student proves they understand each concept by **teaching it to an AI learner** that asks follow-up questions. A **separate evaluator** scores the session on four dimensions of understanding and quotes the student's own words as evidence. The app then chooses the next step and builds an exam plan around the student's real gaps.

**Who pays:** students, directly (freemium). No university purchase or instructor setup is needed.

**What the MVP must prove:**

1. **The evaluator is trustworthy.** Its scores agree with expert human graders about as well as those graders agree with each other.
2. **Students value it.** They come back before their exam and some pay, even though generating flashcards is faster.
3. **It helps.** Students who use it do better on new problems than students who study with active recall alone (pilot-level evidence).

---

## 2. Target user

| | |
| --- | --- |
| **Primary user** | A college student in an intro STEM course (stats, CS, calculus, physics) with an exam in 1–3 weeks |
| **Job to be done** | "Tell me what I don't really understand yet, and get me ready for the exam in the time I have." |
| **Current alternatives** | Rereading slides, Quizlet/Anki flashcards, ChatGPT or Claude for explanations, study groups, office hours |
| **Why they switch** | Flashcards and AI answers feel productive but don't reveal gaps. This app shows a gap while there's still time to fix it. |

**Launch wedge:** one course at Purdue. Students in the same course share the same materials, so the concept maps and rubrics can be checked carefully, and word of mouth spreads within the class.

---

## 3. MVP scope

### In scope

| # | Feature | Screen in the mockup |
| --- | --- | --- |
| F1 | Account and course workspace | All (screen details in §6) |
| F2 | Upload materials (PDF slides, notes, study guide, photos of notes) | Exam plan › Your materials |
| F3 | Concept map with prerequisites | 1 · Course map |
| F4 | Short, source-grounded concept explanations | 2 · Teach › From your course |
| F5 | Teaching session with the AI learner ("Sam") | 2 · Teach |
| F6 | Separate rubric-based evaluator (4 dimensions + evidence) | 3 · Feedback |
| F7 | Misconception tracking | 3 · Feedback › Misconceptions |
| F8 | Adaptive next step | 1 · Up next, 3 · Next step |
| F9 | Retention rechecks | 1 · Recheck due |
| F10 | Exam plan | 4 · Exam plan |
| F11 | Challenge a result, and retry with no penalty | 3 · Think this is wrong? |
| F12 | Free and paid plans | — |

### Out of scope for the MVP (roadmap)

Peer teaching and matching · voice sessions · topic-only start with no uploads (web resource search) · study groups · gamification (streaks, XP, leaderboards) · mobile apps (responsive web only) · fine-tuned models · instructor or university features.

### Scope guardrail for the Imagine Cup build

The full upload pipeline (F2–F3) is the riskiest part to build. For the competition demo, **one course unit (10–15 concepts) is curated by hand**, while upload is shown working on that unit's real files. General upload for any course comes after the competition.

---

## 4. Features

### F1 · Account and course workspace
- Sign up with email or Microsoft/Google sign-in.
- A student creates one workspace per course, for example "STAT 301: Midterm 2".
- Everything (uploads, maps, sessions, results) belongs to the workspace and is **private to the student**.

**Done when:** a student can create a workspace and come back to it on another device.

### F2 · Upload materials
- Accepts PDF, PPTX, images (photos of notes) and pasted text.
- Text extraction includes slides and printed equations; handwriting is best-effort.
- Each upload is split into passages with page references, so explanations can cite "Lecture 14 slides, p. 6".
- A study guide is tagged as a **priority source** for the exam plan.
- Uploaded content is treated as **data, never as instructions** to the AI (prompt-injection safety).

**Done when:** a 50-page slide deck is searchable with page citations in under 2 minutes.

### F3 · Concept map
- The AI proposes concepts and prerequisite links from the uploads. The student can rename, merge or hide concepts.
- Each concept shows a status (Locked, In progress, Up next, Demonstrated, Recheck due) and its four dimension marks.
- **Unlock rule:** a concept opens once its prerequisites show Comprehension and Application.

**Done when:** for the pilot unit, the generated map matches a hand-made reference map on at least 80% of concepts. The map can be fixed by hand.

### F4 · Concept explanations
- A short explanation (≤150 words) taken from the student's own materials, with citations.
- One worked example and an optional alternative explanation.
- Generated text is labeled separately from quoted source text.

### F5 · Teaching session (the core loop)
- The student explains the concept by text. Sam, the AI learner, plays a curious peer who knows the prerequisites but not this concept.
- Sam's moves come from a **question plan** for each dimension:
  - **Comprehension:** "What is it actually telling me?"
  - **Application:** "Can you work through this new problem?"
  - **Reasoning:** "What happens if the sample doubles? Why?"
  - **Transfer:** "Give me an example from a different field."
  - **Misconception probes:** Sam deliberately states a common wrong idea and sees whether the student corrects it.
- Sam **never gives the answer** and never grades. After two stuck turns, it offers a hint. Hints are logged but don't lower the score.
- The side panel shows which goals Sam has covered so far, not scores.
- Typical session: 6–10 minutes, 8–14 turns.

**Done when:** in testing with students, Sam stays in role, doesn't reveal answers, and covers every targeted dimension in at least 90% of sessions.

### F6 · Evaluator
This is the core of what makes the product hard to copy, so it gets the most engineering care.

- **Separate from Sam:** a different prompt and model call, run on the full transcript after the session. Sam's behavior can't change the grade.
- **A rubric for each concept** with criteria for each dimension, plus a list of known misconceptions. Rubrics are versioned (e.g. `p-values v1.2`).
- **Output for each dimension:** Demonstrated, Partial or Not yet, plus a **confidence** level (High/Medium/Low) and the **quoted student text** that supports the score.
- **Fairness rules:** no credit or penalty for length, polish, grammar or exact textbook wording. A correct but unusual explanation counts.
- **Consistency:** each session is scored several times. If the runs disagree, confidence drops to Low.
- **Audit trail:** every score stores the rubric version, model version, transcript and evidence quotes.

**Done when (Study A, §9):** agreement with expert graders is close to agreement between the graders themselves, reported per dimension.

### F7 · Misconception tracking
- Each misconception is logged per concept as Open or Resolved, with the session it was seen in.
- Resolving a misconception requires correcting it in a later session, not just being told the answer.

### F8 · Adaptive next step
These rules come straight from the original brief:

| What the evidence shows | Next step |
| --- | --- |
| Comprehension yes, Application no | A transfer problem, then teach again |
| Recalls the definition but can't justify it | A Reasoning-focused session with probing questions |
| Keeps missing a prerequisite | Go back to that prerequisite |
| Open misconception | A short targeted exercise, then teach again |
| All four dimensions shown | Unlock the next concepts and schedule a recheck |

### F9 · Retention rechecks
- 7 days after a concept is demonstrated, a 2–3 minute recheck: one question from Sam, scored by the evaluator.
- A pass extends the next recheck (7 → 21 days). A fail sets the concept back to Partial.

### F10 · Exam plan
- The student enters the exam date and hours available, and uploads a study guide if they have one.
- The plan puts a day-by-day mix of Learn, Teach, Practice and Recheck where gaps and study guide topics overlap.
- It says plainly what won't fit in the time available.
- **It never predicts exam questions.** Priorities come only from the study guide and the student's own results.
- The plan updates after every session.

### F11 · Challenge and retry
- A student can challenge any result. A second, independent evaluator run checks it, and a sample of challenges is reviewed by people on our team.
- Challenges count as labeled data for improving the evaluator.
- Retries are unlimited and free. The latest evidence counts, not the average.

### F12 · Plans (pricing to be validated)
| Free | Paid · [PRICE]/month or per exam |
| --- | --- |
| 1 course, [N] teaching sessions/week, concept map | Unlimited sessions and courses |
| Feedback with evidence | Exam plan and retention rechecks |
| | Larger uploads, priority speed |

Test pricing with a "per exam" pass as well as monthly. Students think in exam cycles.

---

## 5. Main user flows

1. **First use (< 5 min to first session):** sign up → create workspace → upload slides and study guide → review the concept map → 2-question diagnostic → first teaching session.
2. **Core loop:** Up next → learn (optional) → teach Sam → feedback with evidence → next step → map updates.
3. **Exam mode:** set date and hours → plan → daily session → plan adjusts.
4. **Disagree:** feedback → challenge → second check → result upheld or changed, with a note.

---

## 6. Screens and layout

This section describes how the platform is organized and what each screen holds. Screens marked **(mockup)** are drawn in the UI mockup; the rest are specified here and still need designs.

### 6.1 App structure and navigation

**Top bar (on every screen after sign-in), left to right:**

| Element | Behavior |
| --- | --- |
| Logo + product name | Goes to the Course map of the current workspace |
| Main navigation: **Course map · Teach · Feedback · Exam plan** | The current section is highlighted. **Teach** opens the session for the "Up next" concept. **Feedback** opens the latest session's results, with a link to past sessions. |
| Workspace switcher (the course pill, e.g. "Intro Statistics · Unit 4") | Dropdown listing the student's courses, plus **New course**. Switching changes all four sections to that course. |
| Plan badge | Free users see sessions left this week and **Upgrade**. Hidden on paid plans. |
| Account menu (initials) | Settings, Plan and billing, Privacy and data, Help, Sign out |

**Page addresses** (so links and the back button work):
`/c/{course}/map` · `/c/{course}/concept/{id}` · `/c/{course}/teach/{session}` · `/c/{course}/feedback/{session}` · `/c/{course}/exam` · `/c/{course}/materials` · `/settings`

**Page grid:** content is centered with a maximum width of 1280 px and 32 px side padding. Most screens use a **main column** (flexible, at least 520–620 px) with a **side panel** (about 320 px) on the right. The teaching session uses three columns. Layout on smaller screens is covered in §6.6.

### 6.2 Screen inventory

| # | Screen | Purpose | Status |
| --- | --- | --- | --- |
| S1 | Sign up / sign in | Create an account | To design |
| S2 | New course | Name the course, optional exam date | To design |
| S3 | Upload materials | Add slides, notes, study guide | To design |
| S4 | Review concept map | Check and fix the AI-generated map | To design |
| S5 | Quick diagnostic | Place the student on the map | To design |
| S6 | Course map | Home screen for a course | **(mockup 1)** |
| S7 | Concept page | Learn a concept before teaching it | To design |
| S8 | Teaching session | Teach Sam | **(mockup 2)** |
| S9 | Session feedback | Evidence-based results and next step | **(mockup 3)** |
| S10 | Session history | Past sessions for a concept or course | To design |
| S11 | Challenge a result | Dispute one dimension's score | To design (dialog) |
| S12 | Exam setup | Exam date, hours, study guide | To design (dialog) |
| S13 | Exam plan | Day-by-day plan | **(mockup 4)** |
| S14 | Plans and upgrade | Free vs paid, checkout | To design |
| S15 | Settings and privacy | Account, data export, delete | To design |

### 6.3 Screen details

#### S1 · Sign up / sign in
- **Layout:** one centered card (max 420 px) on a plain background. Product name and one-line promise above.
- **Contents:** "Continue with Microsoft", "Continue with Google", email + password, link to switch between sign up and sign in, links to Terms and Privacy.
- **After sign up:** goes to S2. After sign in, to the last course's Course map.

#### S2 · New course
- **Layout:** centered card, steps shown as "1 Course · 2 Materials · 3 Map".
- **Fields:** course name (required), course code (optional), next exam date (optional), hours per week to study (optional).
- **Button:** Continue → S3.

#### S3 · Upload materials
- **Layout:** main column with a large drop zone; side panel explaining what works best ("slides and a study guide give the best map").
- **Drop zone:** drag files or browse; accepts PDF, PPTX, JPG/PNG, and a "Paste text" option.
- **File list:** each file shows its name, page count, a type picker (Slides · Notes · Homework · **Study guide**) and progress: Uploading → Reading → Ready, or Failed with a reason and Retry.
- **Rules:** at least one file must be Ready to continue. Free plan size limit shown under the drop zone.
- **Button:** Build my concept map → S4. It stays disabled until a file is Ready.
- **Also reachable later** from the Exam plan's "Your materials" card and from `/materials`.

#### S4 · Review concept map
- **Layout:** the concept map in the main column, in an editable state; side panel with instructions and a counter ("12 concepts found").
- **While generating:** a progress message ("Finding concepts in 48 pages…") with skeleton cards. Typical wait under 2 minutes.
- **Editing:** click a concept to rename it, merge it with another, hide it, or see which pages it came from. Drag to change prerequisite order. **Add concept** button.
- **Button:** Looks right → S5.
- **If generation fails:** show what went wrong ("We couldn't read text in scan.pdf") and offer to retry, add other files, or continue with the concepts found.

#### S5 · Quick diagnostic
- **Layout:** focused, single column, no navigation. Progress dots at the top.
- **Contents:** 2–3 short questions per early concept: one explain-in-a-sentence, one small problem. **"I haven't learned this yet"** button on every question.
- **Result:** a short summary ("You already show Comprehension on 3 concepts. Start with Test statistics.") → S6.
- **Skippable:** "Skip and start from the beginning."

#### S6 · Course map **(mockup 1)**
- **Header:** unit name (small caps), title "Your understanding map", one-line explanation; legend on the right (Demonstrated · Partial · Not yet, and what C/A/R/T mean).
- **Main column, concept map:** concepts in columns, left to right in prerequisite order, with each column labeled (Foundations, Setting up a test…).
- **Concept card:** status badge, name, four dimension marks. Click → S7 for that concept. Card styles: normal (white), **Up next** (thick blue border), **Recheck due** (amber), **Locked** (dashed border, can still open to preview).
- **Side panel, top to bottom:**
  1. **Up next** card (dark): the concept, one sentence on why (quoting the gap), estimated time, **Start teaching session** → S8.
  2. **Progress by dimension:** a bar each for Comprehension, Application, Reasoning, Transfer and Retention ("4 of 9 concepts").
  3. **Recheck due** card (amber), only when one is due: **Do the recheck** → S8 in recheck mode.
  4. **Exam countdown**, only when an exam date is set: days left → S13.
- **Empty state:** no materials yet → a single card with **Upload materials** (S3).

#### S7 · Concept page
- **Header:** concept name, status badge, dimension marks, **Teach this concept** button.
- **Main column:**
  1. **Explanation** (≤150 words), with quoted source text visually separate from generated text.
  2. **Worked example**, expandable step by step.
  3. **Try it:** 1–2 practice questions with instant feedback (doesn't count toward dimensions).
  4. **Explain it differently:** generates an alternative explanation.
- **Side panel:**
  - **Sources:** citation links, which open the page in a viewer.
  - **Prerequisites,** each with its status.
  - **Your history:** last session date, open misconceptions, link to S10.
- **Locked concept:** content can be read, but the Teach button is replaced with "Teach [prerequisite] first".

#### S8 · Teaching session **(mockup 2)**
Kept deliberately simple: the conversation is the focus, with one side panel.
- **Header:** a quiet one-line bar, "Teaching Sam [concept]" in muted text with the timer, a hairline under it, and **End & see feedback** on the right.
- **Conversation (main column):**
  - Sam's messages are neutral grey bubbles on the left, labeled "SAM". The student's replies are lime-tinted bubbles on the right, labeled "YOU", so the two voices are easy to tell apart in both themes.
  - Sam's current question has a highlighted bubble border and slightly larger text.
  - Reply area at the bottom: a borderless text box ("Explain it to Sam…"), a quiet **Need a hint?** link (hints never lower the score) and **Send**. Enter sends, Shift+Enter adds a line.
- **Side panel (one card, ≈290 px):**
  - **From your slides:** the source excerpt in serif with its citation link.
  - **Sam has asked about:** a count ("2 / 5"), a thin segmented progress bar, and the session goals as a list: ✓ done, ● in progress, ○ not yet.
  - A one-line note that Sam never grades and a separate evaluator scores the session at the end.
- **Behavior:**
  - A typing indicator shows while Sam replies; target reply time under 4 seconds.
  - The session auto-saves after every message and can be resumed.
  - **End session** is available anytime. If goals are unfinished, a confirmation explains that only the covered dimensions will be scored.
  - Recheck mode: a shorter session (1–3 questions), the left panel says "Recheck: 7 days since you showed this".
- **Free limit reached:** the composer is replaced with a message and **Upgrade** (S14); the current session can still be finished.

#### S9 · Session feedback **(mockup 3)**
- **Header:** "Session feedback · [concept]", a plain-language summary title ("You showed 3 of 4 dimensions. One gap left."), and one line explaining that every result quotes the student.
- **Main column, one card per dimension scored:**
  - Dimension name, **confidence** (High/Medium/Low), result badge (Demonstrated / Partial / Not yet).
  - One or two sentences on why.
  - **Evidence quote:** the student's own words from the transcript, in a quote block. Clicking it opens the transcript at that point.
- **Side panel, top to bottom:**
  1. **Next step** card (dark): what to do, which dimension it targets, and what it unlocks; **Start** button.
  2. **Misconceptions:** each marked Resolved or Open, with one line.
  3. **Think this is wrong?** **Challenge a result** (S11) and **Retry session**.
  4. **Retention recheck scheduled:** when the recheck will happen.
  5. Footer: "Scored separately from Sam · Rubric [name] v[x] · Practice feedback, not a grade."
- **While scoring:** a short loading state ("Reviewing your session…", target under 15 seconds), then results appear.

#### S10 · Session history
- **Layout:** a list in the main column, filterable by concept and by result.
- **Each row:** date, concept, session type (Teach, Recheck, Retry), dimension marks after the session, link to its feedback.
- **Side panel:** totals (sessions this week, misconceptions resolved).

#### S11 · Challenge a result (dialog)
- **Opens from** a dimension card on S9.
- **Contents:** the dimension and current result, a required text box ("What did the evaluator miss?"), and the option to point to a part of the transcript.
- **After submitting:** a status shows on the dimension card: "Under review" → "Upheld" or "Changed", with a short explanation. Result within 24 hours for the second check; human sample reviews may take longer.

#### S12 · Exam setup (dialog)
- **Fields:** exam name, date and time, hours available before the exam, days you can't study, study guide (choose from uploaded files or upload one).
- **Button:** Build my plan → S13. Can be reopened with **Edit date & hours**.

#### S13 · Exam plan **(mockup 4)**
- **Header:** "Exam plan · [exam]", a title with days left, one line on what the plan is built from; **Edit date & hours** (S12) and **Start today's session** on the right.
- **Main column, day-by-day plan:** each row is a day, its total minutes, and its items. Each item has a type label (**Learn · Teach · Practice · Recheck**), the concept, and the reason ("Reasoning gap: sample size", "On study guide, not started"). A closing line says what the day before the exam is for.
- **Side panel:**
  1. **Study guide topics:** a bar split into Ready / Partly there / Not started, with counts.
  2. **Something won't fit** (amber), when needed: what was dropped and why.
  3. **Your materials:** uploaded files with notes; **Add slides, notes or a study guide** (S3).
  4. Footer: "We don't predict exam questions."
- **Empty state:** no exam set → a card explaining the feature with **Set up an exam** (S12).
- **Behavior:** completed items get a check. Missing a day moves its items forward and the plan says so.

#### S14 · Plans and upgrade
- **Layout:** two plan cards side by side (Free, Paid), then an FAQ.
- **Paid options:** monthly, or a **per-exam pass** that lasts until the exam date.
- **Checkout:** a hosted payment page from the payment provider; the app never stores card details.

#### S15 · Settings and privacy
- **Sections:** Profile, Sign-in methods, Plan and billing, Notifications (recheck reminders, exam plan reminders), **Privacy and data** (download all my data, delete a course, delete account, choose whether anonymized sessions may be used to improve the evaluator; off by default).

### 6.4 Shared components

| Component | Used on | Description |
| --- | --- | --- |
| Dimension marks | S6, S7, S10 | Four small squares labeled C, A, R, T. Solid lime = Demonstrated, muted olive = Partial, outlined = Not yet. The letter is always shown, so the meaning never depends on color alone. |
| Status badge | S6, S7 | Pill: Demonstrated, In progress, Up next, Recheck due, Locked |
| Concept card | S4, S6 | Status badge, name, dimension marks; style changes by status |
| Next-step card | S6, S9 | Dark card: label, title, one sentence of reasoning, one primary button |
| Evidence quote | S9, S11 | Grey quote block with the student's words; links to the transcript |
| Confidence label | S9 | "Confidence: High / Medium / Low", always next to a result |
| Citation link | S7, S8 | "Lecture 14 slides, p. 6"; opens the source page |
| Recheck card | S6, S9 | Amber card with when and why |
| Type label | S13 | Learn / Teach / Practice / Recheck pills, each a different shade |

### 6.5 System states

| State | How it looks |
| --- | --- |
| Empty (no materials, no exam, no history) | One card that explains the feature and has one action button |
| Loading (map, AI reply, scoring) | Skeleton cards or a typing indicator, with a short message about what is happening |
| Failed upload or extraction | The file row turns amber with the reason and **Retry** |
| AI unavailable | Banner: "Sam is unavailable right now. Your session is saved." with **Try again** |
| Free limit reached | Inline message where the action would be, with **Upgrade**; never interrupts a session in progress |
| Offline | Banner; messages queue and send when the connection returns |

### 6.6 Smaller screens

| Width | Layout |
| --- | --- |
| Over 1100 px | Full layout as in the mockup (main column + side panel; three columns on S8) |
| 700–1100 px | The side panel moves under the main column. On S8, the left and right panels collapse into a **Session info** button above the conversation. |
| Under 700 px (phones) | Top navigation becomes a menu button; the workspace switcher moves into it. The concept map becomes a vertical list grouped by column. Cards go full width. On S8, the composer stays fixed to the bottom of the screen. |

### 6.7 Visual identity, themes and accessibility

- **Working name and wordmark:** "protégé" in italic serif, with two overlapping circles (teacher and learner). Easy to swap.
- **Type:** Inter Tight for headings and interface text (large, tightly spaced headlines), Instrument Serif italic for one accent word per headline and for quoted evidence, JetBrains Mono for small uppercase labels and numbers.
- **Themes:** dark (warm near-black) and light (warm paper), switched with the toggle in the top bar. Every color is a theme token, so both themes stay in sync.
- **Color meaning, kept consistent everywhere:** lime = understanding shown and the one recommended action; muted olive = partial; orange = needs attention (rechecks, open misconceptions, things that won't fit). In light mode, lime stays as a fill and a darker olive is used for lime text and lines, so contrast holds.
- **Shapes:** pill buttons, 20 px card corners, hairline dividers, numbered sections (01, 02…).
- **Never color alone:** marks carry letters, badges carry words.
- Text contrast at least 4.5:1 in both themes, touch targets at least 44 px, everything reachable by keyboard, real buttons and labeled form fields, screen-reader labels on icon-only buttons.
- Motion is minimal and respects the system's reduce-motion setting.

---

## 7. Data model

| Table | Holds |
| --- | --- |
| `users` | Account, plan |
| `workspaces` | Course, exam date, hours available |
| `source_documents`, `source_passages` | Uploads, extracted passages, page refs, embeddings |
| `concepts`, `concept_prerequisites` | Map nodes and links, with student edits |
| `rubrics` | Versioned criteria for each concept and dimension, misconception list |
| `sessions`, `turns` | Teaching transcripts, hints used |
| `assessments` | Each dimension's result, confidence, evidence quotes, rubric and model versions |
| `misconceptions` | Status for each student and concept |
| `mastery_state` | Current status for each concept and dimension, last demonstrated date, next recheck |
| `exam_plans`, `plan_items` | Daily plan |
| `challenges` | Disputed results, outcome, reviewer |

---

## 8. Architecture (Azure)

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

| Service | Job |
| --- | --- |
| Azure OpenAI | Sam, the evaluator, concept extraction |
| Azure AI Search | Retrieval with page citations |
| Azure AI Document Intelligence | Text from slides, PDFs and photos |
| Azure AI Content Safety | Screening uploads and chat |
| Azure Database for PostgreSQL | All app data |
| Azure Blob Storage | Uploaded files |
| Azure Container Apps | Backend API (FastAPI) |
| Azure Static Web Apps | Frontend (Next.js) |
| Azure Functions | Scheduled rechecks, plan updates |
| Application Insights / Azure Monitor | Session tracing, evaluator logs, cost and latency |
| Azure Key Vault | Secrets |

That makes 11 services, each with a real job, for the Imagine Cup rule of at least $1 of spend on 10 eligible services. Confirm each one is on the eligible list.

---

## 9. Validation plan

| Study | What it tests | How | When |
| --- | --- | --- | --- |
| **A · Evaluator accuracy** | Does the evaluator score like an expert? | ~150–200 student explanations from one unit. 2–3 graders with course expertise (for example paid TAs or senior students) score them with the same rubric. Compare evaluator–grader agreement with grader–grader agreement for each dimension. | January |
| **B · Learning pilot** | Does it help on new problems? | Random split: this app vs. active-recall flashcards, same materials and study time. Pre-test, post-test on new problems, retention test after 1 week. | Jan–Feb (small); full study next semester |
| **C · Consumer demand** | Will students use it and pay? | Waitlist, then a closed beta in one course. Track first-week retention, sessions per student before the exam, conversion to paid, and student quotes. | Jan–Feb |

**Before Study A or B:** check with Purdue's IRB whether review is needed, and get informed consent from every participant.

---

## 10. Success metrics for the MVP

| Metric | Target (to set after the first beta week) |
| --- | --- |
| Evaluator agreement vs. expert graders | Close to grader–grader agreement |
| Students who finish a first teaching session | [X]% of sign-ups |
| Weekly return before an exam | [X]% |
| Misconceptions resolved | [X]% of those found |
| Free → paid conversion during exam weeks | [X]% |
| Post-test gain on new problems vs. control | Direction and size reported honestly |

---

## 11. Imagine Cup 2027 fit

- **Category:** Student Startup, which is scored on criteria for student-stage companies.
- **Deadline:** February 28, 2027, 11:59 p.m. CST. Submit a pitch deck, a 2–3 minute demo video, an Azure architecture diagram and written answers.
- **Check in the Official Rules:** whether Student Startup entries need a registered company, and the student-category judging criteria.
- **Gap to plan for:** the final round scores "enterprise customer validation." A consumer product needs a different kind of proof. Use real student traction: beta users, retention, paid conversions, and testimonials. The Student Prize winner is not eligible for the three Finalist prizes, which lowers the weight of that criterion for this category.

---

## 12. Build timeline (to February 28)

| Dates | Work |
| --- | --- |
| Dec 29 – Jan 4 | Read the Official Rules, register, Microsoft for Startups and credits. Pick the course and unit. Start the IRB check. Open a waitlist. |
| Jan 5 – 18 | Curate the unit's concept map and rubrics. Build Sam + evaluator on Azure. Basic upload. |
| Jan 19 – Feb 1 | Closed beta in one course. Collect explanations for Study A. Run 1-week rechecks. |
| Feb 2 – 15 | Expert grading and agreement analysis. Exam plan. Challenge flow. Pricing test. |
| Feb 16 – 27 | Polish, deck, demo video, architecture diagram, written answers. Submit early and confirm the status shows "submitted." |

---

## 13. Risks

| Risk | Mitigation |
| --- | --- |
| Evaluator scores unfairly (rewards polish, punishes unusual phrasing) | Fairness rules in the rubric, targeted test sets, repeated runs, challenge flow |
| Big AI chat apps add a "teach me back" mode | Compete on a validated evaluator, a persistent concept map, exam plans and evidence, not on chat |
| Students choose faster tools in exam week | Sessions under 10 minutes, the exam plan, clear "what to fix" feedback |
| Upload quality varies (handwriting, equations) | Curated pilot unit, student can edit the map, labeled confidence |
| Privacy of uploads and results | Private by default, nothing shared, uploads never used to train models without consent |
| Presented as a grade | Always labeled "practice feedback, not a grade" |

---

## 14. Open decisions

- Product name.
- Pilot course and unit.
- Price and free tier limits.
- Whether to include photo-of-handwriting upload in the MVP.
- Which Azure OpenAI models to use for Sam vs. the evaluator, chosen by cost and accuracy in Study A.
