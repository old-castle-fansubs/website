import re


def get_anidb_link_id(link: str) -> int | None:
    match = re.search(r"(\d+)", link)
    return int(match.group(1)) if match else None
