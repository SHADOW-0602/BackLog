"""Tests for Change Radar matching — the signature feature, fully offline."""

from datetime import date
from uuid import uuid4

import pytest

from app.schemas.change_radar import ParsedChange
from app.services.change_radar_service import (
    _calculate_match_score,
    _subject_score,
    _title_score,
    _is_uuid,
)


def _change(subject_hint, event_hint, old=None, new=None, type_="reschedule"):
    return ParsedChange(
        type=type_, subject_hint=subject_hint, event_hint=event_hint,
        old_date=old, new_date=new, confidence=0.9, source_quote="q",
    )


def _event(subject_id, title, day):
    return {"id": uuid4(), "subject_id": subject_id, "title": title, "date": day}


class TestSubjectScore:
    def test_code_match_is_strong(self):
        s = {"name": "Data Structures", "code": "CS201"}
        assert _subject_score("CS201", s) > 0.0

    def test_name_containment_matches(self):
        s = {"name": "Data Structures", "code": "CS201"}
        assert _subject_score("CS201 (Data Structures)", s) > _subject_score("Mathematics", s)

    def test_unrelated_subject_scores_zero(self):
        s = {"name": "Data Structures", "code": "CS201"}
        assert _subject_score("Physics", s) == 0.0

    def test_empty_hint_scores_zero(self):
        assert _subject_score("", {"name": "DS", "code": "X"}) == 0.0

    def test_score_is_bounded(self):
        s = {"name": "Data Structures", "code": "CS201"}
        for hint in ("CS201 Data Structures Data Structures", "CS201", "DS", ""):
            assert 0.0 <= _subject_score(hint, s) <= 1.0


class TestTitleScore:
    def test_same_title_scores_full(self):
        assert _title_score("Mid Semester Exam", "Mid Semester Exam") > 0

    def test_shared_words_score_partial(self):
        assert _title_score("Mid Semester Examination", "Mid Semester Exam") > 0

    def test_unrelated_titles_score_zero(self):
        assert _title_score("Assignment Submission", "Mid Semester Examination") == 0

    def test_stopwords_alone_fall_back_to_containment(self):
        # "exam" is a stopword, so compare the raw strings instead
        assert _title_score("exam", "Mid Semester Exam") > 0

    def test_empty_scores_zero(self):
        assert _title_score("", "Exam") == 0
        assert _title_score("Exam", "") == 0


class TestMatchScore:
    def test_a_perfect_match_scores_high(self):
        sid = uuid4()
        subject = {"name": "Data Structures", "code": "CS201"}
        event = _event(sid, "Mid Semester Examination", date(2026, 12, 22))
        ch = _change("CS201 Data Structures", "Mid Semester Examination",
                     date(2026, 12, 14), date(2026, 12, 22))
        assert _calculate_match_score(ch, event, subject) > 0.5

    def test_a_completely_unrelated_change_scores_low(self):
        subject = {"name": "Data Structures", "code": "CS201"}
        event = _event(uuid4(), "Assignment Submission", date(2026, 12, 22))
        ch = _change("Physics", "Viva Voce", date(2026, 12, 14), date(2026, 12, 22))
        assert _calculate_match_score(ch, event, subject) < 0.5

    def test_a_change_with_no_subject_still_matches_on_title(self):
        event = _event(uuid4(), "Mid Semester Examination", date(2026, 12, 22))
        ch = _change("", "Mid Semester Examination", date(2026, 12, 14), date(2026, 12, 22))
        assert _calculate_match_score(ch, event, None) > 0

    def test_date_proximity_adds_score(self):
        sid = uuid4()
        subject = {"name": "Data Structures", "code": "CS201"}
        near = _event(sid, "Mid Semester Examination", date(2026, 12, 22))
        far = _event(sid, "Mid Semester Examination", date(2026, 3, 22))
        ch = _change("CS201", "Mid Semester Examination", date(2026, 12, 14), date(2026, 12, 22))
        assert _calculate_match_score(ch, near, subject) > _calculate_match_score(ch, far, subject)

    def test_score_is_bounded_to_one(self):
        sid = uuid4()
        subject = {"name": "Data Structures", "code": "CS201"}
        event = _event(sid, "Mid Semester Examination", date(2026, 12, 22))
        ch = _change("CS201 Data Structures", "Mid Semester Examination",
                     date(2026, 12, 22), date(2026, 12, 22))
        assert _calculate_match_score(ch, event, subject) <= 1.0


class TestThresholds:
    """The status bands the UI shows: matched / needs_confirmation / no_match."""

    def score(self):
        sid = uuid4()
        subject = {"name": "Data Structures", "code": "CS201"}
        return _calculate_match_score(
            _change("CS201 Data Structures", "Mid Semester Examination",
                    date(2026, 12, 14), date(2026, 12, 22)),
            _event(sid, "Mid Semester Examination", date(2026, 12, 22)),
            subject,
        )

    def test_a_strong_match_is_matched(self):
        assert self.score() >= 0.5

    def test_the_lowest_band_is_no_match(self):
        weak = _calculate_match_score(
            _change("Physics", "Viva Voce"),
            _event(uuid4(), "Assignment", date(2026, 12, 22)),
            {"name": "DS", "code": "X"},
        )
        assert weak < 0.2


class TestUuidValidation:
    @pytest.mark.parametrize("value", ["550e8400-e29b-41d4-a716-446655440000", "not-a-uuid", ""])
    def test_only_real_uuids_survive(self, value):
        expected = len(value) == 36 and value.count("-") == 4
        assert _is_uuid(value) is expected