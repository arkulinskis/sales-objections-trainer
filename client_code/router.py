"""Page addresses: #name/arg1/arg2 -> a page Form (open_form), with sign-in rules.

Links in templates are plain <a href="#home">; code calls router.go("item", id).

    PAGES[name] = (who may open it, browser-tab title)   who: None = anyone, "guest" = signed out only, "user", "admin"
    NAV = the main menu (header + phone tab bar, signed-in people): (page, label, icon). The phone bar shows the first 4.
New page: add it to PAGES, to _form() and (if it belongs in the menu) to NAV.
"""
import anvil
import anvil.js
from anvil.js import window

from . import state

PAGES = {
    "landing": (None, "Handle every objection, sign the contract"),
    "auth": ("guest", "Sign in"),
    "home": ("user", "Today"),
    "library": (None, "Objection library"),
    "drill": (None, "Practise"),
    "review": ("user", "Review"),
    "playbook": (None, "Playbook"),
    "pack": (None, "The full pack"),
    "week": (None, "Objection of the week"),
    "warmup": (None, "Two-minute warm-up"),
    "tomorrow": (None, "Tomorrow's call pack"),
    "chain": (None, "Chain mode"),
    "francais": (None, "Objections en français du Québec"),
    "join": (None, "Join a team"),
    "team": ("user", "Your team"),
    "take": ("user", "A sent recording"),
    "plan": ("user", "New rep plan"),
    "principles": (None, "First principles"),
    "audio": (None, "Listen to the course"),
    "profile": ("user", "Your profile"),
    "admin": ("admin", "Admin"),
}
NAV = [("home", "Today", "flame"), ("library", "Library", "grid"), ("review", "Review", "note"),
       ("team", "Team", "users"), ("playbook", "Playbook", "book")]
GUEST_NAV = [("library", "Library", "grid"), ("playbook", "Playbook", "book"), ("pack", "Full pack", "lock")]
APP_NAME = "Sales Objections Trainer"
_r: dict = {"after": "", "listening": False, "page": None}


def _form(name):
    """The page's Form class (imported when first needed, so start-up stays quick)."""
    if name == "landing":
        from .Pages.Landing import Landing
        return Landing
    if name == "auth":
        from .Pages.Auth import Auth
        return Auth
    if name == "home":
        from .Pages.Home import Home
        return Home
    if name == "library":
        from .Pages.Library import Library
        return Library
    if name == "drill":
        from .Pages.Drill import Drill
        return Drill
    if name == "review":
        from .Pages.Review import Review
        return Review
    if name == "playbook":
        from .Pages.Playbook import Playbook
        return Playbook
    if name == "pack":
        from .Pages.Pack import Pack
        return Pack
    if name == "week":
        from .Pages.Week import Week
        return Week
    if name == "warmup":
        from .Pages.Warmup import Warmup
        return Warmup
    if name == "tomorrow":
        from .Pages.Tomorrow import Tomorrow
        return Tomorrow
    if name == "chain":
        from .Pages.Chain import Chain
        return Chain
    if name == "francais":
        from .Pages.Francais import Francais
        return Francais
    if name == "join":
        from .Pages.Join import Join
        return Join
    if name == "team":
        from .Pages.Team import Team
        return Team
    if name == "take":
        from .Pages.Take import Take
        return Take
    if name == "plan":
        from .Pages.Plan import Plan
        return Plan
    if name == "principles":
        from .Pages.Principles import Principles
        return Principles
    if name == "audio":
        from .Pages.Audio import Audio
        return Audio
    if name == "profile":
        from .Pages.Profile import Profile
        return Profile
    from .Pages.Admin import Admin
    return Admin


def parse(hash_text):
    h = (hash_text or "").lstrip("#").lstrip("!").lstrip("/").split("?")[0]
    parts = [window.decodeURIComponent(p) for p in h.split("/") if p]
    return (parts[0] if parts else ""), parts[1:]


def href(name, *args):
    """'#name/arg1/arg2' with every part URL-encoded (row ids contain brackets and commas)."""
    parts = [str(window.encodeURIComponent(str(a))).replace("%3D", "=") for a in args if a not in (None, "")]
    return "#" + "/".join([name] + parts)  # "=" stays readable: #library/medium=phone


def home_page():
    return "home" if state.me() else "landing"


def show():
    """Open the page for the current address."""
    name, args = parse(window.location.hash)
    if name not in PAGES:
        name, args = home_page(), []
    who = PAGES[name][0]
    if who == "guest" and state.me():
        name, args = "home", []
    elif who in ("user", "admin") and not state.me():
        _r["after"] = window.location.hash
        name, args = "auth", []
    elif who == "admin" and not state.is_admin():
        state.toast("That page is for admins only.", "error")
        name, args = "home", []
    window.document.title = PAGES[name][1] + " · " + APP_NAME
    window.UI_READY = False
    old = _r.get("page")
    if old is not None and hasattr(old, "leave"):
        old.leave()  # stop sounds, recordings and timers of the page being left
    page = _form(name)(args=args)
    _r["page"] = page
    anvil.open_form(page)
    shell = getattr(page, "layout", None)
    if shell is not None and hasattr(shell, "refresh"):
        shell.refresh(name)  # Anvil reuses the layout between pages: tell it who is signed in and which page is open
    window.scrollTo(0, 0)
    window.UI_READY = True  # tests and screenshots wait for this


def go(name, *args):
    """Go to a page. Same address again = reload the page."""
    target = href(name, *args)
    if window.location.hash == target:
        show()
    else:
        window.location.hash = target


def replace(name, *args):
    """Change the address without opening anything (a page that switches its own view)."""
    window.history.replaceState(None, "", href(name, *args))


def after_sign_in():
    """Where to go once someone signs in: the page they were heading for, or home."""
    target = _r["after"]
    _r["after"] = ""
    if target and target != window.location.hash:
        window.location.hash = target
    else:
        go("home")


def remember_after(target):
    _r["after"] = target


def _on_hash(event):
    show()


def start():
    if not _r["listening"]:
        window.addEventListener("hashchange", anvil.js.report_exceptions(_on_hash))
        _r["listening"] = True
    show()
