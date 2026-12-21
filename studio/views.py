"""The website's pages. Every page needs a login, and shows only your own applications."""
import logging

from django.contrib import messages
from django.db.models import Prefetch
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from ai.grade import grade_interview
from ai.interviewer import MINUTES
from ai.plan import make_plan
from ai.schemas import InterviewPlan
from studio.forms import ApplicationForm
from studio.models import Application, Interview
from studio.rooms import room_access

logger = logging.getLogger(__name__)


def applications(request: HttpRequest) -> HttpResponse:
    """Everything you have made, newest first. Interviews that never finished are left out."""
    finished = Interview.objects.filter(ended_at__isnull=False).order_by("-ended_at")
    records = (
        Application.objects.filter(owner=request.user)
        .order_by("-created_at")
        .prefetch_related(Prefetch("interview_set", queryset=finished, to_attr="finished"))
    )
    return render(request, "applications.html", {"applications": records})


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
        "interview": record, "plan": record.application.plan,
        "room": room_access(record.pk), "minutes": MINUTES,
    })


@require_POST
def grade(request: HttpRequest, pk: int) -> HttpResponse:
    """Grade a finished interview once. The interview page asks for this when the call ends."""
    record = get_object_or_404(
        Interview, pk=pk, application__owner=request.user, ended_at__isnull=False
    )
    if record.grade is None and record.has_answers():
        save_grade(request, record)
    return redirect("results", pk)


def results(request: HttpRequest, pk: int) -> HttpResponse:
    record = get_object_or_404(
        Interview, pk=pk, application__owner=request.user, ended_at__isnull=False
    )
    for topic in record.grade["topics"] if record.grade else []:
        topic["answer"] = record.find_answer(topic.get("quote", ""))  # shown only if really said
    return render(request, "results.html", {
        "interview": record, "plan": record.application.plan, "grade": record.grade,
    })


def save_grade(request: HttpRequest, record: Interview) -> None:
    try:
        plan = InterviewPlan.model_validate(record.application.plan)
        record.grade = grade_interview(plan, record.transcript()).model_dump()
    except Exception as error:  # only its type is logged, as in save_plan
        logger.error("Grade failed for interview %s: %s", record.pk, type(error).__name__)
        messages.error(request, "Grading didn't work. Your interview is saved, so you can try again.")
        return
    record.save()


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
