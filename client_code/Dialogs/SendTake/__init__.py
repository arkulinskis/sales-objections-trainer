import anvil.js
import anvil.server
from anvil import *

from ._anvil_designer import SendTakeTemplate
from ... import sound, state


class SendTake(SendTakeTemplate):
    """Before a recording leaves this browser: who will hear it, for how long, and how to take it back. Only the send
    button here uploads anything."""

    def __init__(self, oid="", index=0, team=None, **properties):
        super().__init__(**properties)
        team = team or {}
        self.oid, self.index = oid, index
        me = bool(team.get("me"))
        who = team.get("manager") or "Your manager"
        self.who.text = ("Only you will hear it, on your team page. You can put it on the team's shelf from there." if me
                         else "%s, who runs %s, will hear this recording and see its pause numbers. Nobody else will, unless you both agree to put it on the team's shelf." % (who, team.get("name") or "your team"))
        self.keep.text = "It is deleted after %d days. You or %s can delete it sooner." % (team.get("keep") or 60, "your manager" if not me else "nobody else")
        if me:
            self.keep.text = "It is deleted after %d days, or whenever you delete it." % (team.get("keep") or 60)
        self.send_button.text = "Save to my team page" if me else "Send to " + who

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)

    @handle("send_button", "click")
    def send_button_click(self, **event_args):
        self.send_button.enabled = False
        media = sound.take_media(self.oid, self.index)
        m = sound.measure(self.oid, self.index)
        seconds = next((t["seconds"] for t in sound.takes(self.oid) if t["i"] == self.index), 0)
        r = anvil.server.call("take_send", self.oid, media, seconds, m, self.message_box.text or "") if media else {
            "ok": False, "error": "That recording is no longer on this device."}
        self.send_button.enabled = True
        if not r.get("ok"):
            self.error.text, self.error.visible = str(r.get("error") or "It wasn't sent."), True
            return
        self.raise_event("x-close-alert", value=r["id"])
