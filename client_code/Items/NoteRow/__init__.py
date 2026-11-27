from anvil import *

from ._anvil_designer import NoteRowTemplate
from ... import catalog, router, state


class NoteRow(NoteRowTemplate):
    """One of your notes on Review (and Today). item = {oid, text, updated}. Opens the objection."""

    def __init__(self, **properties):
        super().__init__(**properties)
        o = catalog.item(self.item["oid"]) or {}
        self.line.text = "\u201c%s\u201d" % (o.get("objection") or self.item["oid"])
        self.meta.text = "%s · %s · edited %s" % (self.item["oid"], catalog.label("cat", o.get("cat") or ""),
                                                  state.ago(self.item["updated"]))
        state.set_attr(self.link, "href", router.href("drill", self.item["oid"]))
