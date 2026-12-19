"""Step 2: hold the interview by voice, following the plan.

LiveKit runs the conversation: it listens, notices when you have finished, gets a reply
and speaks it. This file says who the interviewer is and when the interview ends.
"""
import asyncio
from collections.abc import Callable

from livekit.agents import Agent, AgentSession, JobContext
from livekit.agents.beta.tools import EndCallTool

from ai import prompts, services
from ai.schemas import InterviewPlan

MINUTES = 10


class Interviewer(Agent):
    def __init__(self, plan: InterviewPlan) -> None:
        topics = "\n\n".join(
            f"{number}. {topic.title}\n"
            f"Why it matters: {topic.why_it_matters}\n"
            f"Resume: {topic.background}\n"
            f"Opening question: {topic.opening_question}"
            for number, topic in enumerate(plan.topics, 1)
        )
        super().__init__(
            instructions=prompts.INTERVIEWER.format(
                role=plan.role,
                company=f" at {plan.company}" if plan.company else "",
                name=plan.candidate_name or "the candidate",
                topics=topics,
            ),
            tools=[EndCallTool(
                extra_description="Also call this after the last topic is finished.",
                end_instructions=prompts.GOODBYE,
                delete_room=False,
            )],
        )

    async def on_enter(self) -> None:
        self.session.generate_reply(instructions=prompts.GREETING.format(minutes=MINUTES))


async def hold_interview(
    ctx: JobContext, plan: InterviewPlan, on_finish: Callable[[str], None]
) -> None:
    """Run one interview, then pass its transcript to on_finish."""
    session = services.voice_session()
    session.on("close", lambda _: on_finish(transcript(session)))
    await session.start(agent=Interviewer(plan), room=ctx.room)

    await asyncio.sleep(MINUTES * 60)
    await session.say(prompts.TIME_UP)
    session.shutdown()


def transcript(session: AgentSession) -> str:
    names = {"assistant": "Interviewer", "user": "Candidate"}
    return "\n\n".join(
        f"{names[item.role]}: {item.text_content}"
        for item in session.history.items
        if item.type == "message" and item.role in names
    )
