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
5. **Continue** steps through the lecture. A progress bar across the top shows how far along you are and what's next, and a checklist on the right lists every step.

**Teaching from your slides.** When the professor teaches from a page of your slides, the board shows that slide's title and key points, written up line by line, with the original slide taped up in the corner. Click it to open the slide. A common mistake gets written up and crossed out; the recap goes on the board at the end.

![Professor Hale writes your slide's key points on the board, with the original slide in the corner](docs/screens/professor-board-slide.png)

Professor Hale is original art made from simple shapes, like the students.

## Your slides, while you learn

A **Slides** button on the teach and lecture pages opens your slides in a side panel, at the page the concept comes from. Flip pages with the buttons or the arrow keys, or switch to another file. PDFs show the real page; notes and pasted text show the page's text laid out like a slide. You can also open any file from the upload page.

The teach page also gets a progress bar: how many of the class's questions you've answered.

## Past exams and quizzes

Upload a past exam, practice test or quiz as **Past exam or quiz** (or mark a file as one later). It isn't read like slides:

- **Split into questions.** Numbered questions are pulled out, by section (numbering can restart in each one), with their answer choices and, if the file has one, the answer key. Lettered parts like (a), (b) stay with their question.
- **Linked to concepts.** Each question is linked to the concept it names. You can change the link, or unlink it, on the upload page.
- **Real questions first.** Quizzes start with up to two real questions on the concept (one multiple choice, one written), and the unit test with one per concept. Multiple choice needs the answer key to be marked; written answers are marked on the answer key if there is one, otherwise on the concept's key ideas, and the result says which. Each question shows which exam, section and page it came from, with a link to the original page.
- **In the lecture.** If one of your past exams asked about the concept, the professor works through that question before the recap.
- **Kept out of your slides.** Questions never become concepts and are never quoted as "your slides".

Only upload what your course allows you to use. Like everything else you upload, past exams stay private to your account.

![Past exam questions on the upload page, each linked to a concept](docs/screens/past-exam-upload.png)

![A quiz that starts with real questions from a past exam](docs/screens/past-exam-quiz.png)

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
| `POST /api/courses/{id}/materials` with `role=exam` · `PATCH /api/materials/{id}` | Upload a past exam, or mark a file as slides or a past exam |
| `GET /api/courses/{id}/past-questions` · `PATCH /api/past-questions/{id}` | Your past exam questions; link one to a concept |
| `GET /api/materials/{id}/file` · `GET /api/materials/{id}/pages/{n}` | The original PDF (always served as a PDF, only to you), or one page's text |

New tables `Lecture`, `QuizAttempt` and `PastQuestion`, and a `role` column on `Material` (slides or exam), added to existing databases on startup. The professor goes through the same AI boundary as the students (`ai.get_ai()`), so Azure OpenAI can replace the rule-based stand-in in [`api/mock_professor.py`](api/mock_professor.py). Code: [`api/professor.py`](api/professor.py), [`api/pasttests.py`](api/pasttests.py), [`web/src/Lecture.jsx`](web/src/Lecture.jsx), [`web/src/Quiz.jsx`](web/src/Quiz.jsx), [`web/src/Slides.jsx`](web/src/Slides.jsx) (PDF pages are drawn with pdf.js). Tests: [`api/test_professor.py`](api/test_professor.py), [`api/test_pasttests.py`](api/test_pasttests.py).

## Open questions

- Splitting past exams works on clearly numbered questions. Scanned exams, figures and matrices need Azure AI Document Intelligence: until then, the quiz links to the original page so you can see what the text lost.
- Concept maps from real lecture slides are still rough with the rule-based extractor (this branch filters title slides, formulas and table headers, but a real model is the fix). Questions only link to a concept that's named in them, so a rough map means fewer links, not wrong ones.
- Should classmates ask exam-style questions from your past exams while you teach?

- Does sitting in on a lecture first make students better teachers afterwards, or do they just repeat the professor? Worth measuring: compare C·A·R·T marks for concepts taught with and without a lecture first.
- Should the professor be able to call on you, the way you call on students in classroom mode?
- The rule-based professor is only as good as the slides. A real model could explain with its own examples, but it must stay grounded in the student's materials.
- Classmates' quiz scores are simulated. Should they instead answer from what each one actually remembers of your lessons?
