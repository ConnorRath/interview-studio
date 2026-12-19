"""Try each step from the terminal. The web app will replace this file.

    python -m ai.terminal plan resume.pdf job.txt [notes.txt]
    python -m ai.terminal console      hold the interview
    python -m ai.terminal grade
"""
import os
import signal
import sys
from pathlib import Path

os.environ.setdefault("LIVEKIT_LOG_LEVEL", "ERROR")

from livekit.agents import AgentServer, JobContext, cli

from ai.grade import grade_interview
from ai.interviewer import hold_interview
from ai.plan import make_plan
from ai.schemas import InterviewPlan

PLAN_FILE = Path("local/plan.json")
TRANSCRIPT_FILE = Path("local/transcript.txt")
GRADE_FILE = Path("local/grade.json")

server = AgentServer(host="127.0.0.1")


def read_document(path: str) -> str:
    if path.lower().endswith(".pdf"):
        from pypdf import PdfReader

        return "\n".join(page.extract_text() for page in PdfReader(path).pages)
    if path.lower().endswith(".docx"):
        from docx import Document

        return "\n".join(paragraph.text for paragraph in Document(path).paragraphs)
    return Path(path).read_text(encoding="utf-8")


def load_plan() -> InterviewPlan:
    if not PLAN_FILE.exists():
        sys.exit("Make a plan first: python -m ai.terminal plan ai/samples/resume.txt ai/samples/job.txt")
    return InterviewPlan.model_validate_json(PLAN_FILE.read_text(encoding="utf-8"))


def plan(paths: list[str]) -> None:
    result = make_plan(*[read_document(path) for path in paths])
    PLAN_FILE.parent.mkdir(exist_ok=True)
    PLAN_FILE.write_text(result.model_dump_json(indent=2), encoding="utf-8")
    print(f"{result.role} at {result.company or 'unnamed company'}\n")
    for number, topic in enumerate(result.topics, 1):
        print(f"{number}. {topic.title}\n   {topic.opening_question}\n")


@server.rtc_session()
async def interview(ctx: JobContext) -> None:
    turns = await hold_interview(ctx, load_plan())
    transcript = "\n\n".join(f"{speaker}: {text}" for speaker, text in turns)
    TRANSCRIPT_FILE.write_text(transcript, encoding="utf-8")
    print(f"\nInterview finished. Transcript saved to {TRANSCRIPT_FILE}")
    signal.raise_signal(signal.SIGINT)  # close the terminal program


def grade() -> None:
    if not TRANSCRIPT_FILE.exists():
        sys.exit("Hold an interview first: python -m ai.terminal console")
    result = grade_interview(load_plan(), TRANSCRIPT_FILE.read_text(encoding="utf-8"))
    GRADE_FILE.write_text(result.model_dump_json(indent=2), encoding="utf-8")
    for topic in result.topics:
        print(f"{topic.rating}/4  {topic.title}\n     {topic.reason}\n")
    print("Strengths", *[f"- {item}" for item in result.strengths], sep="\n")
    print("\nImprovements", *[f"- {item}" for item in result.improvements], sep="\n")
    print(f"\nPractice next: {result.practice_next}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    command, *paths = sys.argv[1:] or [""]
    if command == "plan" and len(paths) in (2, 3):
        plan(paths)
    elif command == "console":
        load_plan()
        cli.run_app(server)
    elif command == "grade":
        grade()
    else:
        sys.exit(__doc__)
