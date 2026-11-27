from anvil import *

from ._anvil_designer import TechChipTemplate
from ... import router, state


class TechChip(TechChipTemplate):
    """A technique used by a model answer, linking to its playbook entry. item = {id, name}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        state.set_attr(self.link, "href", router.href("playbook", self.item["id"]))
