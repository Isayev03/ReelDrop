import json
import os
import queue
import shutil
import subprocess
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

import instaloader
import requests

from reeldrop.config import RESOURCE_ROOT
from reeldrop.core.urls import normalize_instagram_url
from reeldrop.core.files import (
    available_qualities,
    format_selector,
    publish_file,
)
from reeldrop.services.updater import engine_path


CREATE_NO_WINDOW = getattr(
    subprocess,
    "CREATE_NO_WINDOW",
    0
)


class MediaError(Exception):
    pass


class Cancelled(MediaError):
    pass


def check_cancel(cancel):
    if cancel():
        raise Cancelled("Əməliyyat dayandırıldı.")


def tool_path(name):
    bundled = (
        RESOURCE_ROOT / "tools" / f"{name}.exe"
    )

    if bundled.is_file():
        return bundled

    installed = shutil.which(name)

    if installed:
        return Path(installed)

    raise MediaError(
        f"{name} kompüterdə tapılmadı."
    )


def stop_process(process):
    if process.poll() is not None:
        return

    if os.name == "nt":
        try:
            subprocess.run(
                [
                    "taskkill.exe",
                    "/PID", str(process.pid),
                    "/T", "/F"
                ],
                capture_output=True,
                timeout=5,
                creationflags=CREATE_NO_WINDOW,
            )
        except (OSError, subprocess.TimeoutExpired):
            pass

    if process.poll() is None:
        process.kill()


def run_command(
    arguments,
    cancel,
    timeout=120,
    on_line=None,
    cwd=None,
):
    check_cancel(cancel)

    process = subprocess.Popen(
        [str(arg) for arg in arguments],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        shell=False,
        cwd=cwd,
        creationflags=CREATE_NO_WINDOW,
    )

    messages = queue.Queue()

    def reader():
        try:
            for line in process.stdout:
                messages.put(line.rstrip("\r\n"))
        finally:
            messages.put(None)

    thread = threading.Thread(
        target=reader,
        daemon=True
    )

    thread.start()

    started = time.monotonic()
    output = []
    output_size = 0

    try:
        while True:
            check_cancel(cancel)

            if time.monotonic() - started > timeout:
                raise MediaError(
                    "Əməliyyatın vaxt limiti bitdi."
                )

            try:
                line = messages.get(timeout=0.1)
            except queue.Empty:
                continue

            if line is None:
                break

            output_size += len(line)

            if output_size > 20 * 1024 * 1024:
                raise MediaError(
                    "Mühərrikin çıxışı çox böyükdür."
                )

            output.append(line)

            if on_line:
                on_line(line)

        code = process.wait(timeout=10)

        if code != 0:
            text = "\n".join(output).lower()

            if "429" in text:
                raise MediaError(
                    "Instagram sorğu sayı limiti tətbiq edir."
                )

            if any(
                word in text
                for word in (
                    "login", "private", "403",
                    "authentication", "cookies"
                )
            ):
                raise MediaError(
                    "Instagram giriş və ya məxfilik "
                    "məhdudiyyəti tətbiq edir."
                )

            raise MediaError(
                "Media mühərriki əməliyyatı "
                "tamamlaya bilmədi."
            )

        return "\n".join(output)

    finally:
        if process.poll() is None:
            stop_process(process)
            process.wait(timeout=10)

        thread.join(timeout=2)

        if process.stdout:
            process.stdout.close()


def ytdlp_arguments():
    return [
        str(engine_path()),
        "--ignore-config",
        "--no-plugin-dirs",
        "--no-cache-dir",
        "--no-warnings",
        "--encoding", "utf-8",
        "--socket-timeout", "20",
        "--retries", "2",
        "--extractor-retries", "1",
    ]


def valid_cdn_url(url):
    try:
        parts = urlsplit(url)
        host = parts.hostname or ""

        allowed = any(
            host == domain
            or host.endswith("." + domain)
            for domain in (
                "cdninstagram.com",
                "fbcdn.net"
            )
        )

        return (
            parts.scheme == "https"
            and allowed
            and parts.username is None
            and parts.password is None
            and parts.port in (None, 443)
        )

    except (ValueError, TypeError):
        return False


def fetch_preview(url, cancel):
    if not url or not valid_cdn_url(url):
        return b""

    try:
        with requests.get(
            url,
            stream=True,
            allow_redirects=False,
            timeout=(10, 15),
        ) as response:

            if response.status_code != 200:
                return b""

            mime = response.headers.get(
                "Content-Type", ""
            ).split(";")[0].lower()

            if mime not in {
                "image/jpeg",
                "image/png",
                "image/webp"
            }:
                return b""

            content = bytearray()

            for chunk in response.iter_content(65536):
                check_cancel(cancel)
                content.extend(chunk)

                if len(content) > 8 * 1024 * 1024:
                    return b""

            return bytes(content)

    except requests.RequestException:
        return b""


def analyze_post(url, cancel):
    shortcode = url.rstrip("/").split("/")[-1]

    check_cancel(cancel)

    loader = instaloader.Instaloader(
        quiet=True,
        max_connection_attempts=1,
        request_timeout=20,
        iphone_support=False,
        fatal_status_codes=[401, 403, 429],
    )

    try:
        post = instaloader.Post.from_shortcode(
            loader.context,
            shortcode
        )

        if post.owner_profile.is_private:
            raise MediaError(
                "Məxfi hesablar dəstəklənmir."
            )

        items = []

        if post.typename == "GraphSidecar":
            for node in post.get_sidecar_nodes():
                check_cancel(cancel)

                items.append({
                    "video": node.is_video,
                    "url": (
                        node.video_url
                        if node.is_video
                        else node.display_url
                    ),
                    "thumbnail": node.display_url,
                })

            expected = getattr(
                post,
                "mediacount",
                None
            )

            if expected and len(items) != expected:
                raise MediaError(
                    "Karuselin bütün elementləri "
                    "əldə edilə bilmədi."
                )

        else:
            items.append({
                "video": post.is_video,
                "url": (
                    post.video_url
                    if post.is_video
                    else post.url
                ),
                "thumbnail": post.url,
            })

        if not items or any(
            not valid_cdn_url(item["url"])
            for item in items
        ):
            raise MediaError(
                "Media ünvanı əldə edilə bilmədi."
            )

        info = {
            "backend": "instaloader",
            "id": shortcode,
            "title": (
                post.caption or shortcode
            )[:180],
            "uploader": post.owner_username,
            "upload_date": post.date_utc.isoformat(),
            "duration": (
                post.video_duration
                if post.is_video else None
            ),
            "items": items,
            "has_video": any(
                item["video"] for item in items
            ),
            "has_photo": any(
                not item["video"] for item in items
            ),
            "thumbnail": items[0]["thumbnail"],
            "qualities": [],
        }

    except Cancelled:
        raise

    except MediaError:
        raise

    except Exception as exc:
        raise MediaError(
            "Instagram postu açıq girişlə əldə "
            "edilə bilmədi. Giriş, sorğu sayı "
            "və ya məxfilik məhdudiyyəti ola bilər."
        ) from exc

    finally:
        loader.close()

    check_cancel(cancel)

    return info


def analyze_media(url, cancel, preview=True):
    url = normalize_instagram_url(url)

    if "/p/" in url:
        info = analyze_post(url, cancel)

    else:
        command = ytdlp_arguments() + [
            "--no-playlist",
            "--skip-download",
            "--dump-single-json",
            "--",
            url,
        ]

        output = run_command(
            command,
            cancel,
            timeout=120
        )

        try:
            raw = next(
                json.loads(line)
                for line in reversed(output.splitlines())
                if line.startswith("{")
            )
        except (
            StopIteration,
            json.JSONDecodeError
        ) as exc:
            raise MediaError(
                "Media məlumatları oxunmadı."
            ) from exc

        if raw.get("entries") is not None:
            raise MediaError(
                "Karusel üçün /p/ paylaşım linki "
                "istifadə edilməlidir."
            )

        info = {
            "backend": "yt-dlp",
            "id": raw.get("id"),
            "title": raw.get("title"),
            "uploader": raw.get("uploader"),
            "uploader_id": raw.get("uploader_id"),
            "upload_date": raw.get("upload_date"),
            "duration": raw.get("duration"),
            "width": raw.get("width"),
            "height": raw.get("height"),
            "fps": raw.get("fps"),
            "ext": raw.get("ext"),
            "filesize": raw.get("filesize"),
            "filesize_approx": raw.get("filesize_approx"),
            "thumbnail": raw.get("thumbnail"),
            "qualities": available_qualities(raw),
            "has_video": True,
            "has_photo": False,
        }

    info["url"] = url

    info["preview"] = (
        fetch_preview(
            info.get("thumbnail"),
            cancel
        )
        if preview else b""
    )

    return info


def probe_media(path, cancel=lambda: False):
    output = run_command(
        [
            tool_path("ffprobe"),
            "-v", "error",
            "-show_streams",
            "-show_format",
            "-of", "json",
            str(path),
        ],
        cancel,
        timeout=30,
    )

    data = json.loads(output)

    streams = data.get("streams", [])
    fmt = data.get("format", {})

    video = next(
        (
            stream for stream in streams
            if stream.get("codec_type") == "video"
        ),
        {},
    )

    audio = next(
        (
            stream for stream in streams
            if stream.get("codec_type") == "audio"
        ),
        {},
    )

    return {
        "width": video.get("width"),
        "height": video.get("height"),
        "fps": video.get("avg_frame_rate"),
        "video_codec": video.get("codec_name"),
        "audio_codec": audio.get("codec_name"),
        "duration": fmt.get("duration"),
        "format": fmt.get("format_name"),
        "size": fmt.get("size"),
    }


def number(value):
    try:
        return float(value)
    except (ValueError, TypeError):
        return None


def download_video(
    job,
    info,
    stage,
    cancel,
    progress,
):
    media_format = job["format"]
    quality = job.get("quality")

    if isinstance(quality, str):
        requested = quality.removesuffix("p")

        quality = next(
            (
                pair
                for pair in info["qualities"]
                if str(min(pair)) == requested
            ),
            None
        )

        if quality is None:
            raise MediaError(
                "Seçilmiş keyfiyyət mənbədə yoxdur."
            )

    if quality and (
        tuple(quality) not in info["qualities"]
    ):
        raise MediaError(
            "Seçilmiş video ölçüsü artıq mövcud deyil."
        )

    args = ytdlp_arguments() + [
        "--no-playlist",
        "--continue",
        "--no-overwrites",
        "--newline",
        "--progress",
        "--progress-template",
        (
            "download:RD:"
            "%(progress.downloaded_bytes)s|"
            "%(progress.total_bytes,"
            "progress.total_bytes_estimate)s|"
            "%(progress.speed)s|"
            "%(progress.eta)s"
        ),
        "--print", "after_move:RD_FILE:%(filepath)s",
        "--ffmpeg-location",
        str(tool_path("ffmpeg").parent),
        "-o", "media.%(ext)s",
    ]

    if media_format == "MP3":
        args += [
            "-f", "ba/b",
            "-x",
            "--audio-format", "mp3",
            "--audio-quality",
            f"{job['bitrate']}K"
        ]

    else:
        args += [
            "-f", format_selector(quality),
            "--merge-output-format", "mp4",
            "--recode-video", "mp4"
        ]

    files = []

    def handle_line(line):
        if line.startswith("RD:"):
            fields = line[3:].split("|")

            if len(fields) == 4:
                progress(
                    *[number(field) for field in fields],
                    "Video/audio axını endirilir"
                )

        elif line.startswith("RD_FILE:"):
            path = Path(line[8:])

            if not path.is_absolute():
                path = stage / path

            path = path.resolve()

            if (
                path.parent == stage.resolve()
                and path.is_file()
                and path.suffix.lower()
                == "." + media_format.lower()
            ):
                files.append(path)

    run_command(
        args + ["--", info["url"]],
        cancel,
        timeout=7200,
        on_line=handle_line,
        cwd=stage,
    )

    if not files:
        expected = stage / (
            "media." + media_format.lower()
        )

        if expected.is_file():
            files.append(expected)

    if len(files) != 1:
        raise MediaError(
            "Yekun media faylı müəyyən edilmədi."
        )

    return files


def download_cdn(
    url,
    target,
    is_video,
    cancel,
    progress,
    label,
):
    if not valid_cdn_url(url):
        raise MediaError("Media domeni etibarsızdır.")

    temporary = target.with_suffix(".part")

    allowed = (
        {"video/mp4": ".mp4"}
        if is_video else {
            "image/jpeg": ".jpg",
            "image/png": ".png",
            "image/webp": ".webp"
        }
    )

    started = time.monotonic()
    received = 0

    with requests.get(
        url,
        stream=True,
        allow_redirects=False,
        timeout=(10, 20),
        headers={"Accept-Encoding": "identity"},
    ) as response:

        if response.status_code != 200:
            raise MediaError(
                "Media serveri açıq girişə "
                "icazə vermədi."
            )

        mime = response.headers.get(
            "Content-Type", ""
        ).split(";")[0].lower()

        if mime not in allowed:
            raise MediaError(
                "Media formatı təsdiqlənmədi."
            )

        total = int(
            response.headers.get(
                "Content-Length", 0
            )
        )

        limit = 2 * 1024 ** 3

        if total > limit:
            raise MediaError("Fayl 2 GB limitini keçir.")

        result = target.with_suffix(allowed[mime])

        with temporary.open("wb") as output:
            for chunk in response.iter_content(
                128 * 1024
            ):
                check_cancel(cancel)

                if not chunk:
                    continue

                received += len(chunk)

                if received > limit:
                    raise MediaError(
                        "Fayl ölçüsü limitini keçir."
                    )

                output.write(chunk)

                speed = received / max(
                    time.monotonic() - started,
                    0.01
                )

                eta = (
                    max(0, total - received) / speed
                    if total and speed else None
                )

                progress(
                    received,
                    total or None,
                    speed,
                    eta,
                    label
                )

        if received == 0 or (
            total and received != total
        ):
            raise MediaError(
                "Media tam endirilmədi."
            )

    os.replace(temporary, result)

    return result


def download_post(
    job,
    info,
    stage,
    cancel,
    progress,
):
    files = []

    items = info["items"]

    if job["format"] == "MP3":
        items = [
            item for item in items
            if item["video"]
        ]

    if not items:
        raise MediaError(
            "MP3 üçün video elementi yoxdur."
        )

    if job.get("quality") and job["format"] != "MP3":
        raise MediaError(
            "Bu post üçün konkret keyfiyyət "
            "seçimi mövcud deyil."
        )

    for index, item in enumerate(items, 1):
        check_cancel(cancel)

        label = f"Element {index}/{len(items)}"

        path = download_cdn(
            item["url"],
            stage / f"item_{index:02d}",
            item["video"],
            cancel,
            progress,
            label
        )

        if job["format"] == "MP3":
            converted = path.with_suffix(".mp3")

            progress(
                None, None, None, None,
                "MP3 formatına çevrilir"
            )

            run_command(
                [
                    tool_path("ffmpeg"),
                    "-nostdin",
                    "-hide_banner",
                    "-loglevel", "error",
                    "-y",
                    "-i", path,
                    "-vn",
                    "-codec:a", "libmp3lame",
                    "-b:a", f"{job['bitrate']}k",
                    converted,
                ],
                cancel,
                timeout=600,
            )

            path = converted

        files.append(path)

    return files


def download_media(job, cancel, progress):
    progress(
        None, None, None, None,
        "Media hazırlanır"
    )

    info = analyze_media(
        job["url"],
        cancel,
        preview=False
    )

    if job["format"] == "MP3" and not info["has_video"]:
        raise MediaError(
            "Şəkil postu MP3 formatına çevrilə bilməz."
        )

    directory = Path(
        job["folder"]
    ).expanduser().resolve()

    directory.mkdir(
        parents=True,
        exist_ok=True
    )

    stage = directory / (
        ".reeldrop-" + job["id"]
    )

    stage.mkdir(exist_ok=True)

    if info["backend"] == "yt-dlp":
        sources = download_video(
            job, info, stage, cancel, progress
        )

    else:
        sources = download_post(
            job, info, stage, cancel, progress
        )

    check_cancel(cancel)

    progress(
        None, None, None, None,
        "Fayllar yoxlanılır"
    )

    verified = []

    for source in sources:
        if source.stat().st_size <= 0:
            raise MediaError("Boş media faylı.")

        metadata = probe_media(
            source,
            cancel
        )

        if (
            source.suffix == ".mp4"
            and not metadata["video_codec"]
        ):
            raise MediaError("Video axını tapılmadı.")

        if (
            source.suffix == ".mp3"
            and metadata["audio_codec"] != "mp3"
        ):
            raise MediaError("MP3 axını təsdiqlənmədi.")

        if (
            source.suffix in {".jpg", ".png", ".webp"}
            and not metadata["width"]
        ):
            raise MediaError("Şəkil təsdiqlənmədi.")

        verified.append((source, metadata))

    check_cancel(cancel)

    completed = []

    try:
        name = (
            job["filename"]
            or info.get("title")
            or info.get("id")
            or "ReelDrop"
        )

        for index, (source, metadata) in enumerate(
            verified, 1
        ):
            filename = (
                f"{name}_{index:02d}"
                if len(verified) > 1
                else name
            )

            path = publish_file(
                source,
                directory,
                filename
            )

            completed.append({
                "path": str(path),
                "metadata": metadata,
                "title": info.get("title") or name,
            })

    except Exception:
        for item in completed:
            Path(item["path"]).unlink(
                missing_ok=True
            )
        raise

    shutil.rmtree(
        stage,
        ignore_errors=True
    )

    return completed