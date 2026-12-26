import json

from anvil import *
from anvil.js import window

from ._anvil_designer import TomorrowTemplate
from ... import catalog, router, state

BANDS = [("Any size", ""), ("Under $25,000 a year", "a"), ("$25,000 to $100,000", "b"), ("$100,000 to $400,000", "c"), ("Over $400,000", "d")]
WHY = {"role": "same role", "size": "similar deal size", "deal": "same kind of deal"}


class Tomorrow(TomorrowTemplate):
    """#tomorrow: tell it who you meet, get eight to rehearse. Chosen in the browser by plain rules over the pack's own
    tags and situations (SOT.callPack); the choice stays on this device."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        catalog.ensure()
        state.heading(self.title, 1)
        self.pack = catalog.pack()
        t = catalog.tax()
        saved = state.store_get("sot.call", None)
        try:
            q = json.loads(saved) if saved else {}
        except ValueError:
            q = {}
        self.salt = int(q.get("salt") or 0)
        self.industry_drop.items = [("Any industry", "")] + [(label, k) for k, label, n in json.loads(window.SOT.industries())]
        self.persona_drop.items = [("Any role", "")] + [(v, k) for k, v in t["personas"].items()]
        self.band_drop.items = BANDS
        self.deal_drop.items = [("Any kind of deal", "")] + [(v, k) for k, v in t["deals"].items()]
        for name in ("industry", "persona", "band", "deal"):
            getattr(self, name + "_drop").selected_value = q.get(name) or ""
        self.who_box.text = q.get("who") or ""
        has = bool(self.pack.get("has_pack"))
        self.open_check.visible = not has
        self.open_check.checked = bool(q.get("open")) if not has else False
        self.result_part.visible = False
        if saved:
            self._build()

    def _q(self):
        return {"industry": self.industry_drop.selected_value, "persona": self.persona_drop.selected_value,
                "band": self.band_drop.selected_value, "deal": self.deal_drop.selected_value, "who": (self.who_box.text or "").strip()[:60],
                "open": bool(self.open_check.checked), "salt": self.salt}

    def _build(self):
        q = self._q()
        state.store_set("sot.call", json.dumps(q))
        has = bool(self.pack.get("has_pack"))
        items = json.loads(window.SOT.callPack(json.dumps(dict(q, all=has))))
        self.items = items
        for n, o in enumerate(items):
            ch = catalog.chips(o)
            why = [WHY.get(w, w) for w in o["why"]]
            o["_n"] = n + 1
            o["_meta"] = "%s · %s · %s" % (ch["cat"], ch["medium"], ("picked for: " + ", ".join(why)) if why else "a common one to round out the eight")
            o["_locked"] = not (has or o.get("free"))
            o["_action"] = "Open" if o["_locked"] else "Practise"
        self.rows.items = items
        self.result_part.visible = True
        self.result_title.text = ("Eight for %s" % q["who"]) if q["who"] else "Your eight"
        self.free_ids = [o["id"] for o in items if not o["_locked"]]
        self.run_button.visible = bool(self.free_ids)
        self.run_button.text = "Practise all eight" if len(self.free_ids) == len(items) else "Practise the %d you can open" % len(self.free_ids)
        self.lock_note.visible = len(self.free_ids) < len(items)
        self.lock_note.text = "%d of these are in the full pack. You can still read the buyer's line and think it through." % (len(items) - len(self.free_ids))

    @handle("build_button", "click")
    def build_button_click(self, **event_args):
        self._build()
        self.dom_nodes["result"].scrollIntoView({"block": "start", "behavior": "smooth"})

    @handle("again_button", "click")
    def again_button_click(self, **event_args):
        self.salt += 1
        self._build()

    @handle("run_button", "click")
    def run_button_click(self, **event_args):
        catalog.set_queue(self.free_ids, self.result_title.text)
        router.go("drill", self.free_ids[0])

    @handle("print_button", "click")
    def print_button_click(self, **event_args):
        window.print()
