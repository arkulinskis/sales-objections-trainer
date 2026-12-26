"""Demo content: three fictional sales people with a few weeks of practice on the free objections, so Admin's
numbers and the app's tables aren't empty for the first visitors. The pack itself is content, not demo data.
Loaded the first time anyone opens an objection (ensure_loaded); removed or reloaded from Admin -> Demo data.

Demo users have is_demo=True and @example.com emails; they can't sign in (no password). Every demo row is flagged
is_demo=True, so remove() deletes exactly what load() added.
"""
import datetime as dt

import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import pack_public as P

DEMO_USERS = [
    ("Maya Chen", "maya.demo@example.com"),
    ("Theo Martin", "theo.demo@example.com"),
    ("Ines Ozola", "ines.demo@example.com"),
]
# (user index, free objection index, ratings oldest first, note)
DEMO_PRACTICE = [
    (0, 0, ["missed", "close", "nailed"], "Ask the CFO to confirm the churn number BEFORE doing the maths. Then it's their math."),
    (0, 1, ["close", "nailed"], "Say 'not an opening bid' slowly. Then offer two levers, never a discount."),
    (0, 3, ["missed"], ""),
    (1, 2, ["close", "close", "nailed"], "Offer to help the champion present, don't ask to go over their head."),
    (1, 4, ["nailed", "nailed"], ""),
    (1, 8, ["missed", "close"], "Bid validity: trade the extension for an index clause, don't just say yes."),
    (2, 5, ["missed", "missed", "close"], "Build vs buy: total cost of year two and three, maintenance and on-call."),
    (2, 6, ["close"], ""),
    (2, 9, ["nailed"], "Milestones only is fine if acceptance has a time limit: ten business days, then deemed accepted."),
]
# Tables that hold demo rows (each has an is_demo column). Children before parents.
DEMO_TABLES = ["attempts", "practice", "notes"]


def state():
    return C.get_setting("demo", "never")  # "never" | "loaded" | "removed"


def ensure_loaded():
    """Called from get_objection: loads the demo once, unless an admin removed it."""
    if state() == "never":
        _first_load()


@tables.in_transaction
def _first_load():
    """Two first visitors at once must not load it twice: look again inside the transaction."""
    if state() == "never":
        load()


def load():
    remove(remember=False)
    free = [o["id"] for o in P.ITEMS if o.get("free")]
    users = []
    for name, email in DEMO_USERS:
        u = app_tables.users.get(email=email) or app_tables.users.add_row(email=email, enabled=False)
        u.update(display_name=name, is_demo=True, signed_up=C.now() - dt.timedelta(days=30))
        users.append(u)
    for who, k, ratings, note in DEMO_PRACTICE:
        if k >= len(free):
            continue
        oid, u = free[k], users[who]
        box = 0
        for i, r in enumerate(ratings):
            when = C.now() - dt.timedelta(days=3 * (len(ratings) - i), hours=who)
            app_tables.attempts.add_row(user=u, oid=oid, rating=r, seconds=30 + 7 * i, mode="drill", when=when, is_demo=True)
            box = min(5, box + 1) if r == "nailed" else (max(1, box) if r == "close" else 1)
        app_tables.practice.add_row(user=u, oid=oid, box=box, due=C.now() + dt.timedelta(days=box), reps=len(ratings),
                                    last_rating=ratings[-1], last_at=C.now() - dt.timedelta(days=3), starred=box >= 3,
                                    is_demo=True)
        if note:
            app_tables.notes.add_row(user=u, oid=oid, text=note, updated=C.now() - dt.timedelta(days=2), is_demo=True)
    C.set_setting("demo", "loaded")
    return counts()


def remove(remember=True):
    for name in DEMO_TABLES:
        for r in getattr(app_tables, name).search(is_demo=True):
            r.delete()
    for u in app_tables.users.search(is_demo=True):
        u.delete()
    if remember:
        C.set_setting("demo", "removed")
    return counts()


def counts():
    out = {"users": len(app_tables.users.search(is_demo=True))}
    for name in DEMO_TABLES:
        out[name] = len(getattr(app_tables, name).search(is_demo=True))
    return out
