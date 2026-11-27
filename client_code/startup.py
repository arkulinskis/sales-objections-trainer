"""The app starts here (anvil.yaml: startup module). One server call to learn who is signed in (Anvil's loading
spinner shows meanwhile), the Privacy & Terms kit, then the page for the address in the browser bar."""
import anvil.server

from . import legal, router, session_guard, state

session_guard.start()  # an expired server session reloads quietly instead of "Session expired, refresh now"
LEGAL_THEME = {"accent": "#d0142c"}  # colours for the Privacy & Terms page (match --c-brand in app.css)

legal.setup(LEGAL_THEME)
state.set_me(anvil.server.call("get_me"))
if state.me():
    legal.refresh_soon()
from . import lifetime  # $34 lifetime gate: free until the App Secret stripe_secret_key is set
lifetime.handle_return()


def _test_call(name, args_json):
    """window.sotCall(name, argsJson) -> JSON text: the server calls pages make, so test scripts (tools/ui/seed.js)
    can create practice data in one line. Gives nothing a page couldn't already do."""
    import json
    return json.dumps(anvil.server.call(name, *json.loads(args_json)))


from anvil.js import window as _w  # noqa: E402
_w.sotCall = _test_call
router.start()
