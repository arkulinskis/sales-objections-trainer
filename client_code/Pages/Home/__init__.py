from anvil import *

from ._anvil_designer import HomeTemplate
from ... import catalog, router, state


class Home(HomeTemplate):
    """#home = Today for signed-in people: streak and totals, what's due for review (spaced repetition), the next
    new objections, progress per category, recent notes and the pack offer for free users."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        catalog.ensure()
        me = state.me() or {}
        state.heading(self.hello, 1)
        self.hello.text = "Today, %s" % ((me.get("name") or "there").split(" ")[0])
        d = state.call("get_today")
        self.d = d
        bits = []
        if d["streak"]:
            bits.append("%s in a row" % state.plural(d["streak"], "day"))
        bits += ["%d practised" % d["tried"], "%d mastered" % d["mastered"],
                 "%s speaking" % state.plural(d["minutes"], "minute")]
        self.stats.text = " · ".join(bits) if d["attempts"] else "No practice yet. Your first objection takes two minutes."
        n = d["due_count"]
        self.due_count.text = str(n)
        self.due_button.visible = n > 0
        self.due_text.text = ("These come back because you missed them or it's time to keep them sharp." if n
                              else "Nothing is due. New objections below, or browse the library.")
        fresh = d["fresh"]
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

    @handle("new_button", "click")
    def new_button_click(self, **event_args):
        ids = self.d["fresh"][:10]
        if ids:
            catalog.set_queue(ids, "New for you")
            router.go("drill", ids[0])
