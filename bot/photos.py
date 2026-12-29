"""Opens a photo a customer sent, so Claude can read it (owner, 29 Dec 2026: a screenshot of an error must be understood at once).

Only from the addresses our messaging provider and Meta keep files at: a link somebody typed is never opened. The photo is held in memory
for one answer and is not saved. Voice notes and videos are not opened: they go to the team (engine.media_in)."""
import base64
import re
import urllib.error
import urllib.request

TRUSTED = re.compile(r"https://(?:manychatuserdomain(?:old|new)?\.com|(?:[\w-]+\.)+manychat\.com|lookaside\.fbsbx\.com|(?:[\w-]+\.)+fbcdn\.net|(?:[\w-]+\.)*cdninstagram\.com)/", re.I)
KINDS = (("photo", r"jpe?g|png|gif"), ("voice", r"og[ag]|opus|mp3|m4a|aac|amr|wav"), ("video", r"mp4|mov|3gp|webm"), ("sticker", r"webp"), ("file", r"pdf|docx?|xlsx?"))
MAX_BYTES, SECONDS = 4_000_000, 4  # the provider gives the whole answer ten seconds
MAGIC = ((b"\xff\xd8\xff", "image/jpeg"), (b"\x89PNG\r\n\x1a\n", "image/png"), (b"GIF8", "image/gif"))


def trusted(url):
    return bool(TRUSTED.match(url))


def kind(url):
    """photo, voice, video, sticker, file, or "" when the address does not say."""
    ext = re.search(r"\.(\w{3,4})$", re.split(r"[?#]", url)[0])
    return next((k for k, rx in KINDS if ext and re.fullmatch(rx, ext.group(1), re.I)), "")


class _SameHouse(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not trusted(newurl):
            raise urllib.error.URLError("redirected elsewhere")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url):
    with urllib.request.build_opener(_SameHouse).open(urllib.request.Request(url, headers={"User-Agent": "rounds-hadi"}), timeout=SECONDS) as res:
        return res.read(MAX_BYTES + 1)


def read(url, get=None):
    """-> (media type, base64) of a photo we may open, or None."""
    if not trusted(url) or kind(url) not in ("photo", ""):
        return None
    try:
        raw = (get or fetch)(url)
    except (OSError, ValueError) as e:
        print("photos: not opened,", type(e).__name__, flush=True)  # never the address
        return None
    media = next((m for magic, m in MAGIC if raw.startswith(magic)), None)
    return (media, base64.b64encode(raw).decode()) if media and len(raw) <= MAX_BYTES else None
