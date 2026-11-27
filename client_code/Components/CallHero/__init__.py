from anvil import *

from ._anvil_designer import CallHeroTemplate
from ... import sound


class CallHero(CallHeroTemplate):
    """The landing hero: an objection arrives on a video call, you answer, the order form gets signed (one CSS
    entrance, theme/assets/app.css "CallHero"; everything is visible without it). Hear this objection plays the
    free objection's two real clips: the buyer, then the model answer."""

    def __init__(self, **properties):
        self._oid = "VAL-001"
        self._playing = False
        super().__init__(**properties)

    @property
    def oid(self):
        return self._oid

    @oid.setter
    def oid(self, value):
        self._oid = value or "VAL-001"

    @handle("hear_button", "click")
    def hear_button_click(self, **event_args):
        if self._playing:
            sound.stop()
            return
        self._playing = True
        self.hear_button.text = "Stop"
        self.hear_label.text = "The buyer..."
        why = sound.play("_/theme/vo/%s-q.mp3" % self._oid)
        if why == "ended":
            self.hear_label.text = "Now picture your answer. Then the model answer..."
            why = sound.play("_/theme/vo/%s-a.mp3" % self._oid)
        self._playing = False
        self.hear_button.text = "Hear it again"
        self.hear_label.text = "That's one of 1,000." if why == "ended" else ""
