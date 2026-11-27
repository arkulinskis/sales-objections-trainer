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
assert call("get_me")["name"] == "Bob", "a name comes from the email when none is set"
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

# ---------------------------------------------------------------------------------- demo data
as_user(admin)
ok(call("demo_remove"))
assert M["DemoData"].state() == "removed" and not T.users.search(is_demo=True) and not T.attempts.search(is_demo=True)
assert len(T.attempts.search()) == 2, "removing demo data keeps real practice"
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
          "get_objection", "get_playbook", "legal_state", "legal_accept", "lifetime_status", "lifetime_confirm"}
for name, (f, need) in sorted(anvil.server.CALLABLES.items()):
    if name in PUBLIC:
        continue
    assert need, "%s is callable by anyone: add require_user=True (or list it in PUBLIC in test_server.py)" % name

print("ALL OK (%d server functions)" % len(anvil.server.CALLABLES))
