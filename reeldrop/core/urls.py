import re
from urllib.parse import urlsplit

ALLOWED_HOSTS = {
    "instagram.com",
    "www.instagram.com",
    "m.instagram.com",
}

POST_PATTERN = re.compile(
    r"/(reel|reels|p|tv)/([A-Za-z0-9_-]{1,64})/?"
)


def normalize_instagram_url(value: str) -> str:
    value = value.strip()

    if not value or len(value) > 2048:
        raise ValueError("Link boşdur və ya çox uzundur.")

    if any(
        c.isspace() or ord(c) < 32 or ord(c) == 127
        for c in value
    ):
        raise ValueError("Linkdə etibarsız simvollar var.")

    try:
        parts = urlsplit(value)
    except ValueError as exc:
        raise ValueError("Linkin quruluşu yanlışdır.") from exc

    if (
        parts.scheme != "https"
        or parts.netloc.lower() not in ALLOWED_HOSTS
    ):
        raise ValueError(
            "Yalnız HTTPS Instagram linkləri qəbul edilir."
        )

    match = POST_PATTERN.fullmatch(parts.path)

    if not match:
        raise ValueError(
            "Reel, video və ya post linki daxil edin."
        )

    kind, shortcode = match.groups()

    if kind == "reels":
        kind = "reel"

    return (
        f"https://www.instagram.com/{kind}/{shortcode}/"
    )


def is_valid_instagram_url(value: str) -> bool:
    try:
        normalize_instagram_url(value)
        return True
    except ValueError:
        return False