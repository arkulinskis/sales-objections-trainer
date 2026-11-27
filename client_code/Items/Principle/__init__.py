from anvil import *

from ._anvil_designer import PrincipleTemplate


class Principle(PrincipleTemplate):
    """A principle of handling objections well (Playbook). item = {n, title, body, sources}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.num.text = str(self.item.get("n", ""))
