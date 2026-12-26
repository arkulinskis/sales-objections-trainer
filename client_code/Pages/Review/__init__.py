import anvil.media
from anvil import *

from ._anvil_designer import ReviewTemplate
from ... import catalog, router, state

TABS = ("due", "starred", "notes")


class Review(ReviewTemplate):
    """#review/<due|starred|notes>: what spaced repetition brings back now, your starred objections, and every note
    (searchable, downloadable as Markdown with the model answers you own)."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.tab = args[0] if args and args[0] in TABS else "due"
        catalog.ensure()
        state.heading(self.title, 1)
        self.d = state.call("get_review")
        d = self.d
        catalog.need([r["oid"] for r in d["due"]] + d["starred"] + [n["oid"] for n in d["notes"]])
        self.due_tab_text.text = "Due (%d)" % len(d["due"])
        self.star_tab_text.text = "Starred (%d)" % len(d["starred"])
        self.notes_tab_text.text = "Notes (%d)" % len(d["notes"])
        for name, el in (("due", self.tab_due), ("starred", self.tab_starred), ("notes", self.tab_notes)):
            el.classes["on"] = name == self.tab
        self.list_part.visible = self.tab != "notes"
        self.notes_part.visible = self.tab == "notes"
        if self.tab == "notes":
            state.set_control_attr(self.search_box, "aria-label", "Search your notes")
            self._notes()
        else:
            self._list()

    def _list(self):
        d = self.d
        if self.tab == "due":
            rows = [(r["oid"], "Box %d" % r["box"] if r["box"] else "New") for r in d["due"]]
            soon = len(d["soon"])
            self.list_text.text = ("%s due now. %s coming up later." % (state.plural(len(rows), "objection"), soon)
                                   if rows else "")
            self.empty_title.text = "Nothing due right now"
            self.empty_text.text = ("%s waiting for later. Come back tomorrow, or practise new ones." %
                                    state.plural(soon, "objection is", "objections are") if soon
                                    else "Practise a few objections and rate yourself: they come back here when it's time.")
        else:
            rows = [(oid, "Starred") for oid in d["starred"]]
            self.list_text.text = state.plural(len(rows), "starred objection") if rows else ""
            self.empty_title.text = "No stars yet"
            self.empty_text.text = "Star the objections you want to keep close, like the ones your buyers say every week."
        items = []
        for oid, extra in rows:
            o = catalog.item(oid)
            if o:
                o["_extra"] = extra
                o["_locked"] = not catalog.can_hear(o)
                items.append(o)
        self.items = items
        self.list_panel.items = items
        self.list_empty.visible = not items
        self.run_button.visible = bool(items)

    def _notes(self):
        q = (self.search_box.text or "").strip().lower()
        notes = self.d["notes"]
        if q:
            keep = []
            for n in notes:
                o = catalog.item(n["oid"]) or {}
                if q in (n["text"] + " " + (o.get("objection") or "")).lower():
                    keep.append(n)
            notes = keep
        self.notes_panel.items = notes
        self.notes_empty.visible = not notes
        self.export_button.visible = bool(self.d["notes"])

    @handle("search_box", "change")
    def search_box_change(self, **event_args):
        self._notes()

    @handle("run_button", "click")
    def run_button_click(self, **event_args):
        ids = [o["id"] for o in self.items if not o.get("_locked")]
        if ids:
            catalog.set_queue(ids, "Review" if self.tab == "due" else "Starred")
            router.go("drill", ids[0])

    @handle("export_button", "click")
    def export_button_click(self, **event_args):
        r = state.call("notes_export")
        if r:
            anvil.media.download(BlobMedia("text/markdown", r["text"].encode("utf-8"), name="objection-notes.md"))
