# Challenge Zone

A small formative-assessment tool for classrooms, rebuilt from the system described in
*Web-Based Dynamic Assessment for Learning* (Pfaffman, Schwartz & Martin, AERA 2001).

Students pick questions in any order from a grid, can read resources first, say how sure
they are, get immediate feedback, and can try again. The class sees a colour-coded graph
of how everyone is doing on each question, try by try.

Two kinds of question:

- **Teach Billy** — Billy was asked a question and gave an answer. The student picks the advice to give him.
- **Balance scale** — weights sit on pegs. The student predicts which way the beam tips (and can be asked to explain with math).

Teachers write and change questions in the **Teacher menu**: every question has a *Kind of question*
chooser, and every text box has an *Add a picture* button. The app starts with sample questions,
which can all be changed or deleted.

A picture appears in the text as a code like `[image:abc123 a mayfly nymph]`. Move the code to
move the picture; the words after the id describe it for students who cannot see it. Pictures are
shrunk to 800 pixels before they are saved. (In the just-open-the-file version a browser holds
only about a dozen pictures.)

To share a set of questions, or move it from one way of running the app to another, use
**Save these questions to a file** in the Teacher menu, then **Load questions from a file**
in the other place and click **Save all changes**. The file includes the pictures and the
title, but not the student names or any responses.

A question that is not a balance scale can leave *What Billy said* blank, which makes it an
ordinary multiple-choice question.

## Ready-made question sets

The Teacher menu has **Show ready-made question sets**, which lists the sets in this
repository's [`samples/`](samples) folder and loads one with a click. Each is built so that a
learner who works through every question can discover the rule for themselves:

- **Balance Scale** — which way will the beam tip?
- **Angles in Shapes** — find the missing angle (with pictures)
- **Turkish Plurals** — is it *-ler* or *-lar*?

You can also load a set from any web address, for example one you keep in your own repository.

To contribute a set: make it in the Teacher menu, click **Save these questions to a file**, add
the file to `samples/`, add a line for it to `samples/index.json`, and open a pull request.

## Three ways to run it

The whole app is `index.html`. Where the data goes depends on how you open it.

### 1. Just open the file (data stays in one browser)

Double-click `index.html`, or put it on any web host. Nothing to install.
Answers are kept in that browser only, so this suits one shared computer or trying things out.
The Teacher menu can download the responses as a spreadsheet (CSV). There is no teacher password in this mode.

### 2. Google Sheet (free, no server, data lands in a spreadsheet)

1. Make a new Google Sheet.
2. **Extensions → Apps Script**. Replace the code there with the contents of `Code.gs`.
3. Click **+ → HTML**, name the file `index`, and replace its contents with the contents of `index.html`.
4. **Deploy → New deployment → Web app**. Set *Execute as* **Me** and *Who has access* **Anyone**. Approve the permissions.
5. Open the web app link once, then give it to students.

The first visit adds four tabs to the Sheet: `Questions`, `Roster`, `Responses`, `Settings`.
Your teacher password is in the `Settings` tab. Use it in the Teacher menu and click
**Save all changes** once to copy the sample questions into the `Questions` tab. After that
you can edit questions either in the app or straight in the Sheet.

Students do not need Google accounts. Expect a second or two of delay on each save.

### 3. Your own server (one SQLite file)

    python3 server.py

Needs only Python 3. It prints the address and the teacher password. Settings are environment variables:

| Variable | Default | |
|---|---|---|
| `PORT` | `8000` | |
| `HOST` | `127.0.0.1` | `0.0.0.0` lets other computers on the network connect |
| `CZ_DB` | `challenge-zone.db` | the data file; back this up |
| `TEACHER_PASSWORD` | random, saved in the data file | |

On the public internet, put it behind a reverse proxy that provides HTTPS (Caddy, nginx).

Check that it works: `python3 test.py`

## The data

Every backend stores the same rows:

| Column | |
|---|---|
| `time`, `student`, `qid` | when, who, which question |
| `kind` | `answer`, or `rating` when a student rated a resource |
| `attempt` | 0 for the first try at that question, 1 for the second… |
| `value` | the answer chosen, or the title of the resource rated |
| `correct` | 1 or 0 |
| `rating` | 1–5: how sure (answers) or how helpful (resources) |
| `explanation` | what the student wrote, if the question asked |

## Things to know

- Students say who they are by picking or typing a name. There are no student passwords, so a student can pretend to be another.
- Without the teacher password, other students' names are removed from the data before it is sent to a browser.
- Answers are checked in the browser, so a determined student could find the correct answers. This is a practice tool, not a test.
