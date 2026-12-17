"""Отмена и перегрузка на реальной очереди обновлений python-telegram-bot."""

import asyncio
import threading
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
import telegram

import main
from utils import telegram_utils as tg, user_access, work_budget
from utils.cancellation import CancelledByUser, forget_cancellation, is_cancelled
from utils.download_queue import DownloadQueue, DownloadQueueFull
from utils.public_errors import build_public_error_message, classify_internal_error_category, should_notify_admins


@pytest.fixture
def queue(monkeypatch):
    pool = DownloadQueue(workers=1, max_waiting=main.UPDATE_CONCURRENCY + 8)
    monkeypatch.setattr(tg, "download_queue", pool)
    yield pool
    pool.shutdown()


def test_fifo_cancel_frees_capacity_and_worker_survives_failure():
    pool = DownloadQueue(workers=1, max_waiting=2)
    release = threading.Event()
    calls = []

    def failed():
        calls.append("first")
        raise ValueError("test")

    try:
        running = pool.submit(release.wait, 5)
        first = pool.submit(failed)
        removed = pool.submit(calls.append, "cancelled")
        with pytest.raises(DownloadQueueFull) as error:
            pool.submit(calls.append, "overflow")
        for platform in ("youtube", "x"):
            category = classify_internal_error_category(platform, error.value)
            assert category == "QUEUE" and not should_notify_admins(category)
            assert "Очередь" in build_public_error_message(platform, "test", error.value)
        assert removed.cancel()
        last = pool.submit(calls.append, "last")
        release.set()
        assert running.result(timeout=2)
        with pytest.raises(ValueError):
            first.result(timeout=2)
        last.result(timeout=2)
        assert calls == ["first", "last"]
    finally:
        release.set()
        pool.shutdown()


def test_timeout_removes_pending_work_before_worker_is_free(queue):
    release = threading.Event()
    sid = "queue-timeout"
    queued = Mock()
    try:
        queue.submit(release.wait, 5)
        with pytest.raises(TimeoutError):
            asyncio.run(tg.run_blocking(queued, session_id=sid, timeout=0.05))
        assert is_cancelled(sid)
        assert sid not in tg.active_download_sessions()
        release.set()
        queue.submit(lambda: None).result(timeout=2)
        queued.assert_not_called()
    finally:
        release.set()
        forget_cancellation(sid)


def _update(bot, uid, kind, token="demo"):
    user = {"id": uid, "is_bot": False, "first_name": "Test"}
    message = {
        "message_id": uid, "date": 1, "chat": {"id": uid, "type": "private"},
        "from": user, "text": f"https://x.com/demo/status/{uid}/video/1",
    }
    if kind in {"cancel", "x_download"}:
        payload = {"callback_query": {
            "id": str(uid), "from": user, "message": message,
            "chat_instance": "test", "data": f"s|{token}|main|{kind}",
        }}
    else:
        if kind == "command":
            message["text"] = "/download " + message["text"]
            message["entities"] = [{"type": "bot_command", "offset": 0, "length": 9}]
        payload = {"message": message}
    return telegram.Update.de_json({"update_id": uid, **payload}, bot)


@pytest.mark.integration
@pytest.mark.parametrize("kind", ["link", "command", "x_download"])
def test_real_dispatch_cancel_bypasses_saturated_queue(queue, monkeypatch, kind):
    """Заполняем все места и отправляем отмену через настоящий фетчер PTB."""
    count = main.UPDATE_CONCURRENCY + 8
    release = threading.Event()
    started = []
    session_ids = []

    def heavy(url, *args, session_id=None, **kwargs):
        started.append(url)
        release.wait(8)
        return {"title": "demo"} if kind != "x_download" else "demo.mp4"

    monkeypatch.setattr(main, "TELEGRAM_TOKEN", "123:ABC")
    monkeypatch.setattr(tg, "set_bot_instance", Mock())
    monkeypatch.setattr(user_access, "assert_user_allowed", AsyncMock())
    monkeypatch.setattr(tg, "run_db", AsyncMock(return_value=False))
    monkeypatch.setattr(tg, "_track_tg_user", AsyncMock())
    monkeypatch.setattr(tg, "_cache_get", AsyncMock(return_value=None))
    monkeypatch.setattr(tg, "create_temp_dir", Mock())
    monkeypatch.setattr(tg, "cleanup_temp_files", Mock())
    monkeypatch.setattr(tg, "get_x_info", heavy)
    monkeypatch.setattr(tg, "download_x_video", heavy)
    monkeypatch.setattr(tg, "send_file", AsyncMock())
    monkeypatch.setattr(tg, "_notify_admins_crash", AsyncMock())
    monkeypatch.setattr(telegram.Chat, "send_action", AsyncMock())
    monkeypatch.setattr(telegram.CallbackQuery, "answer", AsyncMock())
    monkeypatch.setattr(telegram.CallbackQuery, "edit_message_text", AsyncMock())
    monkeypatch.setattr(telegram.Message, "reply_text", AsyncMock(
        return_value=SimpleNamespace(edit_text=AsyncMock())
    ))

    async def scenario():
        app = main._build_application()
        app._initialized = True
        app.bot._bot_user = telegram.User(1, "test", True, username="test_bot")
        await app.start()
        try:
            blocker = queue.submit(release.wait, 8)
            for uid in range(1, count + 1):
                if kind == "x_download":
                    app.user_data[uid]["sessions"] = {"demo": {
                        "session_id": f"queue-{uid}", "platform": "x", "video_info": {},
                        "url": f"https://x.com/i/status/{uid}/video/1",
                    }}
                await app.update_queue.put(_update(app.bot, uid, kind))
            async with asyncio.timeout(3):
                while queue.waiting < count:
                    await asyncio.sleep(.005)
            # Новая ссылка получает ответ при заполненной очереди. Нажатие
            # отмены следующим обновлением не должно попасть под тот же лимит.
            await app.update_queue.put(_update(app.bot, count + 1, "link"))
            edit = telegram.Message.reply_text.return_value.edit_text
            async with asyncio.timeout(2):
                while not edit.await_count:
                    await asyncio.sleep(.005)
            assert "X-QUEUE-" in edit.await_args.args[0]
            target = app.user_data[count]["sessions"]
            token, session = next(iter(target.items()))
            sid = session["session_id"]
            session_ids.append(sid)
            await app.update_queue.put(_update(app.bot, count, "cancel", token))
            async with asyncio.timeout(2):
                while target or sid in tg.active_download_sessions():
                    await asyncio.sleep(.005)
            assert is_cancelled(sid)
            assert not blocker.done()
            assert queue.waiting == count - 1
            telegram.CallbackQuery.edit_message_text.assert_any_await(tg.CANCELLED_MESSAGE)
            assert telegram.CallbackQuery.answer.await_count == (count + 1 if kind == "x_download" else 1)
            replacement = queue.submit(lambda: "replacement")
        finally:
            release.set()
            await app.stop()
        assert replacement.result(timeout=2) == "replacement"
        assert len(started) == count - 1
        assert all(f"/status/{count}/" not in url for url in started)
        tg._notify_admins_crash.assert_not_awaited()

    try:
        asyncio.run(scenario())
    finally:
        for sid in session_ids:
            forget_cancellation(sid)


def test_running_cancel_precedes_telegram_ack_and_waits_for_worker_cleanup(queue, monkeypatch):
    sid = "queue-running"
    entered = threading.Event()
    release = threading.Event()
    cleaned = threading.Event()
    monkeypatch.setattr(tg, "cleanup_temp_files", lambda _: cleaned.set())

    def heavy():
        entered.set()
        release.wait(5)
        work_budget.check()

    async def scenario():
        task = asyncio.create_task(tg.run_blocking(heavy, session_id=sid))
        assert await asyncio.to_thread(entered.wait, 2)

        async def answer():
            assert is_cancelled(sid)

        query = SimpleNamespace(
            data="s|demo|main|cancel", answer=answer, edit_message_text=AsyncMock(),
            message=SimpleNamespace(chat=None),
        )
        context = SimpleNamespace(user_data={"sessions": {"demo": {
            "session_id": sid, "url": "https://x.com/demo/status/123", "platform": "x",
        }}})
        update = SimpleNamespace(callback_query=query, effective_user=SimpleNamespace(id=12))
        try:
            await tg.button_callback(update, context)
            assert not cleaned.is_set()
            assert sid in tg.active_download_sessions()
        finally:
            release.set()
        with pytest.raises(CancelledByUser):
            await task
        assert cleaned.is_set() and sid not in tg.active_download_sessions()

    try:
        asyncio.run(scenario())
    finally:
        release.set()
        forget_cancellation(sid)
