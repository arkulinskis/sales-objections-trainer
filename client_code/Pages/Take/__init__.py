import json

import anvil.js
import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import TakeTemplate
from ... import router, sound, state


def clock(v):
    return "%d:%04.1f" % (int(v) // 60, float(v) % 60)


class Take(TakeTemplate):
    """#take/<id>: one sent recording. Speaker and manager see the same thing: the sound, the numbers, the comments at
    their exact second, and the switches for the shelf. A teammate opening it from the shelf only hears it and votes."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self._alive = True
        self.id = args[0] if args else ""
        self.at = 0.0
        self._timer = 0
        self._tick_fn = anvil.js.report_exceptions(self._tick)
        self._seek_fn = anvil.js.report_exceptions(self._seek)
        self.comment_rows.add_event_handler("x-seek", lambda at, **e: self._seek(at, True))
        self.comment_rows.add_event_handler("x-take", lambda take, **e: self._draw(take))
        r = anvil.server.call("take_open", self.id)
        self.missing.visible = not r["ok"]
        self.main.visible = bool(r["ok"])
        self.t: dict = {}
        if not r["ok"]:
            return
        self.private = r["take"]["may_comment"]
        self.boss = r["take"]["manager"]
        self._draw(r["take"])
        self.play_button.enabled = False
        media = anvil.server.call("take_clip", self.id)
        ok = sound.load_clip(media) if media is not None else {"ok": False}
        self.play_button.enabled = bool(ok.get("ok"))
        self.sound_note.visible = not ok.get("ok")
        self.sound_note.text = "This browser can't play the format it was recorded in. Try Chrome, Edge or a newer Safari."
        self.add_event_handler("show", lambda **e: self._pins())   # the canvas has a size only once it is on the page
        self._timer = window.setInterval(self._tick_fn, 100)

    def leave(self):
        self._alive = False
        if self._timer:
            window.clearInterval(self._timer)
        window.SOT.clip.free()

    def _draw(self, t):
        self.t = t
        self.quote.text = "\u201c%s\u201d" % t["objection"]
        state.heading(self.quote, 1)
        self.who.text = ("Your answer" if t["mine"] else "%s's answer" % t["name"]) + ", sent " + state.ago(t["created"])
        self.message.text = "\u201c%s\u201d" % t["message"] if t["message"] else ""
        self.message.visible = bool(t["message"])
        self.comment_part.visible = self.private
        self.meter.show_measure(dict(t["measures"], heard=True) if self.private and t["measures"].get("talk") else None, mine=t["mine"])
        cs = [dict(c, n=i + 1) for i, c in enumerate(t.get("comments") or [])]
        self.comment_rows.items = cs
        self.no_comments.visible = not cs
        self.keep.text = "Deleted for everyone on %s. %s" % (state.short_date(t["expires"]), "You or your manager can delete it sooner." if t["mine"] else "The speaker can delete it sooner.")
        self.delete_button.visible = self.private
        self.keep.visible = self.private
        self._shelf(t)
        if self._timer:
            self._pins()

    def _pins(self):
        window.SOT.clip.draw(self.dom_nodes["wave"], json.dumps([c["at"] for c in self.t.get("comments") or []]), self._seek_fn)

    def _shelf(self, t):
        s, mine = t["shelf"], t["mine"]
        act = ""
        if s == "on":
            text = "On your team's shelf with %s." % state.plural(t["votes"], "vote")
        elif mine:
            text = {"": "Proud of this one? Offer it to your team. Only the sound and your name are shared, not the comments.",
                    "offered": "You offered it. Your manager decides if it goes up.",
                    "asked": "Your manager would like to share this answer with the team. It's your voice, so it's your call."}[s]
        else:
            text = {"": "A good example for the others? Ask the speaker. It goes up only if they say yes.",
                    "offered": "They offered this one to the team.", "asked": "You asked. It goes up only if they say yes."}[s]
        self.shelf_text.text = text
        if mine:
            act = {"": "offer", "offered": "take_back", "asked": "accept", "on": "take_back"}[s]
        elif self.boss:
            act = {"": "ask", "offered": "put_up", "asked": "take_down", "on": "take_down"}[s]
        self._act = act
        labels = {"offer": "Put it on the shelf" if self.boss else "Offer it for the shelf", "take_back": "Take it back", "accept": "Yes, share it", "ask": "Ask for the shelf",
                  "put_up": "Put it up", "take_down": "Take it down" if s == "on" else "Withdraw the question"}
        self.shelf_button.visible = bool(act)
        self.shelf_button.text = labels.get(act, "")
        self.no_button.visible = mine and s == "asked"
        self.vote_button.visible = s == "on" and not mine
        self.vote_button.text = "Take back my vote" if t["voted"] else "Vote for this answer"

    def _tick(self):
        if not self._alive or not self.t:
            return
        playing = bool(window.SOT.clip.playing())
        if playing:
            self.at = float(window.SOT.clip.time())
        self.play_button.text = "Stop" if playing else "Play"
        self.time_label.text = "%s of %s" % (clock(self.at), clock(self.t["seconds"]))
        self.comment_button.text = "Comment at %s" % clock(self.at)

    def _seek(self, at, play=False):
        """Put the needle at this second; a comment's time button also plays from there."""
        self.at = float(at)
        was = bool(window.SOT.clip.playing())
        window.SOT.clip.stop()
        window.SOT.clip.seek(self.at)
        if was or play:
            window.SOT.clip.play(self.at)

    @handle("play_button", "click")
    def play_button_click(self, **event_args):
        if window.SOT.clip.playing():
            self.at = float(window.SOT.clip.time())
            window.SOT.clip.stop()
            window.SOT.clip.seek(self.at)
            return
        window.SOT.clip.play(0 if self.at >= float(self.t["seconds"]) - 0.4 else self.at)

    @handle("text_box", "focus")
    def text_box_focus(self, **event_args):
        if window.SOT.clip.playing():   # writing about this moment: hold it
            self.play_button_click()

    @handle("comment_button", "click")
    def comment_button_click(self, **event_args):
        r = state.call("take_comment", self.id, self.at, self.text_box.text or "")
        if r:
            self.text_box.text = ""
            self._draw(r["take"])

    def _do(self, action):
        r = state.call("take_shelf", self.id, action)
        if r:
            self._draw(r["take"])

    @handle("shelf_button", "click")
    def shelf_button_click(self, **event_args):
        self._do(self._act)

    @handle("no_button", "click")
    def no_button_click(self, **event_args):
        self._do("take_back")

    @handle("vote_button", "click")
    def vote_button_click(self, **event_args):
        r = state.call("take_vote", self.id)
        if r:
            self.t.update(voted=r["voted"], votes=r["votes"])
            self._shelf(self.t)

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if confirm("The recording and its comments are deleted for everyone. The take on the speaker's own device stays there.", title="Delete this recording?",
                   buttons=[("Cancel", False), ("Delete", True)], role="app-dialog"):
            if state.call("take_delete", self.id):
                router.go("team")
