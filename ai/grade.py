"""Step 3: grade the finished interview, with one AI call."""
from ai import prompts, services
from ai.schemas import InterviewGrade, InterviewPlan


def grade_interview(plan: InterviewPlan, transcript: str) -> InterviewGrade:
    content = f"INTERVIEW PLAN\n{plan.model_dump_json(indent=2)}\n\nTRANSCRIPT\n{transcript}"
    return services.ask(prompts.GRADE, content, InterviewGrade)
