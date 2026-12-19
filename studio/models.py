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
