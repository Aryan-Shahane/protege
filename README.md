# protégé · Professor mode

**Swap seats. A professor teaches, and you're one of the students.**

This branch builds on the [classroom branch](https://github.com/Aryan-Shahane/protege/tree/classroom#readme), where you teach four AI students from the front of the class. Hit **⇄ Swap seats** and the roles flip: Professor Hale lectures, and you sit in the class next to Sam, Juno, Rafa and Wren. They ask their usual questions, you can raise your hand any time, and afterwards everyone takes the same quiz.

> This is an experiment on top of `classroom` and isn't planned for merging yet. For the core product, see the [README on main](https://github.com/Aryan-Shahane/protege/tree/main#readme).

![Professor Hale lectures; Rafa asks what a bigger sample changes, and you're at the desk in the middle](docs/screens/professor-lecture.png)

---

## Why swap

Teaching is where protégé measures understanding, but sometimes you don't know a concept well enough to teach it yet. Sitting in on a short lecture first, then checking yourself with a quiz, gives you something to start from. Then you swap back and teach it, which is still where your C·A·R·T marks come from.

## The lecture

**⇄ Swap seats** is on the Teach and Class pages. Pick a concept, or sit in straight from the lesson you're on.

1. **Professor Hale introduces the concept** from its summary and quotes your own slides, with the file and page.
2. **Your classmates ask their questions**, one each, in the order they always do: Sam asks what it is, Juno wants a real example, Rafa asks what changes and why, and Wren asks where else it shows up. The professor answers each.
3. **A common mistake.** Before the examples, the professor warns about the concept's most common mix-up (the same ones the classroom's mix-up board watches for).
4. **You raise your hand.** Type a question at any point. The professor answers from your materials, and your question appears where you asked it. Ask something that repeats a common mistake and you'll be told so.
5. **Continue** steps through the lecture. A checklist on the right shows where you are.

Professor Hale is original art made from simple shapes, like the students.

## Quizzes and the unit test

After the lecture, **Take the quiz**. Everyone in the class takes it: you and your four classmates.

| Question | What it checks |
| --- | --- |
| Which of these describes the concept? | The definition, against other concepts' definitions |
| True or false: a common mistake | Whether you'd fall for the mix-up |
| Which line from your slides is about it? | Whether you can find it in your own materials |
| Explain it in your own words | Short answer, graded on the key ideas (the same ones the evaluator looks for) |

Wrong options never mention the concept itself, so none of them can be argued right.

The **unit test** (on the Swap seats page) asks the definition and true-or-false questions for up to five concepts you can reach on your map, plus one short answer.

**Results.** You see your score, where you placed in the class, and each classmate's score. Every question shows what you picked, the right answer and why. Answers are never sent to your browser before you hand it in, and you can only hand it in once.

**How your classmates do.** Each one is good at one kind of question (Sam at definitions, Rafa at spotting mistakes, Juno at finding it in the slides; Wren is steady on everything), and they all do better on concepts you've already taught them in class. So teaching the class pays off when they sit a quiz too.

![Quiz results: you placed 3rd of 5, with each classmate's score](docs/screens/professor-quiz.png)

## What it doesn't change

Quiz and test scores are kept separately and don't change your C·A·R·T marks. Those still only come from teaching, because a multiple-choice score can't show understanding the way an explanation can.

## API

All routes need the signed-in user and only see that user's courses.

| Route | What it does |
| --- | --- |
| `POST /api/concepts/{id}/lecture` | Starts a lecture: the professor's script, with the classmates' questions |
| `GET /api/lectures/{id}` | A lecture and your questions so far |
| `POST /api/lectures/{id}/ask` | Ask the professor a question |
| `POST /api/lectures/{id}/quiz` | A quiz on the lecture's concept |
| `POST /api/courses/{id}/unit-test` | A unit test across concepts |
| `POST /api/quizzes/{id}/submit` | Hand it in: your marks, explanations, classmates' scores and your place |
| `GET /api/quizzes/{id}` · `GET /api/courses/{id}/quizzes` | One attempt, or your recent scores |

Two new tables, `Lecture` and `QuizAttempt`. The professor goes through the same AI boundary as the students (`ai.get_ai()`), so Azure OpenAI can replace the rule-based stand-in in [`api/mock_professor.py`](api/mock_professor.py). Code: [`api/professor.py`](api/professor.py), [`web/src/Lecture.jsx`](web/src/Lecture.jsx), [`web/src/Quiz.jsx`](web/src/Quiz.jsx). Tests: [`api/test_professor.py`](api/test_professor.py).

## Open questions

- Does sitting in on a lecture first make students better teachers afterwards, or do they just repeat the professor? Worth measuring: compare C·A·R·T marks for concepts taught with and without a lecture first.
- Should the professor be able to call on you, the way you call on students in classroom mode?
- The rule-based professor is only as good as the slides. A real model could explain with its own examples, but it must stay grounded in the student's materials.
- Classmates' quiz scores are simulated. Should they instead answer from what each one actually remembers of your lessons?
