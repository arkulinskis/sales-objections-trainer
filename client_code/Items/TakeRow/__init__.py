from anvil import *

from ._anvil_designer import TakeRowTemplate


class TakeRow(TakeRowTemplate):
    """One of your recorded takes on the Drill page. item = {oid, i, seconds, when, label}. Play asks the page."""

    def __init__(self, **properties):
        super().__init__(**properties)

    @handle("play_button", "click")
    def play_button_click(self, **event_args):
        self.parent.raise_event("x-play", i=self.item["i"])
