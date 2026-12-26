from anvil import *

from ._anvil_designer import HomeTemplate
from ... import catalog, router, sound, state


class Home(HomeTemplate):
    """#home = Today for signed-in people: streak and totals, what's due for review (spaced repetition), the next
    new objections, progress per category, recent notes and the pack offer for free users."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        catalog.ensure()
        me = state.me() or {}
        state.heading(self.hello, 1)
        first = (me.get("name") or "").split(" ")[0]
        self.hello.text = "Today, %s" % first if first else "Today"
        d = state.call("get_today")
        self.d = d
        catalog.need(d["due"] + [n["oid"] for n in d["recent_notes"]])
        last = sound.last_pause()
        if last:
            self.buyer.set("done", float(last["wait"]), float(last["talk"]))
            self.last_text.text = "Your last measured answer: you waited %.1f s and talked for %.1f s. Only this device keeps that." % (last["wait"], last["talk"])
        else:
            self.last_text.text = "Press Hear it, then answer in any drill and the buyer here takes the pose your timing earned."
        t = d.get("team")
        self.team_line.visible = bool(t)
        if t:
            bits = []
            for n, one, many in ((t["to_hear"], "recording to hear", "recordings to hear"), (t["asks"], "sign-off waiting for you", "sign-offs waiting for you"),
                                 (t.get("todo"), "objection on your team's list", "objections on your team's list"),
                                 (t["comments"], "new comment for you", "new comments for you"), (t["wanted"], "answer your manager wants to share", "answers your manager wants to share")):
                if n:
                    bits.append(state.plural(n, one, many))
            self.team_text.text = "%s: %s" % (t["name"], ", ".join(bits) if bits else "nothing waiting")
        bits = []
        if d["streak"]:
            bits.append("%s in a row" % state.plural(d["streak"], "day"))
        bits += ["%d practised" % d["tried"], "%d mastered" % d["mastered"],
                 "%s speaking" % state.plural(d["minutes"], "minute")]
        self.stats.text = " · ".join(bits) if d["attempts"] else "No practice yet. Your first objection takes two minutes."
        n = d["due_count"]
        fresh = d["fresh"]
        self.due_button.visible = n > 0
        self.first_button.visible = not n and bool(fresh)
        self.browse_link.visible = not n and not fresh
        self.due_title.text = "%s due for review" % state.plural(n, "objection") if n else ("Next: a new one" if d["attempts"] else "Start with one objection")
        self.due_text.text = ("These come back because you missed them or it's time to keep them sharp." if n
                              else "Nothing is due for review. Hear one buyer, answer out loud, rate yourself." if fresh
                              else "Nothing is due, and you've practised every objection you can open.")
        cards = [catalog.item(i) for i in fresh[:4]]
        self.next_panel.items = [c for c in cards if c]
        self.new_button.visible = bool(fresh)
        self.done_text.visible = not fresh
        self.cats_panel.items = [dict(d["cats"][k], cat=k, name=catalog.label("cat", k)) for k in catalog.tax()["categories"]
                                if k in d["cats"]]
        self.notes_panel.items = d["recent_notes"]
        self.no_notes.visible = not d["recent_notes"]
        p = catalog.pack()
        self.pack_card.visible = not d["has_pack"]
        self.pack_text.text = ("The full pack opens all %s objections with every model answer and both voice clips. "
                               "Your notes and progress carry over." % catalog.num(p["total"]))

    @handle("due_button", "click")
    def due_button_click(self, **event_args):
        ids = self.d["due"]
        if ids:
            catalog.set_queue(ids, "Review")
            router.go("drill", ids[0])

    @handle("first_button", "click")
    def first_button_click(self, **event_args):
        self.new_button_click()

    @handle("new_button", "click")
    def new_button_click(self, **event_args):
        ids = self.d["fresh"][:10]
        if ids:
            catalog.set_queue(ids, "New for you")
            router.go("drill", ids[0])
