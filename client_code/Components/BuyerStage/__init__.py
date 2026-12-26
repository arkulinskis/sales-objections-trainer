import anvil.js
from anvil import *
from anvil.js import window

from ._anvil_designer import BuyerStageTemplate

FACES = ("cfo", "ceo", "champion", "cto", "procurement", "legal", "security", "manager", "user")


class BuyerStage(BuyerStageTemplate):
    """The buyer across the desk (theme/assets/so-nd.js). start(who) once the page is up, then set(phase, wait, talk);
    listen() lets the open microphone move them. The sentence under it always says what the picture shows."""

    def __init__(self, **properties):
        self._b = None
        self._stop = None
        self._who = "cfo"
        self._fr = False
        self._state = {"phase": "idle", "wait": 0, "talk": 0}
        super().__init__(**properties)
        self._heard = anvil.js.report_exceptions(self._live)
        self.add_event_handler("show", self._show)
        self.add_event_handler("hide", self._hide)

    def _show(self, **event_args):
        if self._b is None:
            self._b = window.SOND.buyer(self.dom_nodes["stage"], {"who": self._who, "state": self._state})
        self._words()

    def _hide(self, **event_args):
        self.quiet()
        if self._b is not None:
            self._b.dispose()
            self._b = None

    def start(self, who, french=False):
        self._fr = bool(french)
        self._words()
        self._who = who if who in FACES else "cfo"
        if self._b is not None:
            self._b.dispose()
            self._b = window.SOND.buyer(self.dom_nodes["stage"], {"who": self._who, "state": self._state})

    def _words(self):
        self.words.text = str(window.SOND.words(self._state, self._fr))

    def set(self, phase, wait=0, talk=0):
        self._state = {"phase": phase, "wait": wait, "talk": talk}
        if self._b is not None:
            self._b.set(self._state)
        self._words()

    def listen(self):
        """Follow the microphone until quiet() (or the page closes)."""
        self.quiet()
        if self._b is not None:
            self._stop = window.SOND.follow(self._b, self._heard, self._fr)

    def _live(self, text):
        import json
        s = json.loads(text)
        self._state = {"phase": s["phase"], "wait": s["wait"], "talk": s["talk"]}
        if str(self.words.text) != s["words"]:
            self.words.text = s["words"]

    def quiet(self):
        if self._stop is not None:
            self._stop()
            self._stop = None

    @property
    def last(self):
        return self._state
