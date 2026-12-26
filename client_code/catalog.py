"""The objection catalogue on the page side: loaded once (cached in the browser by version), filtered in JavaScript
(theme/assets/sot-audio.js, window.SOT) because the browser's Python is too slow for 1,000 items per keystroke.

    catalog.ensure()                 loads it (one quiet server call, or none when the cached version is current)
    catalog.tax()                    labels: categories, deals, mediums, personas, stages, techniques
    catalog.item(oid)                one teaser dict, or None
    catalog.query(filters, offset, limit) -> {count, items, facets, free}
    catalog.ids(filters)             every matching id, in order
    catalog.label(kind, code)        a label for a code ("medium", "phone" -> "Phone call")
    catalog.pack(refresh=False)      the server's pack_status() (cached): has_pack, gate_on, price, free_ids ...
    catalog.add(items) / need(ids)   teasers outside the 1,000 (French, the week's, your team's), so lists can show them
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


def add(items):
    ensure()
    window.SOT.addItems(json.dumps(items))


def need(id_list):
    """Fetch the teasers of extra ids in one call (WK-, FR-, T-); the pack's own are already here."""
    missing = [i for i in id_list if str(i).startswith(("WK-", "FR-", "T-")) and not item(i)]
    if missing:
        add(anvil.server.call_s("get_teasers", missing)["items"])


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
    return bool(teaser_item and (teaser_item.get("free") or teaser_item.get("team") or p.get("has_pack")))


def set_queue(id_list, title=""):
    _c["queue"] = list(id_list)
    _c["queue_title"] = title


def queue():
    return _c["queue"]


def queue_title():
    return _c["queue_title"]


FR = {"cat": {"PRC": "Prix et budget", "VAL": "Valeur et rendement", "TIM": "Délais et « rappelez-moi »", "AUT": "Autorité et décision",
              "NEE": "Besoin et statu quo", "CMP": "Concurrence", "RSK": "Risque, confiance et conformité",
              "PRO": "Achats, juridique et contrat", "REN": "Renouvellement", "SVC": "Services et mandats"},
      "deal": {"saas": "Abonnement SaaS", "renewal": "Renouvellement SaaS", "license": "Licence logicielle",
               "services": "Mandat de développement", "managed": "Infogérance", "fixedbid": "Forfait ou appel d'offres",
               "tm": "Taux horaire"},
      "medium": {"phone": "Appel", "video": "Visioconférence", "inperson": "En personne", "email": "Courriel",
                 "rfp": "Appel d'offres ou annotations", "chat": "LinkedIn, Slack ou Teams"},
      "persona": {"cfo": "Finances", "ceo": "Direction générale", "cto": "TI et technologie", "security": "Sécurité",
                  "procurement": "Approvisionnement", "legal": "Juridique", "champion": "Votre allié à l'interne",
                  "manager": "Chef de service", "user": "Utilisateur"},
      "stage": {"prospecting": "Prospection", "discovery": "Découverte", "demo": "Démonstration", "proposal": "Proposition",
                "negotiation": "Négociation", "closing": "Signature", "renewal": "Renouvellement"},
      "level": {1: "Courante", 2: "Délicate", 3: "Difficile"}}


def chips(o):
    """The short facts shown on a card: medium, deal, persona, level (in French for the French library)."""
    if o.get("lang") == "fr-CA":
        return {k: FR[k].get(o[k], "") for k in ("medium", "deal", "persona", "level", "cat", "stage")}
    return {"medium": label("medium", o["medium"]), "deal": label("deal", o["deal"]),
            "persona": label("persona", o["persona"]), "level": LEVELS.get(o["level"], ""),
            "cat": label("cat", o["cat"]), "stage": label("stage", o["stage"])}
