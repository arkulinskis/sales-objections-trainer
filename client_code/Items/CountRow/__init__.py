from anvil import *

from ._anvil_designer import CountRowTemplate
from ... import router, state


class CountRow(CountRowTemplate):
    """A labelled count bar (what's in the pack). item = {name, count, max, filter}. Opens the filtered library."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it = self.item
        self.count.text = str(it["count"])
        self.dom_nodes["fill"].style.width = "%.1f%%" % (100.0 * it["count"] / max(1, it.get("max") or 1))
        state.set_attr(self.link, "href", router.href("library", it["filter"]) if it.get("filter") else "#library")
