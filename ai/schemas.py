"""The structured outputs we ask the AI for."""
from pydantic import BaseModel, Field


class Topic(BaseModel):
    title: str = Field(description="Short name for the topic, 2 to 6 words.")
    why_it_matters: str = Field(description="One sentence: why this job needs it.")
    background: str = Field(
        description="What the resume says about this topic. If it says nothing, say so plainly."
    )
    opening_question: str = Field(
        description="One spoken question, under 35 words, that asks for a single thing."
    )


class InterviewPlan(BaseModel):
    candidate_name: str = Field(description="First name only. Empty if the resume has no name.")
    role: str
    company: str = Field(description="Empty if the posting does not name one.")
    topics: list[Topic] = Field(
        min_length=4, max_length=6, description="4 to 6 topics, in the order to discuss them."
    )


class TopicGrade(BaseModel):
    title: str = Field(description="The topic's title, copied from the plan.")
    rating: int = Field(ge=1, le=4, description="1 weak, 2 developing, 3 good, 4 strong.")
    reason: str = Field(description="One or two sentences pointing to what the candidate said.")
    quote: str = Field(
        description="The candidate's words that best support the rating: under 25 in a row, copied "
        "exactly from one answer."
    )


class InterviewGrade(BaseModel):
    topics: list[TopicGrade] = Field(description="Only topics the candidate answered, in order.")
    strengths: list[str] = Field(description="Up to 2 things the candidate did well.")
    improvements: list[str] = Field(description="Up to 2 specific things to do better.")
    practice_next: str = Field(description="One concrete thing to practice next.")
