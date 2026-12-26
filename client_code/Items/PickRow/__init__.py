from anvil import *

from ._anvil_designer import PickRowTemplate
from ... import state


class PickRow(PickRowTemplate):
    """One objection in the list dialog. item = {id, text, meta, on}; the button asks the dialog to add or remove it."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.line.text = self.item["text"]
        self.meta.text = self.item["meta"]
        self.pick_button.text = "Remove" if self.item["on"] else "Add"
        state.set_control_attr(self.pick_button, "aria-label", "%s: %s" % (self.pick_button.text, self.item["text"][:60]))

    @handle("pick_button", "click")
    def pick_button_click(self, **event_args):
        self.parent.raise_event("x-pick", oid=self.item["id"])
