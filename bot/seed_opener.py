"""Tell Hadi that someone has already been greeted by hand, so he carries on instead of introducing himself again.

Usage (inside the container): python /bot/seed_opener.py wa <contact id> [<contact id> ...]
Never overwrites an existing conversation.
"""
import sys

import brain
import memory

OPENER = ("أهلاً بيك 👋 أنا هادي من راوندز. راوندز بيوصّلك بناس رايحين نفس سكتك في نفس ميعادك، فتتشاركوا المشوار.\n"
          + brain.ASK["role"])


def seed(channel, sender):
    if memory._conv_file(channel, sender).exists():
        return False
    st = brain.new_state()
    st["greeted"], st["asked"] = True, "role"
    memory.save(channel, sender, {"state": st, "history": [("h", OPENER)]})
    return True


if __name__ == "__main__":
    for s in sys.argv[2:]:
        print(s, "seeded" if seed(sys.argv[1], s) else "already has a conversation")
