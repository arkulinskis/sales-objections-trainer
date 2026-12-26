"""Teams: one manager, reps who join with a code, and only what each rep chooses to send.

What the manager can see: the names people typed when they joined, recordings a rep sent on purpose, and the weeks a rep
asked to have signed off. What nobody can see: practice history, ratings, notes, or takes that weren't sent (those never
leave the rep's browser). There are no scores. A rep sees every comment and every measure the manager sees.

Who gets in: every function below starts from the caller's own membership row (_mine) and reads only that team's rows.
Leaving or being removed deletes the person's sent recordings, their comments, votes and sign-offs at once.
Limits: MAX_BYTES and MAX_SECONDS per recording, MAX_TAKES live per rep, KEEP_DAYS then deleted (SHELF_DAYS on the shelf).
"""
import datetime as dt
import random

import anvil
import anvil.server
import anvil.users
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C

FREE_REPS = 2
MAX_BYTES = 3 * 1024 * 1024
MAX_SECONDS = 125
MAX_TAKES = 30
KEEP_DAYS = 60
SHELF_DAYS = 365
MAX_ITEMS = 60
MAX_COMMENTS = 40
ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
WEEKS: list = [
    {"n": 1, "title": "Meet the objections", "goal": "Practise 10 different objections out loud.",
     "needs": [["distinct", 10, "different objections practised"]]},
    {"n": 2, "title": "Say it better the second time", "goal": "Go back to the ones you missed until four feel right.",
     "needs": [["attempts", 25, "answers in total"], ["nailed", 4, "objections you rated Nailed it"]]},
    {"n": 3, "title": "Your company's own", "goal": "Learn what your buyers really say, and hold three calls that push back.",
     "needs": [["own", 5, "of your company's own objections"], ["chains", 3, "chains of three"]]},
    {"n": 4, "title": "Get heard", "goal": "Send two answers to your manager and use the comments.",
     "needs": [["sent", 2, "recordings sent"], ["nailed", 8, "objections you rated Nailed it"]]},
    {"n": 5, "title": "Ready for live calls", "goal": "Your manager plays the buyer for ten minutes, face to face or on a call.",
     "needs": []},
]


def ready():
    return hasattr(app_tables, "teams") and hasattr(app_tables, "team_members")


def _aware(v):
    return v.replace(tzinfo=dt.timezone.utc) if v is not None and v.tzinfo is None else v


# ------------------------------------------------------------------------------------------------ membership
def membership(user):
    """This person's team_members row, or None."""
    if user is None or not ready():
        return None
    rows = list(app_tables.team_members.search(user=user))
    return rows[0] if rows else None


def _mine(manager=False):
    """(user, membership row) of the caller; raises when they aren't in a team (or don't run it)."""
    user = C.require_user()
    m = membership(user)
    if m is None:
        raise anvil.server.PermissionDenied("You aren't in a team.")
    if manager and m["role"] != "manager":
        raise anvil.server.PermissionDenied("Only the team's manager can do that.")
    return user, m


def licensed(team):
    from . import TeamSales
    return TeamSales.team_licensed(team)


def has_seat(user):
    """Does this person's team hold the team pack? (Pack.has_pack asks this.)"""
    m = membership(user)
    return bool(m is not None and licensed(m["team"]))


def rep_limit(team):
    from . import TeamSales
    return TeamSales.SEATS if licensed(team) else FREE_REPS


def _code():
    r = random.SystemRandom()
    while True:
        code = "".join(r.choice(ALPHABET) for _ in range(8))
        if app_tables.teams.get(code=code) is None:
            return code


def _clean_name(name):
    name = C.text(name, 40)
    return name if len(name) >= 2 and "@" not in name else ""


@anvil.server.callable(require_user=True)
def team_create(team_name, my_name):
    user = C.require_user()
    team_name, my_name = C.text(team_name, 50), _clean_name(my_name)
    if len(team_name) < 2:
        return C.fail("Give the team a name.")
    if not my_name:
        return C.fail("Type the name your team knows you by (not an email address).")
    if C.rate_limited("team_create", 5, 3600):
        return C.fail("Please wait a while before starting another team.")
    return _create(user, team_name, my_name)


@tables.in_transaction
def _create(user, team_name, my_name):
    if membership(user) is not None:
        return C.fail("You are already in a team. Leave it first.")
    team = app_tables.teams.add_row(name=team_name, owner=user, code=_code(), licence="", seats=0, created=C.now())
    app_tables.team_members.add_row(team=team, user=user, name=my_name, role="manager", joined=C.now())
    return C.ok()


@anvil.server.callable
def team_peek(code):
    """What an invite says before you join: the team's name and who runs it."""
    if C.rate_limited("team_peek", 20, 3600):
        return C.fail("Too many codes tried. Please wait an hour.")
    code = C.text(code, 12).upper().replace("-", "")
    team = app_tables.teams.get(code=code) if ready() and len(code) == 8 else None
    if team is None:
        return C.fail("That code doesn't open a team. Ask your manager for a new link.")
    boss = app_tables.team_members.get(team=team, role="manager")
    return C.ok(name=team["name"], manager=boss["name"] if boss else "", code=code)


@anvil.server.callable(require_user=True)
def team_join(code, my_name):
    user = C.require_user()
    if C.rate_limited("team_join", 12, 3600):
        return C.fail("Too many tries. Please wait an hour.")
    my_name = _clean_name(my_name)
    if not my_name:
        return C.fail("Type the name your team knows you by (not an email address).")
    return _join(user, C.text(code, 12).upper().replace("-", ""), my_name)


@tables.in_transaction
def _join(user, code, my_name):
    team = app_tables.teams.get(code=code) if len(code) == 8 else None
    if team is None:
        return C.fail("That code doesn't open a team. Ask your manager for a new link.")
    m = membership(user)
    if m is not None:
        return C.ok(already=True) if m["team"] == team else C.fail("You are already in a team. Leave it first.")
    reps = [r for r in app_tables.team_members.search(team=team) if r["role"] == "rep"]
    if len(reps) >= rep_limit(team):
        return C.fail("This team is full. Ask your manager to make room.")
    app_tables.team_members.add_row(team=team, user=user, name=my_name, role="rep", joined=C.now())
    return C.ok(already=False)


def _delete_take(t):
    for r in app_tables.take_comments.search(take=t):
        r.delete()
    for r in app_tables.take_votes.search(take=t):
        r.delete()
    t.delete()


def _delete_member(m):
    for t in app_tables.team_takes.search(member=m):
        _delete_take(t)
    for r in app_tables.ramp_weeks.search(member=m):
        r.delete()
    mine = {t.get_id() for t in app_tables.team_takes.search(team=m["team"])}
    for r in app_tables.take_votes.search(user=m["user"]):
        if r["take"] is not None and r["take"].get_id() in mine:
            r.delete()
    m.delete()


@anvil.server.callable(require_user=True)
def team_leave():
    user, m = _mine()
    if m["role"] == "manager":
        return C.fail("You run this team. Close the team instead.")
    _delete_member(m)
    return C.ok()


@anvil.server.callable(require_user=True)
def team_remove(member_id):
    user, me = _mine(manager=True)
    m = C.row_by_id(app_tables.team_members, member_id)
    if m is None or m["team"] != me["team"] or m["role"] == "manager":
        return C.fail("That person isn't in your team.")
    _delete_member(m)
    return C.ok()


@anvil.server.callable(require_user=True)
def team_close():
    """The manager closes the team: every recording, comment, vote, sign-off and own objection goes."""
    user, me = _mine(manager=True)
    team = me["team"]
    for r in app_tables.team_items.search(team=team):
        r.delete()
    for m in list(app_tables.team_members.search(team=team)):
        _delete_member(m)
    team.delete()
    return C.ok()


@anvil.server.callable(require_user=True)
def team_new_code():
    user, me = _mine(manager=True)
    me["team"]["code"] = _code()
    return C.ok(code=me["team"]["code"])


@anvil.server.callable(require_user=True)
def team_rename(team_name, my_name):
    user, me = _mine()
    my_name = _clean_name(my_name)
    if not my_name:
        return C.fail("Type the name your team knows you by (not an email address).")
    me["name"] = my_name
    if me["role"] == "manager":
        team_name = C.text(team_name, 50)
        if len(team_name) < 2:
            return C.fail("Give the team a name.")
        me["team"]["name"] = team_name
    return C.ok()


# ------------------------------------------------------------------------------------------------ the list the manager gives out
MAX_LIST = 10


def _list_of(team, user, boss):
    """The team's current list. A rep also sees which ones they have practised since it was set; the manager isn't told."""
    from . import Pack
    a = team["assigned"] if isinstance(team["assigned"], dict) else {}
    done = set()
    if a and not boss:
        done = {x["oid"] for x in app_tables.attempts.search(user=user) if x["when"] and C.iso(_aware(x["when"])) >= a["set"]}
    items = []
    for oid in a.get("ids") or []:
        o = Pack.find(oid, user)
        if o:
            items.append(dict(o, done=oid in done))
    return {"items": items, "note": a.get("note") or "", "set": a.get("set") or ""}


@anvil.server.callable(require_user=True)
def team_assign(ids, note=""):
    """The manager gives the team up to ten objections. Only ones every rep can really open."""
    from . import Pack
    user, me = _mine(manager=True)
    ids = [C.text(i, 12) for i in ids] if isinstance(ids, (list, tuple)) else []
    ids = [i for n, i in enumerate(ids) if i not in ids[:n]]
    if len(ids) > MAX_LIST:
        return C.fail("Ten at most. A short list gets practised.")
    full = licensed(me["team"])
    for oid in ids:
        o = Pack.find(oid, user)
        if o is None:
            return C.fail("One of those objections doesn't exist any more.")
        if not (full or o.get("free") or o.get("team")):
            return C.fail("Your reps can't open %s: it needs the team pack." % oid)
    me["team"]["assigned"] = {"ids": ids, "note": C.text(note, 200), "set": C.iso(C.now())} if ids else {}
    return C.ok()


# ------------------------------------------------------------------------------------------------ the page
def purge(team=None):
    """Delete recordings past their end date (called when a team page opens, and hourly for everyone's)."""
    now = C.now()
    if team is None:
        last = C.get_setting("takes_purged")
        if last and (now - dt.datetime.fromisoformat(last)).total_seconds() < 3600:
            return 0
        C.set_setting("takes_purged", now.isoformat())
        rows = list(app_tables.team_takes.search())
    else:
        rows = list(app_tables.team_takes.search(team=team))
    old = [t for t in rows if _aware(t["expires"]) <= now]
    for t in old:
        _delete_take(t)
    return len(old)


def _votes(t):
    return len(app_tables.take_votes.search(take=t))


def _take_dict(t, user, comments=False):
    from . import Pack
    o = Pack.find(t["oid"], user) or {}
    out = {"id": t.get_id(), "oid": t["oid"], "objection": o.get("objection") or "An objection that was removed",
           "situation": o.get("situation") or "", "name": t["member"]["name"], "mine": t["user"] == user,
           "seconds": t["seconds"] or 0, "measures": t["measures"] or {}, "message": t["message"] or "",
           "created": C.iso(t["created"]), "expires": C.iso(t["expires"]), "shelf": t["shelf"] or "",
           "heard": bool(t["heard_at"]), "votes": _votes(t) if t["shelf"] == "on" else 0,
           "voted": app_tables.take_votes.get(take=t, user=user) is not None,
           "n_comments": len(app_tables.take_comments.search(take=t))}
    if t["user"] == user:
        seen = _aware(t["rep_seen"])
        out["new_comments"] = len([c for c in app_tables.take_comments.search(take=t) if c["user"] != user
                                   and (seen is None or _aware(c["created"]) > seen)])
    if comments:
        out["comments"] = [{"id": c.get_id(), "name": c["name"], "at": c["at"] or 0, "text": c["text"],
                            "when": C.iso(c["created"]), "mine": c["user"] == user}
                           for c in sorted(app_tables.take_comments.search(take=t), key=lambda c: (c["at"] or 0, c["created"]))]
    return out


def _live(rows):
    now = C.now()
    return sorted([t for t in rows if _aware(t["expires"]) > now], key=lambda t: t["created"], reverse=True)


@anvil.server.callable(require_user=True)
def get_team():
    """The Team page. {team: None} when you aren't in one."""
    from . import TeamSales
    user = C.require_user()
    if not ready():
        return {"team": None, "ready": False, "offer": TeamSales.offer(user)}
    m = membership(user)
    if m is None:
        return {"team": None, "ready": True, "offer": TeamSales.offer(user), "name": user["display_name"] or ""}
    team, boss = m["team"], m["role"] == "manager"
    purge(team)
    members = sorted(app_tables.team_members.search(team=team), key=lambda r: (r["role"] != "manager", r["joined"]))
    takes = _live(app_tables.team_takes.search(team=team))
    inbox = takes if boss else [t for t in takes if t["user"] == user]
    shelf = sorted([_take_dict(t, user) for t in takes if t["shelf"] == "on"], key=lambda d: (-d["votes"], d["created"]))
    asks = [r for r in app_tables.ramp_weeks.search(team=team) if r["status"] == "asked"] if boss else []
    return {"ready": True, "offer": TeamSales.offer(user),
            "team": {"name": team["name"], "code": team["code"] if boss else "", "manager": boss, "my_name": m["name"],
                     "licensed": licensed(team), "limit": rep_limit(team), "free_reps": FREE_REPS,
                     "reps": len([x for x in members if x["role"] == "rep"])},
            "members": [{"id": x.get_id() if boss else "", "name": x["name"], "role": x["role"], "me": x["user"] == user,
                         "joined": C.iso(x["joined"])} for x in members],
            "takes": [_take_dict(t, user) for t in inbox[:200]], "shelf": shelf,
            "items": [item_teaser(r) for r in sorted(app_tables.team_items.search(team=team), key=lambda r: r["created"])],
            "asks": [_ramp_dict(r) for r in asks], "list": _list_of(team, user, boss),
            "rules": {"keep": KEEP_DAYS, "shelf": SHELF_DAYS, "max": MAX_TAKES, "seconds": 120}}


def badge(user):
    """For Today: what is waiting in the team, in numbers."""
    m = membership(user)
    if m is None:
        return None
    out: dict = {"name": m["team"]["name"], "manager": m["role"] == "manager", "manager_name": "", "to_hear": 0, "comments": 0,
                 "asks": 0, "wanted": 0, "todo": 0}
    boss = app_tables.team_members.get(team=m["team"], role="manager")
    out["manager_name"] = boss["name"] if boss else ""
    if out["manager"]:
        out["to_hear"] = len([t for t in _live(app_tables.team_takes.search(team=m["team"])) if not t["heard_at"] and t["user"] != user])
        out["asks"] = len(app_tables.ramp_weeks.search(team=m["team"], status="asked"))
    else:
        out["todo"] = len([i for i in _list_of(m["team"], user, False)["items"] if not i["done"]])
    for t in _live(app_tables.team_takes.search(member=m)):
        seen = _aware(t["rep_seen"])
        out["wanted"] += 1 if t["shelf"] == "asked" else 0
        out["comments"] += len([c for c in app_tables.take_comments.search(take=t) if c["user"] != user
                                and (seen is None or _aware(c["created"]) > seen)])
    return out


# ------------------------------------------------------------------------------------------------ sent recordings
def _is_audio(b):
    return (b[:4] == b"\x1aE\xdf\xa3" or b[4:8] == b"ftyp" or b[:4] == b"OggS" or b[:3] == b"ID3"
            or (b[:4] == b"RIFF" and b[8:12] == b"WAVE") or (len(b) > 1 and b[0] == 0xFF and b[1] & 0xE0 == 0xE0))


def _measures(raw):
    """Only the plain numbers the page measured (seconds and counts); anything else is dropped."""
    out: dict = {}
    for k in ("wait", "talk", "longest", "pauses", "total"):
        v = raw.get(k) if isinstance(raw, dict) else None
        if isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 600:
            out[k] = round(float(v), 1)
    return out


@anvil.server.callable(require_user=True)
def take_send(oid, media, seconds, measures=None, message=""):
    """The rep pressed send. The recording goes to their team's manager, nobody else."""
    from . import Pack
    user, m = _mine()
    oid = C.text(oid, 12)
    if not Pack.may_hear(user, oid):
        return C.fail("That objection isn't open to you.")
    if C.rate_limited("take_send", 30, 3600):
        return C.fail("That's a lot of recordings for one hour. Please wait a little.")
    data = media.get_bytes() if media is not None and hasattr(media, "get_bytes") else b""
    if not data or not _is_audio(data):
        return C.fail("That recording couldn't be read. Record it again and send the new one.")
    if len(data) > MAX_BYTES:
        return C.fail("That recording is too big to send. Keep it under two minutes.")
    try:
        seconds = round(float(seconds or 0), 1)
    except (TypeError, ValueError):
        seconds = 0
    if not 0 < seconds <= MAX_SECONDS:
        return C.fail("Recordings can be up to two minutes long.")
    if len(_live(app_tables.team_takes.search(member=m))) >= MAX_TAKES:
        return C.fail("You have %d recordings with your team, which is the most it keeps. Delete one first." % MAX_TAKES)
    kind = str(getattr(media, "content_type", "") or "audio/webm")
    clip = anvil.BlobMedia(kind if kind.startswith(("audio/", "video/")) else "audio/webm", data, name="answer")
    now = C.now()
    t = app_tables.team_takes.add_row(
        team=m["team"], member=m, user=user, oid=oid, clip=clip, seconds=seconds, measures=_measures(measures),
        message=C.text(message, 300), created=now, expires=now + dt.timedelta(days=KEEP_DAYS), shelf="", rep_seen=now)
    return C.ok(id=t.get_id())


def _take(take_id, listen=False):
    """(user, my membership, take) when I may open it: the speaker, the team's manager, or (listen only) a teammate
    when it is on the shelf. Anything else is "gone", so ids can't be probed."""
    user, m = _mine()
    t = C.row_by_id(app_tables.team_takes, take_id)
    if t is None or t["team"] != m["team"] or _aware(t["expires"]) <= C.now():
        return user, m, None
    if t["user"] == user or m["role"] == "manager" or (listen and t["shelf"] == "on"):
        return user, m, t
    return user, m, None


GONE = "That recording is no longer here."


@anvil.server.callable(require_user=True)
def take_open(take_id):
    """One recording with its comments. Opening your own marks its comments as read."""
    if membership(C.require_user()) is None:   # not in a team (any more): the same words as for a deleted one
        return C.fail(GONE)
    user, m, t = _take(take_id, listen=True)
    if t is None:
        return C.fail(GONE)
    private = t["user"] == user or m["role"] == "manager"
    d = _take_dict(t, user, comments=private)
    if not private:
        d.update(message="", measures={}, n_comments=0)
    if t["user"] == user:
        t["rep_seen"] = C.now()
    elif m["role"] == "manager" and not t["heard_at"]:
        t["heard_at"] = C.now()
    d["may_comment"] = private
    d["manager"] = m["role"] == "manager"
    return C.ok(take=d)


@anvil.server.callable(require_user=True)
def take_clip(take_id):
    """The sound itself, only through this check (the table is closed to the browser)."""
    user, m, t = _take(take_id, listen=True)
    if t is None or t["clip"] is None:
        return None
    return anvil.BlobMedia(t["clip"].content_type, t["clip"].get_bytes(), name="answer")


@anvil.server.callable(require_user=True)
def take_comment(take_id, at, text):
    user, m, t = _take(take_id)
    if t is None:
        return C.fail(GONE)
    text = C.text(text, 500, multiline=True)
    if not text:
        return C.fail("Write the comment first.")
    if len(app_tables.take_comments.search(take=t)) >= MAX_COMMENTS:
        return C.fail("This recording has all the comments it can hold.")
    try:
        at = max(0.0, min(float(t["seconds"] or 0), round(float(at or 0), 1)))
    except (TypeError, ValueError):
        at = 0.0
    app_tables.take_comments.add_row(take=t, user=user, name=m["name"], at=at, text=text, created=C.now())
    if t["user"] == user:
        t["rep_seen"] = C.now()
    return C.ok(take=_take_dict(t, user, comments=True))


@anvil.server.callable(require_user=True)
def take_comment_delete(comment_id):
    user, m = _mine()
    c = C.row_by_id(app_tables.take_comments, comment_id)
    if c is None or c["user"] != user or c["take"] is None or c["take"]["team"] != m["team"]:
        return C.fail("That comment isn't yours to delete.")
    t = c["take"]
    c.delete()
    return C.ok(take=_take_dict(t, user, comments=True))


@anvil.server.callable(require_user=True)
def take_delete(take_id):
    """The speaker or the manager deletes it, for everyone."""
    user, m, t = _take(take_id)
    if t is None:
        return C.fail(GONE)
    _delete_take(t)
    return C.ok()


# ------------------------------------------------------------------------------------------------ best answers shelf
@anvil.server.callable(require_user=True)
def take_shelf(take_id, action):
    """The shelf needs both people. Speaker: offer, accept, take_back. Manager: ask, put_up, take_down."""
    user, m, t = _take(take_id)
    if t is None:
        return C.fail(GONE)
    mine, boss, now = t["user"] == user, m["role"] == "manager", t["shelf"] or ""
    new = None
    if mine and action == "take_back" and now:
        new = ""
    elif mine and action == "offer" and now == "":
        new = "on" if boss else "offered"
    elif mine and action == "accept" and now == "asked":
        new = "on"
    elif boss and not mine and action == "ask" and now == "":
        new = "asked"
    elif boss and not mine and action == "put_up" and now == "offered":
        new = "on"
    elif boss and not mine and action == "take_down" and now:
        new = ""
    if new is None:
        return C.fail("That can't be done now. Open the recording again to see where it stands.")
    if new == "on":
        t.update(shelf="on", shelf_at=C.now(), expires=C.now() + dt.timedelta(days=SHELF_DAYS))
    else:
        if now == "on":
            for v in app_tables.take_votes.search(take=t):
                v.delete()
            t["expires"] = max(_aware(t["created"]) + dt.timedelta(days=KEEP_DAYS), C.now() + dt.timedelta(days=7))
        t.update(shelf=new, shelf_at=None)
    return C.ok(take=_take_dict(t, user, comments=True))


@anvil.server.callable(require_user=True)
def take_vote(take_id):
    """One vote each, on shelf recordings only, never your own. Voting again takes it back."""
    user, m, t = _take(take_id, listen=True)
    if t is None or t["shelf"] != "on":
        return C.fail(GONE)
    if t["user"] == user:
        return C.fail("You can't vote for your own answer.")
    return _vote(user, t)


@tables.in_transaction
def _vote(user, t):
    v = app_tables.take_votes.get(take=t, user=user)
    if v is not None:
        v.delete()
    else:
        app_tables.take_votes.add_row(take=t, user=user, created=C.now())
    return C.ok(voted=v is None, votes=_votes(t))


# ------------------------------------------------------------------------------------------------ the company's own objections
def item_row(oid, user):
    m = membership(user)
    return app_tables.team_items.get(oid=str(oid), team=m["team"]) if m is not None else None


def item_ids(user):
    m = membership(user)
    return [r["oid"] for r in app_tables.team_items.search(team=m["team"])] if m is not None else []


def item_teaser(r):
    d = r["data"] or {}
    return {"id": r["oid"], "objection": d.get("objection") or "", "situation": d.get("situation") or "",
            "medium": d.get("medium") or "phone", "persona": d.get("persona") or "manager", "deal": d.get("deal") or "saas",
            "stage": "discovery", "level": 1, "cat": d.get("cat") or "NEE", "tech": [], "free": False, "team": True,
            "lang": d.get("lang") or "en", "clip": r["clip"] is not None}


def item_details(r):
    d = r["data"] or {}
    return {"response": d.get("response") or "", "techniques": [], "why": d.get("why") or "", "next_step": "", "avoid": "", "tip": ""}


@anvil.server.callable(require_user=True)
def team_item_save(oid, data, media=None, drop_clip=False):
    """The manager writes (or records) an objection the company really hears. Private to the team."""
    from . import pack_public as P
    user, me = _mine(manager=True)
    data = data if isinstance(data, dict) else {}
    d = {"objection": C.text(data.get("objection"), 400), "situation": C.text(data.get("situation"), 400),
         "response": C.text(data.get("response"), 1500, multiline=True), "why": C.text(data.get("why"), 400),
         "lang": "fr-CA" if data.get("lang") == "fr-CA" else "en"}
    for k, table in (("medium", "mediums"), ("persona", "personas"), ("deal", "deals"), ("cat", "categories")):
        if data.get(k) in P.TAX[table]:
            d[k] = data[k]
    if len(d["objection"]) < 5:
        return C.fail("Write what the buyer says, word for word if you can.")
    clip = None
    if media is not None:
        b = media.get_bytes()
        if len(b) > MAX_BYTES or not _is_audio(b):
            return C.fail("That recording couldn't be used. Keep it under a minute and try again.")
        clip = anvil.BlobMedia(str(media.content_type or "audio/webm"), b, name="objection")
    row = app_tables.team_items.get(oid=C.text(oid, 12), team=me["team"]) if oid else None
    if oid and row is None:
        return C.fail("That objection was deleted.")
    if row is None:
        if len(app_tables.team_items.search(team=me["team"])) >= MAX_ITEMS:
            return C.fail("A team can keep %d objections of its own. Delete one first." % MAX_ITEMS)
        new = "T-" + "".join(random.SystemRandom().choice(ALPHABET) for _ in range(8))
        row = app_tables.team_items.add_row(team=me["team"], oid=new, data=d, clip=clip, by=user, created=C.now(), updated=C.now())
    else:
        row.update(data=d, updated=C.now())
        if clip is not None or drop_clip:
            row["clip"] = clip
    return C.ok(item=item_teaser(row))


@anvil.server.callable(require_user=True)
def team_item_get(oid):
    user, me = _mine(manager=True)
    row = app_tables.team_items.get(oid=C.text(oid, 12), team=me["team"])
    if row is None:
        return C.fail("That objection was deleted.")
    return C.ok(item=dict(item_teaser(row), **item_details(row)))


@anvil.server.callable(require_user=True)
def team_item_delete(oid):
    user, me = _mine(manager=True)
    row = app_tables.team_items.get(oid=C.text(oid, 12), team=me["team"])
    if row is None:
        return C.fail("That objection was deleted.")
    row.delete()
    return C.ok()


@anvil.server.callable(require_user=True)
def team_item_clip(oid):
    """The manager's recording of the buyer's line, for people in the team."""
    row = item_row(C.text(oid, 12), C.require_user())
    if row is None or row["clip"] is None:
        return None
    return anvil.BlobMedia(row["clip"].content_type, row["clip"].get_bytes(), name="objection")


# ------------------------------------------------------------------------------------------------ the new rep ramp plan
def _ramp_dict(r):
    return {"id": r.get_id(), "week": int(r["week"]), "name": r["member"]["name"], "status": r["status"],
            "snapshot": r["snapshot"] or [], "rep_note": r["rep_note"] or "", "manager_note": r["manager_note"] or "",
            "signed_by": r["signed_by"] or "", "asked": C.iso(r["asked_at"]), "signed": C.iso(r["signed_at"])}


def _counts(user, m):
    """The rep's own numbers since they started the plan. Only the rep sees them until they ask for a sign-off."""
    since = _aware(m["ramp_start"])
    rows = [a for a in app_tables.attempts.search(user=user) if a["when"] and since and _aware(a["when"]) >= since]
    return {"distinct": len({a["oid"] for a in rows}), "attempts": len(rows),
            "nailed": len({a["oid"] for a in rows if a["rating"] == "nailed"}),
            "own": len({a["oid"] for a in rows if str(a["oid"]).startswith("T-")}),
            "chains": len([a for a in rows if a["mode"] == "chain"]),
            "sent": len([t for t in app_tables.team_takes.search(member=m) if since and _aware(t["created"]) >= since])}


def _weeks(user, m):
    n = _counts(user, m)
    n_items = len(app_tables.team_items.search(team=m["team"]))
    out = []
    for w in WEEKS:
        needs = []
        for key, want, label in w["needs"]:
            if key == "own":
                want = min(want, n_items)
                if not want:
                    continue
            needs.append({"have": min(n[key], want), "want": want, "label": label})
        out.append({"n": w["n"], "title": w["title"], "goal": w["goal"], "needs": needs,
                    "done": all(int(x["have"]) >= int(x["want"]) for x in needs)})
    return out


@anvil.server.callable(require_user=True)
def get_ramp():
    """My plan (a rep), or what reps have asked me to sign (the manager)."""
    user, m = _mine()
    if m["role"] == "manager":
        rows = sorted(app_tables.ramp_weeks.search(team=m["team"]), key=lambda r: r["asked_at"], reverse=True)
        return {"manager": True, "rows": [_ramp_dict(r) for r in rows], "weeks": [{"n": w["n"], "title": w["title"], "goal": w["goal"]} for w in WEEKS]}
    if m["ramp_start"] is None:
        return {"manager": False, "started": None, "weeks": [{"n": w["n"], "title": w["title"], "goal": w["goal"]} for w in WEEKS]}
    signed = {int(r["week"]): _ramp_dict(r) for r in app_tables.ramp_weeks.search(member=m)}
    return {"manager": False, "started": C.iso(m["ramp_start"]), "weeks": [dict(w, sign=signed.get(w["n"])) for w in _weeks(user, m)]}


@anvil.server.callable(require_user=True)
def ramp_begin():
    user, m = _mine()
    if m["role"] == "manager":
        return C.fail("The plan is for your reps.")
    if m["ramp_start"] is None:
        m["ramp_start"] = C.now()
    return C.ok()


@anvil.server.callable(require_user=True)
def ramp_ask(week, note=""):
    """The rep asks for a sign-off. This is the moment the manager gets to see this week's counts, not before."""
    user, m = _mine()
    if m["role"] == "manager" or m["ramp_start"] is None:
        return C.fail("Start the plan first.")
    w = next((x for x in _weeks(user, m) if x["n"] == week), None)
    if w is None:
        return C.fail("That week isn't in the plan.")
    before = {int(r["week"]) for r in app_tables.ramp_weeks.search(member=m, status="signed")}
    if week > 1 and week - 1 not in before:
        return C.fail("Week %d needs its sign-off first." % (week - 1))
    if not w["done"]:
        return C.fail("Finish this week's practice first. The counts show what is left.")
    row = app_tables.ramp_weeks.get(member=m, week=week)
    if row is not None and row["status"] == "signed":
        return C.fail("That week is already signed.")
    if row is None:
        row = app_tables.ramp_weeks.add_row(team=m["team"], member=m, week=week)
    row.update(status="asked", snapshot=w["needs"], rep_note=C.text(note, 300), asked_at=C.now(), manager_note="",
               signed_by="", signed_at=None)
    return C.ok()


@anvil.server.callable(require_user=True)
def ramp_sign(row_id, signed, note=""):
    """A person signs, never the app: the manager signs the week or sends it back with a reason."""
    user, me = _mine(manager=True)
    r = C.row_by_id(app_tables.ramp_weeks, row_id)
    if r is None or r["team"] != me["team"]:
        return C.fail("That request is gone.")
    if r["status"] != "asked":
        return C.fail("That one is already answered.")
    note = C.text(note, 400)
    if not signed and not note:
        return C.fail("Say what is missing, so they know what to practise.")
    r.update(status="signed" if signed else "back", manager_note=note, signed_by=me["name"], signed_at=C.now())
    return C.ok()
