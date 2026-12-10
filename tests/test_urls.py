import pytest

from reeldrop.core.urls import (
    normalize_instagram_url,
)


@pytest.mark.parametrize(
    "original, expected",
    [
        (
            "https://instagram.com/reel/Ab_12",
            "https://www.instagram.com/reel/Ab_12/",
        ),
        (
            "https://www.instagram.com/p/XYZ/?igsh=test#x",
            "https://www.instagram.com/p/XYZ/",
        ),
        (
            " https://m.instagram.com/reels/Ab-12/ ",
            "https://www.instagram.com/reel/Ab-12/",
        ),
        (
            "https://www.instagram.com/tv/abc/",
            "https://www.instagram.com/tv/abc/",
        ),
    ],
)
def test_valid_instagram_urls(original, expected):
    assert normalize_instagram_url(original) == expected


@pytest.mark.parametrize(
    "url",
    [
        "",
        "http://instagram.com/reel/abc/",
        "https://instagram.com.evil.test/p/abc/",
        "https://evil.test/?url=https://instagram.com/p/abc/",
        "https://instagram.com@evil.test/p/abc/",
        "https://evil.test@instagram.com/p/abc/",
        "https://instagram.com:443/p/abc/",
        "https://instagram.com/username/",
        "https://instagram.com/p/../",
        "https://instagram.com/p/a%2Fb/",
        "https://instagram.com/p/a b/",
        "https://instagram.com/p/abc/extra",
        "https://instagram.com/p/a\nb/",
        "https://instagram.com\\evil.test/p/abc/",
    ],
)
def test_invalid_instagram_urls(url):
    with pytest.raises(ValueError):
        normalize_instagram_url(url)