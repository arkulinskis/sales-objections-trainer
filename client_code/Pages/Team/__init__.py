import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import TeamTemplate
from ... import catalog, router, state


class Team(TeamTemplate):
    """#team: start or join a team; then sent recordings, the best answers shelf, your company's own objections, the new
    rep plan and the people. A rep sees their own recordings and the shelf; the manager sees what was sent."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        catalog.ensure()
        for p in (self.member_rows,):
            p.add_event_handler("x-changed", self._reload)
        self.own_rows.add_event_handler("x-edit", self._edit)
        self._draw(anvil.server.call("get_team"))

    def _reload(self, **event_args):
        self._draw(anvil.server.call("get_team"))

    def _draw(self, d):
        self.d = d
        t = d["team"]
        self.start_part.visible = t is None and d["ready"]
        self.wait_part.visible = t is None and not d["ready"]
        self.team_part.visible = t is not None
        o = d["offer"]
        if t is None:
            self.title.text = "Practise as a team"
            self.my_name_box.text = d.get("name") or ""
            self.free_line.text = "Free for you and %d reps. The team pack makes room for %d and opens every objection for all of you." % (o["free_reps"], o["seats"])
            return
        boss = t["manager"]
        self.title.text = t["name"]
        self.lead.text = ("Reps send you what they want heard. Practice you aren't sent stays theirs." if boss
                          else "Your manager hears only what you send.")
        self.invite_part.visible = boss
        if boss:
            self.link_box.text = "%s/%s" % (window.location.origin, router.href("join", t["code"]))
            self.code_label.text = "Code %s · %d of %d reps" % (t["code"], t["reps"], t["limit"])
            state.set_control_attr(self.link_box, "readonly", "readonly")
            state.set_control_attr(self.link_box, "aria-label", "Invite link")
        a = d["list"]
        catalog.add([i for i in a["items"] if not catalog.item(i["id"])])
        self.list_rows.items = [dict(i, _n=n + 1, _meta=("Practised since " + state.short_date(a["set"])) if i["done"] else "") for n, i in enumerate(a["items"])]
        self.list_note.text = a["note"]
        self.list_note.visible = bool(a["note"])
        self.run_list.visible = bool(a["items"])
        self.list_button.visible = boss
        self.list_button.text = "Change it" if a["items"] else "Choose up to ten"
        self.list_part.visible = boss or bool(a["items"])
        self.no_list.text = ("Pick up to ten for the team. You won't be told who practised: ask them, or listen to what they send." if boss else "")
        self.no_list.visible = boss
        self.inbox_title.text = "Sent to you" if boss else "What you sent"
        self.take_rows.items = d["takes"]
        self.no_takes.visible = not d["takes"]
        self.no_takes.text = ("Nothing yet. When a rep presses Send on a recording, it lands here." if boss
                              else "Nothing yet. Record an answer in any drill, then press Send next to the take.")
        self.shelf_rows.items = [dict(x, _shelf=True) for x in d["shelf"]]
        self.no_shelf.visible = not d["shelf"]
        rows = [dict(i, _edit=boss, _meta=catalog.chips(i)["medium"] + " · " + catalog.chips(i)["persona"] + (" · recorded" if i["clip"] else "")) for i in d["items"]]
        catalog.add(d["items"])
        self.own_rows.items = rows
        self.no_own.visible = not rows
        self.no_own.text = ("Add the ones you hear every week. Your team can drill them like any other." if boss
                            else "Your manager hasn't added any yet.")
        self.add_button.visible = boss
        self.run_own.visible = bool(rows)
        self.member_rows.items = d["members"]
        n = len(d["asks"])
        self.plan_text.text = (("%s waiting for your signature." % state.plural(n, "week is", "weeks are") if n else "Four weeks and a final check. Reps ask, you sign.") if boss
                               else "Four weeks from your first objection to your first live calls. Your manager signs each one.")
        self.plan_button.text = "Read and sign" if n else "Open the plan"
        self.my_name_edit.text = t["my_name"]
        self.team_name_edit.text = t["name"]
        self.team_name_field.visible = boss
        self.leave_button.text = "Close the team" if boss else "Leave the team"
        self.leave_text.text = ("Closing deletes every recording, comment, sign-off and objection of your team." if boss
                                else "Leaving deletes every recording you sent, with its comments and votes.")
        self._offer(o, t, boss)

    def _offer(self, o, t, boss):
        self.pack_part.visible = boss and not t["licensed"]
        self.licence_line.visible = t["licensed"]
        self.licence_line.text = "Team pack: every objection is open for you and up to %d reps." % t["limit"]
        if boss and not t["licensed"]:
            self.pack_text.text = "Every objection and voice clip for you and up to %d reps. $%d once, no monthly bill." % (o["seats"], o["price"])
            listed = catalog.pack().get("waitlisted")
            self.buy_button.text = "Get the team pack for $%d" % o["price"] if o["on"] else ("You're on the list" if listed else "Tell me when it opens")
            self.buy_button.enabled = bool(o["on"] or not listed)
            self.buy_note.text = "One card payment through Stripe. If you ask for a refund, the pack closes for the team." if o["on"] else "It isn't on sale yet. Your free team works today."

    @handle("create_button", "click")
    def create_button_click(self, **event_args):
        if state.call("team_create", self.team_name_box.text or "", self.my_name_box.text or ""):
            self._reload()

    @handle("have_code_button", "click")
    def have_code_button_click(self, **event_args):
        router.go("join")

    @handle("copy_button", "click")
    def copy_button_click(self, **event_args):
        ok = window.SOT.copy(self.link_box.text)
        state.toast("Invite link copied." if ok else "Couldn't copy. Select the link and copy it.", "ok" if ok else "error")

    @handle("new_code_button", "click")
    def new_code_button_click(self, **event_args):
        if confirm("The old link and code stop working. People already in the team stay.", title="Make a new invite?",
                   buttons=[("Cancel", False), ("Make a new one", True)], role="app-dialog"):
            if state.call("team_new_code"):
                self._reload()

    @handle("add_button", "click")
    def add_button_click(self, **event_args):
        self._edit("")

    def _edit(self, oid="", **event_args):
        from ...Dialogs.TeamItem import TeamItem
        if alert(TeamItem(oid=oid), buttons=[], role="app-dialog", large=True):
            self._reload()

    @handle("list_button", "click")
    def list_button_click(self, **event_args):
        from ...Dialogs.TeamList import TeamList
        a = self.d["list"]
        if alert(TeamList(current=a["items"], own=self.d["items"], full=self.d["team"]["licensed"], note=a["note"]), buttons=[], role="app-dialog", large=True):
            self._reload()

    @handle("run_list", "click")
    def run_list_click(self, **event_args):
        ids = [i["id"] for i in self.d["list"]["items"]]
        catalog.set_queue(ids, self.d["team"]["name"])
        router.go("drill", ids[0])

    @handle("run_own", "click")
    def run_own_click(self, **event_args):
        ids = [i["id"] for i in self.d["items"]]
        catalog.set_queue(ids, self.d["team"]["name"])
        router.go("drill", ids[0])

    @handle("plan_button", "click")
    def plan_button_click(self, **event_args):
        router.go("plan")

    @handle("buy_button", "click")
    def buy_button_click(self, **event_args):
        if self.d["offer"]["on"]:
            r = state.call("team_checkout")
            if r:
                window.location.href = r["url"]
        elif state.call("join_waitlist") is not None:
            catalog.pack(refresh=True)
            state.toast("You're on the list. We'll tell you when it opens.", "ok")
            self._reload()

    @handle("rename_button", "click")
    def rename_button_click(self, **event_args):
        if state.call("team_rename", self.team_name_edit.text or "", self.my_name_edit.text or ""):
            state.toast("Saved", "ok")
            self._reload()

    @handle("leave_button", "click")
    def leave_button_click(self, **event_args):
        boss = self.d["team"]["manager"]
        if confirm(self.leave_text.text + " This can't be undone.", title=self.leave_button.text + "?",
                   buttons=[("Cancel", False), (self.leave_button.text, True)], role="app-dialog"):
            if state.call("team_close" if boss else "team_leave"):
                catalog.pack(refresh=True)
                self._reload()
