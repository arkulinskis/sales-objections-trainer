from anvil import *

from ._anvil_designer import TakeRowTemplate
from ... import state


class TakeRow(TakeRowTemplate):
    """One of your recorded takes on the Drill page. item = {oid, i, seconds, when, label, team, fr}. The page does the work."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.send_button.visible = bool(self.item.get("team"))
        if self.item.get("fr"):
            self.play_button.text, self.delete_button.text, self.send_button.text = "Écouter", "Supprimer", "Envoyer"
        state.set_control_attr(self.delete_button, "aria-label", "Delete " + self.item["label"])

    @handle("play_button", "click")
    def play_button_click(self, **event_args):
        self.parent.raise_event("x-play", i=self.item["i"])

    @handle("send_button", "click")
    def send_button_click(self, **event_args):
        self.parent.raise_event("x-send", i=self.item["i"])

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        self.parent.raise_event("x-delete", i=self.item["i"])
