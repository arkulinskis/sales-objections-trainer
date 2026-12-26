"""The team pack: one payment by the manager opens the full pack for the manager and up to SEATS reps.

It uses the same Stripe key, hold and webhook as the rep's own pack (Lifetime.py). The payment is recorded there as a
normal purchase of the manager's; team_orders remembers that this Checkout Session was for a team. The licence counts
while that purchase counts, so a cancelled or refunded payment closes the team's pack too.
With no Stripe key nothing is sold and nothing changes: the pack stays locked and people can join the waitlist.
"""
import re

import anvil.server
from anvil.tables import app_tables

from . import Lifetime, Team
from . import common as C

PRICE = 299
SEATS = 15


def _order_active(order, s):
    row = app_tables.lifetime_purchases.get(session=order["session"]) if order["session"] else None
    return row is not None and Lifetime._active(row, s)


def team_licensed(team):
    if team is None:
        return False
    if team["licence"] == "granted":
        return True
    s = Lifetime.settings()
    return any(_order_active(o, s) for o in app_tables.team_orders.search(user=team["owner"]))


def offer(user):
    """What the page may say about buying: true prices and seats, and whether paying is possible right now."""
    s = Lifetime.settings()
    owns = bool(user is not None and Team.ready() and any(_order_active(o, s) for o in app_tables.team_orders.search(user=user)))
    return {"price": PRICE, "seats": SEATS, "currency": s["currency"].upper(), "on": Lifetime.gate_on(s), "owns": owns,
            "rep_price": s["price"], "free_reps": Team.FREE_REPS}


@anvil.server.callable
def team_offer():
    import anvil.users
    return offer(anvil.users.get_user())


@anvil.server.callable(require_user=True)
def team_checkout():
    """{url}: the Stripe page for the team pack."""
    me = C.require_user()
    s = Lifetime.settings()
    if not Lifetime.gate_on(s):
        return C.fail("The team pack isn't on sale yet. Join the waitlist and we'll tell you when it is.")
    if offer(me)["owns"]:
        return C.fail("You already have the team pack.")
    m = Team.membership(me)
    if m is not None and m["role"] != "manager":
        return C.fail("Your manager buys the team pack. Ask them, or get the pack for yourself.")
    origin = (anvil.server.get_app_origin() or "").rstrip("/")
    name = "%s: team pack, 1 manager and up to %d reps" % ("Sales Objections Trainer", SEATS)
    ref = Lifetime.user_ref(me)
    fields = [("mode", "payment"), ("success_url", origin + "/#lifetime/{CHECKOUT_SESSION_ID}"),
              ("cancel_url", origin + "/#lifetime-cancelled"), ("client_reference_id", ref),
              ("customer_email", me["email"] or ""), ("payment_method_types[0]", "card"),
              ("line_items[0][quantity]", "1"), ("line_items[0][price_data][currency]", s["currency"]),
              ("line_items[0][price_data][unit_amount]", str(PRICE * 100)),
              ("line_items[0][price_data][product_data][name]", name),
              ("line_items[0][price_data][product_data][description]", "One payment. The full pack for every seat, no monthly bill."),
              ("payment_intent_data[capture_method]", s["capture"]), ("payment_intent_data[description]", name),
              ("payment_intent_data[metadata][lifetime]", "1"), ("payment_intent_data[metadata][team]", "1"),
              ("payment_intent_data[metadata][user]", ref), ("metadata[lifetime]", "1"), ("metadata[team]", "1"),
              ("allow_promotion_codes", "true")]
    try:
        r = Lifetime._stripe("checkout/sessions", fields)
    except Exception as e:
        print("Team checkout failed: %r" % (e,))
        return C.fail("We couldn't reach the payment page. Please try again in a minute.")
    url = str(r.get("url") or "") if isinstance(r, dict) else ""
    sid = str(r.get("id") or "") if isinstance(r, dict) else ""
    if not url.startswith("https://") or not re.fullmatch(r"cs_(live|test)_\w+", sid):
        return C.fail("We couldn't reach the payment page.")
    app_tables.team_orders.add_row(user=me, session=sid, seats=SEATS, price=PRICE, created=C.now())
    return C.ok(url=url)


@anvil.server.callable(require_user=True)
def admin_teams():
    """Counts only: an admin sees how many teams there are, never their recordings."""
    C.require_admin()
    if not Team.ready():
        return {"ready": False, "teams": 0, "licensed": 0, "reps": 0}
    teams = list(app_tables.teams.search())
    return {"ready": True, "teams": len(teams), "licensed": len([t for t in teams if team_licensed(t)]),
            "reps": len(app_tables.team_members.search(role="rep"))}


@anvil.server.callable(require_user=True)
def admin_team_grant(email, on=True):
    """Give a manager's team the team pack for free, or take that gift back."""
    C.require_admin()
    user = app_tables.users.get(email=C.text(email, 200).lower())
    m = Team.membership(user) if user is not None else None
    if m is None or m["role"] != "manager":
        return C.fail("Nobody with that email runs a team here.")
    m["team"].update(licence="granted" if on else "")
    return C.ok(teams=admin_teams())
