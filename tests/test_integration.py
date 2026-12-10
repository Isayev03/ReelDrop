import os

import pytest

from reeldrop.services.engine import analyze_media


@pytest.mark.skipif(
    not os.environ.get("REELDROP_TEST_URL"),
    reason="İcazəli Instagram test linki verilməyib"
)
def test_real_instagram_analysis():
    url = os.environ["REELDROP_TEST_URL"]

    result = analyze_media(
        url,
        lambda: False,
        preview=True
    )

    assert result["url"]
    assert result["id"]
    assert (
        result["has_video"]
        or result["has_photo"]
    )