import random

import anvil.js
from anvil import *
from anvil.js import window

from ._anvil_designer import LibraryTemplate
from ... import catalog, router, state

PAGE = 24
KEYS = ("cat", "deal", "medium", "persona", "level", "tech", "free", "q")


class Library(LibraryTemplate):
    """#library[/key=value...]: every objection, filtered in the browser (catalog.query -> sot-audio.js).
    The filters live in the address (shareable, Back works): cat, deal, medium, persona, level, tech, free, q.
    The results you can practise become the run queue, so Drill's Next walks through them."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.f: dict = {}
        for a in args:
            k, _, v = a.partition("=")
            if k in KEYS and v:
                self.f[k] = v
        self.shown = PAGE
        self._search_t = 0
        self._search_fn = anvil.js.report_exceptions(self._search_now)
        catalog.ensure()
        self.pack = catalog.pack()
        state.heading(self.title, 1)
        self.search_box.text = self.f.get("q", "")
        self.free_check.checked = self.f.get("free") == "1"
        state.set_control_attr(self.search_box, "aria-label", "Search objections")
        self._draw()

    # ------------------------------------------------------------------ drawing
    def _options(self, drop, kind, all_label, facets):
        names = catalog.tax()[{"cat": "categories", "deal": "deals", "medium": "mediums", "persona": "personas"}[kind]]
        counts = facets.get(kind, {})
        drop.items = [(all_label, "")] + [("%s (%d)" % (names[c], counts.get(c, 0)), c) for c in names]
        drop.selected_value = self.f.get(kind, "")
        state.set_control_attr(drop, "aria-label", all_label)

    def _filters(self):
        f = dict(self.f)
        if f.get("free"):
            f["free"] = True
        f["freeFirst"] = not self.pack.get("has_pack")
        return f

    def _draw(self):
        f = self._filters()
        r = catalog.query(f, 0, self.shown)
        self._options(self.cat_drop, "cat", "All categories", r["facets"])
        self._options(self.deal_drop, "deal", "All deal types", r["facets"])
        self._options(self.medium_drop, "medium", "Every medium", r["facets"])
        self._options(self.persona_drop, "persona", "Every buyer", r["facets"])
        lv = self.f.get("level", "")
        for code, b in (("", self.lv_all), ("1", self.lv_1), ("2", self.lv_2), ("3", self.lv_3)):
            b.role = ["seg", "on"] if code == lv else ["seg"]
        tech = self.f.get("tech")
        self.tech_label.visible = bool(tech)
        self.tech_label.text = "Technique: " + catalog.label("tech", tech) if tech else ""
        self.clear_button.visible = bool(self.f)
        has = bool(self.pack.get("has_pack"))
        items = []
        for o in r["items"]:
            o["_locked"] = not (has or o.get("free"))
            items.append(o)
        self.results.items = items
        self.empty.visible = r["count"] == 0
        self.more_button.visible = r["count"] > self.shown
        self.more_button.text = "Show more (%d left)" % (r["count"] - self.shown)
        total = self.pack.get("total", 0)
        if r["count"] == total:
            self.count_label.text = "%s objections · %d free to practise%s" % (
                catalog.num(r["count"]), r["free"], "" if not has else ", all unlocked")
        else:
            self.count_label.text = "%s of %s objections match · %d free" % (catalog.num(r["count"]), catalog.num(total), r["free"])
        self.lead.text = ("Real objections from software, SaaS, engineering-services and contract sales, each with a "
                          "model answer for its situation and medium.")
        playable = catalog.ids(dict(f, free=True) if not has else f)
        catalog.set_queue(playable, self._title())
        self.run_button.text = "Practise these (%d)" % len(playable) if playable else "Practise these"
        self.run_button.enabled = bool(playable)
        self.random_button.enabled = bool(playable)
        self.upsell.visible = not has
        self.upsell_text.text = ("%s objections, every model answer and both voice clips, for one price. "
                                 "The %d free ones are yours to practise now." % (catalog.num(total), self.pack.get("free", 0)))

    def _title(self):
        bits = [catalog.label(k, self.f[k]) for k in ("cat", "medium", "deal", "persona") if self.f.get(k)]
        if self.f.get("tech"):
            bits.append(catalog.label("tech", self.f["tech"]))
        return ", ".join(bits)

    def _apply(self):
        parts = ["%s=%s" % (k, self.f[k]) for k in KEYS if self.f.get(k)]
        router.replace("library", *parts)
        self.shown = PAGE
        self._draw()

    def _set(self, key, value):
        if value:
            self.f[key] = str(value)
        else:
            self.f.pop(key, None)
        self._apply()

    # ------------------------------------------------------------------ events
    @handle("cat_drop", "change")
    def cat_drop_change(self, **event_args):
        self._set("cat", self.cat_drop.selected_value)

    @handle("deal_drop", "change")
    def deal_drop_change(self, **event_args):
        self._set("deal", self.deal_drop.selected_value)

    @handle("medium_drop", "change")
    def medium_drop_change(self, **event_args):
        self._set("medium", self.medium_drop.selected_value)

    @handle("persona_drop", "change")
    def persona_drop_change(self, **event_args):
        self._set("persona", self.persona_drop.selected_value)

    @handle("lv_all", "click")
    def lv_all_click(self, **event_args):
        self._set("level", "")

    @handle("lv_1", "click")
    def lv_1_click(self, **event_args):
        self._set("level", "1")

    @handle("lv_2", "click")
    def lv_2_click(self, **event_args):
        self._set("level", "2")

    @handle("lv_3", "click")
    def lv_3_click(self, **event_args):
        self._set("level", "3")

    @handle("free_check", "change")
    def free_check_change(self, **event_args):
        self._set("free", "1" if self.free_check.checked else "")

    @handle("clear_button", "click")
    def clear_button_click(self, **event_args):
        self.f = {}
        self.search_box.text = ""
        self.free_check.checked = False
        self._apply()

    @handle("search_box", "change")
    def search_box_change(self, **event_args):
        if self._search_t:
            window.clearTimeout(self._search_t)
        self._search_t = window.setTimeout(self._search_fn, 250)

    @handle("search_box", "pressed_enter")
    def search_box_pressed_enter(self, **event_args):
        self._search_now()

    def _search_now(self):
        self._search_t = 0
        self._set("q", (self.search_box.text or "").strip())

    @handle("more_button", "click")
    def more_button_click(self, **event_args):
        self.shown += PAGE * 2
        self._draw()

    @handle("run_button", "click")
    def run_button_click(self, **event_args):
        q = catalog.queue()
        if q:
            router.go("drill", q[0])

    @handle("random_button", "click")
    def random_button_click(self, **event_args):
        q = list(catalog.queue())
        if q:
            random.shuffle(q)
            catalog.set_queue(q, "Shuffled" + (": " + self._title() if self._title() else ""))
            router.go("drill", q[0])

    def leave(self):
        if self._search_t:
            window.clearTimeout(self._search_t)
