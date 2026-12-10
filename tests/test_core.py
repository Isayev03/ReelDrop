import shutil
import sys

import pytest

from reeldrop.core.files import (
    safe_filename,
    publish_file,
    available_qualities,
    format_selector,
    format_time,
    human_size,
)

from reeldrop.storage.database import Database

from reeldrop.services.engine import (
    valid_cdn_url,
    run_command,
    probe_media,
    Cancelled,
    analyze_media,
)

from reeldrop.services import engine


@pytest.mark.parametrize(
    "name",
    [
        "CON",
        "NUL",
        "COM1",
        "../test",
        r"..\test",
        "file:name",
        "hello*world",
        "",
    ],
)
def test_safe_filename(name):
    result = safe_filename(name)

    assert result
    assert "/" not in result
    assert "\\" not in result
    assert ":" not in result
    assert "*" not in result
    assert result.upper() not in {
        "CON", "NUL", "COM1"
    }


def test_existing_file_protection(tmp_path):
    source = tmp_path / "source.mp4"

    source.write_bytes(b"test-content")

    destination = tmp_path / "downloads"

    first = publish_file(
        source,
        destination,
        "video"
    )

    second = publish_file(
        source,
        destination,
        "video"
    )

    assert first != second

    assert first.read_bytes() == b"test-content"
    assert second.read_bytes() == b"test-content"


def test_quality_selection():
    info = {
        "formats": [
            {
                "width": 1920,
                "height": 1080,
                "vcodec": "h264"
            },
            {
                "width": 720,
                "height": 1280,
                "vcodec": "h264"
            },
            {
                "width": 1920,
                "height": 1080,
                "vcodec": "h264"
            },
            {
                "vcodec": "none"
            }
        ]
    }

    assert available_qualities(info) == [
        (1920, 1080),
        (720, 1280)
    ]


def test_format_selector():
    assert format_selector(None) == "bv*+ba/b"

    selector = format_selector((1920, 1080))

    assert "[width=1920]" in selector
    assert "[height=1080]" in selector


def test_invalid_quality():
    with pytest.raises(ValueError):
        format_selector((-1, 1080))


def test_format_time():
    assert format_time(65) == "01:05"
    assert format_time(3661) == "01:01:01"
    assert format_time(None) == "Naməlum"


def test_size():
    assert human_size(1024) == "1.00 KB"
    assert human_size(None) == "Naməlum"


@pytest.mark.parametrize(
    "url",
    [
        "http://cdninstagram.com/video.mp4",
        "https://cdninstagram.com.evil.test/a",
        "https://evil.test/a",
        "https://evil.test@cdninstagram.com/a",
        "https://cdninstagram.com:8080/a",
    ],
)
def test_unsafe_cdn(url):
    assert not valid_cdn_url(url)


def test_valid_cdn():
    assert valid_cdn_url(
        "https://scontent.cdninstagram.com/a.jpg"
    )


def test_settings(tmp_path):
    database_path = tmp_path / "test.db"

    db = Database(database_path)

    db.save_settings({
        "theme": "OLED",
        "bitrate": 320
    })

    db.close()

    db = Database(database_path)

    assert db.get_settings()["theme"] == "OLED"
    assert db.get_settings()["bitrate"] == 320

    db.reset_settings()

    assert db.get_settings()["theme"] == "Dark"

    db.close()


def test_history(tmp_path):
    db = Database(tmp_path / "history.db")

    file = tmp_path / "video.mp4"
    file.write_bytes(b"sample")

    db.add_history(
        "https://www.instagram.com/reel/abc/",
        "Test",
        str(file),
    )

    records = db.history()

    assert len(records) == 1
    assert records[0]["format"] == "MP4"
    assert records[0]["size"] == 6

    db.clear_history()

    assert db.history() == []
    assert file.exists()

    db.close()


def test_subprocess():
    result = run_command(
        [
            sys.executable,
            "-c",
            "print('ReelDrop')"
        ],
        lambda: False
    )

    assert result == "ReelDrop"


def test_cancellation():
    with pytest.raises(Cancelled):
        run_command(
            [sys.executable, "--version"],
            lambda: True
        )


def test_mock_analysis(monkeypatch):
    monkeypatch.setattr(
        engine,
        "engine_path",
        lambda: "mock.exe"
    )

    monkeypatch.setattr(
        engine,
        "run_command",
        lambda *args, **kwargs:
            '{"id":"test","title":"Sample",'
            '"formats":[{"width":1080,'
            '"height":1920,"vcodec":"h264"}]}'
    )

    result = analyze_media(
        "https://www.instagram.com/reel/abc/",
        lambda: False,
        preview=False
    )

    assert result["title"] == "Sample"
    assert result["qualities"] == [(1080, 1920)]


@pytest.mark.skipif(
    not shutil.which("ffmpeg")
    or not shutil.which("ffprobe"),
    reason="FFmpeg və FFprobe mövcud deyil"
)
def test_ffmpeg_probe(tmp_path):
    video = tmp_path / "sample.mp4"

    run_command(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel", "error",
            "-f", "lavfi",
            "-i", "color=black:s=64x64:d=0.5",
            "-c:v", "mpeg4",
            "-y",
            video,
        ],
        lambda: False,
        timeout=30
    )

    result = probe_media(video)

    assert result["width"] == 64
    assert result["height"] == 64
    assert result["video_codec"] == "mpeg4"