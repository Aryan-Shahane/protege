# protégé · Classroom

**You're the teacher. The class learns from you.**

This branch is a separate take on protégé. Instead of explaining a concept to one AI learner, you teach from the front of a classroom of four AI students. They raise their hands, you call on them, they react as your explanations land, and they remember what you taught them.

> This is a standalone experiment and is not planned for merging into `main`. For the product itself, see the [README on main](https://github.com/Aryan-Shahane/protege/tree/main#readme).

![The classroom: Sam just got your answer, and every student with a question left has a hand up](docs/screens/classroom-hands-up.png)

---

## The class

Each student is curious about one part of understanding, so together they cover all four C·A·R·T dimensions.

| Student | Personality | Asks about | Typical question |
| --- | --- | --- | --- |
| **Sam** | The curious one | Comprehension | "What is it, really?" |
| **Juno** | The hands-on one | Application | "Can you show me an example?" |
| **Rafa** | The skeptic | Reasoning | "But what if the sample got bigger?" |
| **Wren** | The big-picture one | Transfer | "Where else does this show up?" |

You can rename them. The avatars are original art made of simple shapes.

## How a lesson plays

1. **The board** shows today's lesson and the question being asked.
2. **A student asks.** If they remember a concept you taught earlier, they bring it up first, quoting your words: *"We remember Sampling distributions! You told us: …"*
3. **You answer**, typing or out loud with **Speak** (your browser turns speech into text you can edit before sending). If it's too short, the student looks puzzled and asks again. If it contains a common misconception, they question it. If you just paste your notes, they ask you to say it your own way.
4. **Your answer lands.** That student pops a *Got it!*, and everyone with a question left raises a hand.
5. **You call on someone**, in any order, or hit **Pick for me**. The order matters: students build on what you've already told the class. Call on Rafa after Juno and he reuses your example: *"Okay, take your example: … What changes if…"*
6. **Mix-ups come back.** If the class picked up a misconception from you earlier, Juno reads it back from their notes (*"I wrote this down: … That's right, isn't it?"*). Correct it with the right idea and it's marked fixed. Just saying "no" gets *"so what should it say instead?"*; agreeing keeps it in their notes.
7. **Classmates disagree.** Wren believes a common mix-up and Rafa doesn't: *"Wren thinks “Failing to reject proves the null.” I say that's wrong. Who's right, and why?"* Settle it with a reason. Side with the wrong one and the class learns the mix-up from you.
8. **The mix-up board.** A small board next to the lesson lists this concept's common mix-ups to watch for. When a student says one out loud (asking about your answer, reading it from their notes, or taking a side in a debate), it's pinned to the board with who said it. Explain what's right and it's crossed out as *Cleared up*; go along with it and it's marked *They believe it*.
9. **Class dismissed** once everyone has asked. Feedback shows which student understood each dimension ("Rafa got it", "Juno half gets it").

![Rafa and Wren disagree, and you settle it](docs/screens/classroom-debate.png)

![The mix-up board: Sam asked about a mix-up in your answer, and you cleared it up](docs/screens/classroom-mixup-board.png)

![Juno builds on your definition, after you corrected a mix-up from their notes](docs/screens/classroom-builds-on.png)

![A short answer leaves Rafa confused, so he asks you to explain it differently](docs/screens/classroom-confused.png)

Students never grade you. Scores still come from the separate evaluator, with quotes from your explanation as evidence. Only your own words are scored: runs of seven or more words copied from your notes are left out, so a pasted definition earns nothing while your own explanation around it still counts.

![Feedback shows which student got each dimension](docs/screens/classroom-feedback.png)

## The Class page

![The Class page: each student's grade and the class average](docs/screens/classroom-class-page.png)

- **Grades from D to A+.** Each student has their own letter grade for how much of the course they understand (D, D+, C-, … A, A+). The **class average** is the mean of the four. It's the class's report card, not yours.
- **XP behind the grades.** A student gains 10 xp when they fully get a concept from you, and 4 when it's still shaky. Re-teaching the same concept doesn't add more.
- **What each student remembers,** in your own words, marked *Remembers*, *Shaky*, *Getting fuzzy* or *Forgetting*.
- **Needs a refresher.** A week after the class learns a concept, they get fuzzy. Leave it another week and they start forgetting: that concept stops counting toward their grades until you review it.
- **Class mix-ups.** Misconceptions the class picked up from you, which Juno will bring back up next time.

The map's **Your class** card shows each student's face and grade, plus the class average.

## What's different from main

**API**
- `classroom.py`: the roster, the classroom summary, and renaming.
  - `GET /api/classroom`, `PATCH /api/classroom/students/{key}`.
  - `GET /api/courses/{id}/classroom`: memories, forgetting, mix-ups, XP, each student's grade and the class average.
- `POST /api/sessions/{id}/call` calls on a student with a raised hand. The student builds on your earlier answers.
- A "settle" question: when an open misconception exists on this concept or one it builds on, Juno reads it back for you to correct. A correction only counts if it explains the right idea, not just "no".
- A "debate" question: two students argue over one of the concept's known mix-ups. Siding with the wrong one opens it as a class mix-up. Reviews skip it.
- The mix-up board: each session keeps the mix-ups students said out loud (`board` in the session payload, with who said it and whether it's open, cleared or kept) and the concept's other common mix-ups (`watch`).
- Copy check: a student asks you to rephrase when an answer matches your notes word for word, and the evaluator scores only the words you wrote yourself.
- Session responses now include `current` (who has the floor), `hands` (who's waiting), and a `speaker` on every message.
- New table `ClassStudent` stores the names you give the students.
- The mock AI waits for you to call on someone instead of moving straight to the next question.

**Web**
- `Classmate.jsx`: avatar art, moods (asking, confused, happy, fuzzy), raised-hand animation, shared roster.
- `Classroom.jsx`: the Class page and the map card.
- `Teach.jsx`: the classroom scene (board, desks, calling on students) above the chat, plus the **Speak** button.
- `useDictation.js`: speech input through the browser's speech recognition (Chrome and Edge; the button hides where it's unsupported).
- Phone layout: all four desks fit in one row.
- A new **Class** tab in the nav, and wording across the app that talks about teaching the class.

**Tests**
- `test_classroom.py` covers calling on students in any order, building on answers, mix-up read-backs, debates, copied answers, forgetting, grades and renaming.
- The existing tests now call on the next raised hand.

## Run it

Setup is the same as on main. See [Run it locally](https://github.com/Aryan-Shahane/protege/tree/main#run-it-locally). For the fastest look, create a course, choose **Use sample statistics notes** on the upload step, and teach **Sampling distributions**.

## Open questions

- Does picking who goes next feel fun, or like an extra click? A setting could let the class pick automatically.
- Do letter grades motivate, or start to feel like being graded yourself?
- How smart can the mock checks get before a real model takes over? Right now "explains the right idea" means mentioning the concept's key terms.
- Would a real model play four personalities convincingly, or should each student be a separate prompt?
- Browser speech recognition in Chrome sends audio to Google. A production version would use Azure Speech instead.
