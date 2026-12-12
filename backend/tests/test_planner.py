"""Tests for the deterministic planner — no database required."""

from datetime import date, datetime, timedelta


from app.schemas.planner import PlannerConstraints
from app.services.planner_service import (
    _build_deterministic_plan,
    _detect_conflicts,
    _day_capacity,
    _urgency,
)
from app.schemas.planner import AcademicEventResponse
from uuid import uuid4


def _topic(name, hours=2.0, subject=None, tid=None):
    return {
        "id": tid or uuid4(),
        "subject_id": subject or uuid4(),
        "name": name,
        "estimated_hours": hours,
    }


def _constraints(hours=None, start=None, end=None):
    if hours is None:
        hours = {d: 2 for d in
                 ["monday", "tuesday", "wednesday", "thursday", "friday"]}
    return PlannerConstraints(
        daily_hours=hours,
        preferred_windows=[],
        semester_start=start or date(2026, 12, 14),
        semester_end=end or date(2026, 12, 25),
        existing_commitments=[],
    )


def _event(date_, subject_id, title="Exam"):
    return AcademicEventResponse(
        id=uuid4(), user_id=uuid4(), subject_id=subject_id,
        title=title, event_type="exam", date=date_,
        start_time=None, end_time=None, description=None,
        source_document_id=None,
        created_at=datetime(2026, 1, 1), updated_at=datetime(2026, 1, 1),
    )


class TestDayCapacity:
    def test_zero_availability_yields_no_days(self):
        caps = _day_capacity(_constraints(hours={"monday": 0}), date(2026, 12, 14), date(2026, 12, 25))
        assert caps == []

    def test_weekend_hours_are_optional(self):
        caps = _day_capacity(_constraints(), date(2026, 12, 14), date(2026, 12, 18))
        # Mon..Fri = 5 days
        assert len(caps) == 5
        assert all(c["cap"] == 2 for c in caps)

    def test_missing_weekday_defaults_to_zero(self):
        caps = _day_capacity(_constraints(hours={"monday": 4}), date(2026, 12, 14), date(2026, 12, 15))
        assert [c["left"] for c in caps] == [4.0]


class TestDeadlineUrgency:
    def test_no_deadline_means_baseline_urgency(self):
        assert _urgency(_topic("x"), {}, date(2026, 12, 14)) == 1.0

    def test_exam_tomorrow_is_more_urgent_than_exam_next_month(self):
        sid = uuid4()
        deadlines = {str(sid): date(2026, 12, 15)}
        soon = _urgency(_topic("x", subject=sid), deadlines, date(2026, 12, 14))
        far_dl = {str(sid): date(2027, 1, 14)}
        far = _urgency(_topic("x", subject=sid), far_dl, date(2026, 12, 14))
        assert soon > far

    def test_past_deadline_is_maximally_urgent(self):
        sid = uuid4()
        dl = {str(sid): date(2026, 12, 1)}
        assert _urgency(_topic("x", subject=sid), dl, date(2026, 12, 14)) == 4.0

    def test_urgency_is_bounded(self):
        sid = uuid4()
        for d in range(1, 60):
            u = _urgency(_topic("x", subject=sid), {str(sid): date(2026, 12, 14) + timedelta(days=d)},
                         date(2026, 12, 14))
            assert 0.5 <= u <= 4.0


class TestDeterministicPlan:
    def test_plans_every_hour_of_work_that_fits(self):
        topics = [_topic(f"t{i}", hours=2.0) for i in range(3)]
        tasks, _ = _build_deterministic_plan(
            topics, [], _constraints(hours={"monday": 6, "tuesday": 6}),
            date(2026, 12, 14), date(2026, 12, 16))
        assert sum(t["duration_hours"] for t in tasks) == 6.0
        assert len(tasks) == 3

    def test_no_availability_produces_a_warning_not_a_crash(self):
        tasks, warnings = _build_deterministic_plan([_topic("a")], [],
                                                    _constraints(hours={}), date(2026, 12, 14), date(2026, 12, 16))
        assert tasks == []
        assert any("availability" in w.lower() for w in warnings)

    def test_no_topics_produces_a_warning(self):
        tasks, warnings = _build_deterministic_plan([], [], _constraints(),
                                                    date(2026, 12, 14), date(2026, 12, 16))
        assert tasks == []
        assert warnings

    def test_null_estimated_hours_falls_back_to_a_default(self):
        topics = [{**_topic("a", hours=0.0), "estimated_hours": None}]
        tasks, _ = _build_deterministic_plan(topics, [], _constraints(),
                                             date(2026, 12, 14), date(2026, 12, 16))
        # a default session must have been scheduled rather than crashing
        assert sum(t["duration_hours"] for t in tasks) > 0

    def test_capacity_shortage_is_reported_honestly(self):
        topics = [_topic(f"t{i}", hours=10.0) for i in range(5)]
        _, warnings = _build_deterministic_plan(topics, [], _constraints(hours={"monday": 2}),
                                                date(2026, 12, 14), date(2026, 12, 15))
        assert any("not enough capacity" in w.lower() for w in warnings)

    def test_sessions_never_overlap(self):
        topics = [_topic(f"t{i}", hours=1.0) for i in range(8)]
        tasks, _ = _build_deterministic_plan(topics, [], _constraints(hours={"monday": 8}),
                                             date(2026, 12, 14), date(2026, 12, 15))
        spans = sorted((t["start_at"], t["end_at"]) for t in tasks)
        for (s1, e1), (s2, _) in zip(spans, spans[1:]):
            assert s2 >= e1

    def test_a_day_never_gets_more_than_its_stated_hours(self):
        topics = [_topic(f"t{i}", hours=1.0) for i in range(20)]
        tasks, _ = _build_deterministic_plan(topics, [], _constraints(hours={"monday": 3}),
                                             date(2026, 12, 14), date(2026, 12, 15))
        total = sum(t["duration_hours"] for t in tasks)
        assert total <= 3.0

    def test_nearer_deadline_is_scheduled_first(self):
        soon_subj = uuid4()
        far_subj = uuid4()
        events = [_event(date(2026, 12, 15), soon_subj, "Soon Exam")]
        topics = [_topic("far", subject=far_subj), _topic("soon", subject=soon_subj)]
        tasks, _ = _build_deterministic_plan(topics, events, _constraints(hours={"monday": 2}),
                                             date(2026, 12, 14), date(2026, 12, 15))
        # only one 2h session fits, and it belongs to the urgent subject
        assert len(tasks) == 1
        assert tasks[0]["subject_id"] == soon_subj

    def test_pyq_weights_break_ties_between_equal_urgency(self):
        """PYQ weights are keyed by topic id, so give both subjects no deadline."""
        weighted_topic = _topic("weighted")
        plain_topic = _topic("plain")
        tasks, _ = _build_deterministic_plan(
            [plain_topic, weighted_topic], [], _constraints(hours={"monday": 2}),
            date(2026, 12, 14), date(2026, 12, 15),
            pyq_weights={str(weighted_topic["id"]): 3.0})
        assert len(tasks) == 1
        assert tasks[0]["topic_id"] == weighted_topic["id"]

    def test_a_near_deadline_outranks_a_modest_pyq_weight(self):
        """Deadline urgency is a 14x multiplier, so a 3x weight must not win."""
        weighted_topic = _topic("weighted")
        urgent = uuid4()
        urgent_topic = _topic("urgent", subject=urgent)
        events = [_event(date(2026, 12, 15), urgent, "Soon Exam")]
        tasks, _ = _build_deterministic_plan(
            [urgent_topic, weighted_topic], events, _constraints(hours={"monday": 2}),
            date(2026, 12, 14), date(2026, 12, 15),
            pyq_weights={str(weighted_topic["id"]): 3.0})
        assert len(tasks) == 1
        assert tasks[0]["topic_id"] == urgent_topic["id"]

    def test_every_task_carries_a_reason(self):
        topics = [_topic("a")]
        tasks, _ = _build_deterministic_plan(topics, [], _constraints(),
                                             date(2026, 12, 14), date(2026, 12, 16))
        assert all(t["reason"] for t in tasks)

    def test_end_before_start_is_impossible(self):
        topics = [_topic("a")]
        tasks, _ = _build_deterministic_plan(topics, [], _constraints(),
                                             date(2026, 12, 14), date(2026, 12, 16))
        assert all(t["end_at"] > t["start_at"] for t in tasks)


class TestConflictDetection:
    def test_clean_plan_has_no_conflicts(self):
        planned = [{"start_at": datetime(2026, 12, 14, 9), "end_at": datetime(2026, 12, 14, 11),
                    "title": "a"}]
        assert _detect_conflicts(planned, []) == []

    def test_overlapping_sessions_are_reported(self):
        planned = [
            {"start_at": datetime(2026, 12, 14, 9), "end_at": datetime(2026, 12, 14, 11), "title": "a"},
            {"start_at": datetime(2026, 12, 14, 10), "end_at": datetime(2026, 12, 14, 12), "title": "b"},
        ]
        conflicts = _detect_conflicts(planned, [])
        assert len(conflicts) == 1

    def test_back_to_back_sessions_are_not_a_conflict(self):
        planned = [
            {"start_at": datetime(2026, 12, 14, 9), "end_at": datetime(2026, 12, 14, 11), "title": "a"},
            {"start_at": datetime(2026, 12, 14, 11), "end_at": datetime(2026, 12, 14, 13), "title": "b"},
        ]
        assert _detect_conflicts(planned, []) == []