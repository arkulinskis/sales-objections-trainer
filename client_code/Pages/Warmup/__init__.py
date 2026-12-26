import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import WarmupTemplate
from ... import catalog, router, sound, state

DAYS = (("mo", "MO"), ("tu", "TU"), ("we", "WE"), ("th", "TH"), ("fr", "FR"))


class Warmup(WarmupTemplate):
    """#warmup: three objections before a call, and a calendar file for the days you choose. No emails, no account
    needed: the reminder lives in your own calendar."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        catalog.ensure()
        items = anvil.server.call("get_warmup")["items"]
        catalog.add([i for i in items if str(i["id"]).startswith(("WK-", "FR-", "T-"))])
        for n, o in enumerate(items):
            o["_n"], o["_meta"] = n + 1, o["why"]
        self.items = items
        self.rows.items = items
        self.time_drop.items = ["%02d:%02d" % (h, m) for h in range(6, 19) for m in (0, 15, 30, 45)]
        self.time_drop.selected_value = str(state.store_get("sot.warm.time", "08:45"))
        chosen = state.store_get("sot.warm.days", "mo tu we th fr")
        for k, _ in DAYS:
            getattr(self, k + "_check").checked = k in str(chosen).split()
        state.set_control_attr(self.time_drop, "aria-label", "Time of day")

    @handle("go_button", "click")
    def go_button_click(self, **event_args):
        ids = [o["id"] for o in self.items]
        catalog.set_queue(ids, "Warm-up")
        router.go("drill", ids[0], "auto")

    @handle("ics_button", "click")
    def ics_button_click(self, **event_args):
        days = [k for k, _ in DAYS if getattr(self, k + "_check").checked]
        if not days:
            state.toast("Pick at least one day.", "error")
            return
        t = self.time_drop.selected_value
        state.store_set("sot.warm.time", t)
        state.store_set("sot.warm.days", " ".join(days))
        codes = [code for k, code in DAYS if k in days]
        d = window.eval("new Date()")
        names = ["SU", "MO", "TU", "WE", "TH", "FR", "SA"]
        first = 1
        while names[int(window.Date.new(d.getFullYear(), d.getMonth(), d.getDate() + first).getDay())] not in codes:
            first += 1
        s = window.Date.new(d.getFullYear(), d.getMonth(), d.getDate() + first)
        day = "%04d%02d%02d" % (int(s.getFullYear()), int(s.getMonth()) + 1, int(s.getDate()))
        start = int(t[:2]) * 60 + int(t[3:])
        end = start + 5
        link = str(window.location.origin) + "/#warmup"
        now = str(d.toISOString()).split(".")[0].replace("-", "").replace(":", "") + "Z"
        lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Sales Objections Trainer//Warm-up//EN", "CALSCALE:GREGORIAN",
                 "BEGIN:VEVENT", "UID:warmup-%s@salesobjections" % now, "DTSTAMP:" + now,
                 "DTSTART:%sT%s00" % (day, t.replace(":", "")), "DTEND:%sT%02d%02d00" % (day, end // 60, end % 60),
                 "RRULE:FREQ=WEEKLY;BYDAY=" + ",".join(codes), "SUMMARY:Two-minute objection warm-up",
                 "DESCRIPTION:Three objections out loud before your first call.\\n" + link, "URL:" + link, "TRANSP:TRANSPARENT",
                 "BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:Two-minute objection warm-up", "TRIGGER:PT0M", "END:VALARM",
                 "END:VEVENT", "END:VCALENDAR", ""]
        window.SOT.save("objection-warm-up.ics", "\r\n".join(lines), "text/calendar;charset=utf-8")
        self.ics_note.text = "Saved objection-warm-up.ics. Open it to add the reminder to your calendar. To stop, delete it there."
