"""Hadi over HTTP (container rounds-landing-hadi). The messaging provider calls this for each customer
message and sends back whatever text it returns.

    POST /reply   header X-Hadi-Token: <secret>   body {"channel": "wa", "sender": "<contact id>", "text": "..."}
    ->  {"text": "<replies joined by a blank line, or empty>", "replies": [...], "handoff": false}

Optional "lead": {"phone": "<the provider's phone field>", "wa": "<the WhatsApp number they write from>"} lets Hadi recognise a registered person we wrote to
first (the leads campaign); see engine.campaign_replies. An unknown or empty number changes nothing.
The provider's request body must encode "text" and "name" itself (Manychat: click the variable, «Encode to JSON», and no
quotes around it). With plain quotes, a message holding a line break or a quote made the body invalid, Manychat refused to
send it at all, and the person got silence (24 Dec: a campaign answer with the two times on two lines).
Optional "name": the contact's first name as the provider knows it; used only as a hint for masculine or
feminine wording (brain.name_gender), never stored and never sent to the model.

Standard library only. The secret comes from the environment (HADI_TOKEN, set in hadi.env on the server,
never in git). Without a secret the server refuses every request.

Test mode: while HADI_ALLOW_SENDERS lists contact ids, only those contacts get replies; everyone else
gets an empty reply (the provider sends nothing). Empty list = everyone.
HADI_OPEN_CHANNELS (e.g. "fb,ig") lists channels open to everyone even while the list is in use.
Handoffs are appended to handoffs.jsonl in the data folder until the alert channel is wired.
"""
import hashlib
import hmac
import json
import os
import re
import sys
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock, Thread

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alerts  # noqa: E402
import brain  # noqa: E402
import engine  # noqa: E402
import memory  # noqa: E402
import nudge  # noqa: E402
import photos  # noqa: E402
import times  # noqa: E402
import wa_status  # noqa: E402

TOKEN = os.environ.get("HADI_TOKEN", "")
ALLOW = {s.strip() for s in os.environ.get("HADI_ALLOW_SENDERS", "").split(",") if s.strip()}
PAIR = os.environ.get("HADI_PAIR_CODE", "").strip().lower()  # a tester sends this once to be let in
ALERT_SEEN = "تم الاستلام"  # the button under an alert to the team. The template must say the same
PAIRED = "تمام ✅ هادي اتفتح ليك هنا. ابعت «السلام عليكم» وجرّب."
OPEN = {s.strip() for s in os.environ.get("HADI_OPEN_CHANNELS", "").split(",") if s.strip()}
CHANNELS = {"wa", "fb", "ig", "tt"}
PORT = int(os.environ.get("HADI_PORT", "8080"))
MAX_BODY = 8000
_locks, _locks_guard = {}, Lock()
_last_text = {}  # chat -> hash of the last text answered (memory only)
ECHO_SECONDS = 120
AD_AGAIN = 3600  # seconds: an ad's ready text again after this is a new press on the ad, not the app's echo
HAND_SECONDS = 90
PLACEHOLDER = re.compile(r"\{\{[^{}]*\}\}")
# A sticker, photo or voice note reaches us as one bare file link and nothing else. Hadi cannot open
# it, and the model once read a thumbs-up sticker as a question it could not answer and called the
# team (22 Dec). Stickers and emoji-only messages need no answer; for anything else Claude is told what
# happened (engine.WORDLESS) and answers in his own words (owner, 26 Dec: no ready-made replies).
ATTACHMENT = re.compile(r"https?://\S+")
POST_LINK = re.compile(r"^https?://(?:[\w-]+\.)*(?:facebook\.com|fb\.watch|fb\.me|instagram\.com|tiktok\.com|youtube\.com|youtu\.be|threads\.(?:net|com)|x\.com)/", re.I)
MEDIA_SECONDS = 600
PHOTOS_TOGETHER = 30  # photos sent within these seconds get one answer
_last_media = {}  # chat -> when a message without words was last answered (memory only)
LOST_WAIT = 6  # seconds
OURS_SECONDS = 20  # an empty event this soon after a hello belongs to the same message, not to an answer


def allow_file():
    memory.DATA.mkdir(parents=True, exist_ok=True)
    return Path(memory.DATA) / "testers.txt"


def load_testers():
    try:
        ALLOW.update(x.strip() for x in allow_file().read_text(encoding="utf-8").split() if x.strip())
    except OSError:
        pass


def chat_lock(key):
    """One message at a time per chat, so two quick messages cannot overwrite each other's saved state."""
    with _locks_guard:
        if len(_locks) > 5000:
            _locks.clear()
        return _locks.setdefault(key, Lock())


TOGETHER = 2.5  # seconds without another call for the same person before we speak
SHOWN = 6  # seconds the provider needs to send a text and empty the field it sits in
_calls, _given = {}, {}  # chat -> number of the latest call; chat -> when it was last given a text (memory only)


def last_of_the_burst(key):
    """The provider starts one wait per message, and every wait that ends at night comes back at 9:00 together. All of a
    person's calls share one text field over there, so on 26 Dec one text answered to the first call was sent by all nine.
    Only the last call of a burst may speak: the earlier ones are let go, empty-handed, as soon as a newer one arrives."""
    with _locks_guard:
        if len(_calls) > 5000:
            _calls.clear()
        mine = _calls[key] = _calls.get(key, 0) + 1
    end = time.time() + TOGETHER
    while _calls.get(key) == mine and time.time() < end:
        time.sleep(0.05)
    return _calls.get(key) == mine


def lost(channel, sender, body):
    """An event with no text in a WhatsApp chat where nothing was ever said. -> the hello to send, or None for silence.

    The text usually follows within seconds (the app's own greeting fires first), so we wait a little before speaking;
    the provider gives up after 10 seconds. When we wrote first to someone who has not written to us, WhatsApp itself
    refuses the free message, so this hello reaches only people who did write."""
    if channel != "wa" or (ALLOW and channel not in OPEN and sender not in ALLOW) or memory.switched_off():
        return None
    key, now, phone = "lost:" + sender, time.time(), engine.own_phone(body.get("lead"))
    again = engine.hello_to_ours(channel, sender, phone)  # the hello before this one answered our own message, so they never got it
    if not again and not engine.is_new(channel, sender):
        return None
    if now - _last_media.get(key, 0) < (OURS_SECONDS if again else MEDIA_SECONDS):  # one wait per chat, not one per event
        return None
    _last_media[key] = now
    found = engine.is_registered(None, phone) if phone else None
    time.sleep(max(0, LOST_WAIT - (time.time() - now)))
    with chat_lock(channel + ":" + sender):
        text = engine.lost_message(channel, sender, name=str(body.get("name") or "")[:60], found=found, phone=phone)
    if not text:
        return None
    print("hadi: a first message arrived empty, answered", flush=True)
    return {"text": text, "replies": [text], "handoff": False, "menu": "0", "followup": "0"}


def wordless(channel, sender, body, kind, llm_factory=None, only_new=False, **photo):
    """A post, photo or voice note with no words -> the answer Claude writes, in the shape of /reply."""
    phone = engine.own_phone(body.get("lead"))
    found = engine.is_registered(None, phone) if phone else None
    with chat_lock(channel + ":" + sender):
        out = engine.wordless(channel, sender, kind, llm_factory=llm_factory, name=str(body.get("name") or "")[:60], found=found, only_new=only_new, lead=body.get("lead"), **photo)
    return {"text": "\n\n".join(out["replies"]), "replies": out["replies"], "handoff": False, "menu": "1" if out["menu"] else "0", "followup": "0"}


def handle(body, llm_factory=None):
    """The whole request as a function, so the tests can call it without a socket."""
    channel, sender, text = str(body.get("channel", "")), str(body.get("sender", "")).strip(), body.get("text")
    if text is None or isinstance(text, (int, float)):  # the provider encodes the text itself now: nothing typed can come as null
        text = "" if text is None else str(text)
    if channel not in CHANNELS or not sender or len(sender) > 80 or not isinstance(text, str):
        return 400, {"error": "bad request"}
    text = text.strip()
    silent = {"text": "", "replies": [], "handoff": False, "menu": "0", "followup": "0"}
    if body.get("event") == "new_contact":
        # Instagram: a post shared with us and no words opens a chat but starts no automation at the provider, so the
        # provider's «New contact» rule calls us a minute later. Whoever did write has been answered by then: silence.
        if channel == "wa" or (ALLOW and channel not in OPEN and sender not in ALLOW):
            return 200, silent
        return 200, wordless(channel, sender, body, engine.SHARED, llm_factory, only_new=True)
    if not text or PLACEHOLDER.fullmatch(text):  # no customer text: a message we sent ourselves, or a first message whose text was lost
        return 200, lost(channel, sender, body) or silent
    if PAIR and len(PAIR) >= 8 and text.lower() == PAIR:
        # The pairing code lets a tester in, and sent again it starts that tester's chat from zero
        # (so the first-greeting buttons can be tried more than once). Only that one chat is cleared.
        if ALLOW and sender not in ALLOW:
            ALLOW.add(sender)
            with allow_file().open("a", encoding="utf-8") as f:
                f.write(sender + "\n")
        with chat_lock(channel + ":" + sender):
            memory._conv_file(channel, sender).unlink(missing_ok=True)
            _last_text.pop(channel + ":" + sender, None)
        return 200, {"text": PAIRED, "replies": [PAIRED], "handoff": False, "menu": "0", "followup": "0"}
    if ALLOW and channel not in OPEN and sender not in ALLOW:
        return 200, silent
    if not re.search(r"[\w?؟]", text):  # emoji only
        return 200, silent
    if channel == "wa" and brain.fold(text) == brain.fold(ALERT_SEEN) and alerts.is_team(sender):
        return 200, silent  # the button under an alert: one of us, not a customer
    if ATTACHMENT.fullmatch(text):
        key, now = channel + ":" + sender, time.time()
        if photos.kind(text) == "sticker":
            return 200, silent
        photo, just = None, now - _last_media.get(key, 0)
        if not POST_LINK.match(text):  # every file is read or sent to the team, also when Hadi stays quiet
            with chat_lock(key):
                kept = engine.keep_media(channel, sender, text)
            if kept == "again":
                return 200, silent
            photo = photos.read(text) if kept == "new" else None
            if kept == "new" and not photo:
                with chat_lock(key):
                    engine.media_in(channel, sender, text, body.get("lead"), str(body.get("name") or "")[:60])
        if photo:  # a photo he can read is a message like any other; only several sent together get one answer
            _last_media[key] = now
            return 200, wordless(channel, sender, body, engine.PHOTO, llm_factory, look=photo, url=text, hush=just < PHOTOS_TOGETHER)
        if just < MEDIA_SECONDS:
            return 200, silent
        if len(_last_media) > 5000:
            _last_media.clear()
        _last_media[key] = now
        return 200, wordless(channel, sender, body, engine.SHARED if POST_LINK.match(text) else engine.FILE, llm_factory)
    with chat_lock(channel + ":" + sender):
        # A message the team sends from the WhatsApp app also fires the automation, carrying the customer's
        # previous text again. Long texts are not repeated word for word by accident; short answers can be.
        # The app's own automatic greeting does the same within seconds, so a short text repeated inside
        # ECHO_SECONDS is treated as that echo too (22 Dec: «مساء الخير» was answered twice).
        key, digest, now = channel + ":" + sender, hashlib.sha256(text.encode()).hexdigest(), time.time()
        since = now - memory.hand_sent_at(channel, sender, engine.own_phone(body.get("lead"))) if channel == "wa" else HAND_SECONDS
        if since < HAND_SECONDS and engine.same_as_last(channel, sender, text, since):
            return 200, silent  # we wrote to them from the app a moment ago: this is their old message again, however short
        # A batch is written down before it is sent, so the seconds are unknown: the first repeat of their last word is the echo.
        # 29 Dec 2026: an ad pressed three days earlier came back this way and was answered under our own message.
        owed = memory.owed_echo(channel, sender, engine.own_phone(body.get("lead")), now=now) if channel == "wa" else 0
        if owed and engine.same_as_last(channel, sender, text, 0):
            memory.spend_echo(channel, sender, owed)
            _last_text[key] = (digest, now)
            return 200, silent
        last = _last_text.get(key)
        if not last and len(text) >= 12 and engine.last_said(channel, sender) == text[:500]:
            last = (digest, 0)  # after a restart the memory above is empty: the saved chat says what was answered last
        pressed = brain.fold(text) in brain.AD_BUTTONS and now - memory.load(channel, sender)["updated"] > AD_AGAIN  # 28 Dec: pressed the ad on three days, answered once
        if last and last[0] == digest and not pressed and (len(text) >= 12 or now - last[1] < ECHO_SECONDS):
            return 200, silent
        if len(_last_text) > 5000:
            _last_text.clear()
        _last_text[key] = (digest, now)
        out = engine.reply(channel, sender, text[:2000], llm_factory=llm_factory, lead=body.get("lead"), name=str(body.get("name") or "")[:60])
    st, wa = out["state"], channel == "wa"
    wa_status.note(st.get("who") or memory.who(engine.own_phone(body.get("lead")) if wa else None), st.get("code"), wrote=wa, answered=wa and bool(out["replies"]), said=out.get("said") or None)
    handoff = False
    for ev in out["events"]:
        if ev.get("type") == "handoff":
            handoff = True
            log_handoff(ev)
    # "menu" is "1" or "0", never empty: Manychat does not overwrite a field with an empty value, so an
    # empty "no" left the last "1" in place and the buttons came back under the next reply (22 Dec).
    return 200, {"text": "\n\n".join(out["replies"]), "replies": out["replies"], "handoff": handoff,
                 "menu": "1" if out.get("menu") else "0", "followup": "1" if out.get("followup") else "0"}


def handle_followup(body):
    """Ten minutes after Hadi sent the form link: one reminder if no registration came from it.

        POST /followup   body {"channel": "wa|fb|ig", "sender": "<contact id>", "lead": {"phone": "...", "wa": "..."}}
        ->  {"send": "1|0", "text": "...", "menu": "0", "followup": "0"}"""
    channel, sender = str(body.get("channel", "")), str(body.get("sender", "")).strip()
    if channel not in CHANNELS or not sender or len(sender) > 80:
        return 400, {"error": "bad request"}
    if ALLOW and channel not in OPEN and sender not in ALLOW:
        return 200, {"send": "0", "text": "", "menu": "0", "followup": "0"}
    key = channel + ":" + sender
    if not last_of_the_burst(key):
        return 200, {"send": "0", "text": "", "menu": "0", "followup": "0"}
    with chat_lock(key):
        # "round": "nudge" = twelve hours after their last message, someone who did not finish signing up
        text = (engine.nudge if body.get("round") == "nudge" else engine.followup)(channel, sender, lead=body.get("lead"))
        if text:
            if len(_given) > 5000:
                _given.clear()
            _given[key] = time.time()
    if not text:  # a late call must not find the text of the one before it still in the field
        time.sleep(max(0, min(SHOWN, _given.get(key, 0) + SHOWN - time.time())))
    if text and channel == "wa":
        wa_status.note(memory.who(engine.own_phone(body.get("lead"))), None, answered=True)
    # same shape as /reply, so the provider can hand the text to the same sending steps; "followup": "0" ends the round
    return 200, {"send": "1" if text else "0", "text": text, "menu": "0", "followup": "0"}


def handle_sent(body):
    """The team is about to send one text by hand from the WhatsApp app (called from the registrations page, team cookie).

        POST /sent   header X-Rounds: 1   body {"phones": ["01...", ...], "text": "...", "sent": false}   ->  {"saved": 50}

    "sent": true = the batch has gone out already: Hadi learns what we wrote, and no echo is waited for."""
    phones, text = body.get("phones"), body.get("text")
    if not isinstance(phones, list) or not 0 < len(phones) <= 100 or not isinstance(text, str) or not text.strip():
        return 400, {"error": "bad request"}
    return 200, {"saved": memory.log_outreach(phones, text.strip(), echo=body.get("sent") is not True)}


_seen_comments = {}  # comment key -> when (memory only): the provider can deliver one comment twice


def handle_comment(body, llm_factory=None):
    """A public comment on a Rounds post. -> what the provider should do: answer in public, like, or nothing.

        POST /comment   body {"channel": "fb" | "ig", "sender": "<contact id>", "text": "<the comment>"}
        ->  {"action": "reply|like|none", "reply": "1|0", "like": "1|0", "text": "...", "dm": "1|0", "dm_text": "..."}

    A reply is also liked. Flags are "1"/"0", never empty (Manychat keeps the old value for an empty one)."""
    channel, sender, text = str(body.get("channel", "")), str(body.get("sender", "")).strip(), body.get("text")
    if channel not in ("fb", "ig") or not sender or len(sender) > 80 or not isinstance(text, str):
        return 400, {"error": "bad request"}
    text = text.strip()[:1000]
    quiet = {"action": "none", "reply": "0", "like": "0", "text": "", "dm": "0", "dm_text": ""}
    if not text or PLACEHOLDER.fullmatch(text) or (ALLOW and channel not in OPEN and sender not in ALLOW):
        return 200, quiet
    key, now = hashlib.sha256(f"{channel}:{sender}:{text}".encode()).hexdigest(), time.time()
    with chat_lock("c:" + channel + ":" + sender):
        if now - _seen_comments.get(key, 0) < 3600:
            return 200, quiet
        if len(_seen_comments) > 5000:
            _seen_comments.clear()
        _seen_comments[key] = now
        out = engine.comment(channel, sender, text, llm_factory=llm_factory)
    for ev in out["events"]:
        if ev.get("type") == "handoff":
            log_handoff(ev)
    action = out["action"] if out["action"] in ("reply", "like") else "none"
    memory.DATA.mkdir(parents=True, exist_ok=True)
    with (Path(memory.DATA) / "comments.jsonl").open("a", encoding="utf-8") as f:  # for the QA review: no name, no id
        f.write(json.dumps({"at": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()), "channel": channel, "comment": text[:300],
                            "action": out["action"], "reply": out["text"]}, ensure_ascii=False) + "\n")
    return 200, {"action": action, "reply": "1" if action == "reply" else "0", "like": "1" if action in ("reply", "like") else "0",
                 "text": out["text"], "dm": "1" if out["dm"] else "0", "dm_text": out["dm_text"],
                 "handoff": any(ev.get("type") == "handoff" for ev in out["events"])}


def log_handoff(ev):
    row = {"at": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()), "channel": ev.get("channel"),
           "reason": ev.get("reason"), "summary": ev.get("summary")}
    memory.DATA.mkdir(parents=True, exist_ok=True)
    with (Path(memory.DATA) / "handoffs.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


class Handler(BaseHTTPRequestHandler):
    server_version = "hadi"

    def log_message(self, *a):  # no request logging: bodies carry customer messages
        pass

    def send(self, code, obj):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        self.send(200, {"ok": True}) if self.path == "/health" else self.send(404, {"error": "not found"})

    def do_POST(self):
        if self.path not in ("/reply", "/comment", "/followup", "/sent"):
            return self.send(404, {"error": "not found"})
        given = self.headers.get("X-Hadi-Token", "")
        if self.path == "/sent":  # web/default.conf lets only the team's cookie reach it; the header stops a foreign page from posting
            if self.headers.get("X-Rounds") != "1":
                return self.send(403, {"error": "forbidden"})
        elif not TOKEN or not hmac.compare_digest(given.encode(), TOKEN.encode()):
            return self.send(401, {"error": "unauthorized"})
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if n <= 0 or n > MAX_BODY:
                return self.send(400, {"error": "bad request"})
            # strict=False: a message written on several lines may arrive with its line breaks as they are
            body = json.loads(self.rfile.read(n).decode("utf-8"), strict=False)
            if not isinstance(body, dict):
                return self.send(400, {"error": "bad request"})
            code, obj = {"/comment": handle_comment, "/followup": handle_followup, "/sent": handle_sent}.get(self.path, handle)(body)
        except (ValueError, UnicodeDecodeError):
            return self.send(400, {"error": "bad request"})
        except Exception:  # never leak details; the provider just sends nothing
            print("hadi error:", traceback.format_exc().splitlines()[-1], flush=True)
            return self.send(200, {"text": "", "replies": [], "handoff": False, "menu": "0", "followup": "0", "send": "0"})
        self.send(code, obj)


if __name__ == "__main__":
    if not TOKEN:
        print("HADI_TOKEN is not set: every request will be refused", flush=True)
    if ALLOW:
        load_testers()
    print(f"hadi listening on {PORT}; test mode: {'on' if ALLOW else 'off'}", flush=True)
    Thread(target=nudge.forever, daemon=True).start()  # the texts for people who did not finish, written before they are asked for
    Thread(target=alerts.forever, daemon=True).start()  # what the team should know, on WhatsApp
    Thread(target=times.forever, daemon=True).start()  # what people say about their times goes into their registration
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
