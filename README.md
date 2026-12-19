# Interview Studio

Give it your resume and a job posting. It holds a spoken mock interview, then grades it.

This is a focused rewrite of a larger prototype. [The plan](docs/PLAN.md) explains what was
kept, what was left out, and what comes next.

```mermaid
flowchart LR
    A([Resume and job]) --> B[Plan<br/>1 AI call]
    B --> C[Interview<br/>live voice agent]
    C --> D[Grade<br/>1 AI call]
    D --> E([Ratings and feedback])
```

All three steps work on the website and from the terminal.

## Code

| File | What it does |
|---|---|
| `ai/plan.py` | Turns a resume and job posting into 4 to 6 interview topics |
| `ai/interviewer.py` | The voice agent that holds the interview |
| `ai/grade.py` | Rates the transcript and suggests what to practice |
| `ai/schemas.py` | The structured outputs the AI must return |
| `ai/prompts.py` | Every prompt |
| `ai/services.py` | Every model, voice, provider and timing setting. Swap services here |
| `ai/terminal.py` | Runs each step without the website |
| `studio/` | The website's pages, forms, file reading and database tables |
| `studio/rooms.py` | Lets a browser into a LiveKit room and calls the voice agent |
| `studio/management/commands/interviewer.py` | The voice agent for the website |
| `interview_studio/` | Django settings and URLs |
| `templates/`, `static/` | Pages, one stylesheet and four small scripts |

Built with Django, [LiveKit Agents](https://docs.livekit.io/agents/) for the conversation,
Pydantic for structured outputs, and [OpenRouter](https://openrouter.ai) for the AI models.

## Setup

You need Python 3.12 and an OpenRouter key. In PowerShell:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
Copy-Item .env.example .env   # then fill it in
.venv\Scripts\python manage.py migrate
.venv\Scripts\python manage.py createsuperuser
```

## Try the interview

```powershell
.venv\Scripts\python -m ai.terminal plan ai\samples\resume.txt ai\samples\job.txt
.venv\Scripts\python -m ai.terminal console
.venv\Scripts\python -m ai.terminal grade
```

Results are saved in `local/`, which Git ignores. Resume, job and interview content is sent
to the AI providers through OpenRouter.

## Run the website

Interviews need a [LiveKit Cloud](https://cloud.livekit.io) project; put its URL and keys in
`.env`. Run these two programs side by side, each in its own terminal:

```powershell
.venv\Scripts\python manage.py runserver
```

```powershell
.venv\Scripts\python manage.py interviewer
```

LiveKit carries the audio between your browser and the voice agent. Stopping the voice agent
during an interview loses that interview.

## Run the tests

```powershell
.venv\Scripts\python manage.py test
```

They are offline: every AI call is mocked, and they use a temporary database.
