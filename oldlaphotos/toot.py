"""Post one random photograph from the Los Angeles Public Library to Mastodon."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import click
import pandas as pd
import requests
from mastodon import Mastodon
from rich import print

THIS_DIR = Path(__file__).parent.absolute()
MASTODON_URL = "https://mastodon.palewi.re"
IMAGE_BASE_URL = "https://lapl-photo-collection-bot.s3.us-west-2.amazonaws.com/media/"


def load_photos(csv_path: Path | None = None) -> pd.DataFrame:
    """Read the photo catalog.

    Args:
        csv_path: The catalog to read. Defaults to the `photos.csv` next to this file.

    Returns:
        The catalog, sorted by id.

    Examples:
        >>> load_photos().empty  # doctest: +SKIP
        False
    """
    return pd.read_csv(csv_path or THIS_DIR / "photos.csv").sort_values("id")


def build_status(photo: dict[str, Any]) -> str:
    """Write the text of the post for one photo.

    Args:
        photo: One row of the catalog, as a dictionary.

    Returns:
        The photo's title followed by its link.

    Examples:
        >>> build_status({"title": "Stagg", "link": "http://example.com/1"})
        'Stagg http://example.com/1'
    """
    return f"{photo['title']} {photo['link']}"


def pick_alt_text(photo: dict[str, Any]) -> str | None:
    """Choose the image description for one photo.

    Args:
        photo: One row of the catalog, as a dictionary.

    Returns:
        The description, or the title when there is no description, or None
        when both are empty.

    Examples:
        >>> pick_alt_text({"description": "A street", "title": "Main"})
        'A street'
        >>> pick_alt_text({"description": None, "title": "Main"})
        'Main'
        >>> pick_alt_text({"description": float("nan"), "title": float("nan")}) is None
        True
    """
    alt_text = photo["description"] or photo["title"]
    if not alt_text or pd.isna(alt_text):
        return None
    return str(alt_text)


def download_url(url: str, output_path: Path, timeout: int = 180) -> None:
    """Download the provided URL to the provided path.

    Args:
        url: The address to download.
        output_path: Where to save the file.
        timeout: Seconds to wait for the server.

    Examples:
        >>> download_url("https://example.com/a.jpg", Path("a.jpg"))  # doctest: +SKIP
    """
    with requests.get(url, stream=True, timeout=timeout) as r:
        r.raise_for_status()
        with output_path.open("wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)


@click.command()
def cli() -> None:
    """Post a random photo to Mastodon."""
    # Get all photos
    df = load_photos()
    print(f"Reading in {len(df)} photos")

    # Pull one randomly
    random_img = df.sample().iloc[0].to_dict()

    # Connect to Mastodon
    api = Mastodon(
        client_id=os.getenv("MASTODON_CLIENT_KEY"),
        client_secret=os.getenv("MASTODON_CLIENT_SECRET"),
        access_token=os.getenv("MASTODON_ACCESS_TOKEN"),
        api_base_url=MASTODON_URL,
    )

    # Download the image
    image_url = f"{IMAGE_BASE_URL}{random_img['image']}"
    image_path = Path(f"./{random_img['image']}")
    download_url(image_url, image_path)

    # Upload the image
    print(f"Uploading {image_path}")
    alt_text = pick_alt_text(random_img)
    if alt_text is None:
        media_obj = api.media_post(image_path)
    else:
        media_obj = api.media_post(image_path, description=alt_text)
    image_path.unlink()

    # Post
    status = build_status(random_img)
    print(f"Tooting {status}")
    api.status_post(status, media_ids=media_obj["id"])


if __name__ == "__main__":
    cli()
