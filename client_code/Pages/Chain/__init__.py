import json

import anvil.js
import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import ChainTemplate
from ... import catalog, router, sound, state


class Chain(ChainTemplate):
    """#chain (pick one) and #chain/<id>: a call that pushes back twice. After each answer you say which move you made
    and the buyer answers that move. The clock can change it too: a very long or an instant answer gets a remark first.
    Nothing listens to your words."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self._alive = True
        self.oid = args[0] if args else ""
        catalog.ensure()
        self.pick_part.visible = not self.oid
        self.play_part.visible = bool(self.oid)
        self.missing.visible = False
        state.heading(self.title, 1)
        if not self.oid:
            rows = []
            for i in catalog.pack()["free_ids"]:
                o = catalog.item(i)
                rows.append(dict(o, _meta=" · ".join([catalog.chips(o)["medium"], catalog.chips(o)["persona"]]), _href=router.href("chain", i), _action="Start"))
            self.rows.items = rows
            return
        r = anvil.server.call("get_chain", self.oid)
        if not r.get("ok"):
            self.play_part.visible, self.missing.visible = False, True
            self.missing_text.text = r.get("error")
            return
        self.c = r
        o = r["item"]
        self.lang = "" if r["english"] else "fr-CA"
        self.title.text = "Three in a row"
        self.situation.text = o["situation"]
        self.own_note.text = ("" if r["own"] else "This one uses general follow-ups. The ten free objections have their own.") + ("" if r["english"] else " The follow-ups are in English.")
        self.own_note.visible = bool(self.own_note.text.strip())
        self.buyer.start(o["persona"])  # English follow-ups, so English words here
        self._reset()

    def leave(self):
        self._alive = False
        self.buyer.quiet()
        sound.stop()
        if sound.recording():
            sound.rec_stop()

    def _reset(self):
        self.turn, self.moves, self.takes = 1, [], []
        self.log.items = []
        self.lines: list = [{"text": self.c["item"]["objection"], "url": (self.c.get("audio") or {}).get("q"), "lang": self.lang}]
        self.end_part.visible = False
        self.turn_part.visible = True
        self._draw()

    def _draw(self):
        self.step.text = "Turn %d of 3" % self.turn
        self.quote.text = "\u201c%s\u201d" % self.lines[-1]["text"]
        self.move_part.visible = False
        self.talk_button.visible = True
        self.talk_button.text = "Hear it, then answer" if self.turn == 1 else "Hear what they say back"
        self.talk_button.role = ["btn", "btn-primary", "btn-lg", "ic-play"]
        self.type_button.visible = True
        self.meter.show_measure(None)
        self.status.text = ""
        self.quote.visible = self.turn == 1

    @handle("talk_button", "click")
    def talk_button_click(self, **event_args):
        if sound.recording():
            r = sound.rec_stop()
            self.buyer.quiet()
            if not r.get("ok"):
                state.toast(r.get("error"), "error")
                self._draw()
                return
            m = sound.measure("chain-" + self.oid, 0)
            self.takes.append(m)
            self._ask_move(m)
            return
        line = self.lines[-1]
        self.quote.visible = True
        self.talk_button.enabled = False
        self.type_button.visible = False
        self.status.text = "The buyer is speaking. Your microphone starts when they stop."
        self.buyer.set("speaking")
        before: list = line.get("before") or []
        for extra in before:
            sound.say(extra["url"], extra["text"])
        r = sound.hear_then_record("chain-" + self.oid, self.dom_nodes["wave"], line["url"], line["text"], False, line.get("lang") or "")
        if not self._alive:
            return
        self.talk_button.enabled = True
        if not r.get("ok"):
            self.status.text = "" if r.get("stopped") else (r.get("error") or "")
            self.type_button.visible = True
            self.buyer.set("idle")
            return
        self.buyer.set("wait", 0)
        self.buyer.listen()
        self.status.text = "Your turn. Speak, then press the button when you're done."
        self.talk_button.text = "I'm done"
        self.talk_button.role = ["btn", "btn-danger", "btn-solid", "btn-lg", "ic-stop"]

    @handle("type_button", "click")
    def type_button_click(self, **event_args):
        """No microphone: answer in your head or out loud, then say which move it was."""
        self.quote.visible = True
        self.takes.append(None)
        self._ask_move(None)

    def _ask_move(self, m):
        self.talk_button.visible = self.type_button.visible = False
        self.meter.show_measure(m, limits=False)
        self.status.text = ""
        self.move_part.visible = True

    def _move(self, move):
        self.moves.append(move)
        m = self.takes[-1] or {}
        if self.turn == 3:
            self._finish()
            return
        part = self.c["second"][move] if self.turn == 1 else self.c["third"]["open" if move in ("ask", "step") else "push"]
        before = []
        if m.get("heard") and float(m.get("longest") or 0) > 45:
            before = [self.c["long"]]
        elif m.get("heard") and m.get("live") and float(m.get("wait") or 0) < 0.3:
            before = [self.c["fast"]]
        self.lines.append(dict(part, before=before))
        self.turn += 1
        self.buyer.set("idle")
        self._draw()
        if before:
            self.status.text = "They noticed your timing. Listen to how they start."

    @handle("ask_button", "click")
    def ask_button_click(self, **event_args):
        self._move("ask")

    @handle("defend_button", "click")
    def defend_button_click(self, **event_args):
        self._move("defend")

    @handle("give_button", "click")
    def give_button_click(self, **event_args):
        self._move("give")

    @handle("step_button", "click")
    def step_button_click(self, **event_args):
        self._move("step")

    def _finish(self):
        self.turn_part.visible = False
        self.end_part.visible = True
        names = self.c["moves"]
        rows = []
        for i, line in enumerate(self.lines):
            m = self.takes[i] or {}
            rows.append({"id": self.oid, "objection": line["text"], "_n": i + 1, "_href": router.href("drill", self.oid), "_action": "Drill",
                         "_meta": names[self.moves[i]] + ((" · waited %.1f s, talked %.1f s" % (m["wait"], m["talk"])) if m.get("heard") else "")})
        self.log.items = rows
        self.aim.text = self.c["aim"]
        n = len([m for m in self.moves if m in ("ask", "step")])
        self.sum.text = ("You asked or moved forward in %d of 3 answers." % n) + (" The buyer had less to push against." if n >= 2 else " Try a question first next time and hear how the call changes.")
        self.rate_part.visible = bool(state.me())

    def _rate(self, rating):
        total = sum(int(float((m or {}).get("talk") or 0)) for m in self.takes)
        if state.call("practice_rate", self.oid, rating, total, "chain"):
            self.rate_part.visible = False
            state.toast("Saved to your practice.", "ok")

    @handle("nailed_button", "click")
    def nailed_button_click(self, **event_args):
        self._rate("nailed")

    @handle("close_button", "click")
    def close_button_click(self, **event_args):
        self._rate("close")

    @handle("missed_button", "click")
    def missed_button_click(self, **event_args):
        self._rate("missed")

    @handle("again_button", "click")
    def again_button_click(self, **event_args):
        self.buyer.set("idle")
        self._reset()
