from anvil import *

from ._anvil_designer import MediumCardTemplate
from ... import catalog, router, state


class MediumCard(MediumCardTemplate):
    """How to handle objections in one medium (phone, video, in person, email, RFP, chat). item = playbook medium
    + {id, count}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it = self.item
        self.dom_nodes["icon"].className = "ic ic-" + catalog.MEDIUM_ICONS.get(it["id"], "chat")
        self.do_panel.items = [{"text": s, "kind": "do"} for s in it.get("do") or []]
        self.dont_panel.items = [{"text": s, "kind": "dont"} for s in it.get("dont") or []]
        self.link_text.text = "Practise %d %s objections" % (it.get("count", 0), it["name"].lower())
        state.set_attr(self.link, "href", router.href("library", "medium=" + it["id"]))
