import anvil.server
from anvil import *

from ._anvil_designer import PlanTemplate
from ... import router, state


class Plan(PlanTemplate):
    """#plan: four weeks and a final check. The rep sees their own counts and asks; the manager reads and signs. The app
    never signs anything."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        self.week_rows.add_event_handler("x-changed", self._load)
        self.ask_rows.add_event_handler("x-changed", self._load)
        self._load()

    def _load(self, **event_args):
        team = anvil.server.call("get_team")
        self.none_part.visible = team["team"] is None
        self.rep_part.visible = self.boss_part.visible = False
        if team["team"] is None:
            return
        d = anvil.server.call("get_ramp")
        if d["manager"]:
            self.boss_part.visible = True
            w = {x["n"]: x for x in d["weeks"]}
            rows = [dict(r, _title=w[r["week"]]["title"], _goal=w[r["week"]]["goal"]) for r in d["rows"]]
            rows.sort(key=lambda r: r["status"] != "asked")
            self.ask_rows.items = rows
            self.no_asks.visible = not rows
            self.outline.text = "\n".join("%s %s. %s" % ("Week %d:" % x["n"] if x["n"] < 5 else "Then:", x["title"], x["goal"]) for x in d["weeks"])
            return
        self.rep_part.visible = True
        started = d["started"] is not None
        self.begin_button.visible = not started
        self.begin_note.visible = not started
        self.since.text = "Started on %s. Only practice since then counts, and only you see these counts until you ask for a signature." % state.short_date(d["started"]) if started else ""
        self.since.visible = started
        open_next = started
        rows = []
        for x in d["weeks"]:
            x["_open"] = open_next
            open_next = open_next and (x.get("sign") or {}).get("status") == "signed"
            rows.append(x)
        self.week_rows.items = rows

    @handle("begin_button", "click")
    def begin_button_click(self, **event_args):
        if state.call("ramp_begin"):
            self._load()
