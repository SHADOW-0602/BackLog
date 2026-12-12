"""Tests for Panic Mode triage and PYQ heatmap aggregation — no network.

The triage maths is deterministic; only the plain-language rationale comes from
the model, so it is stubbed out to keep these tests fast and offline.
"""

import pytest
from datetime import date
from uuid import uuid4

from app.schemas.panic_mode import PanicModeRequest, TopicConfidence
from app.services import panic_mode_service as pms
from app.services.panic_mode_service import generate_panic_plan
from app.services.paper_analysis_service import _split_questions, _year_from_filename


@pytest.fixture(autouse=True)
def stub_rationale(monkeypatch):
    """Replace the AI rationale with a deterministic one."""
    async def _fake(request, buckets, total_available):
        return f"stub rationale for {total_available}h"
    monkeypatch.setattr(pms, "_generate_rationale", _fake)


def _request(n_topics=6, conf=1, hours=2.0, available=12.0, exam=None, weights=None):
    return PanicModeRequest(
        exam_date=exam or (date(2026, 12, 22)),
        daily_hours={"2026-12-20": available, "2026-12-21": available},
        topics=[TopicConfidence(topic_id=uuid4(), confidence=conf,
                                estimated_hours=hours) for _ in range(n_topics)],
        pyq_weights=weights,
    )


class TestTriage:
    @pytest.mark.asyncio
    async def test_returns_three_buckets(self):
        pm = await generate_panic_plan(_request())
        assert [b.label for b in pm.buckets] == ["must_do", "if_time", "skip"]

    @pytest.mark.asyncio
    async def test_must_do_never_exceeds_stated_availability(self):
        for hours in (2, 6, 12, 24, 40):
            pm = await generate_panic_plan(_request(n_topics=12, hours=2.0, available=hours))
            must = next(b for b in pm.buckets if b.label == "must_do")
            assert must.total_hours <= hours * 2  # two days of that budget

    @pytest.mark.asyncio
    async def test_revision_time_is_reserved(self):
        pm = await generate_panic_plan(_request(n_topics=1, hours=2.0, available=20))
        must = next(b for b in pm.buckets if b.label == "must_do")
        # 15% of 40h total is held back for revision, so not everything is scheduled
        assert must.total_hours <= 20 * 2 * 0.85 + 0.001

    @pytest.mark.asyncio
    async def test_totals_reflect_inputs(self):
        pm = await generate_panic_plan(_request(n_topics=5, hours=3.0, available=10))
        assert pm.total_available_hours == 20.0
        assert pm.total_required_hours == 15.0

    @pytest.mark.asyncio
    async def test_every_topic_appears_exactly_once(self):
        pm = await generate_panic_plan(_request(n_topics=8))
        seen = [str(t["topic_id"]) for b in pm.buckets for t in b.topics]
        assert len(seen) == 8
        assert len(set(seen)) == 8

    @pytest.mark.asyncio
    async def test_lost_topics_outrank_confident_ones(self):
        """Confidence 0 (lost) must be scheduled before confidence 2 (confident)."""
        lost = uuid4()
        confident = uuid4()
        req = PanicModeRequest(
            exam_date=date(2026, 12, 22),
            daily_hours={"2026-12-20": 6.0},
            topics=[TopicConfidence(topic_id=lost, confidence=0, estimated_hours=2.0),
                    TopicConfidence(topic_id=confident, confidence=2, estimated_hours=2.0)],
            pyq_weights=None,
        )
        pm = await generate_panic_plan(req)
        must = next(b for b in pm.buckets if b.label == "must_do")
        assert must.topics
        assert str(must.topics[0]["topic_id"]) == str(lost)

    @pytest.mark.asyncio
    async def test_higher_pyq_weight_outranks_equal_confidence(self):
        plain = uuid4()
        weighted = uuid4()
        req = PanicModeRequest(
            exam_date=date(2026, 12, 22),
            daily_hours={"2026-12-20": 6.0},
            topics=[TopicConfidence(topic_id=plain, confidence=1, estimated_hours=2.0),
                    TopicConfidence(topic_id=weighted, confidence=1, estimated_hours=2.0)],
            pyq_weights={str(weighted): 3.0},
        )
        pm = await generate_panic_plan(req)
        must = next(b for b in pm.buckets if b.label == "must_do")
        assert str(must.topics[0]["topic_id"]) == str(weighted)

    @pytest.mark.asyncio
    async def test_every_topic_gets_a_reason(self):
        pm = await generate_panic_plan(_request(n_topics=6))
        assert all(t["reason"] for b in pm.buckets for t in b.topics)

    @pytest.mark.asyncio
    async def test_a_rationale_is_produced(self):
        pm = await generate_panic_plan(_request())
        assert pm.rationale


class TestPaperQuestionSplitting:
    def test_splits_numbered_questions(self):
        text = "PAPER 2023\nQ1. First question here. [5 marks]\nQ2. Second question. [10 marks]\n"
        qs = _split_questions(text)
        assert len(qs) == 2
        assert qs[0]["text"] == "First question here."
        assert qs[0]["marks"] == 5
        assert qs[1]["marks"] == 10

    def test_page_markers_do_not_swallow_marks(self):
        """Chunk text carries our own [Page N] markers between questions."""
        text = ("Q1. Explain arrays. [5 marks]\n[Page 2]\n"
                "Q2. Explain stacks. [10 marks]\n[Page 3]\n")
        qs = _split_questions(text)
        assert [q["marks"] for q in qs] == [5, 10]

    def test_marks_without_a_bracket_suffix_are_zero(self):
        qs = _split_questions("Q1. A question with no marks printed.\n")
        assert qs[0]["marks"] == 0

    def test_headers_before_the_first_question_are_ignored(self):
        text = "CS201 FINAL EXAM\nTotal marks: 100\nQ1. Real question. [10 marks]\n"
        qs = _split_questions(text)
        assert len(qs) == 1
        assert qs[0]["text"] == "Real question."

    def test_empty_text_yields_no_questions(self):
        assert _split_questions("") == []
        assert _split_questions("   \n\n  ") == []

    def test_question_without_a_number_is_dropped(self):
        """A bare sentence with no numbering is not a question."""
        assert _split_questions("Just some prose with no numbering at all.\n") == []


class TestYearExtraction:
    @pytest.mark.parametrize("name,expected", [
        ("paper2023.pdf", 2023),
        ("CS301-2024-final.pdf", 2024),
        ("backlog_1998.pdf", 1998),
        ("syllabus.pdf", 0),
        ("", 0),
    ])
    def test_extracts_year_from_filename(self, name, expected):
        assert _year_from_filename(name) == expected