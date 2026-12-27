from datetime import UTC, datetime, timedelta
from unittest.mock import Mock

import pytest

from sns_recommend.events import event_worker
from sns_recommend.events.sync_cursor import next_position


def test_nothing_changed_reports_zero(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(event_worker, "sync_events", lambda: 0)
    assert event_worker.run_until_empty() == {"events": 0}


def test_run_until_empty_adds_up_every_round(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(event_worker, "sync_events", Mock(side_effect=[1000, 5, 0]))
    assert event_worker.run_until_empty() == {"events": 1005}


def test_cursor_keeps_the_overlap_window() -> None:
    settled = datetime(2026, 1, 1, 12, tzinfo=UTC)
    current = (settled - timedelta(hours=1), 5)
    old = {"changed_at": settled - timedelta(minutes=1), "source_id": 9}
    recent = {"changed_at": settled + timedelta(seconds=1), "source_id": 10}
    assert next_position([old], current, settled) == (old["changed_at"], 9)
    assert next_position([old, recent], current, settled) == (settled, 0)
    assert next_position([], current, settled) == (settled, 0)
    assert next_position([recent], (settled + timedelta(seconds=5), 3), settled) == (
        settled + timedelta(seconds=5),
        3,
    )
