from anvil import *

from ._anvil_designer import ObjectionCardTemplate
from ... import catalog, router, state


class ObjectionCard(ObjectionCardTemplate):
    """One objection in a list (Library, Review, Today). item = a catalogue teaser, plus optional "_extra" (a short
    note such as "Box 3" or "Due") and "_locked". Opens #drill/<id>."""

    def __init__(self, **properties):
        super().__init__(**properties)
        o = self.item
        ch = catalog.chips(o)
        self.cat.text = ch["cat"]
        self.line.text = "\u201c%s\u201d" % o["objection"]
        self.facts.text = " · ".join([ch["medium"], ch["deal"], ch["persona"], ch["level"]])
        self.free_badge.visible = bool(o.get("free"))
        self.lock_badge.visible = bool(o.get("_locked"))
        self.extra.text = o.get("_extra") or ""
        self.extra.visible = bool(o.get("_extra"))
        state.set_attr(self.card, "href", router.href("drill", o["id"]))
        state.set_attr(self.card, "data-key", o["id"])
