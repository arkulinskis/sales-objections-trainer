from anvil import *

from ._anvil_designer import TechniqueCardTemplate
from ... import router, state


class TechniqueCard(TechniqueCardTemplate):
    """One technique in the Playbook, folded until opened. item = the playbook entry + {id, count, source_text, open}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it = self.item
        self.steps_panel.items = [{"text": s, "kind": "step"} for s in it.get("how") or []]
        self.example.text = "\u201c%s\u201d" % it.get("example", "")
        self.sources.text = it.get("source_text") or ""
        self.practise_text.text = "Practise the %d objections that use it" % it.get("count", 0)
        self.practise_link.visible = bool(it.get("count"))
        state.set_attr(self.practise_link, "href", router.href("library", "tech=" + it["id"]))
        state.set_attr(self.box, "id", "t-" + it["id"])
        if it.get("open"):
            self.dom_nodes["details"].setAttribute("open", "")
