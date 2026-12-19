"""Step 2: hold the interview by voice, following the plan.

LiveKit runs the conversation: it listens, notices when you have finished, gets a reply
and speaks it. This file says who the interviewer is and when the interview ends.
"""
import asyncio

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


async def hold_interview(ctx: JobContext, plan: InterviewPlan) -> list[tuple[str, str]]:
    """Run one interview and return what was said, as (speaker, text) pairs."""
    session = services.voice_session()
    closed = asyncio.Event()  # set when either side ends the interview
    session.on("close", lambda _: closed.set())
    ctx.room.on("disconnected", lambda _: closed.set())  # or our own connection is lost
    await session.start(agent=Interviewer(plan), room=ctx.room)
    try:
        await asyncio.wait_for(closed.wait(), MINUTES * 60)
    except TimeoutError:
        await session.say(prompts.TIME_UP)
        session.shutdown()
        await closed.wait()
    return turns(session)


def turns(session: AgentSession) -> list[tuple[str, str]]:
    names = {"assistant": "Interviewer", "user": "Candidate"}
    return [
        (names[item.role], item.text_content)
        for item in session.history.items
        if item.type == "message" and item.role in names and item.text_content
    ]
