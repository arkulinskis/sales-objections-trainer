from anvil import *

from ._anvil_designer import PlanWeekTemplate
from ... import state


class PlanWeek(PlanWeekTemplate):
    """One week of the new rep plan as the rep sees it. item = {n, title, goal, needs, done, sign, _open, _started}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        w = self.item
        s = w.get("sign") or {}
        self.num.text = str(w["n"])
        self.title.text = w["title"]
        self.goal.text = w["goal"]
        self.needs.text = "\n".join("%d of %d %s" % (n["have"], n["want"], n["label"]) for n in w.get("needs") or [])
        self.needs.visible = bool(w.get("needs"))
        status, kind = "", ""
        if s.get("status") == "signed":
            status, kind = "Signed by %s on %s" % (s["signed_by"], state.short_date(s["signed"])), "good"
        elif s.get("status") == "asked":
            status, kind = "Waiting for your manager since %s" % state.short_date(s["asked"]), "warn"
        elif s.get("status") == "back":
            status, kind = "Sent back by %s" % s["signed_by"], "bad"
        self.status.text, self.status.visible = status, bool(status)
        self.status.role = ["badge", "badge-" + (kind or "brand")]
        self.note.text = ("%s: %s" % (s["signed_by"], s["manager_note"])) if s.get("manager_note") else ""
        self.note.visible = bool(self.note.text)
        ask = bool(w.get("_open")) and bool(w.get("done")) and s.get("status") not in ("signed", "asked")
        self.ask_part.visible = ask

    @handle("ask_button", "click")
    def ask_button_click(self, **event_args):
        if state.call("ramp_ask", self.item["n"], self.note_box.text or ""):
            state.toast("Sent. Your manager signs it, not the app.", "ok")
            self.parent.raise_event("x-changed")
