import re
from urllib.parse import urlparse, parse_qs


def is_valid_youtube_url(url: str) -> bool:
    """Valida se a URL é do YouTube (youtube.com ou youtu.be)."""
    try:
        parsed = urlparse(url.strip())
        host = parsed.netloc.lower().replace("www.", "")

        if host == "youtu.be":
            return bool(parsed.path.strip("/"))

        if host == "youtube.com":
            if parsed.path == "/watch":
                return bool(parse_qs(parsed.query).get("v"))
            if re.match(r"^/(shorts|embed|v)/[\w-]+", parsed.path):
                return True

        return False
    except Exception:
        return False


def sanitize_filename(name: str) -> str:
    """Remove caracteres inválidos para nomes de arquivo."""
    return re.sub(r'[\\/*?:"<>|]', "_", name).strip()
