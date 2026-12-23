"""Posting a release's torrent to nyaa.si, as publish_due does."""

import json
import os

import requests

UPLOAD_URL = "https://nyaa.si/api/upload"
CATEGORY = "1_2"  # anime, English-translated
INFORMATION = "https://oldcastle.moe"


def torrent_data(name: str, is_batch: bool) -> dict[str, str]:
    """The form nyaa.si's upload API takes next to the torrent."""
    return {
        "torrent_data": json.dumps(
            {
                "name": name,
                "category": CATEGORY,
                "information": INFORMATION,
                "description": "",
                "anonymous": False,
                "hidden": False,
                "complete": is_batch,
                "remake": False,
                "trusted": True,
            }
        )
    }


def post(name: str, torrent: bytes, is_batch: bool) -> str:
    """Post the torrent as the group's account; return its page on nyaa.si.

    The account comes from NYAA_SI_USER and NYAA_SI_PASS.
    """
    response = requests.post(
        UPLOAD_URL,
        auth=(os.environ["NYAA_SI_USER"], os.environ["NYAA_SI_PASS"]),
        data=torrent_data(name, is_batch),
        files={"torrent": (f"{name}.torrent", torrent)},
        timeout=120,
    )
    response.raise_for_status()
    result = response.json()
    if result.get("errors"):
        raise RuntimeError(f"nyaa.si: {result['errors']}")
    return result["url"]
