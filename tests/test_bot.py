import datetime
import os
from unittest.mock import MagicMock

import numpy as np
import pytest

import bot


@pytest.fixture(autouse=True)
def recordings(tmp_path, monkeypatch):
    monkeypatch.setattr(bot, "RECORDINGS_DIR", str(tmp_path))
    monkeypatch.setattr(bot, "TELEGRAM_TOKEN", "token")
    monkeypatch.setattr(bot, "TELEGRAM_CHAT_ID", "42")
    return tmp_path


@pytest.mark.parametrize(
    ("url", "valid"),
    [
        ("rtsp://192.168.1.10:554/stream", True),
        ("https://example.com/live.m3u8", True),
        ("http://localhost:8080", True),
        ("ftp://example.com/file", False),
        ("/status", False),
        ("not a url", False),
    ],
)
def test_stream_url_validation(url, valid):
    assert bot.is_valid_stream_url(url) is valid


def test_make_paths(recordings):
    folder, video, audio = bot.make_paths("auto")
    assert folder == os.path.join(recordings, datetime.date.today().isoformat())
    assert os.path.isdir(folder)
    assert os.path.basename(video).startswith("auto_v_") and video.endswith(".mp4")
    assert os.path.basename(audio).startswith("auto_a_") and audio.endswith(".wav")


def test_cleanup_old_files(recordings):
    old = recordings / (datetime.date.today() - datetime.timedelta(days=30)).isoformat()
    new = recordings / datetime.date.today().isoformat()
    other = recordings / "notes"
    for d in (old, new, other):
        d.mkdir()

    bot.cleanup_old_files()
    assert not old.exists()
    assert new.exists() and other.exists()


def test_heatmap_decays_and_accumulates(monkeypatch):
    monkeypatch.setattr(bot, "heatmap", np.ones((2, 2), dtype=np.float32))
    bot.generate_heatmap(np.array([[255, 0], [0, 0]], dtype=np.uint8))
    assert bot.heatmap[0, 0] == pytest.approx(bot.HEATMAP_DECAY + 255)
    assert bot.heatmap[1, 1] == pytest.approx(bot.HEATMAP_DECAY)


def test_send_message_uses_configured_chat(monkeypatch):
    get = MagicMock()
    monkeypatch.setattr(bot.requests, "get", get)
    bot.send_telegram_message("hello", parse_mode="Markdown")
    url = get.call_args.args[0]
    assert url == "https://api.telegram.org/bottoken/sendMessage"
    assert get.call_args.kwargs["params"] == {
        "chat_id": "42",
        "text": "hello",
        "parse_mode": "Markdown",
    }


def test_large_file_is_not_uploaded(recordings, monkeypatch):
    path = recordings / "big.mp4"
    with open(path, "wb") as f:
        f.truncate(50 * 1024 * 1024)
    messages, post = [], MagicMock()
    monkeypatch.setattr(bot, "send_telegram_message", messages.append)
    monkeypatch.setattr(bot.requests, "post", post)

    bot.send_telegram_file(str(path))
    post.assert_not_called()
    assert messages and "too large" in messages[0]


def test_handle_command_status_and_unknown(monkeypatch):
    monkeypatch.setattr(bot, "motion_count", 3)
    monkeypatch.setattr(bot, "is_recording", True)
    status = bot.handle_command("/status")
    assert "`3`" in status and "ACTIVE" in status
    assert "/status" in bot.handle_command("/help")
    assert bot.handle_command("/nope").startswith("Unknown command")


def test_handle_command_dispatches(monkeypatch):
    played, spoken, cleaned = [], [], []
    monkeypatch.setattr(bot, "play_stream_in_vlc", played.append)
    monkeypatch.setattr(bot, "speak_text", spoken.append)
    monkeypatch.setattr(bot, "cleanup_old_files", lambda: cleaned.append(True))

    bot.handle_command(" rtsp://10.0.0.2/cam ")
    bot.handle_command("/say  intruder alert ")
    bot.handle_command("/cleanup")
    assert played == ["rtsp://10.0.0.2/cam"]
    assert spoken == ["intruder alert"]
    assert cleaned == [True]


def test_merge_audio_video_reports_failure(monkeypatch):
    monkeypatch.setattr(
        bot.subprocess, "run", MagicMock(return_value=MagicMock(returncode=1))
    )
    assert bot.merge_audio_video("v.mp4", "a.wav", "out.mp4") is False


def test_setup_requires_credentials(monkeypatch):
    monkeypatch.setattr(bot, "TELEGRAM_CHAT_ID", "")
    with pytest.raises(SystemExit):
        bot.setup()


def test_video_recorder_writes_frames(recordings, monkeypatch):
    monkeypatch.setattr(bot, "FRAME_SIZE", (64, 48))
    path = str(recordings / "clip.mp4")
    rec = bot.VideoRecorder(path)
    rec.start()
    for _ in range(5):
        rec.put_frame(np.zeros((48, 64, 3), dtype=np.uint8))
    rec.stop()
    rec.join(timeout=5)
    assert os.path.getsize(path) > 0
