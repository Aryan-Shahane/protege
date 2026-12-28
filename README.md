# protégé · Study tools

**See where you stand, know what's next, and walk into the exam ready.**

This branch builds on the [classroom branch](https://github.com/Aryan-Shahane/protege/tree/classroom#readme), where you teach four AI students from the front of the class. It adds the tools around the lessons: a study calendar with reminders, a progress bar and checklist, achievements, exam week with a practice exam for your class, and a card you can share.

> This is an experiment on top of `classroom` and isn't planned for merging yet. For the core product, see the [README on main](https://github.com/Aryan-Shahane/protege/tree/main#readme).

![Progress: the course progress bar, the concept checklist and the share card](docs/screens/study-progress.png)

---

## Calendar

The **Calendar** tab puts everything on one month view:

| Dot | What it is |
| --- | --- |
| Taught | A class you finished, linking to its feedback |
| Review | A review your class is due for (spaced rechecks from main) |
| Forgetting | The day a missed review starts to fade from the class's memory, 7 days after it was due |
| Plan | A session from your exam plan (paid plan) |
| Exam | Your exam date |

Pick a day to see what's on it and jump straight into that lesson or review.

**Reminders.** *Add to my calendar* downloads a calendar file (`.ics`) that works with Google, Apple and Outlook calendars. It has your reviews, study plan days and the exam; reviews and the exam come with a 9am reminder. Past classes and forgetting warnings stay in the app.

![The study calendar with exam week at the top](docs/screens/study-calendar.png)

## Progress and checks

The **Progress** tab shows:

- **A progress bar.** Each concept has four checks, one per C·A·R·T dimension: your class can explain it, apply it, reason about it and spot it somewhere new. The bar is the share of checks passed across the whole map.
- **A checklist** of every concept: a tick once it's fully understood, its status (locked, ready to teach, started, understood) and its four checks.
- **Your streak**: days in a row with a finished class. It lasts until the end of today, so it isn't lost before you've had a chance to study.

## Achievements

Eleven to unlock, each tied to teaching well rather than time spent:

| Achievement | How |
| --- | --- |
| First class | Finish your first class |
| Full house | All four students get it in one class |
| Fixed it | Correct a mix-up the class picked up |
| Settled it | Win a debate between classmates with a reason |
| Right on time | Pass a review within two days of it being due |
| Three in a row | Teach three days in a row |
| Halfway there | The class understands half the map |
| Star student | Any student reaches an A- |
| Sharp class | The class average reaches B- |
| Exam ready | Your class scores 80% on a practice exam |
| Whole map | The class understands every concept |

Locked ones show how close you are (*1/3 days*, *Best 79%*, *Now C-*).

## Exam week

In the seven days before your exam, the calendar opens with an exam week panel: the countdown, today's sessions from your plan, and your last practice exam score.

**The class's practice exam.** Give your class a practice exam on everything they can reach on the map. Each student answers the questions about their own dimension (Sam explains, Juno applies, Rafa reasons, Wren transfers) from what they remember of your lessons:

- Something you taught well: they answer in your words. **Right.**
- Something you got partway, or that they're starting to forget: **Half.**
- Something you never taught: *"We never really covered that one…"* **Wrong.**

Missed questions point back at your teaching, so the panel lists which concepts to teach again and which dimensions were missed, each linking to a lesson.

![Exam week: the class scored 79% and the panel says what to teach again](docs/screens/study-exam-week.png)

## Share card

The Progress tab draws a share card: your course, how many concepts you've taught, the class average, each student's grade, the progress bar, your streak, classes taught and achievements. **Share** opens your phone's share sheet where supported; otherwise it downloads the PNG. There's a dark and a light version.

Only the course name, grades and counts are on the card, nothing from your notes or answers.

## API

All routes need the signed-in user and only see that user's courses.

| Route | What it returns |
| --- | --- |
| `GET /api/courses/{id}/calendar` | Classes, reviews, forgetting dates, plan days and the exam |
| `GET /api/courses/{id}/calendar.ics` | The same as a calendar file with reminders |
| `GET /api/courses/{id}/progress` | Percent, checks, streak, checklist, students' grades, achievements |
| `GET /api/courses/{id}/exam-week` | Countdown, whether exam week is on, today's plan, past practice scores |
| `POST /api/courses/{id}/practice-exam` | Runs the class's practice exam and saves the score |

One new table, `PracticeExam` (user, course, score, time). Everything else is computed from what the app already records. Code: [`api/studytools.py`](api/studytools.py), [`web/src/Calendar.jsx`](web/src/Calendar.jsx), [`web/src/Progress.jsx`](web/src/Progress.jsx). Tests: [`api/test_studytools.py`](api/test_studytools.py).

## Open questions

- Should reminders also be push notifications or email, not just a calendar file? Both need a mail or push service.
- A subscribable calendar link that updates on its own, instead of a one-time download. That needs a private, revocable link per user.
- Which achievements actually change how students study, and which are noise?
- The practice exam is graded from past evaluations. With a real model, students could write fresh answers in their own voice from your lesson transcripts.
