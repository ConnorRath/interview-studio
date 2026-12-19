"""The website's pages. Every page needs a login, and shows only your own applications."""
import logging

from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from ai.interviewer import MINUTES
from ai.plan import make_plan
from studio.forms import ApplicationForm
from studio.models import Application, Interview
from studio.rooms import room_access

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
    return render(request, "plan.html", {"application": application, "plan": application.plan})


@require_POST
def start_interview(request: HttpRequest, pk: int) -> HttpResponse:
    application = get_object_or_404(Application, pk=pk, owner=request.user, plan__isnull=False)
    return redirect("interview", application.interview_set.create().pk)


def interview(request: HttpRequest, pk: int) -> HttpResponse:
    record = get_object_or_404(Interview, pk=pk, application__owner=request.user)
    if record.ended_at:
        return redirect("results", pk)  # interview.js watches for this redirect
    return render(request, "interview.html", {
        "application": record.application, "room": room_access(record.pk), "minutes": MINUTES,
    })


def results(request: HttpRequest, pk: int) -> HttpResponse:
    record = get_object_or_404(
        Interview, pk=pk, application__owner=request.user, ended_at__isnull=False
    )
    return render(request, "results.html", {"interview": record})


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
