"""Сквозные проверки интерфейса с SQLite, авторизацией и настоящими шаблонами."""

import re
from html import unescape

import pytest
from fastapi.testclient import TestClient

from utils import analytics_db as db
from web import app as web


@pytest.fixture
def client(tmp_path, monkeypatch):
    db.close_connection()
    monkeypatch.setattr(db, "_DB_PATH", tmp_path / "analytics.db")
    monkeypatch.setenv("WEB_PASSWORD", "test-password")
    monkeypatch.setattr(web, "WEB_PASSWORD_HASH", web._web_password_hash())
    web._login_attempts.clear()
    with TestClient(web.app) as client:
        response = client.post(
            "/login", data={"username": web.WEB_USERNAME, "password": "test-password"},
            follow_redirects=False,
        )
        assert response.status_code == 303
        yield client
    db.close_connection()


def test_empty_dashboard_and_invalid_view(client):
    assert "No deliveries in this period" in client.get("/").text
    page = client.get("/?view=analytics")
    assert page.status_code == 200 and "No low-rated feedback" in page.text
    assert client.get("/?period=year").status_code == 422
    assert client.get("/?view=unknown").status_code == 422


def test_platform_selection_and_language_preserve_period(client):
    db.track_user(1)
    for site in ("youtube", "youtube", "x"):
        db.track_event(1, "download", site)
        db.track_event(1, "delivery", site)
    path = "/?period=month&platform=youtube"
    response = client.get(path)
    assert 'class="big">2<' in response.text
    assert "Delivered · YouTube" in response.text
    assert response.text.count('aria-pressed="false"') == 30
    assert 'class="big">3<' in client.get("/").text
    switch = re.search(r'href="(/language/ru[^"]+)"', response.text)[1]
    result = client.get(unescape(switch))
    assert str(result.url).endswith(path)
    assert "Доставлено · YouTube" in result.text
    compare = client.get("/?period=month&view=compare")
    assert "Доля доставок" in compare.text
    assert "66,7%" in compare.text and "33,3%" in compare.text
    assert client.get("/api/summary").json()["total_deliveries"] == 3


@pytest.mark.parametrize("with_comments", [False, True])
def test_low_rating_counts_all_votes_and_only_lists_recent_comments(client, with_comments):
    db.track_user(7)
    for i in range(13):
        vote = db.save_csi_rating(7, 0 if i == 0 else 6)
        if with_comments:
            db.update_csi_feedback(vote, "<em>sample</em>")
    db.save_csi_rating(7, 7)
    response = client.get("/?view=analytics")
    assert response.context["low_ratings"] == 13
    assert "<dt>Low ratings (&lt;7)</dt><dd>13</dd>" in response.text
    assert response.text.count("&lt;em&gt;sample&lt;/em&gt;") == (10 if with_comments else 0)
    assert len(response.context["engagement_per_day"]) == 30


def test_users_search_filters_before_pagination_and_escapes_urls(client):
    db.track_user(3, username="early_user")
    db.set_user_blocked(3, True)
    db.track_event(3, "download", "youtube", "javascript:alert(1)")
    for i in range(101, 151):
        db.track_user(i, username=f"user{i}")
    assert "early_user" not in client.get("/users").text
    assert "early_user" in client.get("/users?page=2").text
    assert "early_user" in client.get("/users?q=@EARLY_&access=blocked").text
    assert "early_user" in client.get("/users?q=3").text
    assert "early_user" not in client.get("/users?access=allowed").text
    assert "No users" in client.get("/users?q=%25").text
    for path in ("/users/3", "/?view=analytics"):
        page = client.get(path)
        assert page.status_code == 200
        assert 'href="javascript:' not in page.text


def test_feedback_change_returns_to_filtered_queue(client):
    db.track_user(3)
    entry = db.save_feedback(3, "Example feedback")
    page = client.get("/feedback?status=all")
    token = page.context["csrf_token"]
    updated = client.post(
        f"/feedback/{entry}/status",
        data={"csrf_token": token, "status": "closed", "current": "all", "page": 1},
    )
    assert updated.url.query == b"status=all&page=1"
    assert "Reopen" in updated.text
