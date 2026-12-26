import anvil.server
from anvil import *

from ._anvil_designer import JoinTemplate
from ... import catalog, router, state


class Join(JoinTemplate):
    """#join/<code>: an invite. Says which team and who runs it, what they will and won't see, then asks for a name."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        self.code = args[0] if args else ""
        self.code_part.visible = not self.code
        self.team_part.visible = False
        self.error.visible = False
        if self.code:
            self._peek()

    def _peek(self):
        r = anvil.server.call("team_peek", self.code)
        if not r.get("ok"):
            self.error.text, self.error.visible = r["error"], True
            self.code_part.visible = True
            return
        self.error.visible = False
        self.code = r["code"]
        self.code_part.visible = False
        self.team_part.visible = True
        self.title.text = "Join %s" % r["name"]
        boss = r["manager"] or "The manager"
        self.facts.text = "%s runs this team." % boss
        me = state.me()
        self.name_part.visible = bool(me)
        self.signup_part.visible = not me
        self.name_box.text = (me or {}).get("name") or ""

    @handle("code_button", "click")
    def code_button_click(self, **event_args):
        self.code = (self.code_box.text or "").strip()
        if self.code:
            self._peek()

    @handle("code_box", "pressed_enter")
    def code_box_pressed_enter(self, **event_args):
        self.code_button_click()

    @handle("signup_button", "click")
    def signup_button_click(self, **event_args):
        router.remember_after(router.href("join", self.code))
        router.go("auth", "signup")

    @handle("signin_button", "click")
    def signin_button_click(self, **event_args):
        router.remember_after(router.href("join", self.code))
        router.go("auth")

    @handle("join_button", "click")
    def join_button_click(self, **event_args):
        if state.call("team_join", self.code, self.name_box.text or ""):
            catalog.pack(refresh=True)
            router.go("team")
