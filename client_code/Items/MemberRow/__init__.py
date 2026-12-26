from anvil import *

from ._anvil_designer import MemberRowTemplate
from ... import state


class MemberRow(MemberRowTemplate):
    """One person in the team. The manager can remove a rep; that deletes everything the rep sent."""

    def __init__(self, **properties):
        super().__init__(**properties)
        m = self.item
        self.name.text = m["name"] + (" (you)" if m["me"] else "")
        self.meta.text = ("Manager" if m["role"] == "manager" else "Rep") + " · since " + state.short_date(m["joined"])
        self.remove_button.visible = bool(m["id"]) and m["role"] != "manager"
        state.set_control_attr(self.remove_button, "aria-label", "Remove " + m["name"])

    @handle("remove_button", "click")
    def remove_button_click(self, **event_args):
        if confirm("Every recording %s sent, with its comments and sign-offs, is deleted. Their own practice history stays theirs." % self.item["name"],
                   title="Remove %s from the team?" % self.item["name"], buttons=[("Cancel", False), ("Remove", True)], role="app-dialog"):
            if state.call("team_remove", self.item["id"]):
                self.parent.raise_event("x-changed")
