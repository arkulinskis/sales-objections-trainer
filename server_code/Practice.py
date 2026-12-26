"""Your practice: ratings (spaced repetition), notes, stars, the Today dashboard and the Review page.

Spaced repetition (Leitner boxes 1-5): after hearing the model answer you rate your own take.
  nailed -> one box up (max 5), due after BOX_DAYS of the new box
  close  -> same box (at least 1), due after half that time
  missed -> box 1, due again in 10 minutes (it comes back in the same session)
Recordings stay in the browser (IndexedDB, sot-audio.js). The one exception is a take somebody sends to their team's
manager on purpose (Team.take_send); nothing here ever sees it.
"""
import datetime as dt

import anvil.server
from anvil.tables import app_tables

from . import Pack, Team
from . import common as C

BOX_DAYS = {1: 1, 2: 3, 3: 7, 4: 16, 5: 35}
RATINGS = ("nailed", "close", "missed")
MODES = ("drill", "run", "review", "chain", "warmup")


def _aware(v):
    return v.replace(tzinfo=dt.timezone.utc) if v is not None and v.tzinfo is None else v


def _state(user, oid, create=False):
    p = app_tables.practice.get(user=user, oid=oid)
    if p is None and create:
        p = app_tables.practice.add_row(user=user, oid=oid, box=0, reps=0, starred=False, is_demo=False)
    return p


def schedule(box, rating, when):
    """(new box, due time) for a rating. Pure: tested on its own."""
    box = int(box or 0)
    if rating == "nailed":
        nb = min(5, box + 1)
        return nb, when + dt.timedelta(days=BOX_DAYS[nb])
    if rating == "close":
        nb = max(1, box)
        return nb, when + dt.timedelta(hours=BOX_DAYS[nb] * 12)
    return 1, when + dt.timedelta(minutes=10)


def _visible(rows, user):
    """Leave out rows about extras this person can't open any more (a team they left, a French one taken away).
    The rows themselves stay."""
    extra: dict = {}
    out = []
    for r in rows:
        oid = r["oid"]
        if oid not in Pack.BY_ID:
            if oid not in extra:
                extra[oid] = Pack.may_hear(user, oid)
            if not extra[oid]:
                continue
        out.append(r)
    return out


@anvil.server.callable(require_user=True)
def practice_rate(oid, rating, seconds=0, mode="drill"):
    user = C.require_user()
    oid = C.text(oid, 12)
    if rating not in RATINGS:
        return C.fail("Pick Nailed it, Close or Missed.")
    if not Pack.may_hear(user, oid):
        return C.fail("That objection is part of the full pack.")
    if C.rate_limited("rate", 400, 3600):
        return C.fail("That's a lot of practice for one hour. Take a breather.")
    try:
        seconds = max(0, min(600, int(float(seconds or 0))))
    except (TypeError, ValueError):
        seconds = 0
    when = C.now()
    p = _state(user, oid, create=True)
    box, due = schedule(p["box"], rating, when)
    p.update(box=box, due=due, reps=(p["reps"] or 0) + 1, last_rating=rating, last_at=when)
    app_tables.attempts.add_row(user=user, oid=oid, rating=rating, seconds=seconds,
                                mode=mode if mode in MODES else "drill", when=when, is_demo=False)
    return C.ok(box=box, due=C.iso(due))


@anvil.server.callable(require_user=True)
def note_save(oid, text):
    user = C.require_user()
    oid = C.text(oid, 12)
    if Pack.find(oid, user) is None:
        return C.fail("That objection doesn't exist.")
    if not Pack.may_hear(user, oid):
        return C.fail("Notes are for objections you can practise.")
    text = C.text(text, 4000, multiline=True)
    row = app_tables.notes.get(user=user, oid=oid)
    if not text:
        if row is not None:
            row.delete()
        return C.ok(saved=C.iso(C.now()), empty=True)
    if row is None:
        app_tables.notes.add_row(user=user, oid=oid, text=text, updated=C.now(), is_demo=False)
    else:
        row.update(text=text, updated=C.now())
    return C.ok(saved=C.iso(C.now()))


@anvil.server.callable(require_user=True)
def star_toggle(oid):
    user = C.require_user()
    oid = C.text(oid, 12)
    if Pack.find(oid, user) is None:
        return C.fail("That objection doesn't exist.")
    p = _state(user, oid, create=True)
    p["starred"] = not p["starred"]
    return C.ok(starred=bool(p["starred"]))


def streak(dates, today):
    """Days in a row with practice, ending today (or yesterday, so the streak isn't lost before you practise)."""
    days = set(dates)
    d = today if today in days else today - dt.timedelta(days=1)
    n = 0
    while d in days:
        n += 1
        d -= dt.timedelta(days=1)
    return n


@anvil.server.callable(require_user=True)
def get_today():
    user = C.require_user()
    now = C.now()
    rows = _visible(app_tables.practice.search(user=user), user)
    tried = [p for p in rows if (p["reps"] or 0) > 0]
    due = sorted([p for p in tried if p["due"] is not None and _aware(p["due"]) <= now], key=lambda p: p["due"])
    attempts = list(app_tables.attempts.search(user=user))
    dates = [_aware(a["when"]).date() for a in attempts if a["when"]]
    week = [a for a in attempts if a["when"] and now - _aware(a["when"]) < dt.timedelta(days=7)]
    cats: dict = {c: {"tried": 0, "mastered": 0, "total": 0} for c in Pack.P.TAX["categories"]}
    for o in Pack.P.ITEMS:
        cats[o["cat"]]["total"] += 1
    for p in tried:
        o = Pack.BY_ID.get(p["oid"])
        if o:
            cats[o["cat"]]["tried"] += 1
            if (p["box"] or 0) >= 4:
                cats[o["cat"]]["mastered"] += 1
    seen = set(p["oid"] for p in tried)
    has = Pack.has_pack(user)
    fresh = [o["id"] for o in Pack.P.ITEMS if o["id"] not in seen and (has or o.get("free"))][:200]
    notes = sorted(_visible(app_tables.notes.search(user=user), user), key=lambda n: n["updated"], reverse=True)
    return {"due": [p["oid"] for p in due][:100], "due_count": len(due), "tried": len(tried),
            "mastered": len([p for p in tried if (p["box"] or 0) >= 4]), "attempts": len(attempts),
            "week": len(week), "streak": streak(dates, now.date()), "cats": cats, "fresh": fresh,
            "has_pack": has, "notes": len(notes), "team": Team.badge(user),
            "minutes": int(sum((a["seconds"] or 0) for a in attempts) / 60),
            "recent_notes": [{"oid": n["oid"], "text": n["text"][:160], "updated": C.iso(n["updated"])}
                             for n in notes[:3]]}


@anvil.server.callable(require_user=True)
def get_review():
    user = C.require_user()
    now = C.now()
    rows = _visible(app_tables.practice.search(user=user), user)
    due = sorted([p for p in rows if (p["reps"] or 0) > 0 and p["due"] is not None and _aware(p["due"]) <= now],
                 key=lambda p: p["due"])
    soon = sorted([p for p in rows if (p["reps"] or 0) > 0 and p["due"] is not None and _aware(p["due"]) > now],
                  key=lambda p: p["due"])
    notes = sorted(_visible(app_tables.notes.search(user=user), user), key=lambda n: n["updated"], reverse=True)
    return {"due": [{"oid": p["oid"], "box": p["box"] or 0, "last": p["last_rating"] or ""} for p in due],
            "soon": [{"oid": p["oid"], "box": p["box"] or 0, "due": C.iso(p["due"])} for p in soon[:50]],
            "starred": [p["oid"] for p in rows if p["starred"]],
            "notes": [{"oid": n["oid"], "text": n["text"], "updated": C.iso(n["updated"])} for n in notes]}


@anvil.server.callable(require_user=True)
def notes_export():
    """All your notes as one Markdown text: the situation, the buyer's line, your note, and the model answer when
    you own it."""
    user = C.require_user()
    has = Pack.has_pack(user)
    out = ["# My objection notes", "", "Sales Objections Trainer, exported %s" % C.now().strftime("%d %b %Y"), ""]
    rows = sorted(app_tables.notes.search(user=user), key=lambda n: n["oid"])
    for n in rows:
        o = Pack.find(n["oid"], user)
        if not o:
            continue
        out += ["## %s: \"%s\"" % (o["id"], o["objection"]), "", "*%s*" % o["situation"], "", "**My note:** " + n["text"], ""]
        if has or o.get("free") or o.get("team"):
            d = Pack.details_of(o["id"], user)
            if d:
                out += ["**Model answer:** " + (d.get("response") or ""), ""]
    if not rows:
        out.append("No notes yet.")
    return C.ok(text="\n".join(out), count=len(rows))
