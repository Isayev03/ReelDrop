import hashlib
import os
import re
import shutil
import subprocess
import tempfile

import requests

from reeldrop.config import (
    ENGINE_DIR,
    RESOURCE_ROOT,
    DEFAULT_ENGINE_VERSION,
)

LOCAL_ENGINE = ENGINE_DIR / "yt-dlp.exe"
BACKUP_ENGINE = ENGINE_DIR / "yt-dlp.previous.exe"

GITHUB_API = (
    "https://api.github.com/repos/yt-dlp/yt-dlp/releases"
)

CREATE_NO_WINDOW = getattr(
    subprocess,
    "CREATE_NO_WINDOW",
    0
)


def engine_path():
    bundled = (
        RESOURCE_ROOT / "engine" / "yt-dlp.exe"
    )

    if LOCAL_ENGINE.is_file():
        return LOCAL_ENGINE

    if bundled.is_file():
        return bundled

    raise RuntimeError(
        "yt-dlp mühərriki quraşdırılmayıb."
    )


def engine_version(path=None):
    path = path or engine_path()

    result = subprocess.run(
        [str(path), "--ignore-config", "--version"],
        capture_output=True,
        text=True,
        timeout=20,
        check=True,
        creationflags=CREATE_NO_WINDOW,
    )

    return result.stdout.strip()


def install_engine(
    tag=None,
    progress=None,
    cancelled=lambda: False,
):
    endpoint = (
        f"{GITHUB_API}/tags/{tag}"
        if tag else f"{GITHUB_API}/latest"
    )

    response = requests.get(
        endpoint,
        timeout=(10, 30),
        headers={
            "Accept": "application/vnd.github+json"
        }
    )

    response.raise_for_status()
    release = response.json()

    version = release["tag_name"]

    if not re.fullmatch(
        r"\d{4}\.\d{2}\.\d{2}(?:\.\d+)?",
        version
    ):
        raise RuntimeError(
            "Buraxılış versiyası etibarsızdır."
        )

    if release.get("prerelease"):
        raise RuntimeError(
            "Sınaq buraxılışı qəbul edilmədi."
        )

    asset = next(
        (
            item
            for item in release["assets"]
            if item["name"] == "yt-dlp.exe"
        ),
        None,
    )

    if asset is None:
        raise RuntimeError(
            "Rəsmi Windows mühərriki tapılmadı."
        )

    base = (
        "https://github.com/yt-dlp/yt-dlp/"
        f"releases/download/{version}/"
    )

    expected = asset.get("digest") or ""

    if expected.startswith("sha256:"):
        expected = expected.removeprefix("sha256:")

    else:
        sums = requests.get(
            base + "SHA2-256SUMS",
            timeout=(10, 30)
        )

        sums.raise_for_status()

        expected = ""

        for line in sums.text.splitlines():
            fields = line.split()

            if (
                len(fields) == 2
                and fields[1].lstrip("*") == "yt-dlp.exe"
            ):
                expected = fields[0]
                break

    if not re.fullmatch(
        r"[a-fA-F0-9]{64}",
        expected
    ):
        raise RuntimeError(
            "SHA256 yoxlama məlumatı tapılmadı."
        )

    fd, temp_name = tempfile.mkstemp(
        suffix=".exe",
        dir=ENGINE_DIR
    )

    os.close(fd)

    from pathlib import Path

    candidate = Path(temp_name)

    try:
        digest = hashlib.sha256()
        received = 0

        with requests.get(
            base + "yt-dlp.exe",
            stream=True,
            timeout=(10, 30),
        ) as download:

            download.raise_for_status()

            total = int(
                download.headers.get(
                    "Content-Length", 0
                )
            )

            with candidate.open("wb") as output:
                for chunk in download.iter_content(
                    256 * 1024
                ):
                    if cancelled():
                        raise RuntimeError(
                            "Yeniləmə ləğv edildi."
                        )

                    if not chunk:
                        continue

                    received += len(chunk)

                    if received > 150 * 1024 * 1024:
                        raise RuntimeError(
                            "Mühərrik faylı çox böyükdür."
                        )

                    digest.update(chunk)
                    output.write(chunk)

                    if progress:
                        progress(
                            received,
                            total,
                            None,
                            None,
                            "Mühərrik endirilir"
                        )

        if digest.hexdigest() != expected.lower():
            raise RuntimeError(
                "SHA256 yoxlaması uğursuz oldu."
            )

        if engine_version(candidate) != version:
            raise RuntimeError(
                "Mühərrik versiyası təsdiqlənmədi."
            )

        if cancelled():
            raise RuntimeError("Yeniləmə ləğv edildi.")

        if LOCAL_ENGINE.exists():
            shutil.copy2(
                LOCAL_ENGINE,
                BACKUP_ENGINE
            )

        os.replace(candidate, LOCAL_ENGINE)

        return version

    finally:
        candidate.unlink(missing_ok=True)


def restore_engine():
    if not BACKUP_ENGINE.is_file():
        raise RuntimeError(
            "Əvvəlki mühərrik nüsxəsi yoxdur."
        )

    version = engine_version(BACKUP_ENGINE)

    os.replace(
        BACKUP_ENGINE,
        LOCAL_ENGINE
    )

    return version


if __name__ == "__main__":
    version = install_engine(
        DEFAULT_ENGINE_VERSION
    )

    print("yt-dlp quraşdırıldı:", version)
    