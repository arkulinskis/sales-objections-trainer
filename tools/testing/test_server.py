"""Server tests against the strict mock of Anvil (tools/testing/mock).

    python tools/testing/test_server.py          -> prints ALL OK, or the first failure

call(name, ...) runs a server function the way the browser does: by name, with require_user enforced,
and the reply must be JSON (a datetime or a row in a reply fails here, like it would break the page).
Add tests for every new server function: the happy path, bad input, and someone who isn't allowed.
"""
import datetime as dt
import importlib
import json
import os
import pathlib
import shutil
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
_tmp = pathlib.Path(tempfile.mkdtemp())
shutil.copytree(PROJECT / "server_code", _tmp / "app")
(_tmp / "app" / "__init__.py").write_text("")
os.environ["ANVIL_APP_YAML"] = str(PROJECT / "anvil.yaml")  # the mock's tables follow the app's own schema
sys.path[:0] = [str(HERE / "mock"), str(_tmp)]
import anvil.server  # noqa: E402
import anvil.users  # noqa: E402
import anvil.secrets  # noqa: E402
anvil.secrets.SECRETS["admin_emails"] = "admin@example.com"  # the App Secret, faked
from anvil.tables import app_tables as T  # noqa: E402

M = {p.stem: importlib.import_module("app." + p.stem) for p in sorted((PROJECT / "server_code").glob("*.py"))}
now = dt.datetime.now(dt.timezone.utc)


def call(name, *args):
    r = anvil.server.call(name, *args)
    json.dumps(r)  # strict: must be JSON-able
    return r


def as_user(row):
    anvil.users.CURRENT[0] = row
    anvil.server.session.use(row.get_id() if row is not None else None)


def denied(name, *args):
    try:
        call(name, *args)
    except anvil.server.PermissionDenied:
        return True
    return False


def ok(r, msg=""):
    assert isinstance(r, dict) and r.get("ok"), (msg, r)
    return r


def bad(r, msg=""):
    assert isinstance(r, dict) and r.get("ok") is False and r.get("error"), (msg, r)
    return r


def person(email, name=None, **kw):
    return T.users.add_row(email=email, enabled=True, signed_up=now, display_name=name, **kw)


# ---------------------------------------------------------------------------------- accounts
admin = person("admin@example.com", "The Admin")
ana = person("ana@example.com", "Ana")
bob = person("bob@example.com")

as_user(None)
assert call("get_me") is None
assert denied("update_profile", "X")
as_user(admin)
assert call("get_me")["is_admin"] is True, "ADMIN_EMAILS become admins on first sign-in"
as_user(ana)
me = call("get_me")
assert me["name"] == "Ana" and me["is_admin"] is False
assert ana["last_seen"] is not None
as_user(bob)
assert call("get_me")["name"] == "", "a name is never made from the email address"
bad(call("update_profile", " x "))
assert ok(call("update_profile", "  Bob   Stone "))["me"]["name"] == "Bob Stone"

# ---------------------------------------------------------------------------------- feedback
as_user(None)
bad(call("submit_feedback", "bug", "hi"))
ok(call("submit_feedback", "bug", "The button is broken", "guest@example.com", {"page": "#home", "evil": "x" * 9999}))
fb = T.feedback.search()[0]
assert fb["name"] == "Guest" and fb["email"] == "guest@example.com" and "evil" not in fb["context"] and fb["status"] == "new"
for i in range(4):
    ok(call("submit_feedback", "idea", "Idea number %d" % i))
bad(call("submit_feedback", "idea", "One too many this hour"), "rate limit")
as_user(ana)
ok(call("submit_feedback", "nonsense-kind", "Signed-in feedback"))
assert T.feedback.get(message="Signed-in feedback")["kind"] == "other"
assert denied("list_feedback")
as_user(admin)
lst = call("list_feedback")
assert lst["counts"]["new"] == 6 and len(lst["items"]) == 6
fid = lst["items"][0]["id"]
ok(call("set_feedback_status", fid, "done", "Fixed it"))
assert call("list_feedback", "done")["items"][0]["note"] == "Fixed it"
bad(call("set_feedback_status", fid, "weird"))
bad(call("set_feedback_status", "nope", "done"))
ok(call("delete_feedback", fid))
assert len(call("list_feedback")["items"]) == 5

# ---------------------------------------------------------------------------------- admin
as_user(ana)
for fn, args in [("admin_overview", ()), ("list_users", ()), ("set_admin", (bob.get_id(), True)), ("demo_load", ()), ("demo_remove", ())]:
    assert denied(fn, *args), fn
as_user(admin)
ov = call("admin_overview")
assert ov["users"] == 3 and ov["admins"] == 1 and ov["feedback_new"] == 5
assert len(call("list_users")["users"]) == 3 and len(call("list_users", "bob")["users"]) == 1
ok(call("set_admin", bob.get_id(), True))
assert bob["is_admin"] is True
bad(call("set_admin", admin.get_id(), False), "can't remove your own admin")
ok(call("set_enabled", bob.get_id(), False))
assert bob["enabled"] is False
bad(call("set_enabled", admin.get_id(), False))
ok(call("set_enabled", bob.get_id(), True))
ok(call("set_admin", bob.get_id(), False))
assert bob["is_admin"] is False

# ---------------------------------------------------------------------------------- the pack: catalogue, locks, audio
P, PR, A = M["Pack"], M["Practice"], M["Audio"]
ITEMS = M["pack_public"].ITEMS
free = P.FREE_IDS
assert len(free) == 10 and len(ITEMS) >= 100
paid = next(o["id"] for o in ITEMS if not o.get("free"))
assert not any("response" in o for o in ITEMS), "paid answers must never be in the public catalogue"
as_user(None)
cat = call("get_catalog", None)
assert json.loads(cat["json"])["items"] and call("get_catalog", cat["version"])["same"]
st = call("pack_status")
assert st["has_pack"] is False and st["free"] == 10 and st["total"] == len(ITEMS) and st["gate_on"] is False
g = call("get_objection", free[0])
assert g["ok"] and not g["locked"] and g["details"]["response"] and g["audio"]["q"].endswith(free[0] + "-q.mp3")
assert M["DemoData"].state() == "loaded", "demo loads on first visit"
g = call("get_objection", paid)
assert g["locked"] and g["details"] is None and g["audio"] is None, "guests get only the teaser of a paid objection"
bad(call("get_objection", "NOPE-1"))
for fn, args in [("practice_rate", (free[0], "nailed")), ("note_save", (free[0], "x")), ("star_toggle", (free[0],)),
                 ("get_today", ()), ("get_review", ()), ("notes_export", ()), ("join_waitlist", ())]:
    assert denied(fn, *args), fn

# ---------------------------------------------------------------------------------- practice, notes, stars
as_user(ana)
bad(call("practice_rate", paid, "nailed"), "a locked objection can't be rated")
bad(call("practice_rate", free[0], "great"))
assert ok(call("practice_rate", free[0], "missed", 30))["box"] == 1
assert ok(call("practice_rate", free[0], "nailed", "41.5"))["box"] == 2
ok(call("note_save", free[0], "  Use their numbers  "))
assert call("get_objection", free[0])["note"] == "Use their numbers"
bad(call("note_save", paid, "x"), "no notes on locked objections")
bad(call("note_save", "ZZZ-000", "x"))
ok(call("note_save", free[0], ""))
assert call("get_objection", free[0])["note"] == "", "an empty note deletes it"
ok(call("note_save", free[1], "second note"))
assert ok(call("star_toggle", free[1]))["starred"] is True
t = call("get_today")
assert t["tried"] == 1 and t["attempts"] == 2 and t["streak"] == 1 and not t["has_pack"] and t["notes"] == 1
assert t["fresh"] and all(o in free for o in t["fresh"]), "free users are only offered objections they can open"
assert sum(c["total"] for c in t["cats"].values()) == len(ITEMS)
rv = call("get_review")
assert free[1] in rv["starred"] and len(rv["notes"]) == 1 and rv["soon"][0]["oid"] == free[0]
ex = ok(call("notes_export"))
assert "second note" in ex["text"] and ex["count"] == 1 and "Model answer" in ex["text"]
as_user(bob)
assert call("get_review")["notes"] == [], "notes are private"
as_user(ana)
ok(call("join_waitlist"))
ok(call("join_waitlist"))
assert len(T.waitlist.search()) == 1 and call("pack_status")["waitlisted"]

# spaced repetition and streak maths
b1, due = PR.schedule(0, "nailed", now)
assert b1 == 1 and round((due - now).total_seconds() / 86400) == 1
assert PR.schedule(5, "nailed", now)[0] == 5 and PR.schedule(3, "missed", now)[0] == 1 and PR.schedule(0, "close", now)[0] == 1
assert PR.schedule(4, "close", now)[1] - now == dt.timedelta(hours=16 * 12)
d0 = now.date()
assert PR.streak([d0, d0 - dt.timedelta(days=1)], d0) == 2
assert PR.streak([d0 - dt.timedelta(days=1)], d0) == 1
assert PR.streak([d0 - dt.timedelta(days=3)], d0) == 0

# ---------------------------------------------------------------------------------- admin: importing and opening the pack
for fn, args in [("admin_pack", ()), ("admin_pack_settings", ({"open": True},)), ("admin_pack_import", (None,))]:
    assert denied(fn, *args), fn
as_user(admin)
ap = call("admin_pack")
assert ap["imported"] == 0 and ap["waitlist"] == 1 and ap["audio"] == "none"
g = call("get_objection", paid)
assert g["locked"] is False and g["details"] is None, "admins have the pack; answers not imported yet"
bad(P.import_items([]))
r = P.import_items([{"id": paid, "response": "Model answer", "techniques": ["roi", 5], "why": "w"},
                    {"id": free[0], "response": "x"}, {"id": "ZZZ-999", "response": "x"}])
assert r["imported"] == 1 and r["skipped"] == 2 and T.pack_items.get(oid=paid)["details"]["techniques"] == ["roi"]


class FakeMedia:
    def __init__(self, b):
        self.b = b

    def get_bytes(self):
        return self.b


bad(call("admin_pack_import", FakeMedia(b"not json")))
bad(call("admin_pack_import", FakeMedia(b'{"no": 1}')))
ok(call("admin_pack_import", FakeMedia(json.dumps({"items": [{"id": paid, "response": "Model answer 2"}]}).encode())))
assert len(T.pack_items.search()) == 1, "importing replaces the old answers"
assert call("get_objection", paid)["details"]["response"] == "Model answer 2"
as_user(ana)
assert call("get_objection", paid)["locked"]
as_user(admin)
ok(call("admin_pack_settings", {"open": True}))
as_user(ana)
assert call("get_objection", paid)["locked"] is False and call("pack_status")["has_pack"], "open pack = everyone"
as_user(admin)
ok(call("admin_pack_settings", {"open": False}))
bad(call("admin_pack_settings", {"audio_base": "ftp://x"}))
ok(call("admin_pack_settings", {"audio_base": "http://localhost:8799"}))
assert call("get_objection", paid)["audio"]["a"] == "http://localhost:8799/core/a/%s.mp3" % paid

# a lifetime purchase (the shared $34 gate) unlocks the pack even before Stripe is switched on
assert P.has_pack(ana) is False
T.lifetime_purchases.add_row(user=ana, email=ana["email"], status="paid", created=now, updated=now)
assert P.has_pack(ana) is True and P.has_pack(bob) is False
as_user(ana)
assert call("get_objection", paid)["details"]["response"] == "Model answer 2"
assert call("get_today")["has_pack"] and paid in call("get_today")["fresh"]

# signed R2 links
cfg = A.parse_r2("r2://KEY:SECRET@acct/bucket")
assert cfg["bucket"] == "bucket" and A.parse_r2("nope") is None and A.parse_r2("r2://k@acct/") is None
url = A.presign(cfg, "GET", "/bucket/core/q/X.mp3", 3600)
assert url.startswith("https://acct.r2.cloudflarestorage.com/bucket/core/q/X.mp3?") and "X-Amz-Signature=" in url

# ---------------------------------------------------------------------------------- extras: the week, French, chains, warm-up
X, TM, TS, L = M["Extras"], M["Team"], M["TeamSales"], M["Lifetime"]
as_user(None)
w = call("get_week")
assert w["item"]["free"] and w["details"]["response"] and w["stock"] == 16
for i in range(40):
    oid = X.week_oid(X.FIRST_MONDAY + dt.timedelta(days=7 * i + i % 7))
    assert oid in M["extra_public"].FREE or oid in M["pack_public"].FREE, "the public week only ever shows a free objection"
assert len({X.week_oid(X.FIRST_MONDAY + dt.timedelta(days=7 * i)) for i in range(16)}) == 16
fr = call("get_french")
assert fr["total"] == 5 and fr["free"] == 5
g = call("get_objection", "FR-001")
assert g["ok"] and not g["locked"] and g["item"]["lang"] == "fr-CA" and g["details"]["response"]
bad(call("get_objection", "FR-002"), "not imported yet")
as_user(admin)
fake_fr = [{"id": "FR-%03d" % i, "lang": "fr-CA", "deal": "saas", "medium": "phone", "persona": "cfo", "stage": "demo", "level": 1,
            "situation": "s", "objection": "o", "cat": "PRC", "techniques": ["roi"], "response": "SECRET", "clip": i == 2} for i in (1, 2, 3)]
r = ok(call("admin_pack_import", FakeMedia(json.dumps({"kind": "french", "items": fake_fr}).encode())))
assert r["imported"] == 2 and len(T.pack_items.search()) == 1, "French has its own table, the English answers stay"
assert denied("admin_week_pick", "x") is False
bad(call("admin_week_pick", paid), "a paid objection can never be the public one")
ok(call("admin_week_pick", "WK-003"))
assert call("get_week")["item"]["id"] == "WK-003"
ok(call("admin_week_pick", ""))
as_user(None)
g = call("get_objection", "FR-002")
assert g["locked"] and g["details"] is None and "SECRET" not in json.dumps(call("get_french")), "paid French answers stay closed"
as_user(ana)
g = call("get_objection", "FR-002")
assert g["details"]["response"] == "SECRET" and g["audio"] and call("get_objection", "FR-003")["audio"] is None
as_user(None)
ch = ok(call("get_chain", free[0]))
assert ch["own"] and set(ch["second"]) == {"ask", "defend", "give", "step"} and set(ch["third"]) == {"open", "push"}
assert all(set(M["chain_data"].CHAINS[f]["second"]) == {"ask", "defend", "give", "step"} for f in free)
bad(call("get_chain", paid))
as_user(ana)
assert ok(call("get_chain", paid))["own"] is False
as_user(None)
assert len(call("get_warmup")["items"]) == 3 and all(i["free"] for i in call("get_warmup")["items"])

# ---------------------------------------------------------------------------------- teams: a manager, two reps, a stranger, another team
boss, rita, ravi, stan, eve = (person(n + "@example.com") for n in ("boss", "rita", "ravi", "stan", "eve"))
WEBM = b"\x1aE\xdf\xa3" + b"x" * 500


def clip(b=WEBM):
    m_ = anvil.BlobMedia("audio/webm", b, name="a")
    return m_


import anvil  # noqa: E402
as_user(None)
for fn, args in [("get_team", ()), ("team_create", ("A", "B")), ("take_clip", ("x",)), ("get_ramp", ())]:
    assert denied(fn, *args), fn
as_user(boss)
bad(call("team_create", "North", "boss@example.com"), "an email address is not a name")
ok(call("team_create", "North", "Bea"))
bad(call("team_create", "Second", "Bea"))
code = call("get_team")["team"]["code"]
as_user(eve)
ok(call("team_create", "Rivals", "Eve"))
as_user(rita)
assert call("get_team")["team"] is None
bad(call("team_join", "AAAAAAAA", "Rita"))
pk = ok(call("team_peek", code.lower()))
assert pk["name"] == "North" and pk["manager"] == "Bea"
ok(call("team_join", code, "Rita"))
assert ok(call("team_join", code, "Rita"))["already"]
as_user(ravi)
ok(call("team_join", code, "Ravi"))
as_user(stan)
bad(call("team_join", code, "Stan"), "a free team holds two reps")
as_user(rita)
assert call("get_team")["team"]["code"] == "" and "@" not in json.dumps(call("get_team")), "no emails, no code for reps"
assert P.has_pack(rita) is False and call("get_objection", paid)["locked"], "a free team doesn't open the pack"

# own objections: private to the team
as_user(rita)
assert denied("team_item_save", "", {"objection": "We only buy local."})
as_user(boss)
bad(call("team_item_save", "", {"objection": "no"}))
it = ok(call("team_item_save", "", {"objection": "We only buy from local firms.", "response": "Our crew is in Laval.", "medium": "phone", "cat": "ZZZ"}, clip()))["item"]
tid = it["id"]
assert it["clip"] and it["cat"] == "NEE"
as_user(rita)
g = call("get_objection", tid)
assert g["details"]["response"] == "Our crew is in Laval." and g["team"]["manager"] == "Bea"
assert anvil.server.call("team_item_clip", tid).get_bytes() == WEBM
ok(call("practice_rate", tid, "close", 5))
ok(call("note_save", tid, "mention the depot"))
assert "mention the depot" in call("notes_export")["text"]
for who in (stan, eve, None):
    as_user(who)
    bad(call("get_objection", tid), "another team or a stranger gets nothing")
    assert call("get_teasers", [tid])["items"] == []
as_user(eve)
assert anvil.server.call("team_item_clip", tid) is None
bad(call("team_item_save", tid, {"objection": "Hacked objection"}))
bad(call("team_item_delete", tid))

# sending a recording: only on purpose, only to the manager
as_user(stan)
assert denied("take_send", free[0], clip(), 9)
as_user(rita)
bad(call("take_send", paid, clip(), 9), "can't send an answer to a locked objection")
bad(call("take_send", free[0], clip(b"<html>not sound</html>"), 9))
bad(call("take_send", free[0], clip(WEBM + b"x" * TM.MAX_BYTES), 9))
bad(call("take_send", free[0], clip(), 400))
bad(call("take_send", free[0], None, 9))
tk = ok(call("take_send", free[0], clip(), 21.4, {"wait": 1.44, "talk": 18, "pauses": 2, "evil": "x", "longest": "y"}, "Too fast?"))["id"]
row = T.team_takes.get_by_id(tk)
assert row["measures"] == {"wait": 1.4, "talk": 18.0, "pauses": 2.0} and 59 <= (row["expires"] - now).days <= 60
as_user(ravi)
assert call("get_team")["takes"] == [], "a teammate doesn't see what you sent"
for who in (ravi, stan, eve):
    as_user(who)
    if who is stan:
        bad(call("take_open", tk)); assert denied("take_clip", tk) and denied("take_comment", tk, 1, "hi") and denied("take_delete", tk)
        continue
    bad(call("take_open", tk)); bad(call("take_comment", tk, 1, "hi")); bad(call("take_delete", tk)); bad(call("take_vote", tk))
    bad(call("take_shelf", tk, "ask"))
    assert anvil.server.call("take_clip", tk) is None
as_user(boss)
tt = call("get_team")["takes"]
assert len(tt) == 1 and tt[0]["name"] == "Rita" and tt[0]["heard"] is False and call("get_today")["team"]["to_hear"] == 1
assert anvil.server.call("take_clip", tk).get_bytes() == WEBM
o_ = ok(call("take_open", tk))["take"]
assert o_["measures"]["wait"] == 1.4 and o_["message"] == "Too fast?"
__import__("time").sleep(.05)   # Windows clocks tick every 16 ms: a comment must be later than the sending
c1 = ok(call("take_comment", tk, 7.25, "Stop here and ask."))["take"]["comments"][0]
assert c1["at"] == 7.2 and c1["name"] == "Bea"
assert ok(call("take_comment", tk, 9999, "End"))["take"]["comments"][-1]["at"] == 21.4, "a comment can't sit past the end"
as_user(rita)
assert call("get_today")["team"]["comments"] == 2
o_ = ok(call("take_open", tk))["take"]
assert [c["text"] for c in o_["comments"]] == ["Stop here and ask.", "End"] and o_["heard"]
assert call("get_today")["team"]["comments"] == 0
bad(call("take_comment_delete", c1["id"]), "you can't delete the manager's words")

# the shelf: both sides agree, one vote each, never your own, and it can be taken back
as_user(boss)
bad(call("take_shelf", tk, "put_up"))
ok(call("take_shelf", tk, "ask"))
as_user(ravi)
bad(call("take_open", tk), "asked is not agreed")
as_user(rita)
assert call("get_today")["team"]["wanted"] == 1
assert ok(call("take_shelf", tk, "accept"))["take"]["shelf"] == "on"
bad(call("take_vote", tk), "no voting for yourself")
as_user(ravi)
sh = call("get_team")["shelf"]
assert len(sh) == 1 and sh[0]["name"] == "Rita"
o_ = ok(call("take_open", tk))["take"]
assert "comments" not in o_ and o_["measures"] == {} and o_["message"] == "", "teammates get the answer, not the coaching"
assert anvil.server.call("take_clip", tk).get_bytes() == WEBM
bad(call("take_comment", tk, 1, "hi"))
assert ok(call("take_vote", tk))["votes"] == 1 and ok(call("take_vote", tk))["votes"] == 0 and ok(call("take_vote", tk))["votes"] == 1
for who in (stan, eve):
    as_user(who)
    assert denied("take_vote", tk) if who is stan else bad(call("take_vote", tk))
as_user(rita)
ok(call("take_shelf", tk, "take_back"))
assert len(T.take_votes.search()) == 0 and (T.team_takes.get_by_id(tk)["expires"] - now).days <= 60
as_user(ravi)
bad(call("take_open", tk)); assert anvil.server.call("take_clip", tk) is None and call("get_team")["shelf"] == []

# the manager's list: ten at most, only what every rep can open; the manager is not told who did it
as_user(rita)
assert denied("team_assign", [free[0]])
as_user(boss)
bad(call("team_assign", free + ["WK-001"]), "eleven")
bad(call("team_assign", [paid]), "a free team can't open a paid one")
bad(call("team_assign", ["T-nope"]))
ok(call("team_assign", [free[0], tid, free[0]], "Before Thursday"))
assert [i["id"] for i in call("get_team")["list"]["items"]] == [free[0], tid]
as_user(ravi)
assert call("get_today")["team"]["todo"] == 2
ok(call("practice_rate", tid, "close", 5))
assert [i["done"] for i in call("get_team")["list"]["items"]] == [False, True] and call("get_today")["team"]["todo"] == 1
as_user(boss)
assert not any(i["done"] for i in call("get_team")["list"]["items"]), "the manager's page never says who practised"
as_user(ravi)

# the ramp plan: counts stay with the rep until they ask; a person signs
bad(call("ramp_ask", 1))
ok(call("ramp_begin"))
bad(call("ramp_ask", 1), "not finished")
for f in free:
    ok(call("practice_rate", f, "nailed", 5))
as_user(boss)
assert call("get_ramp")["rows"] == [] and "distinct" not in json.dumps(call("get_team")), "the manager sees no counts before the rep asks"
as_user(ravi)
bad(call("ramp_ask", 2), "one week at a time")
ok(call("ramp_ask", 1, "Ready"))
as_user(rita)
assert denied("ramp_sign", T.ramp_weeks.search()[0].get_id(), True)
as_user(eve)
bad(call("ramp_sign", T.ramp_weeks.search()[0].get_id(), True))
as_user(boss)
rr = call("get_ramp")["rows"][0]
assert rr["name"] == "Ravi" and rr["snapshot"][0]["have"] == 10 and rr["status"] == "asked"
bad(call("ramp_sign", rr["id"], False, ""))
ok(call("ramp_sign", rr["id"], False, "Do the price one again"))
bad(call("ramp_sign", rr["id"], True))
as_user(ravi)
assert call("get_ramp")["weeks"][0]["sign"]["status"] == "back"
ok(call("ramp_ask", 1))
as_user(boss)
ok(call("ramp_sign", rr["id"], True))
as_user(ravi)
assert call("get_ramp")["weeks"][0]["sign"]["signed_by"] == "Bea"

# removed = nothing left, on either side
as_user(rita)
tk2 = ok(call("take_send", tid, clip(), 5))["id"]
as_user(boss)
rid = next(x["id"] for x in call("get_team")["members"] if x["name"] == "Rita")
as_user(eve)
bad(call("team_remove", rid))
as_user(rita)
assert denied("team_remove", rid)
as_user(boss)
ok(call("team_remove", rid))
assert T.team_takes.search(user=rita) == [] or len(T.team_takes.search(user=rita)) == 0
assert len(T.take_comments.search()) == 0 and call("get_team")["takes"] == []
as_user(rita)
bad(call("take_open", tk)); assert denied("take_clip", tk2) and call("get_team")["team"] is None
bad(call("get_objection", tid))
assert tid not in [n["oid"] for n in call("get_review")["notes"]] and T.notes.get(user=rita, oid=tid) is not None, "hidden, not deleted"

# end dates and the count cap
as_user(ravi)
ids = [ok(call("take_send", free[0], clip(), 3))["id"] for _ in range(2)]
T.team_takes.get_by_id(ids[0])["expires"] = now - dt.timedelta(minutes=1)
bad(call("take_open", ids[0])); assert anvil.server.call("take_clip", ids[0]) is None
assert len(call("get_team")["takes"]) == 1 and T.team_takes.get_by_id(ids[0]) is None, "past its end date it is deleted"
TM.MAX_TAKES, keep = 1, TM.MAX_TAKES
bad(call("take_send", free[0], clip(), 3))
TM.MAX_TAKES = keep

# ---------------------------------------------------------------------------------- the team pack, without and with a Stripe key
as_user(boss)
of = call("team_offer")
assert of["price"] == 299 and of["seats"] == 15 and of["on"] is False and of["rep_price"] == 49
bad(call("team_checkout"), "nothing is sold without a key")
assert call("lifetime_status")["price"] == 49 and P.has_pack(boss) is False, "no key: the pack stays locked"
import anvil.http  # noqa: E402
anvil.secrets.SECRETS["stripe_secret_key"] = "sk_test_abc"
real = L._stripe
sent = []


def fake_stripe(path, fields=None, method="POST"):
    sent.append((path, dict(fields or [])))
    if path == "checkout/sessions":
        return {"id": "cs_test_team1", "url": "https://checkout.stripe.com/x"}
    return {"id": "cs_test_team1", "status": "complete", "payment_status": "paid", "client_reference_id": L.user_ref(boss),
            "amount_total": 29900, "currency": "usd", "metadata": {"lifetime": "1", "team": "1"},
            "payment_intent": {"id": "pi_1", "status": "requires_capture"}}


L._stripe = fake_stripe
assert P.has_pack(boss) is False and call("team_offer")["on"], "a key alone opens nothing"
ok(call("team_checkout"))
assert sent[0][1]["line_items[0][price_data][unit_amount]"] == "29900" and "15 reps" in sent[0][1]["line_items[0][price_data][product_data][name]"]
assert P.has_pack(boss) is False and TS.team_licensed(TM.membership(boss)["team"]) is False, "an unpaid checkout opens nothing"
ok(call("lifetime_confirm", "cs_test_team1"))
assert P.has_pack(boss) and P.has_pack(ravi) and not P.has_pack(rita) and not P.has_pack(stan) and not P.has_pack(eve)
as_user(ravi)
assert call("get_objection", paid)["details"]["response"] == "Model answer 2"
bad(call("team_checkout"), "a rep doesn't buy for the team")
as_user(stan)
ok(call("team_join", code, "Stan"))
assert P.has_pack(stan), "with the team pack there is room for 15 reps"
as_user(boss)
assert call("get_team")["team"]["limit"] == 15
bad(call("team_checkout"), "not twice")
T.lifetime_purchases.get(session="cs_test_team1")["status"] = "refunded"
assert not P.has_pack(boss) and not P.has_pack(ravi), "refunded: the team's pack closes"
as_user(admin)
bad(call("admin_team_grant", "stan@example.com"))
assert ok(call("admin_team_grant", "boss@example.com"))["teams"]["licensed"] == 1 and P.has_pack(ravi)
ok(call("admin_team_grant", "boss@example.com", False))
assert not P.has_pack(ravi)
L._stripe = real
del anvil.secrets.SECRETS["stripe_secret_key"]
# a rep's own pack bought before still works after leaving
as_user(ravi)
ok(call("team_leave"))
as_user(boss)
bad(call("team_leave"))
ok(call("team_close"))
assert all(len(list(getattr(T, t).search())) == n for t, n in (("team_takes", 0), ("team_items", 0), ("ramp_weeks", 0), ("teams", 1), ("team_members", 1)))
as_user(eve)
assert call("get_team")["team"]["name"] == "Rivals", "closing one team leaves the others alone"

# ---------------------------------------------------------------------------------- demo data
as_user(admin)
ok(call("demo_remove"))
assert M["DemoData"].state() == "removed" and not T.users.search(is_demo=True) and not T.attempts.search(is_demo=True)
assert len(T.attempts.search()) == 14, "removing demo data keeps real practice"
as_user(None)
call("get_objection", free[0])
assert M["DemoData"].state() == "removed", "removed demo data doesn't come back by itself"
as_user(admin)
ok(call("demo_load"))
n1 = len(T.attempts.search())
ok(call("demo_load"))
assert len(T.attempts.search()) == n1 > 2, "reloading replaces the demo instead of doubling it"

# ---------------------------------------------------------------------------------- Privacy & Terms
if "legal_server" in M:
    as_user(ana)
    st = call("legal_state")
    assert st["signedIn"] and st["accepted_version"] is None
    ok(call("legal_accept", st["version"], "signup"))
    assert ana["legal_source"] == "signup" and call("legal_state")["accepted_version"] == st["version"]

# ---------------------------------------------------------------------------------- schema check (App Board): names only, never data
r = anvil.server.ENDPOINTS["/schema-check"](tables="users, notes,no_such_table")
json.dumps(r)
assert "email" in r["tables"]["users"] and "text" in r["tables"]["notes"] and r["tables"]["no_such_table"] is None, r

# ---------------------------------------------------------------------------------- every callable is covered by a permission check
# A callable that changes data without require_user / a C.require_* check is a security hole. List the public ones here.
PUBLIC = {"log_client_error", "get_me", "session_ping", "submit_feedback", "get_catalog", "pack_status",
          "get_objection", "get_playbook", "legal_state", "legal_accept", "lifetime_status", "lifetime_confirm",
          "get_french", "get_week", "get_chain", "get_warmup", "get_teasers", "team_peek", "team_offer", "recordings_page", "recordings_all", "recording_link", "principle_for", "principles_all",}
for name, (f, need) in sorted(anvil.server.CALLABLES.items()):
    if name in PUBLIC:
        continue
    assert need, "%s is callable by anyone: add require_user=True (or list it in PUBLIC in test_server.py)" % name

print("ALL OK (%d server functions)" % len(anvil.server.CALLABLES))
