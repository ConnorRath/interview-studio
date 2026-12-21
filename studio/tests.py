"""Offline tests: every AI call is mocked, so they cost nothing and need no network."""
import io
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, call, patch

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase
from django.utils import timezone
from docx import Document
from livekit import api, rtc
from pydantic import ValidationError

from ai import interviewer as voice, services
from ai.schemas import InterviewGrade, InterviewPlan, Topic, TopicGrade
from studio.management.commands import interviewer
from studio.models import Application, Interview
from studio.rooms import AGENT_NAME, room_access

TOPIC = Topic(title="APIs", why_it_matters="Why", background="Built one", opening_question="How?")
PLAN = InterviewPlan(candidate_name="Jo", role="Engineer", company="Acme", topics=[TOPIC] * 4)
GRADE = InterviewGrade(
    topics=[
        TopicGrade(title="APIs", rating=3, reason="Clear example", quote="like THIS."),
        TopicGrade(title="SQL", rating=1, reason="Vague", quote="Words never said"),
    ],
    strengths=["Specific"], improvements=["Results"], practice_next="Numbers",
)
PDF = b"""%PDF-1.4
1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj
2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj
3 0 obj<</Type/Page/Parent 2 0 R/Contents 4 0 R/Resources<</Font<</F 5 0 R>>>>>>endobj
4 0 obj<</Length 35>>stream
BT /F 12 Tf 9 9 Td (PDF text) Tj ET
endstream endobj
5 0 obj<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>endobj
trailer<</Root 1 0 R>>
startxref
0
%%EOF"""


def word_file() -> bytes:
    document = Document()
    document.add_paragraph("Word text")
    document.add_table(1, 1).cell(0, 0).text = "Table text"
    file = io.BytesIO()
    document.save(file)
    return file.getvalue()


class WebsiteTests(TestCase):
    def setUp(self) -> None:
        self.user = User.objects.create_user("owner")
        self.client.force_login(self.user)
        self.application = Application.objects.create(
            owner=self.user, resume="My resume", job="A job", plan=PLAN.model_dump()
        )

    def finished_interview(self, *turns: tuple[str, str]) -> Interview:
        interview = self.application.interview_set.create()
        interviewer.save(interview, list(turns))
        return interview

    def upload(self, name: str, content: bytes):
        files = {"resume": SimpleUploadedFile(name, content), "job": SimpleUploadedFile("j.txt", b"Job")}
        return self.client.post("/applications/new/", {**files, "notes": ""}, follow=True)

    def test_pages_are_private(self) -> None:
        interview = self.finished_interview(("Candidate", "Hello"))
        own_pages = [
            f"/applications/{self.application.pk}/", f"/applications/{self.application.pk}/interview/",
            f"/interviews/{interview.pk}/", f"/interviews/{interview.pk}/grade/",
            f"/interviews/{interview.pk}/results/",
        ]
        self.client.logout()
        for page in ["/applications/", "/applications/new/", *own_pages]:
            self.assertIn("/account/login/", self.client.post(page).url, page)
        self.client.force_login(User.objects.create_user("someone else"))
        for page in own_pages:
            self.assertEqual(self.client.post(page).status_code, 404, page)
        self.assertNotContains(self.client.get("/applications/"), "Engineer")

    @patch("studio.views.make_plan", return_value=PLAN)
    def test_each_file_type_becomes_a_plan(self, make_plan) -> None:
        for name, content, text in [
            ("r.pdf", PDF, "PDF text"), ("R.DOCX", word_file(), "Word text\nTable text"), ("r.txt", b"Hi", "Hi"),
        ]:
            with self.subTest(name):
                self.assertContains(self.upload(name, content), "Go to the interview")
                self.assertEqual(make_plan.call_args.args, (text, "Job", ""))

    @patch("studio.views.make_plan")
    def test_bad_files_are_explained_and_never_sent(self, make_plan) -> None:
        for name, content, message in [
            ("r.exe", b"x", "not allowed"), ("r.pdf", b"junk", "could not be read"),
            ("r.txt", b" \n", "No text was found"), ("r.txt", b"x" * (5 * 1024 * 1024 + 1), "larger than 5 MB"),
        ]:
            with self.subTest(message):
                self.assertContains(self.upload(name, content), message)
        make_plan.assert_not_called()

    def test_failed_plan_can_be_retried_without_logging_the_resume(self) -> None:
        with patch("studio.views.make_plan", side_effect=ValueError("My secret")), self.assertLogs("studio") as logs:
            response = self.upload("r.txt", b"My secret")
        self.assertContains(response, "Try again")
        self.assertNotIn("secret", str(logs.output))
        with patch("studio.views.make_plan", return_value=PLAN):
            self.assertContains(self.client.post(response.request["PATH_INFO"], follow=True), "Go to the interview")

    @patch.dict("os.environ", LIVEKIT_URL="wss://test", LIVEKIT_API_KEY="key", LIVEKIT_API_SECRET="s" * 32)
    def test_browser_may_only_join_its_own_room(self) -> None:
        claims = api.TokenVerifier().verify(room_access(7)["token"])
        self.assertEqual((claims.video.room, claims.video.can_publish_sources), ("interview-7", ["microphone"]))
        self.assertFalse(claims.video.room_admin)
        [agent] = claims.room_config.agents
        self.assertEqual((agent.agent_name, agent.metadata), (AGENT_NAME, "7"))

    def test_finished_interview_is_graded_once(self) -> None:
        interview = self.finished_interview(("Interviewer", "How?"), ("Candidate", "Like this"))
        page = f"/interviews/{interview.pk}/"
        self.assertRedirects(self.client.get(page), f"{page}results/")  # interview.js relies on this
        with patch("studio.views.grade_interview", side_effect=ValueError), self.assertLogs("studio"):
            response = self.client.post(f"{page}grade/", follow=True)
        self.assertContains(response, "try again")
        self.assertContains(response, "Like this")
        with patch("studio.views.grade_interview", return_value=GRADE) as grade_interview:
            for _ in range(2):
                self.assertContains(self.client.post(f"{page}grade/", follow=True), "3 out of 4")
        grade_interview.assert_called_once_with(PLAN, "Interviewer: How?\n\nCandidate: Like this")
        response = self.client.get(f"{page}results/")
        self.assertContains(response, f'href="#turn-{interview.turns.last().pk}"')
        self.assertNotContains(response, "Words never said")

    @patch("studio.views.grade_interview")
    def test_interview_without_answers_is_not_graded(self, grade_interview) -> None:
        interview = self.finished_interview(("Interviewer", "How?"))
        response = self.client.post(f"/interviews/{interview.pk}/grade/", follow=True)
        self.assertContains(response, "nothing to grade")
        grade_interview.assert_not_called()

    def test_list_leaves_out_unfinished_interviews(self) -> None:
        finished, unfinished = self.finished_interview(), self.application.interview_set.create()
        response = self.client.get("/applications/")
        self.assertContains(response, f"/interviews/{finished.pk}/results/")
        self.assertNotContains(response, f"/interviews/{unfinished.pk}/")


class VoiceAgentTests(TestCase):
    async def test_interview_is_held_once(self) -> None:
        owner = await User.objects.acreate(username="owner")
        application = await Application.objects.acreate(owner=owner, plan=PLAN.model_dump())
        record = await application.interview_set.acreate()
        job = SimpleNamespace(metadata=str(record.pk), room=SimpleNamespace(name="the-room"))
        room = SimpleNamespace(job=job, delete_room=AsyncMock())
        hold = AsyncMock(return_value=[("Interviewer", "Hi"), ("Candidate", "Hello")])
        with patch.object(interviewer, "hold_interview", hold):
            await interviewer.interview(room)
            await interviewer.interview(room)  # what reloading the page at the end can cause
        await record.arefresh_from_db()
        self.assertLessEqual(record.ended_at, timezone.now())
        self.assertEqual([turn.text async for turn in record.turns.all()], ["Hi", "Hello"])
        hold.assert_awaited_once()
        self.assertEqual(room.delete_room.await_args_list, [call("the-room")] * 2)

    async def test_losing_the_connection_keeps_what_was_said(self) -> None:
        room = rtc.EventEmitter()
        said = SimpleNamespace(type="message", role="user", text_content="Hello")
        session = MagicMock(history=SimpleNamespace(items=[said]))
        session.start = AsyncMock(side_effect=lambda **_: room.emit("disconnected", None))
        with patch("ai.services.voice_session", return_value=session), patch.object(voice, "MINUTES", 0.001):
            turns = await voice.hold_interview(SimpleNamespace(room=room), PLAN)
        self.assertEqual(turns, [("Candidate", "Hello")])


class AiCallTests(SimpleTestCase):
    @patch("ai.services.OpenAI")
    def test_model_is_shown_the_field_descriptions(self, openai) -> None:
        services.ask("Plan it.", "Resume", InterviewPlan)
        system = openai.return_value.chat.completions.parse.call_args.kwargs["messages"][0]["content"]
        self.assertIn("under 35 words", system)  # the host hides these, and plans get worse

    def test_plans_need_four_to_six_topics(self) -> None:
        for count in (3, 7):
            with self.assertRaises(ValidationError):
                InterviewPlan(**{**PLAN.model_dump(), "topics": [TOPIC] * count})
