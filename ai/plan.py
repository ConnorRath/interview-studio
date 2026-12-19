"""Step 1: turn a resume and a job posting into an interview plan, with one AI call."""
from ai import prompts, services
from ai.schemas import InterviewPlan


def make_plan(resume: str, job: str, notes: str = "") -> InterviewPlan:
    content = f"RESUME\n{resume}\n\nJOB POSTING\n{job}\n\nNOTES\n{notes or 'None'}"
    return services.ask(prompts.PLAN, content, InterviewPlan)
