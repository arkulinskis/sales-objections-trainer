from anvil import *

from ._anvil_designer import AdminTemplate
from ... import state

TABS = ["overview", "feedback", "users", "demo", "pack"]


class Admin(AdminTemplate):
    """#admin/<tab>: overview numbers, the old feedback inbox, users (admin / active switches) and the demo data.
    Each tab is its own address, so the browser's back button works."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.tab = args[0] if args and args[0] in TABS else "overview"
        self._filter = "new"
        parts = {"overview": self.overview_part, "feedback": self.feedback_part,
                 "users": self.users_part, "demo": self.demo_part, "pack": self.pack_part}
        tabs = {"overview": self.tab_overview, "feedback": self.tab_feedback,
                "users": self.tab_users, "demo": self.tab_demo, "pack": self.tab_pack}
        for name in TABS:
            parts[name].visible = name == self.tab
            tabs[name].classes["on"] = name == self.tab
        self.feedback_panel.add_event_handler("x-changed", self._feedback_changed)
        getattr(self, "_" + self.tab)()

    # ---- overview
    def _overview(self):
        d = state.call("admin_overview")
        self.s_users.text, self.s_admins.text = str(d["users"]), str(d["admins"])
        self.s_admins_label.text = "admin" if d["admins"] == 1 else "admins"
        self.s_feedback.text, self.s_items.text = str(d["feedback_new"]), str(d["items"])
        self.demo_line.text = "Demo data is %s (%d demo people). Manage it in the Demo data tab." % (
            d["demo"]["state"], d["demo"]["counts"].get("users", 0))

    # ---- pack
    def _pack(self):
        d = state.call("admin_pack")
        self._show_pack(d)

    def _show_pack(self, d):
        self.pack_line.text = ("%d objections, %d free (%s), %d paid answers imported of %d. Content version %s." % (
            d["total"], len(d["free_ids"]), ", ".join(d["free_ids"]), d["imported"], d["paid"], d["version"]))
        self.pack_audio.text = {"r2": "Paid clips: private Cloudflare R2 (App Secret r2_url), signed links.",
                                "public": "Paid clips: the public test address below.",
                                "none": "Paid clips: not set up yet (pages fall back to the browser's voice). Add the App Secret r2_url."}[d["audio"]]
        self.open_check.checked = d["open"]
        self.audio_box.text = d["audio_base"]
        state.set_control_attr(self.audio_box, "aria-label", "Public audio address")
        self.wait_line.text = "%s waiting for the full pack." % state.plural(d["waitlist"], "person", "people")
        self.wait_panel.items = d["waitlist_recent"]
        self.pack_line.text += " %d French ones imported." % d["french"]
        self._week(d["week"])
        self._teams(d["teams"])

    def _week(self, w):
        names = {o["id"]: o["text"] for o in w["stock"]}
        self.week_line.text = "\n".join("%s: %s" % (state.short_date(n["from"]), names[n["id"]]) for n in w["next"])
        self.week_drop.items = [("Follow the calendar", "")] + [("%s  %s" % (o["id"], o["text"][:60]), o["id"]) for o in w["stock"]]

    def _teams(self, t):
        self.team_line.text = ("%s, %s, %d with the team pack." % (state.plural(t["teams"], "team"), state.plural(t["reps"], "rep"), t["licensed"])
                               if t["ready"] else "Accept the new tables in the Anvil editor first (Schema Mismatch).")

    @handle("week_button", "click")
    def week_button_click(self, **event_args):
        r = state.call("admin_week_pick", self.week_drop.selected_value or "")
        if r:
            self._week(r["week"])
            state.toast("Saved", "ok")

    def _grant(self, on):
        r = state.call("admin_team_grant", self.team_box.text or "", on)
        if r:
            self._teams(r["teams"])
            state.toast("The team has the team pack." if on else "The gift is taken back.", "ok")

    @handle("grant_button", "click")
    def grant_button_click(self, **event_args):
        self._grant(True)

    @handle("ungrant_button", "click")
    def ungrant_button_click(self, **event_args):
        self._grant(False)

    @handle("pack_file", "change")
    def pack_file_change(self, file, **event_args):
        if file is None:
            return
        r = state.call("admin_pack_import", file)
        self.pack_file.clear()
        if r:
            state.toast("Imported %d answers%s." % (r["imported"], (", skipped %d" % r["skipped"]) if r["skipped"] else ""), "ok")
            self._pack()

    @handle("open_check", "change")
    def open_check_change(self, **event_args):
        r = state.call("admin_pack_settings", {"open": bool(self.open_check.checked)})
        if r:
            state.toast("The full pack is open to everyone." if self.open_check.checked else "The full pack is locked again.", "ok")

    @handle("audio_save", "click")
    def audio_save_click(self, **event_args):
        r = state.call("admin_pack_settings", {"audio_base": self.audio_box.text or ""})
        if r:
            state.toast("Saved", "ok")
            self._show_pack(r["pack"])

    # ---- feedback
    def _feedback(self):
        d = state.call("list_feedback", None)
        self._fb = d
        items = [i for i in d["items"] if self._filter == "all" or i["status"] == self._filter]
        self.feedback_panel.items = items
        self.no_feedback.visible = not items
        labels = {"new": "New", "read": "Read", "done": "Done", "all": "All"}
        for key, el in (("new", self.f_new), ("read", self.f_read), ("done", self.f_done), ("all", self.f_all)):
            n = len(d["items"]) if key == "all" else d["counts"].get(key, 0)
            el.text = "%s (%d)" % (labels[key], n)
            el.role = ["seg", "on"] if key == self._filter else ["seg"]

    def _set_filter(self, value):
        self._filter = value
        self._feedback()

    @handle("lifetime_button", "click")
    def lifetime_button_click(self, **event_args):
        from ...Dialogs.LifetimeSales import LifetimeSales
        alert(LifetimeSales(), buttons=[], role="app-dialog", large=True)

    @handle("f_new", "click")
    def f_new_click(self, **event_args):
        self._set_filter("new")

    @handle("f_read", "click")
    def f_read_click(self, **event_args):
        self._set_filter("read")

    @handle("f_done", "click")
    def f_done_click(self, **event_args):
        self._set_filter("done")

    @handle("f_all", "click")
    def f_all_click(self, **event_args):
        self._set_filter("all")

    def _feedback_changed(self, **event_args):
        self._feedback()

    # ---- users
    def _users(self, query=None):
        d = state.call("list_users", query or None)
        self.users_panel.items = d["users"]
        self.users_count.text = state.plural(d["total"], "person", "people")

    @handle("search_box", "pressed_enter")
    def search_box_pressed_enter(self, **event_args):
        self._users(self.search_box.text)

    @handle("search_button", "click")
    def search_button_click(self, **event_args):
        self._users(self.search_box.text)

    # ---- demo data
    def _demo(self):
        d = state.call("admin_overview")["demo"]
        counts = ", ".join("%s %s" % (v, k) for k, v in d["counts"].items())
        self.demo_status.text = "Status: %s · %s" % (d["state"], counts)
        self.demo_load_button.text = "Reload demo data" if d["state"] == "loaded" else "Load demo data"

    @handle("demo_load_button", "click")
    def demo_load_button_click(self, **event_args):
        if confirm("Demo people and content are added (any old demo rows are replaced).", title="Load the demo data?",
                   buttons=[("Cancel", False), ("Load", True)], role="app-dialog"):
            if state.call("demo_load"):
                state.toast("Done", "ok")
                self._demo()

    @handle("demo_remove_button", "click")
    def demo_remove_button_click(self, **event_args):
        if confirm("Every demo row is deleted. Real data stays.", title="Remove the demo data?",
                   buttons=[("Cancel", False), ("Remove", True)], role="app-dialog"):
            if state.call("demo_remove"):
                state.toast("Done", "ok")
                self._demo()
