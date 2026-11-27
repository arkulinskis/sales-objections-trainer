from anvil import *

from ._anvil_designer import CatBarTemplate
from ... import router, state


class CatBar(CatBarTemplate):
    """Progress in one category on Today: practised (light red) and mastered (red) out of the total.
    item = {cat, name, tried, mastered, total}. Opens the library filtered to the category."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it = self.item
        total = max(1, it["total"])
        self.count.text = "%d of %d practised · %d mastered" % (it["tried"], it["total"], it["mastered"])
        self.dom_nodes["fill"].style.width = "%.1f%%" % (100.0 * it["tried"] / total)
        self.dom_nodes["master"].style.width = "%.1f%%" % (100.0 * it["mastered"] / total)
        state.set_attr(self.link, "href", router.href("library", "cat=" + it["cat"]))
        state.set_attr(self.track, "role", "img")
        state.set_attr(self.track, "aria-label", self.count.text)
