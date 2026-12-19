"""The website's pages. Every page needs a login, and shows only your own applications."""
import logging

from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from ai.plan import make_plan
from studio.forms import ApplicationForm
from studio.models import Application

logger = logging.getLogger(__name__)


def new_application(request: HttpRequest) -> HttpResponse:
    form = ApplicationForm(request.POST or None, request.FILES or None, label_suffix="")
    if form.is_valid():
        application = Application.objects.create(owner=request.user, **form.cleaned_data)
        save_plan(application)
        return redirect("plan", application.pk)
    return render(request, "new_application.html", {"form": form})


def plan(request: HttpRequest, pk: int) -> HttpResponse:
    application = get_object_or_404(Application, pk=pk, owner=request.user)
    if request.method == "POST" and application.plan is None:  # the "Try again" button
        save_plan(application)
        return redirect("plan", pk)
    return render(request, "plan.html", {"plan": application.plan})


def save_plan(application: Application) -> None:
    """Make the plan. If that fails, leave it empty so the plan page offers to try again."""
    try:
        result = make_plan(application.resume, application.job, application.notes)
        application.plan = result.model_dump()
    except Exception as error:
        # Only the error's type: its message can contain text from the resume or the AI's answer.
        logger.error("Plan failed for application %s: %s", application.pk, type(error).__name__)
        return
    application.save()
