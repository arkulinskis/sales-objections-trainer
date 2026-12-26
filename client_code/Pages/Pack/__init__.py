from anvil import *

from ._anvil_designer import PackTemplate
from ... import catalog, lifetime, router, state


class Pack(PackTemplate):
    """#pack: the full pack offer. What's inside (counts by category, medium, deal), the free ten, FAQ.
    The button: owners go practise; with Stripe set up (lifetime gate on) it opens the shared lifetime offer;
    before that, signed-in people join the waitlist and visitors are asked to create an account."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        catalog.ensure()
        state.heading(self.title, 1)
        self.p = catalog.pack(refresh=True)
        p = self.p
        self.lead.text = ("%s objections from real software, SaaS, engineering-services and contract deals, each with the "
                          "answer written to move the deal forward, for its situation and its medium. "
                          "Hear the buyer, record yourself, hear what works." % catalog.num(p["total"]))
        self.price.text = "$%s" % p["price"] if p.get("gate_on") else "Opening soon"
        o = p["team"]
        self.team_price.text = "$%s" % o["price"] if o["on"] else "Opening soon"
        self.team_note.text = ("One payment for the team, no monthly bill." if o["on"] else "The team pack will be $%s once. It isn't on sale yet; free teams work today." % o["price"])
        self.team_seats.text = "Room for you and %d reps (a free team has room for %d)" % (o["seats"], o["free_reps"])
        self.rep_note.text = "One payment. Yours for good, with every update." if p.get("gate_on") else "It will be $%s once, no monthly bill." % p["price"]
        extra = p.get("french") or 0
        self.dom_nodes["french_item"].style.display = "" if extra > 5 else "none"   # the five free ones alone are no reason to buy
        self.french_line.text = "%s written in Québec business French, included" % state.plural(extra, "objection")
        r = catalog.query({}, 0, 1)
        f = r["facets"]
        t = catalog.tax()
        top = max([1] + list(f["cat"].values()) + list(f["medium"].values()) + list(f["deal"].values()))
        self.cat_panel.items = [{"name": t["categories"][k], "count": f["cat"].get(k, 0), "max": top, "filter": "cat=" + k}
                                for k in t["categories"]]
        self.medium_panel.items = [{"name": t["mediums"][k], "count": f["medium"].get(k, 0), "max": top,
                                    "filter": "medium=" + k} for k in t["mediums"]]
        self.deal_panel.items = [{"name": t["deals"][k], "count": f["deal"].get(k, 0), "max": top, "filter": "deal=" + k}
                                 for k in t["deals"]]
        free = [catalog.item(i) for i in p["free_ids"]]
        self.free_panel.items = [o for o in free if o]
        self._button()

    def _button(self):
        p = self.p
        me = state.me()
        self.signup_link.visible = False
        self.buy_button.visible = True
        self.buy_button.enabled = True
        self.status_text.visible = False
        if p.get("has_pack"):
            self.buy_button.text = "You own the full pack: practise"
            self.price.text = "Yours"
            self.rep_note.text = "Every objection is open for you."
        elif p.get("gate_on"):
            self.buy_button.text = "Get the full pack for $%s" % p["price"]
        elif not me:
            self.buy_button.visible = False
            self.signup_link.visible = True
            self.status_text.visible = True
            self.status_text.text = "The full pack opens soon. Create a free account to practise the free ten and get on the list."
        elif p.get("waitlisted"):
            self.buy_button.text = "You're on the list"
            self.buy_button.enabled = False
            self.status_text.visible = True
            self.status_text.text = "We'll email you when the full pack opens. Meanwhile, the free ten are yours."
        else:
            self.buy_button.text = "Tell me when it opens"

    @handle("buy_button", "click")
    def buy_button_click(self, **event_args):
        p = self.p
        if p.get("has_pack"):
            catalog.set_queue([], "")
            router.go("library")
        elif p.get("gate_on"):
            if not state.me():
                router.remember_after("#pack")
                router.go("auth", "signup")
                return
            lifetime.offer("The full pack")
            self.p = catalog.pack(refresh=True)
            self._button()
        elif state.call("join_waitlist") is not None:
            state.toast("You're on the list. We'll tell you when it opens.", "ok")
            self.p = catalog.pack(refresh=True)
            self._button()
