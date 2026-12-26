from anvil import *

from ._anvil_designer import AskRowTemplate
from ... import state


class AskRow(AskRowTemplate):
    """The manager's side of one sign-off: what the rep sent, a note, and the two answers a person can give."""

    def __init__(self, **properties):
        super().__init__(**properties)
        r = self.item
        self.title.text = "%s, week %d: %s" % (r["name"], r["week"], r["_title"])
        self.goal.text = r["_goal"]
        self.counts.text = "\n".join("%d of %d %s" % (n["have"], n["want"], n["label"]) for n in r["snapshot"])
        self.counts.visible = bool(r["snapshot"])
        self.rep_note.text = "\u201c%s\u201d" % r["rep_note"] if r["rep_note"] else ""
        self.rep_note.visible = bool(r["rep_note"])
        asked = r["status"] == "asked"
        self.answer_part.visible = asked
        self.done.visible = not asked
        if not asked:
            self.done.text = ("Signed by %s on %s" if r["status"] == "signed" else "Sent back by %s on %s") % (r["signed_by"], state.short_date(r["signed"]))
            self.done.role = ["badge", "badge-good" if r["status"] == "signed" else "badge-warn"]
        self.sign_button.text = "Sign: ready for live calls" if r["week"] == 5 else "Sign week %d" % r["week"]

    def _answer(self, signed):
        if state.call("ramp_sign", self.item["id"], signed, self.note_box.text or ""):
            state.toast("Signed." if signed else "Sent back with your note.", "ok")
            self.parent.raise_event("x-changed")

    @handle("sign_button", "click")
    def sign_button_click(self, **event_args):
        self._answer(True)

    @handle("back_button", "click")
    def back_button_click(self, **event_args):
        self._answer(False)
