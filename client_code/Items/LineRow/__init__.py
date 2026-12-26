from anvil import *

from ._anvil_designer import LineRowTemplate
from ... import catalog, router, state


class LineRow(LineRowTemplate):
    """One objection as an open row (warm-up, call pack, chains, French, your company's own). item = a teaser plus
    _meta (small line), _locked, _href (default: the Drill), _action (link words), _n (number shown), _edit."""

    def __init__(self, **properties):
        super().__init__(**properties)
        o = self.item
        fr = o.get("lang") == "fr-CA"
        self.line.text = ("« %s »" if fr else "\u201c%s\u201d") % o["objection"]
        self.situation.text = o.get("situation") or ""
        self.situation.visible = bool(o.get("situation"))
        self.meta.text = o.get("_meta") or ""
        self.meta.visible = bool(o.get("_meta"))
        self.num.text = str(o.get("_n") or "")
        self.num.visible = bool(o.get("_n"))
        self.lock.visible = bool(o.get("_locked"))
        self.lock.text = "Banque complète" if fr else "Full pack"
        self.edit_button.visible = bool(o.get("_edit"))
        state.set_attr(self.go, "href", o.get("_href") or router.href("drill", o["id"]))
        self.go_text.text = o.get("_action") or ("Pratiquer" if fr else "Practise")
        if fr:
            state.set_attr(self, "lang", "fr-CA")

    @handle("edit_button", "click")
    def edit_button_click(self, **event_args):
        self.parent.raise_event("x-edit", oid=self.item["id"])
