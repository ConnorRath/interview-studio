# Interview Studio

[![Tests](https://github.com/ConnorRath/interview-studio/actions/workflows/tests.yml/badge.svg)](https://github.com/ConnorRath/interview-studio/actions/workflows/tests.yml)

Give it your resume and a job posting. It plans an interview around both, holds it with you
out loud, then grades your answers and shows you the words behind each rating.

```mermaid
flowchart LR
    A([Resume and job]) --> B[Plan<br/>1 AI call]
    B --> C[Interview<br/>live voice agent]
    C --> D[Grade<br/>1 AI call]
    D --> E([Ratings and feedback])
```

I built it to practice for my own interviews, to learn how live voice agents really work, and
to show how I design software around AI models.

## Why this is version two

My first draft got away from me. In three months it grew from 18 modules to 97. Review, study
and practice features took over from the interview itself, and reviewing five questions took 11
to 16 AI calls. It was slow, and I could no longer say exactly which calls, prompts and loops
were running, or explain every part of the code.

So I started again with a narrower goal: plan, interview, grade. I wanted direct control over
everything the AI does. This version is about 750 lines of Python, not counting tests, and you
can read every prompt in [one file](ai/prompts.py). [The plan](docs/PLAN.md) lists what I left
out on purpose.

## Decisions

- **One AI call per step.** The plan is one call and the grade is one call. There are no agent
  loops and no second opinions. If a call fails, the page says so and offers to try again.
- **One interviewer, one prompt.** The voice agent follows a plan you can read before you
  start. It asks one question at a time and follows up on vague answers. Code, not the model,
  enforces the 10 minute limit.
- **Every service in one place.** Each model, voice, provider and timing setting is in
  [`ai/services.py`](ai/services.py), so swapping one means editing one file.

## What I learned

- **More reasoning wasn't worth the wait.** A plan took about 14 seconds with the model's
  reasoning on and about 2 with it off, so it is off.
- **A live call has to survive losing its connection.** If the voice agent dropped out, the
  whole interview was lost. Now what was said is saved about a second later.
- **A narrow interviewer is a good place to stop, for now.** Better prompting could make the
  questions deeper and harder, and add "gear changes" that shift topics more naturally. For
  this version, keeping the interviewer focused mattered more.

## Limits

- It is made for one person or a small group. SQLite is plenty for that, and needs no setup.
  For many users I would first move the AI calls into a background queue, because a page now
  waits while its plan or grade is made. Then I would move to PostgreSQL.
- Stopping the voice agent during an interview loses that interview.
- Grades are practice feedback from an AI model. A borderline answer can be rated a point
  higher or lower on another try.

## Run it yourself

You need Python 3.12 and an [OpenRouter](https://openrouter.ai) key with some credit. These
commands are for PowerShell. On macOS or Linux, use `.venv/bin/python` instead of
`.venv\Scripts\python`.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
Copy-Item .env.example .env
.venv\Scripts\python manage.py migrate
.venv\Scripts\python manage.py createsuperuser
```

The tests already work at this point. They are offline, so they need no keys and cost nothing:

```powershell
.venv\Scripts\python manage.py test
```

Next, open `.env` and add your keys. Its notes say what each one is for.

**On the website.** Spoken interviews need a [LiveKit Cloud](https://cloud.livekit.io) project,
which carries the audio. Run these side by side, each in its own terminal, then open
http://localhost:8000 and sign in with the account you made above:

```powershell
.venv\Scripts\python manage.py runserver
```

```powershell
.venv\Scripts\python manage.py interviewer
```

**In the terminal.** This needs only the OpenRouter key, and uses a made-up resume and job:

```powershell
.venv\Scripts\python -m ai.terminal plan ai\samples\resume.txt ai\samples\job.txt
.venv\Scripts\python -m ai.terminal console
.venv\Scripts\python -m ai.terminal grade
```

**Privacy.** The text of your resume, the job posting and the interview is sent to AI providers
through OpenRouter. On the website, the audio also passes through LiveKit. Transcripts and
grades are saved on your computer; recordings are not.

## Code

| File | What it does |
|---|---|
| `ai/plan.py` | Turns a resume and job posting into 4 to 6 interview topics |
| `ai/interviewer.py` | The voice agent that holds the interview |
| `ai/grade.py` | Rates the transcript and suggests what to practice |
| `ai/schemas.py` | The structured outputs the AI must return |
| `ai/prompts.py` | Every prompt |
| `ai/services.py` | Every model, voice, provider and timing setting |
| `ai/terminal.py` | Runs each step without the website |
| `studio/` | The website's pages, forms, file reading, database tables and tests |
| `studio/rooms.py` | Lets a browser into a LiveKit room and calls the voice agent |
| `studio/management/commands/interviewer.py` | The voice agent for the website |
| `interview_studio/` | Django settings and URLs |
| `templates/`, `static/` | Pages, one stylesheet and four small scripts |

Built with Django, [LiveKit Agents](https://docs.livekit.io/agents/) for the conversation,
Pydantic for structured outputs, and OpenRouter for the AI models.

## How AI helped

AI coding tools wrote much of this code. I set the scope, the design and how the AI process
works, and reviewed each piece as it was built.

## License

[MIT](LICENSE)
