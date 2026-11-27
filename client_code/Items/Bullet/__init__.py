from anvil import *

from ._anvil_designer import BulletTemplate


class Bullet(BulletTemplate):
    """A line in a list with an icon: playbook steps, do / don't lists. item = {text, kind} (kind: step, do, dont)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        kind = self.item.get("kind") or "step"
        self.dom_nodes["icon"].className = "ic ic-" + {"do": "check", "dont": "x", "step": "arrow"}.get(kind, "arrow")
        self.row.classes["bl-" + kind] = True
