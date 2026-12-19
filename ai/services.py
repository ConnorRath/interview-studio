"""The only file that knows which outside services the app uses.

To swap a model, voice or provider, or to change the timing, edit this file and nothing else.
Everything currently goes through one OpenRouter account.
"""
import os
from typing import TypeVar

from dotenv import load_dotenv
from livekit.agents import AgentSession, inference
from livekit.plugins import openai as livekit_openai
from livekit.plugins.openai.tts import AUDIO_STREAM_MODELS
from openai import OpenAI
from pydantic import BaseModel

load_dotenv()

Output = TypeVar("Output", bound=BaseModel)

OPENROUTER = {
    "api_key": os.environ["OPENROUTER_API_KEY"],
    "base_url": "https://openrouter.ai/api/v1",
}
FAST_HOSTS = {"order": ["cerebras", "groq"]}  # OpenRouter tries these companies first

WRITING_MODEL = "anthropic/claude-haiku-5.5"  # plans and grades
INTERVIEWER_MODEL = "anthropic/claude-haiku-5.5"
SPEECH_TO_TEXT_MODEL = "nvidia/parakeet-tdt-0.6b-v3"
TEXT_TO_SPEECH_MODEL = "mistralai/voxtral-mini-tts-2603"
VOICE = "en_paul_neutral"

# Seconds of silence before the interviewer replies.
WAIT_WHEN_FINISHED = 1.2  # you sound finished
WAIT_WHEN_THINKING = 3.0  # you sound like you are mid-thought


def ask(instructions: str, content: str, output: type[Output]) -> Output:
    """Make one AI call and return its answer as the given schema."""
    response = OpenAI(**OPENROUTER).chat.completions.parse(
        model=WRITING_MODEL,
        messages=[
            {"role": "system", "content": instructions},
            {"role": "user", "content": content},
        ],
        response_format=output,
        extra_body={"provider": {**FAST_HOSTS, "require_parameters": True}},
    )
    return response.choices[0].message.parsed


def voice_session() -> AgentSession:
    """Put together the parts of a live conversation: ears, brain, voice and turn-taking."""
    # OpenRouter sends speech as plain audio, which LiveKit only expects from models in this set.
    AUDIO_STREAM_MODELS.add(TEXT_TO_SPEECH_MODEL)
    return AgentSession(
        stt=livekit_openai.STT(model=SPEECH_TO_TEXT_MODEL, use_realtime=False, **OPENROUTER),
        llm=livekit_openai.LLM.with_openrouter(
            model=INTERVIEWER_MODEL, provider=FAST_HOSTS, reasoning_effort="low", **OPENROUTER
        ),
        tts=livekit_openai.TTS(
            model=TEXT_TO_SPEECH_MODEL, voice=VOICE, response_format="mp3", **OPENROUTER
        ),
        # These two run on this computer.
        vad=inference.VAD(),
        turn_handling={
            "turn_detection": inference.TurnDetector(version="v1-mini"),
            "endpointing": {"min_delay": WAIT_WHEN_FINISHED, "max_delay": WAIT_WHEN_THINKING},
            "interruption": {"mode": "vad"},
        },
    )
