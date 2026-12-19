"""Connect a browser to the voice agent through a LiveKit room. LiveKit carries the audio."""
import os
from datetime import timedelta

from livekit import api

AGENT_NAME = "interview-studio"


def room_access(interview_id: int) -> dict[str, str]:
    """What the browser needs to join. Joining also calls the voice agent into the room."""
    room = f"interview-{interview_id}"
    agent = api.RoomAgentDispatch(agent_name=AGENT_NAME, metadata=str(interview_id))
    token = (
        api.AccessToken(os.environ["LIVEKIT_API_KEY"], os.environ["LIVEKIT_API_SECRET"])
        .with_identity("candidate")
        .with_ttl(timedelta(hours=1))
        .with_grants(api.VideoGrants(room_join=True, room=room, can_publish_sources=["microphone"]))
        .with_room_config(api.RoomConfiguration(agents=[agent]))
    )
    return {"url": os.environ["LIVEKIT_URL"], "token": token.to_jwt()}
