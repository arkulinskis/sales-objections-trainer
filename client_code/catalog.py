"""The objection catalogue on the page side: loaded once (cached in the browser by version), filtered in JavaScript
(theme/assets/sot-audio.js, window.SOT) because the browser's Python is too slow for 1,000 items per keystroke.

    catalog.ensure()                 loads it (one quiet server call, or none when the cached version is current)
    catalog.tax()                    labels: categories, deals, mediums, personas, stages, techniques
    catalog.item(oid)                one teaser dict, or None
    catalog.query(filters, offset, limit) -> {count, items, facets, free}
    catalog.ids(filters)             every matching id, in order
    catalog.label(kind, code)        a label for a code ("medium", "phone" -> "Phone call")
    catalog.pack(refresh=False)      the server's pack_status() (cached): has_pack, gate_on, price, free_ids ...
    catalog.queue / set_queue(ids, title)   the run being practised (Drill shows "3 of 10" and Next)
"""
import json

import anvil.server
from anvil.js import window

_c: dict = {"loaded": False, "tax": {}, "pack": None, "queue": [], "queue_title": ""}
LEVELS = {1: "Common", 2: "Tricky", 3: "Hard"}
MEDIUM_ICONS = {"phone": "phone", "video": "video", "inperson": "users", "email": "mail", "rfp": "doc", "chat": "chat"}


def ensure():
    if _c["loaded"]:
        return
    have = window.localStorage.getItem("sot.catalog.v")
    r = anvil.server.call_s("get_catalog", have)
    text = window.SOT.cached(r["version"]) if r.get("same") else ""
    if not text:
        if r.get("same"):
            r = anvil.server.call_s("get_catalog", None)
        text = r["json"]
    window.SOT.setCatalog(text)
    _c["tax"] = json.loads(window.SOT.taxJson())
    _c["loaded"] = True


def num(n):
    """1000 -> '1,000'."""
    s = str(int(n))
    out = ""
    while len(s) > 3:
        out = "," + s[-3:] + out
        s = s[:-3]
    return s + out


def tax():
    ensure()
    return _c["tax"]


def label(kind, code):
    t = tax()
    if kind == "level":
        return LEVELS.get(int(code or 1), "")
    key = {"cat": "categories", "deal": "deals", "medium": "mediums", "persona": "personas", "stage": "stages",
           "tech": "techniques"}[kind]
    return t.get(key, {}).get(code, code or "")


def item(oid):
    ensure()
    text = window.SOT.item(oid)
    return json.loads(text) if text else None


def query(filters, offset=0, limit=24):
    ensure()
    return json.loads(window.SOT.query(json.dumps(filters), offset, limit))


def ids(filters):
    ensure()
    return json.loads(window.SOT.ids(json.dumps(filters)))


def pack(refresh=False):
    if refresh or _c["pack"] is None:
        _c["pack"] = anvil.server.call_s("pack_status")
    return _c["pack"]


def can_hear(teaser_item):
    p = pack()
    return bool(teaser_item and (teaser_item.get("free") or p.get("has_pack")))


def set_queue(id_list, title=""):
    _c["queue"] = list(id_list)
    _c["queue_title"] = title


def queue():
    return _c["queue"]


def queue_title():
    return _c["queue_title"]


def chips(o):
    """The short facts shown on a card: medium, deal, persona, level."""
    return {"medium": label("medium", o["medium"]), "deal": label("deal", o["deal"]),
            "persona": label("persona", o["persona"]), "level": LEVELS.get(o["level"], ""),
            "cat": label("cat", o["cat"]), "stage": label("stage", o["stage"])}
