"""What happens on WhatsApp, on the registration (owner, 26 Dec 2026: «اللي بيحصل ف الواتس يسمع ف الموقع»).

After each WhatsApp turn the registration learns three things and nothing else: they wrote to us, we wrote to them, and, when a
registered person says something in it changed, their own words. The registrations page shows them. It runs in the background and
never raises: a customer's answer does not wait for it or depend on it."""
import json
import os
import threading
import urllib.request


def send(row):
    url = os.environ.get("HADI_LEADS_URL", "")
    if not url:
        return False
    req = urllib.request.Request(url.rsplit("/", 1)[0] + "/rpc/wa_seen", data=json.dumps(row, ensure_ascii=False).encode(),
                                 method="POST", headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=5) as res:
            return res.status < 300
    except Exception as e:
        print("wa status: not saved,", type(e).__name__, flush=True)
        return False


def note(who=None, code=None, wrote=False, answered=False, said=None, sender=None):
    """who: SHA-256 of the 01xxxxxxxxx they registered with; code: this chat's own registration link. Neither = nobody to mark."""
    if not (who or code) or not (wrote or answered or said):
        return None
    row = {"p_who": who, "p_code": code, "p_in": bool(wrote), "p_out": bool(answered), "p_said": (str(said).strip()[:300] or None) if said else None}
    t = threading.Thread(target=sender or send, args=(row,), daemon=True)
    t.start()
    return t
