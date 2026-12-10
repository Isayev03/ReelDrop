import re
import shutil
from pathlib import Path


RESERVED = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}


def safe_filename(value: str) -> str:
    name = re.sub(
        r'[<>:"/\\|?*\x00-\x1f\x7f]',
        "_",
        str(value)
    )

    name = name.strip(" .")

    if not name:
        name = "ReelDrop"

    if name.split(".")[0].upper() in RESERVED:
        name = "_" + name

    return name[:100].rstrip(" .") or "ReelDrop"


def publish_file(
    source: Path,
    directory: Path,
    filename: str,
) -> Path:

    directory = directory.resolve()

    directory.mkdir(
        parents=True,
        exist_ok=True
    )

    stem = safe_filename(filename)
    suffix = source.suffix.lower()

    for index in range(10000):
        extra = f" ({index})" if index else ""

        destination = (
            directory / f"{stem}{extra}{suffix}"
        )

        try:
            output = destination.open("xb")
        except FileExistsError:
            continue

        try:
            with output:
                with source.open("rb") as original:
                    shutil.copyfileobj(
                        original,
                        output,
                        length=1024 * 1024
                    )

        except Exception:
            destination.unlink(missing_ok=True)
            raise

        return destination

    raise RuntimeError(
        "Unikal fayl adı yaradıla bilmədi."
    )


def human_size(value) -> str:
    try:
        size = float(value)
    except (ValueError, TypeError):
        return "Naməlum"

    if size < 0:
        return "Naməlum"

    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024 or unit == "TB":
            return f"{size:.2f} {unit}"

        size /= 1024

    return "Naməlum"


def format_time(value) -> str:
    try:
        seconds = max(0, int(value))
    except (ValueError, TypeError, OverflowError):
        return "Naməlum"

    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)

    if hours:
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

    return f"{minutes:02d}:{seconds:02d}"


def available_qualities(info: dict) -> list:
    resolutions = set()

    for item in info.get("formats") or []:
        width = item.get("width")
        height = item.get("height")

        if item.get("vcodec") == "none":
            continue

        if (
            isinstance(width, int)
            and isinstance(height, int)
            and width > 0
            and height > 0
        ):
            resolutions.add((width, height))

    return sorted(
        resolutions,
        key=lambda pair: pair[0] * pair[1],
        reverse=True,
    )


def format_selector(quality) -> str:
    if not quality:
        return "bv*+ba/b"

    width, height = quality

    if (
        not isinstance(width, int)
        or not isinstance(height, int)
        or not 1 <= width <= 16384
        or not 1 <= height <= 16384
    ):
        raise ValueError("Keyfiyyət seçimi etibarsızdır.")

    condition = f"[width={width}][height={height}]"

    return (
        f"bv*{condition}+ba/b{condition}"
        f"/bv{condition}"
    )