import anvil.server
from anvil import *

from ._anvil_designer import TeamListTemplate
from ... import catalog, state


class TeamList(TeamListTemplate):
    """The manager picks up to ten objections for the team: their own, the free ten, or with the team pack any of the 1,000."""

    def __init__(self, current=None, own=None, full=False, note="", **properties):
        super().__init__(**properties)
        self.own = own or []
        self.full = full
        self.chosen = [o["id"] for o in current or []]
        self.note_box.text = note
        self.cat_drop.items = [("Every kind", "")] + [(v, k) for k, v in catalog.tax()["categories"].items()]
        self.cat_drop.selected_value = ""
        self.on_rows.add_event_handler("x-pick", self._drop)
        self.found_rows.add_event_handler("x-pick", self._add)
        self.limit_note.text = ("Any of the 1,000, and your company's own." if full else
                                "Your company's own and the free ten: the ones every rep can open today. The team pack opens the rest.")
        self._draw()

    def _row(self, o, on):
        ch = catalog.chips(o)
        return {"id": o["id"], "text": "\u201c%s\u201d" % o["objection"], "on": on,
                "meta": ("Your company's own" if o.get("team") else ch["cat"]) + " · " + ch["medium"]}

    def _draw(self):
        self.count.text = "On the list: %d of 10" % len(self.chosen)
        self.on_rows.items = [self._row(o, True) for o in (catalog.item(i) for i in self.chosen) if o]
        q = (self.search_box.text or "").strip()
        f = {"q": q, "cat": self.cat_drop.selected_value or ""}
        if not self.full:
            f["free"] = True
        words = q.lower().split()
        found = [o for o in self.own if all(w in (o["objection"] + " " + o["situation"]).lower() for w in words) and not f["cat"]]
        found += catalog.query(f, 0, 20)["items"]
        self.found_rows.items = [self._row(o, False) for o in found if o["id"] not in self.chosen][:8]
        self.none.visible = not self.found_rows.items

    def _add(self, oid, **event_args):
        if len(self.chosen) >= 10:
            state.toast("Ten at most. A short list gets practised.", "error")
            return
        self.chosen.append(oid)
        self._draw()

    def _drop(self, oid, **event_args):
        self.chosen.remove(oid)
        self._draw()

    @handle("search_box", "change")
    def search_box_change(self, **event_args):
        self._draw()

    @handle("cat_drop", "change")
    def cat_drop_change(self, **event_args):
        self._draw()

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        r = anvil.server.call("team_assign", self.chosen, self.note_box.text or "")
        if r.get("ok"):
            self.raise_event("x-close-alert", value=True)
        else:
            self.error.text, self.error.visible = r["error"], True
