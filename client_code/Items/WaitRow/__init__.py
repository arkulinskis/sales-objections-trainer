from anvil import *

from ._anvil_designer import WaitRowTemplate
from ... import state


class WaitRow(WaitRowTemplate):
    """Someone on the full-pack waitlist (Admin, Pack). item = {email, when}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.when.text = state.ago(self.item["when"])
