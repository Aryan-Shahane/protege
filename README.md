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
3. **You answer.** If it's too short, the student looks puzzled and asks again. If it contains a common misconception, they question it.
4. **Your answer lands.** That student pops a *Got it!*, and everyone with a question left raises a hand.
5. **You call on someone**, in any order, or hit **Pick for me**.
6. **Class dismissed** once everyone has asked. Feedback shows which student understood each dimension ("Rafa got it", "Juno half gets it").

![A short answer leaves Rafa confused, so he asks you to explain it differently](docs/screens/classroom-confused.png)

Students never grade you. Scores still come from the separate evaluator, with quotes from your explanation as evidence.

![Feedback shows which student got each dimension](docs/screens/classroom-feedback.png)

## The Class page

![The Class page: level, XP, and what each student remembers in your words](docs/screens/classroom-class-page.png)

- **Class level and XP.** A student gains 10 xp when they fully get a concept from you, and 4 when it's still shaky.
- **What each student remembers,** in your own words, marked *Remembers*, *Shaky*, or *Getting fuzzy*.
- **Needs a refresher.** A week after the class learns a concept, they get fuzzy until you review it with them.
- **Class mix-ups.** Misconceptions the class picked up from you, with a link to teach that concept again.

The map also has a **Your class** card showing each student's face and the class level.

## What's different from main

**API**
- `classroom.py`: the roster, the classroom summary, and renaming.
  - `GET /api/classroom`, `PATCH /api/classroom/students/{key}`.
  - `GET /api/courses/{id}/classroom`: memories, fuzzy concepts, mix-ups, XP and level.
- `POST /api/sessions/{id}/call` calls on a student with a raised hand.
- Session responses now include `current` (who has the floor), `hands` (who's waiting), and a `speaker` on every message.
- New table `ClassStudent` stores the names you give the students.
- The mock AI waits for you to call on someone instead of moving straight to the next question.

**Web**
- `Classmate.jsx`: avatar art, moods (asking, confused, happy, fuzzy), raised-hand animation, shared roster.
- `Classroom.jsx`: the Class page and the map card.
- `Teach.jsx`: the classroom scene (board, desks, calling on students) above the chat.
- A new **Class** tab in the nav, and wording across the app that talks about teaching the class.

**Tests**
- `test_classroom.py` covers calling on students in any order, memory, levels and renaming.
- The existing tests now call on the next raised hand.

## Run it

Setup is the same as on main. See [Run it locally](https://github.com/Aryan-Shahane/protege/tree/main#run-it-locally). For the fastest look, create a course, choose **Use sample statistics notes** on the upload step, and teach **Sampling distributions**.

## Open questions

- Does picking who goes next feel fun, or like an extra click? A setting could let the class pick automatically.
- Should students take part beyond asking questions, for example by disagreeing with each other?
- Would a real model play four personalities convincingly, or should each student be a separate prompt?
