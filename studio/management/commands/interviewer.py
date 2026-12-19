"""The voice agent: waits for interviews started on the website, holds them and saves them."""
import asyncio

from asgiref.sync import sync_to_async
from django.core.management.base import BaseCommand
from django.utils import timezone
from livekit.agents import AgentServer, JobContext

from ai.interviewer import hold_interview
from ai.schemas import InterviewPlan
from studio.models import Interview, Turn
from studio.rooms import AGENT_NAME

server = AgentServer(host="127.0.0.1")  # its status page stays on this computer


@server.rtc_session(agent_name=AGENT_NAME)
async def interview(ctx: JobContext) -> None:
    record = await Interview.objects.select_related("application").aget(pk=int(ctx.job.metadata))
    if record.ended_at is None:  # reloading the page mid-interview can call us back too late
        turns = await hold_interview(ctx, InterviewPlan.model_validate(record.application.plan))
        await sync_to_async(save)(record, turns)
    await ctx.delete_room(ctx.job.room.name)  # tells the browser the interview is over


def save(record: Interview, turns: list[tuple[str, str]]) -> None:
    Turn.objects.bulk_create(
        Turn(interview=record, speaker=speaker, text=text) for speaker, text in turns
    )
    record.ended_at = timezone.now()
    record.save()


class Command(BaseCommand):
    help = "Run the voice agent. Keep it running next to the website."

    def handle(self, *args, **options) -> None:
        self.stdout.write("The interviewer is ready. Press Ctrl+C to stop.")
        try:
            asyncio.run(server.run(devmode=True))
        except KeyboardInterrupt:
            pass
