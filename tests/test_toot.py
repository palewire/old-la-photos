"""Tests for the toot module. Nothing here talks to Mastodon or the network."""

from pathlib import Path

import pytest
from click.testing import CliRunner

from oldlaphotos import toot

PHOTO = {
    "title": "Stagg",
    "link": "http://example.com/1",
    "description": None,
    "image": "1.jpg",
}


@pytest.mark.unit
def test_catalog_loads():
    df = toot.load_photos()
    assert len(df) > 0
    assert {"id", "title", "link", "image", "description"} <= set(df.columns)


@pytest.mark.unit
def test_build_status():
    assert toot.build_status(PHOTO) == "Stagg http://example.com/1"


@pytest.mark.unit
@pytest.mark.parametrize(
    ("description", "title", "expected"),
    [
        ("A street", "Main", "A street"),
        (None, "Main", "Main"),
        ("", "Main", "Main"),
        (float("nan"), float("nan"), None),
        (None, "", None),
    ],
)
def test_pick_alt_text(description, title, expected):
    assert toot.pick_alt_text({"description": description, "title": title}) == expected


@pytest.mark.component
def test_cli_posts_once_with_fakes(monkeypatch, tmp_path):
    """Run the command with a fake Mastodon and a fake download."""
    posts = []

    class FakeMastodon:
        def __init__(self, **kwargs):
            posts.append(("init", kwargs["api_base_url"]))

        def media_post(self, path, description=None):
            posts.append(("media", Path(path).name, description))
            return {"id": 7}

        def status_post(self, status, media_ids=None):
            posts.append(("status", status, media_ids))

    def fake_download(url, output_path, timeout=180):
        output_path.write_bytes(b"x")

    monkeypatch.setattr(toot, "Mastodon", FakeMastodon)
    monkeypatch.setattr(toot, "download_url", fake_download)
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(toot.cli)
    assert result.exit_code == 0, result.output
    assert [p[0] for p in posts] == ["init", "media", "status"]
    assert posts[2][2] == 7
