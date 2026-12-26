from anvil import *

from ._anvil_designer import TakeCardTemplate
from ... import router, state


class TakeCard(TakeCardTemplate):
    """One sent recording in a list. item = Team._take_dict; _shelf when it is drawn on the best answers shelf."""

    def __init__(self, **properties):
        super().__init__(**properties)
        t = self.item
        shelf = bool(t.get("_shelf"))
        self.who.text = "You" if t["mine"] else t["name"]
        self.line.text = "\u201c%s\u201d" % t["objection"]
        bits = ["%d:%02d" % (int(t["seconds"]) // 60, int(t["seconds"]) % 60), state.ago(t["created"])]
        if shelf:
            bits = [state.plural(t["votes"], "vote")] + bits
        elif t["n_comments"]:
            bits.append(state.plural(t["n_comments"], "comment"))
        self.meta.text = " · ".join(bits)
        note = ""
        if not shelf:
            if t.get("new_comments"):
                note = "New comments"
            elif t["mine"] and t["shelf"] == "asked":
                note = "Your manager wants this on the shelf"
            elif not t["mine"] and t["shelf"] == "offered":
                note = "Offered for the shelf"
            elif not t["mine"] and not t["heard"]:
                note = "Not heard yet"
        self.note.text, self.note.visible = note, bool(note)
        state.set_attr(self.card, "href", router.href("take", t["id"]))
