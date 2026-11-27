from anvil import *

from ._anvil_designer import SourceRowTemplate
from ... import state


class SourceRow(SourceRowTemplate):
    """A research source in the Playbook. item = {n, title, publisher, url}. Opens in a new tab."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.num.text = str(self.item.get("n", ""))
        state.set_attr(self.link, "href", self.item.get("url") or "#playbook")
