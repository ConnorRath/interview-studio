"""The only file that knows which outside services the app uses.

To swap a model, voice or provider, or to change the timing, edit this file and nothing else.
Everything currently goes through one OpenRouter account.
"""
import json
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
WRITING_MODEL = "deepseek/deepseek-v4.1-flash-1017"  # plans and grades
INTERVIEWER_MODEL = "deepseek/deepseek-v4.1-flash-1017"
# Both models run on this host only. If it is down, calls fail instead of going elsewhere.
MODEL_HOST = {"only": ["nebius/fp4"], "allow_fallbacks": False}
# Off, because a plan takes about 2 seconds without it and 14 with it.
REASONING = "none"
GIVE_UP_AFTER = 20  # seconds to wait for a plan or grade, which is then tried twice more

SPEECH_TO_TEXT_MODEL = "nvidia/parakeet-tdt-0.6b-v3"
TEXT_TO_SPEECH_MODEL = "mistralai/voxtral-mini-tts-2603"
VOICE = "en_paul_neutral"

# Seconds of silence before the interviewer replies.
WAIT_WHEN_FINISHED = 1.2  # you sound finished
WAIT_WHEN_THINKING = 3.0  # you sound like you are mid-thought


def ask(instructions: str, content: str, output: type[Output]) -> Output:
    """Make one AI call and return its answer as the given schema."""
    # The host enforces the schema's shape, but does not show the model its descriptions.
    schema = json.dumps(output.model_json_schema())
    response = OpenAI(**OPENROUTER, timeout=GIVE_UP_AFTER).chat.completions.parse(
        model=WRITING_MODEL,
        messages=[
            {"role": "system", "content": f"{instructions}\n\nAnswer as JSON in this format:\n{schema}"},
            {"role": "user", "content": content},
        ],
        response_format=output,
        reasoning_effort=REASONING,
        extra_body={"provider": {**MODEL_HOST, "require_parameters": True}},
    )
    return response.choices[0].message.parsed


def voice_session() -> AgentSession:
    """Put together the parts of a live conversation: ears, brain, voice and turn-taking."""
    # OpenRouter sends speech as plain audio, which LiveKit only expects from models in this set.
    AUDIO_STREAM_MODELS.add(TEXT_TO_SPEECH_MODEL)
    return AgentSession(
        stt=livekit_openai.STT(model=SPEECH_TO_TEXT_MODEL, use_realtime=False, **OPENROUTER),
        llm=livekit_openai.LLM.with_openrouter(
            model=INTERVIEWER_MODEL, provider=MODEL_HOST, reasoning_effort=REASONING, **OPENROUTER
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
