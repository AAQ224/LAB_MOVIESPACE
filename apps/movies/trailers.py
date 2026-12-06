import re
from urllib.parse import parse_qs, urlsplit

from django.core.exceptions import ValidationError


YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com"}
EMBED_HOSTS = {"youtube-nocookie.com", "www.youtube-nocookie.com"}
VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")


def youtube_video_id(url):
    if not url or any(character.isspace() for character in url):
        return None

    try:
        parsed = urlsplit(url)
        host = parsed.netloc.lower()
        path = parsed.path.split("/")
        if parsed.scheme not in {"http", "https"}:
            return None

        if host == "youtu.be" and len(path) == 2:
            candidate = path[1]
        elif host in YOUTUBE_HOSTS and parsed.path == "/watch":
            values = parse_qs(parsed.query, keep_blank_values=True).get("v", [])
            candidate = values[0] if len(values) == 1 else ""
        elif host in YOUTUBE_HOSTS | EMBED_HOSTS and len(path) == 3 and path[1] == "embed":
            candidate = path[2]
        else:
            return None
    except ValueError:
        return None

    return candidate if VIDEO_ID.fullmatch(candidate) else None


def validate_youtube_url(url):
    if not youtube_video_id(url):
        raise ValidationError("Enter a YouTube watch, share, or embed URL for one video.")

