from django.conf import settings
from django.db import models


class Application(models.Model):
    """One job you are preparing for: the text of your documents, and the plan made from them."""

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    resume = models.TextField()
    job = models.TextField()
    notes = models.TextField(blank=True)
    plan = models.JSONField(null=True, blank=True)  # an InterviewPlan, or None if the AI call failed
    created_at = models.DateTimeField(auto_now_add=True)


class Interview(models.Model):
    """One spoken interview that follows an application's plan."""

    application = models.ForeignKey(Application, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)  # set once its turns are saved
    grade = models.JSONField(null=True, blank=True)  # an InterviewGrade, or None until graded

    def transcript(self) -> str:
        return "\n\n".join(f"{turn.speaker}: {turn.text}" for turn in self.turns.all())

    def has_answers(self) -> bool:
        return self.turns.filter(speaker="Candidate").exists()


class Turn(models.Model):
    """One thing said in an interview, by either side."""

    interview = models.ForeignKey(Interview, on_delete=models.CASCADE, related_name="turns")
    speaker = models.CharField(max_length=20)  # "Interviewer" or "Candidate"
    text = models.TextField()

    class Meta:
        ordering = ["id"]
