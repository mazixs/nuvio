"""Проверка агрегации событий Prism на реальной SQLite в WAL-режиме."""

import sqlite3
from contextlib import closing
from datetime import UTC, datetime, timedelta

import pytest

from utils import analytics_db

NOW = datetime(2026, 1, 2, 0, 25, 30, 123456, tzinfo=UTC)
TICK = timedelta(microseconds=1)


@pytest.fixture
def db(tmp_path, monkeypatch):
    class FrozenTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return NOW.astimezone(tz)

    analytics_db.close_connection()
    monkeypatch.setattr(analytics_db, "_DB_PATH", tmp_path / "analytics.db")
    monkeypatch.setattr(analytics_db, "datetime", FrozenTime)
    analytics_db.init_db()
    try:
        yield analytics_db._get_connection()
    finally:
        analytics_db.close_connection()


@pytest.mark.parametrize(
    "period, size, step, start, first, last",
    [
        ("day", 24, timedelta(hours=1), "2026-01-01T01:00:00+00:00", "01:00", "00:00"),
        ("week", 7, timedelta(days=1), "2025-12-27T00:00:00+00:00", "27.12", "02.01"),
        ("month", 30, timedelta(days=1), "2025-12-04T00:00:00+00:00", "04.12", "02.01"),
    ],
)
def test_utc_windows_include_partial_slot_and_exclude_future(
    db, period, size, step, start, first, last
):
    begin = datetime.fromisoformat(start)
    previous = begin - size * step
    timestamps = [
        previous - TICK,
        previous,
        begin - TICK,
        begin,
        begin + step - TICK,
        begin + step,
        NOW,
        NOW + TICK,
    ]
    db.executemany(
        "INSERT INTO events(user_id, event, platform, ts) VALUES (?, ?, ?, ?)",
        [
            (i, event, "x", ts.isoformat())
            for i, ts in enumerate(timestamps)
            for event in ("delivery", "download")
        ],
    )
    result = analytics_db.prism_summary(period)
    assert result["period"] == period
    assert result["start"] == start[:10]
    assert result["end"] == "2026-01-02"
    assert result["users"] == 4
    assert len(set(result["labels"])) == len(result["labels"]) == size
    assert (result["labels"][0], result["labels"][-1]) == (first, last)
    assert [p["id"] for p in result["platforms"]] == [
        "youtube",
        "tiktok",
        "instagram",
        "vk",
        "rutube",
        "x",
    ]
    assert result["platforms"][-1] == {
        "id": "x",
        "deliveries": 4,
        "previous": 2,
        "requests": 4,
        "users": 4,
        "buckets": [2, 1] + [0] * (size - 3) + [1],
    }
    for platform in result["platforms"][:-1]:
        assert platform["buckets"] == [0] * size
        assert platform["deliveries"] == platform["previous"] == 0
        assert platform["requests"] == platform["users"] == 0


def test_unique_requesters_across_platforms_and_repeat_deliveries(db):
    for user, platform in [
        (1, "youtube"),
        (1, "youtube"),
        (2, "youtube"),
        (1, "tiktok"),
    ]:
        analytics_db.track_event(user, "download", platform)
    analytics_db.track_event(3, "delivery", "tiktok")
    analytics_db.track_event(3, "delivery", "tiktok")
    analytics_db.track_event(4, "start")

    result = analytics_db.prism_summary("week")
    youtube, tiktok = result["platforms"][:2]
    assert result["users"] == 2
    assert (youtube["requests"], youtube["users"], youtube["deliveries"]) == (3, 2, 0)
    assert (tiktok["requests"], tiktok["users"], tiktok["deliveries"]) == (1, 1, 2)
    assert tiktok["buckets"][-1] == 2


def test_concurrent_write_visible_only_in_next_summary(db):
    with closing(
        sqlite3.connect(analytics_db._DB_PATH, isolation_level=None)
    ) as writer:
        reads = 0

        def insert_after_first_read(sql):
            nonlocal reads
            if not sql.lstrip().upper().startswith("SELECT"):
                return
            reads += 1
            if reads == 2:
                writer.execute(
                    "INSERT INTO events(user_id, event, platform, ts) VALUES (?, ?, ?, ?)",
                    (1, "download", "youtube", NOW.isoformat()),
                )

        db.set_trace_callback(insert_after_first_read)
        try:
            result = analytics_db.prism_summary("day")
        finally:
            db.set_trace_callback(None)
        assert writer.total_changes == 1
    assert result["users"] == result["platforms"][0]["requests"] == 0
    assert analytics_db.prism_summary("day")["users"] == 1


def test_unsupported_period_rejected():
    with pytest.raises(ValueError, match="период"):
        analytics_db.prism_summary("year")
