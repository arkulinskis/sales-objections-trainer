from anvil import *

from ._anvil_designer import CommentRowTemplate
from ... import state


class CommentRow(CommentRowTemplate):
    """One comment at one second. The time button plays from there. item = {id, n, name, at, text, when, mine}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        c = self.item
        at = float(c["at"])
        self.num.text = str(c["n"])
        self.at_button.text = "%d:%04.1f" % (int(at) // 60, at % 60)
        state.set_control_attr(self.at_button, "aria-label", "Play from %.1f seconds" % at)
        self.words.text = c["text"]
        self.meta.text = "%s · %s" % (c["name"], state.ago(c["when"]))
        self.delete_button.visible = bool(c["mine"])

    @handle("at_button", "click")
    def at_button_click(self, **event_args):
        self.parent.raise_event("x-seek", at=self.item["at"])

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        r = state.call("take_comment_delete", self.item["id"])
        if r:
            self.parent.raise_event("x-take", take=r["take"])
