"""Objections outside the English 1,000, all opened by the same Drill page:

    WK-001 ...  six written for "Objection of the week": free, in extra_public.py
    FR-001 ...  the Québec French library: five free in extra_public.py, the paid rest in the pack_extra table
                (Admin -> Pack imports french-pack.json; the numbers on the page count what is really there)
    T-XXXXXX    a team's own objections (Team.py): private to that team, never part of the pack

find(oid, user) -> the teaser this person may know about, or None. may_hear / details / audio follow the same ids.
"""
import datetime as dt

import anvil.server
import anvil.users
from anvil.tables import app_tables

from . import Audio, Team
from . import common as C
from . import extra_public as X
from . import pack_public as P

BY_ID = {o["id"]: o for o in X.ITEMS}
WEEKLY = [o["id"] for o in X.ITEMS if o["id"].startswith("WK-")] + [o["id"] for o in P.ITEMS if o.get("free")]
FIRST_MONDAY = dt.date(2026, 12, 28)   # the calendar starts here and goes round the stock in this order
TEASER_KEYS = ("deal", "medium", "persona", "stage", "level", "situation", "objection", "cat")
DETAIL_KEYS = ("response", "techniques", "why", "next_step", "avoid", "tip")


def ready():
    """False until the new tables exist (Anvil adds them once the admin accepts the Schema Mismatch)."""
    return hasattr(app_tables, "pack_extra")


def is_extra(oid):
    return str(oid).startswith(("WK-", "FR-", "T-"))


def find(oid, user):
    oid = str(oid)
    if oid in BY_ID:
        return dict(BY_ID[oid])
    if oid.startswith("FR-") and ready():
        row = app_tables.pack_extra.get(oid=oid)
        return dict(row["teaser"]) if row else None
    if oid.startswith("T-"):
        row = Team.item_row(oid, user)
        return Team.item_teaser(row) if row else None
    return None


def details(oid, user):
    if oid in X.FREE:
        return dict(X.FREE[oid])
    if oid.startswith("FR-") and ready():
        row = app_tables.pack_extra.get(oid=oid)
        return {k: (row["details"] or {}).get(k) for k in DETAIL_KEYS} if row else None
    if oid.startswith("T-"):
        row = Team.item_row(oid, user)
        return Team.item_details(row) if row else None
    return None


def audio(oid, user):
    if oid in BY_ID:
        return Audio.free_urls(oid)
    if oid.startswith("FR-") and ready():
        row = app_tables.pack_extra.get(oid=oid)
        return Audio.paid_urls(oid) if row and row["clip"] else None
    return None


# ------------------------------------------------------------------------------------------------ French
def french_items():
    """Every French teaser that is really here: the free five, then the imported ones."""
    out = {o["id"]: dict(o) for o in X.ITEMS if o.get("lang") == "fr-CA"}
    if ready():
        for r in app_tables.pack_extra.search(lang="fr-CA"):
            if r["oid"] not in out:
                out[r["oid"]] = dict(r["teaser"], clip=bool(r["clip"]))
    return [out[k] for k in sorted(out)]


@anvil.server.callable
def get_french():
    from . import Pack
    items = french_items()
    return {"items": items, "free": len([o for o in items if o.get("free")]), "total": len(items),
            "has_pack": Pack.has_pack(anvil.users.get_user())}


def import_french(items):
    """Replace the paid French ones with the items of french-pack.json (the free five stay in the code)."""
    if not ready():
        return C.fail("The new tables aren't there yet. Accept the Schema Mismatch in the Anvil editor first.")
    good = []
    for it in items if isinstance(items, list) else []:
        oid = it.get("id") if isinstance(it, dict) else None
        if not isinstance(oid, str) or not oid.startswith("FR-") or oid in BY_ID or not isinstance(it.get("response"), str):
            continue
        t = {k: it.get(k) for k in TEASER_KEYS}
        t.update(id=oid[:12], free=False, lang="fr-CA", tech=[x for x in it.get("techniques") or [] if isinstance(x, str)][:3])
        d = {k: it.get(k) for k in DETAIL_KEYS}
        d["techniques"] = t["tech"]
        good.append({"oid": oid[:12], "lang": "fr-CA", "teaser": t, "details": d, "clip": bool(it.get("clip")),
                     "updated": C.now()})
    if not good:
        return C.fail("No French answers found in that file. Use french-pack.json from the private pack folder.")
    for r in app_tables.pack_extra.search(lang="fr-CA"):
        r.delete()
    app_tables.pack_extra.add_rows(good)
    return C.ok(imported=len(good), skipped=len(items) - len(good), french=True)


# ------------------------------------------------------------------------------------------------ the week
def week_start(day):
    return day - dt.timedelta(days=day.weekday())


def week_oid(day):
    """Which objection belongs to the week of this day: an admin's pick for that week, else the calendar."""
    start = week_start(day)
    pick = C.get_setting("week_pick")
    if isinstance(pick, dict) and pick.get("week") == start.isoformat() and pick.get("oid") in WEEKLY:
        return pick["oid"]
    return WEEKLY[((start - FIRST_MONDAY).days // 7) % len(WEEKLY)]


@anvil.server.callable
def get_week():
    """The objection of the week, for anyone. Only ever one of the free ones."""
    today = C.now().date()
    start = week_start(today)
    oid = week_oid(today)
    o = dict(BY_ID.get(oid) or next(x for x in P.ITEMS if x["id"] == oid))
    d = X.FREE.get(oid) or P.FREE[oid]
    return {"item": o, "details": dict(d), "audio": Audio.free_urls(oid), "from": start.isoformat(),
            "to": (start + dt.timedelta(days=6)).isoformat(), "stock": len(WEEKLY)}


@anvil.server.callable(require_user=True)
def admin_week():
    C.require_admin()
    start = week_start(C.now().date())
    names = {o["id"]: o["objection"] for o in P.ITEMS if o["id"] in WEEKLY}
    names.update({k: BY_ID[k]["objection"] for k in WEEKLY if k in BY_ID})
    return {"now": week_oid(start), "stock": [{"id": k, "text": names[k]} for k in WEEKLY],
            "next": [{"from": (start + dt.timedelta(days=7 * i)).isoformat(), "id": week_oid(start + dt.timedelta(days=7 * i))}
                     for i in range(4)]}


@anvil.server.callable(require_user=True)
def admin_week_pick(oid):
    """Put one free objection up for this week ('' = back to the calendar)."""
    C.require_admin()
    oid = C.text(oid, 12)
    if oid and oid not in WEEKLY:
        return C.fail("Only the free objections can be the objection of the week.")
    C.set_setting("week_pick", {"week": week_start(C.now().date()).isoformat(), "oid": oid} if oid else None)
    return C.ok(week=admin_week())


# ------------------------------------------------------------------------------------------------ chain mode
@anvil.server.callable
def get_chain(oid):
    """The follow-up lines for one objection you may practise. The ten free ones have their own; the rest share one
    general set."""
    from . import Pack, chain_data
    user = anvil.users.get_user()
    oid = C.text(oid, 12)
    o = Pack.find(oid, user)
    if o is None:
        return C.fail("That objection doesn't exist.")
    if not Pack.may_hear(user, oid):
        return C.fail("That objection is part of the full pack.")
    own = oid in chain_data.CHAINS
    c = chain_data.CHAINS[oid] if own else chain_data.GENERIC
    base = "_/theme/vo/chain/%s-" % (oid if own else "any")
    english = o.get("lang", "en") == "en"

    def line(key):
        return {"text": c["second"].get(key) or c["third"][key], "url": base + key + ".mp3"}
    return C.ok(item=o, own=own, english=english, aim=c["aim"], moves=chain_data.MOVES,
                second={k: line(k) for k in c["second"]}, third={k: line(k) for k in c["third"]},
                long={"text": chain_data.LONG, "url": "_/theme/vo/chain/long.mp3"},
                fast={"text": chain_data.FAST, "url": "_/theme/vo/chain/fast.mp3"},
                audio=Pack.audio_of(oid, user))


# ------------------------------------------------------------------------------------------------ warm-up + teasers
@anvil.server.callable
def get_warmup():
    """Three to say out loud before a call: one that is due, one you haven't tried, one of your team's own. Guests and
    new accounts get free ones. The choice changes with the day, not with every click."""
    from . import Pack, Practice
    user = anvil.users.get_user()
    day = C.now().date().toordinal()
    picks = []

    def add(oid, why):
        if oid and oid not in [p["id"] for p in picks] and len(picks) < 3:
            picks.append({"id": oid, "why": why})
    has = Pack.has_pack(user)
    tried = set()
    if user is not None:
        rows = [p for p in app_tables.practice.search(user=user) if (p["reps"] or 0) > 0]
        tried = {p["oid"] for p in rows}
        due = sorted([p for p in rows if p["due"] and Practice._aware(p["due"]) <= C.now()], key=lambda p: p["due"])
        for p in due:
            if Pack.may_hear(user, p["oid"]):
                add(p["oid"], "Due for review")
                break
        own = Team.item_ids(user)
        if own:
            fresh = [i for i in own if i not in tried] or own
            add(fresh[day % len(fresh)], "Your company's own")
    pool = [o["id"] for o in P.ITEMS if (has or o.get("free")) and o["id"] not in tried]
    step = 37 if len(pool) > 100 else 3
    for i in range(3):
        if pool:
            add(pool[(day * step + i * step) % len(pool)], "New to you" if user is not None else "One of the free ten")
    free = [o["id"] for o in P.ITEMS if o.get("free")]
    for i in range(len(free)):
        add(free[(day + i) % len(free)], "Worth another go")
    items = [dict(Pack.find(p["id"], user), why=p["why"]) for p in picks]
    return {"items": items}


@anvil.server.callable
def get_teasers(oids):
    """Teasers for extra ids a list shows (Today, Review): only the ones this person may still know about."""
    user = anvil.users.get_user()
    out = []
    for oid in (oids if isinstance(oids, list) else [])[:200]:
        o = find(C.text(oid, 12), user) if is_extra(oid) else None
        if o:
            out.append(o)
    return {"items": out}
