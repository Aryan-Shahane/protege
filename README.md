# protégé · Learn on your own

**A classroom for the things no class teaches you.**

Most of what people learn after school has no course: interview prep, a new language, music theory, a certification, a framework for work. You learn it from videos and articles, alone, with nobody checking whether it stuck. This branch lets you open a classroom for any of it. You get a professor to sit in on, classmates to teach, quizzes, and a map of what you've really got down.

This branch builds on the [professor-mode branch](https://github.com/Aryan-Shahane/protege/tree/professor-mode#readme), which itself builds on the [classroom branch](https://github.com/Aryan-Shahane/protege/tree/classroom#readme). Everything there works the same here. This README covers only what's new.

> An experiment, not planned for merging yet. For the core product, see the [README on main](https://github.com/Aryan-Shahane/protege/tree/main#readme).

![New course: for a class I'm taking, or on my own. The coding interview course is ready to start.](docs/screens/learn-on-your-own.png)

---

## Two kinds of course

**New course** now starts with one choice:

- **For a class I'm taking.** Same as before: upload your slides, notes and past exams, and your class follows your course.
- **On my own.** No class needed. There are two ways in:
  - **Start from a ready-made course.** It comes with its own notes, a practice set and practice links, so you can start teaching in a minute.
  - **Your own topic.** Type the topics you want to learn, one per line, in order. They become your concept map, each one building on the one before (change that on the review page). Then add any notes, articles or book chapters you're learning from, as with any course.

Both kinds also get an optional **Finish by** date, which drives the plan the way an exam date does. In a self-study course, "Exam plan" in the nav becomes "Plan".

## The sample course: coding interview patterns

The first ready-made course, and the example for the whole idea. Seven patterns, in four groups:

| Group | Concepts |
| --- | --- |
| Foundations | Big-O complexity |
| Arrays and strings | Hash maps, two pointers, sliding window |
| Searching | Binary search |
| Graphs and DP | BFS and DFS, dynamic programming |

Each pattern has what the statistics course has:
- your classmates' questions: what it is, how it differs from a look-alike, a worked example, a "what if", and where else it shows up
- a rubric for C·A·R·T
- a common mistake for the mix-up board, like "binary search works on unsorted data" or "DFS finds the shortest path"

Teaching a pattern works like a whiteboard interview. You explain the idea, walk through an example, and say what happens to the running time when something changes. No code is run.

**Practice set.** A short set of original practice problems, loaded as the course's past exam: four multiple-choice questions with an answer key, and four "talk it through" problems. Every question links to its pattern, so the professor works through one in each lecture and quizzes start with them.

**Practice it.** Each pattern lists a few related LeetCode problems, beside the lecture and the teaching page. The idea is to teach the pattern here first, then go solve one there. These are plain links: no LeetCode problem text or solutions are copied into the app. The notes and practice problems are written for this project.

![Professor Hale lectures on two pointers, with the notes page on the board and LeetCode practice links on the right](docs/screens/coding-course-lecture.png)

## Adding more ready-made courses

A ready-made course is three things in [`api/starters.py`](api/starters.py):
- a pack: concepts, questions, rubrics and common mistakes, the same shape as the statistics pack
- notes pages
- a practice set in the past-exam format

The coding course lives in [`api/pack_coding.py`](api/pack_coding.py). More could come from the community or from partners, like bootcamps, certification programs or open courseware.

## API

| Route | What it does |
| --- | --- |
| `GET /api/starters` | The ready-made courses |
| `POST /api/courses` with `mode: "self"` | A course you're taking on your own (`class` is the default) |
| `POST /api/courses/{id}/starter` | Add a ready-made course's notes and practice set, and build its map |
| `POST /api/courses/{id}/outline` | Your own topic: the topics you list become the map, in order (up to 20) |

Teaching sessions and lectures now include `links`: practice links for the concept, when its course has them. Courses get a new `mode` column, added to existing databases on startup. Tests: [`api/test_starters.py`](api/test_starters.py).

## Open questions

- **Your own topic without notes.** Your class can only ask general questions ("what is it, in your own words?") until Azure OpenAI is connected, because the rule-based stand-in only knows the courses it ships with. With a model, the professor could explain any topic. But it needs to cite sources, or ask you to add some, so it isn't making things up.
- **Keeping at it.** People learning on their own drop off without a deadline. The [study-tools branch](https://github.com/Aryan-Shahane/protege/tree/study-tools#readme) has a streak, achievements and a calendar. A daily goal, streak freezes and reminders would matter most here.
- **Running code.** Should the coding course also run code in the browser, with sample tests? Explaining is what protégé measures, but interviews also want working code.
- **Which courses next?** Data structures basics, SQL, system design, intro statistics, Spanish for travel. And should people be able to share courses they've built?
