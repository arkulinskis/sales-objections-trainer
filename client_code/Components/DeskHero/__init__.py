import anvil.js
from anvil import *
from anvil.js import window

from ._anvil_designer import DeskHeroTemplate
from ... import sound, state

OID = "VAL-001"
LINE = "I see features and I see a price. What I don't see is the return. Where's the ROI?"


class DeskHero(DeskHeroTemplate):
    """The front page's hands-on example: a buyer across a desk. Play the free objection, wait as long as you dare, speak,
    and the buyer moves with your real timing. By button for a quiet room, or with the microphone (stays on the device)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self._phase = "idle"
        self._t0 = 0.0
        self._wait = 0.0
        self._timer = 0
        self._mic = False
        self._tick_fn = anvil.js.report_exceptions(self._tick)
        self.result.visible = self.answer_button.visible = False

    @handle("", "hide")
    def form_hide(self, **event_args):
        self.close()

    def close(self):
        self._clock_off()
        if self._phase in ("speaking", "answer"):
            sound.stop()
        if self._mic and sound.recording():
            sound.rec_stop()
        self._phase, self._mic = "closed", False

    def _clock_off(self):
        if self._timer:
            window.clearInterval(self._timer)
            self._timer = 0

    def _go(self, phase, text, icon="ic-play"):
        self._phase = phase
        self.main_button.text = text
        self.main_button.role = ["btn", "btn-primary", icon]

    def _tick(self):
        s = (window.Date.now() - self._t0) / 1000
        if self._phase == "wait":
            self.buyer.set("wait", s, 0)
        elif self._phase == "talk":
            self.buyer.set("talk", self._wait, s)

    @handle("main_button", "click")
    def main_button_click(self, **event_args):
        p = self._phase
        if p in ("speaking", "answer"):
            sound.stop()
        elif p == "wait":
            self._wait = (window.Date.now() - self._t0) / 1000
            self._t0 = window.Date.now()
            self._go("talk", "I'm done", "ic-stop")
        elif p == "talk":
            self._clock_off()
            self._done(self._wait, (window.Date.now() - self._t0) / 1000)
        elif p == "mic":
            self._mic_done()
        else:
            self._start()

    def _start(self):
        self.result.visible = self.answer_button.visible = self.mic_button.visible = False
        self._go("speaking", "Stop", "ic-stop")
        self.buyer.set("speaking")
        why = sound.say("_/theme/vo/%s-q.mp3" % OID, LINE)
        if self._phase != "speaking":
            return
        if why == "stopped":
            self._idle()
            return
        self._t0 = window.Date.now()
        self._go("wait", "I'd start talking now", "ic-chat")
        self.buyer.set("wait", 0)
        self._timer = window.setInterval(self._tick_fn, 100)

    def _idle(self):
        self._go("idle", "Play the objection")
        self.mic_button.visible = True
        self.buyer.set("idle")

    def _done(self, wait, talk):
        self.buyer.set("done", wait, talk)
        self._go("done", "Try it again", "ic-refresh")
        self.mic_button.visible = True
        self.result.text = "You waited %.1f s, then talked for %.1f s." % (wait, talk)
        self.result.visible = self.answer_button.visible = True
        self.answer_button.text = "Hear the model answer"

    @handle("mic_button", "click")
    def mic_button_click(self, **event_args):
        self.result.visible = self.answer_button.visible = False
        self._go("speaking", "Stop", "ic-stop")
        self.buyer.set("speaking")
        r = sound.hear_then_record(OID, None, "_/theme/vo/%s-q.mp3" % OID, LINE)
        if self._phase != "speaking":
            if r.get("ok"):
                sound.rec_stop()
            return
        self.mic_button.visible = False
        if not r.get("ok"):
            self._idle()
            if r.get("error"):
                state.toast(r["error"], "error")
            return
        self._mic = True
        self._go("mic", "I'm done", "ic-stop")
        self.buyer.set("wait", 0)
        self.buyer.listen()

    def _mic_done(self):
        self.buyer.quiet()
        self._mic = False
        r = sound.rec_stop()
        m = sound.measure(OID, 0) if r.get("ok") else {}
        if m.get("heard"):
            self._done(float(m["wait"]), float(m["talk"]))
            self.result.text = str(self.result.text) + " The recording is only on this device."
        else:
            self._idle()
            state.toast("We didn't hear an answer. Try again a little closer to the microphone.", "error")

    @handle("answer_button", "click")
    def answer_button_click(self, **event_args):
        if self._phase == "answer":
            sound.stop()
            return
        self._go("answer", "Stop", "ic-stop")
        self.answer_button.visible = self.mic_button.visible = False
        sound.play("_/theme/vo/%s-a.mp3" % OID)
        if self._phase == "answer":
            self._go("done", "Try it again", "ic-refresh")
            self.answer_button.visible = self.mic_button.visible = True
