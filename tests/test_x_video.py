"""Выбор вложения X, доставка в Telegram и скачивание через API."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, Mock

import pytest
import yt_dlp

from utils import media_fetch, rutube_vk_utils as media, telegram_utils as tg
from utils.callback_fsm import CallbackEvent
from utils.media_errors import DurationLimitError, XVideoUnavailableError
from utils.public_errors import build_public_error_message, make_error_code

POST = "https://x.com/example/status/1234567890123456789"
CANONICAL = "https://x.com/i/status/1234567890123456789"


@pytest.mark.parametrize("url", [
    POST + "/video/2?s=20&t=share",
    CANONICAL + "/video/2/",
    "https://mobile.twitter.com/i/web/status/1234567890123456789/video/2#media",
])
def test_x_links_keep_the_attachment_number(url):
    assert media_fetch.detect_platform(url) == "x"
    assert media.normalize_x_url(url) == CANONICAL + "/video/2"
    assert media.normalize_x_url(POST + "/video/1") != media.normalize_x_url(url)


@pytest.mark.parametrize("url", [
    "https://x.com/example", "https://x.com.example.org/user/status/123",
    "https://example.org/x.com/user/status/123", "https://x.com/user/status/abc",
    POST + "/photo/1", POST + "/video/0", POST + "/video/1/more",
])
def test_x_rejects_non_video_links(url):
    assert media.normalize_x_url(url) is None
    assert media_fetch.detect_platform(url) is None


def test_x_selects_one_video_with_real_extractor(monkeypatch):
    """Подменяем ответ X, оставляя выбор номера и разбор форматов самому yt-dlp."""
    twitter = pytest.importorskip("yt_dlp.extractor.twitter")

    def video(number):
        return {
            "id_str": str(number), "type": "video",
            "video_info": {
                "duration_millis": 17000,
                "variants": [{"url": f"https://example.org/{number}.mp4", "bitrate": 1500000}],
            },
        }

    status = {
        "full_text": "Demo",
        "extended_entities": {"media": [{"type": "photo"}, video(2), video(3)]},
    }
    monkeypatch.setattr(twitter.TwitterIE, "_extract_status", lambda self, twid: status)
    assert media.get_x_info(POST)["formats"][0]["url"] == "https://example.org/2.mp4"
    assert media.get_x_info(POST + "/video/3")["formats"][0]["url"] == "https://example.org/3.mp4"
    with pytest.raises(XVideoUnavailableError):
        media.get_x_info(POST + "/video/1")
    with pytest.raises(media_fetch.UnsupportedMediaError):
        media_fetch.prepare_download(POST + "/video/4", "x", "video", "api-x")


def test_x_does_not_follow_links_in_text():
    ydl = Mock()
    ydl.extract_info.return_value = {"_type": "url", "url": "https://example.org/"}
    with pytest.raises(XVideoUnavailableError) as error:
        media._extract_x_video(ydl, POST)
    ydl.process_ie_result.assert_not_called()
    code = make_error_code("x", tg._classify_internal_error_category("x", error.value))
    assert code.startswith("X-FORMAT_U-")
    assert CallbackEvent.parse(f"feedback|open|{code}").value == code
    assert code in build_public_error_message("x", code, error.value)


@pytest.mark.parametrize("kind", ["video", "audio"])
def test_x_download_reuses_menu_and_refreshes_only_on_retry(monkeypatch, tmp_path, kind):
    """Истекшая подпись обновляется один раз, с сохранением номера вложения."""
    url = POST + "/video/2"
    initial = {"formats": [{"url": "https://example.org/old.mp4"}]}
    fresh = {"formats": [{"url": "https://example.org/new.mp4"}]}
    selected = []
    output = tmp_path / ("movie.mp4" if kind == "video" else "movie.mp3")
    ydl = Mock()
    ydl.extract_info.return_value = fresh
    ydl.prepare_filename.return_value = str(tmp_path / "movie.mp4")

    def process(info, *, download):
        assert download
        selected.append(info["formats"][0].pop("url"))
        if len(selected) == 1:
            ydl.extract_info.assert_not_called()
            raise yt_dlp.utils.DownloadError("ERROR: unable to download video data: HTTP Error 403: Forbidden")
        output.write_bytes(b"demo")
        return {"format_id": "http-720"}

    ydl.process_ie_result.side_effect = process
    factory = MagicMock()
    factory.return_value.__enter__.return_value = ydl
    monkeypatch.setattr(yt_dlp, "YoutubeDL", factory)
    monkeypatch.setattr(media.work_budget, "pause", Mock())
    monkeypatch.setattr(media, "_ensure_ios_compatible", lambda path, session_id: path)
    download = getattr(media, f"download_x_{kind}")
    assert download(url, "x-test", output_dir=tmp_path, video_info=initial) == output
    assert selected == ["https://example.org/old.mp4", "https://example.org/new.mp4"]
    assert initial["formats"][0]["url"] == selected[0]
    ydl.extract_info.assert_called_once_with(CANONICAL + "/video/2", download=False, process=False)
    assert factory.call_args.args[0]["noplaylist"] is True


def test_x_duration_limit_applies_to_the_selected_video(monkeypatch):
    monkeypatch.setattr(media, "_extract_x_video", lambda *_: {"duration": media.MAX_VIDEO_DURATION + 1})
    monkeypatch.setattr(yt_dlp, "YoutubeDL", MagicMock())
    with pytest.raises(DurationLimitError):
        media.get_x_info(POST)


@pytest.mark.parametrize("kind", ["video", "audio"])
def test_x_api_download(monkeypatch, kind):
    metadata = Mock(return_value={})
    download = Mock(return_value="file")
    monkeypatch.setattr(media, "get_x_info", metadata)
    monkeypatch.setattr(media, f"download_x_{kind}", download)
    url = POST + "/video/2"
    prepared = media_fetch.prepare_download(url, "x", kind, "api-x")
    metadata.assert_called_once_with(url, session_id="api-x")
    assert prepared.run() == "file"
    download.assert_called_once_with(url, "api-x", video_info=metadata.return_value)


@pytest.mark.parametrize(("action", "key", "kind"), [
    ("x_download", "direct_video", "video"), ("x_audio", "x_audio", "audio"),
])
@pytest.mark.parametrize("cached", [False, True])
def test_x_telegram_menu_and_delivery(monkeypatch, action, key, kind, cached):
    menu = SimpleNamespace(edit_text=AsyncMock())
    update = SimpleNamespace(
        effective_user=SimpleNamespace(id=12),
        message=SimpleNamespace(reply_text=AsyncMock(return_value=menu)),
    )
    context = SimpleNamespace(user_data={})
    query = SimpleNamespace(
        from_user=update.effective_user, edit_message_text=AsyncMock(),
        message=SimpleNamespace(reply_video=AsyncMock(), reply_audio=AsyncMock()),
    )
    monkeypatch.setattr(tg, "_track_tg_user", AsyncMock())
    monkeypatch.setattr(tg, "run_db", AsyncMock())
    monkeypatch.setattr(tg, "create_temp_dir", Mock())
    monkeypatch.setattr(tg, "run_blocking", AsyncMock(side_effect=[{"title": "Demo"}, "file"]))
    monkeypatch.setattr(tg, "_cache_get", AsyncMock(return_value="cached-id" if cached else None))
    monkeypatch.setattr(tg, "_record_delivery", AsyncMock())
    monkeypatch.setattr(tg, "_cleanup_user_session", AsyncMock())
    monkeypatch.setattr(tg, "send_file", AsyncMock())
    url = CANONICAL + "/video/2"
    asyncio.run(tg.process_url(update, context, POST.replace(":", r"\:") + "/video/2?s=20"))
    token, session = next(iter(context.user_data["sessions"].items()))
    assert session["platform"] == "x" and session["url"] == url
    assert tg.run_blocking.call_args.args[0].func is tg.get_x_info
    buttons = menu.edit_text.call_args.kwargs["reply_markup"].inline_keyboard
    actions = [CallbackEvent.parse(row[0].callback_data).action for row in buttons]
    assert actions == ["x_download", "x_audio", "cancel"]
    assert tg._should_rate_limit_callback(f"s|{token}|main|{action}")
    assert not tg._is_main_action_allowed(session, "rutube_download")
    asyncio.run(tg._handle_main_callback(query, context, 12, token, action))
    tg._cache_get.assert_awaited_once_with(url, format_id=key)
    if cached:
        tg.run_blocking.assert_awaited_once()
        assert getattr(query.message, f"reply_{kind}").call_args.kwargs[kind] == "cached-id"
        tg.send_file.assert_not_awaited()
    else:
        download, *args = tg.run_blocking.call_args.args
        assert download.func is getattr(tg, f"download_x_{kind}")
        assert download.keywords["video_info"] is session["video_info"]
        assert args == [url, session["session_id"]]
        assert tg.send_file.call_args.kwargs["cache_format_id"] == key
