# Interview Studio: plan

## The app

Give it your resume and a job posting. It holds a spoken mock interview, then grades it.

Build the simplest version that works. Add checks and guardrails only where real use shows
they are needed.

## How it works

```mermaid
flowchart LR
    A([Resume, job, notes]) --> B[Plan<br/>1 AI call]
    B --> C[Interview<br/>live voice agent]
    C --> D([Transcript])
    D --> E[Grade<br/>1 AI call]
    E --> F([Results page])
```

| Step | What it does | Built with |
|---|---|---|
| **Plan** | Reads the documents and returns 4 to 6 topics with opening questions | One OpenAI-style call through OpenRouter |
| **Interview** | Talks with the candidate, following the plan | LiveKit Agents |
| **Grade** | Reads the transcript and returns ratings and feedback | One OpenAI-style call through OpenRouter |

- **Plan and Grade are single calls.** No graph, loop, automatic repair or second opinion.
  If one fails, show the error and a "Try again" button.
- **The interviewer is one agent with one prompt.** The prompt contains the plan and a few
  rules: one question at a time, follow up when an answer is vague, then move on.
- **LiveKit runs the conversation:** listening, knowing when the candidate has finished,
  replying, speaking and being interrupted.
- **Our code ends the interview** at the time limit.

## Structured outputs

```
InterviewPlan
  candidate_name, role, company
  topics: [ title, why_it_matters, background, opening_question ]

InterviewGrade
  topics: [ title, rating 1-4, reason, quote ]
  strengths: [ up to 2 ]
  improvements: [ up to 2 ]
  practice_next
```

## Why LiveKit

It is made for live voice conversations and already contains the listen, think and speak
loop. Plan and Grade are single calls, so they need no framework.

## Code

```
ai/
  services.py     every outside service, model, voice and timing setting
  plan.py         one call
  interviewer.py  the voice agent
  grade.py        one call
  schemas.py      the two outputs above
  prompts.py      every prompt
  terminal.py     runs each step without the website
studio/           Django app: pages, forms, file reading, tables, tests, and the voice agent command
```

- **Swapping a service** means editing `services.py` only. The other files never name a
  provider. LiveKit itself also appears in the voice agent, `terminal.py`, `studio/rooms.py`
  and the interview page.
- **Each step stands alone:** Plan returns data, Interview takes a plan and returns a
  transcript, Grade takes both. None of them touch the website or database.
- **Three tables:** `Application`, `Interview`, `Turn`.
- **Six pages:** home, your interviews, new application, plan, interview, grade, using the
  current design.
- **Two programs to run:** the Django site and the voice agent. LiveKit's
  cloud carries the audio between the browser and the agent.

Basic protections stay: login, upload size and type limits, keys in `.env`, and a maximum
interview length.

## Build order

1. **Talk to it.** *Done.* The voice sounded natural and did not cut in, but it waited too
   long, so the longest wait was shortened. Fine-tune once the website works.
2. **Grade.** *Done.* One call on a saved transcript.
3. **Web pages** on the current design, connected to the voice agent. *Done.*
4. **README.** *Done.* **A short demo video** comes next.

## Later, not now

- Guardrails and tighter structured outputs.
- Evals.
- Website hosting: invite links, spending limits, deleting resumes automatically, visitors'
  own keys.

## Why it is this small

This is a rewrite of a prototype that grew from 18 modules to 97 in three months. Review,
study and practice features became more than half of its app code, and reviewing a
5-question interview took 11 to 16 AI calls. This version keeps the one workflow that
mattered: plan, interview, grade.

## Not building

Web research, question banks, multiple-choice or coding questions, study plans, answer
retries, progress dashboards, model pickers, or custom audio streaming.

## Sources

- LiveKit: [turn handling](https://docs.livekit.io/agents/logic/turns/),
  [OpenRouter support](https://docs.livekit.io/agents/models/llm/openrouter/),
  [running locally](https://docs.livekit.io/transport/self-hosting/local/),
  [pricing](https://livekit.com/pricing)
- Pipecat: [local connections](https://docs.pipecat.ai/api-reference/server/services/transport/small-webrtc),
  [OpenRouter support](https://docs.pipecat.ai/api-reference/server/services/llm/openrouter)
- OpenAI: [voice agents](https://developers.openai.com/api/docs/guides/voice-agents),
  [pricing](https://developers.openai.com/api/docs/pricing)
