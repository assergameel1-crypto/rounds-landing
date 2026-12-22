"""One real chat registration, end to end, against the live leads API. Run by hand inside the hadi container.

It writes ONE clearly-marked test row (name «تجربة هادي», phone 01000000009) and prints what Hadi said and the save result.
Delete the row afterwards: delete from api.leads where phone='01000000009';
"""
import brain, engine

st = brain.new_state()
results = []


def register(payload):
    out = engine.register(payload)
    results.append((out, payload["source"], payload["from_place"], payload["to_place"], payload["depart_time"]))
    return out


for t in ["السلام عليكم", "بدور على مشوار", "من حلوان للمعادي", "الساعة 9", "اكمل معاك هنا", "تجربة هادي", "1/1/1990", "ذكر", "01000000009", "موافق"]:
    r, st = brain.handle(t, st, channel="wa", register=register)
    print("U:", t.encode("unicode_escape").decode()[:40], "| replies:", len(r), "| stage:", (st.get("reg") or {}).get("stage"))
print("SAVE:", results, "| form_sent:", st["form_sent"])
