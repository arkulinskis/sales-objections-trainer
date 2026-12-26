import json

import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import WeekTemplate
from ... import catalog, router, sound, state


class Week(WeekTemplate):
    """#week: the free objection of the week, for anyone. Hear it, answer it, and take a picture, a short video or the
    words for your own post. Nothing is posted for you."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        catalog.ensure()
        d = anvil.server.call("get_week")
        self.d = d
        o = d["item"]
        catalog.add([o] if str(o["id"]).startswith("WK-") else [])
        ch = catalog.chips(o)
        self.quote.text = "\u201c%s\u201d" % o["objection"]
        state.heading(self.quote, 1)
        self.situation.text = o["situation"]
        self.dates.text = "Objection of the week, %s to %s" % (state.short_date(d["from"]), state.short_date(d["to"]))
        self.facts.text = " · ".join([ch["medium"], ch["persona"], ch["level"]])
        self.buyer.start(o["persona"])
        self.answer_part.visible = False
        state.set_attr(self.drill_link, "href", router.href("drill", o["id"]))
        self.post_box.text = ("A buyer says: \u201c%s\u201d\n\nWhat would you say back?\n\nI try to wait a moment and ask one question before I explain anything.\n\nHear it and record your own answer, free: %s/#week" % (o["objection"], window.location.origin))
        self.stock.text = ("A new one every Monday. The list has %d free objections and then goes round again. They never come from the paid pack." % d["stock"])

    def leave(self):
        sound.stop()

    @handle("hear_button", "click")
    def hear_button_click(self, **event_args):
        if self.hear_button.text == "Stop":
            sound.stop()
            return
        self.hear_button.text = "Stop"
        self.buyer.set("speaking")
        sound.say(self.d["audio"]["q"], self.d["item"]["objection"])
        self.hear_button.text = "Hear it again"
        self.buyer.set("wait", 1.6)

    @handle("answer_button", "click")
    def answer_button_click(self, **event_args):
        if self.answer_button.text == "Stop":
            sound.stop()
            return
        self.answer_part.visible = True
        self.answer_text.text = self.d["details"]["response"]
        self.why_text.text = self.d["details"]["why"]
        self.answer_button.text = "Stop"
        sound.say(self.d["audio"]["a"], self.d["details"]["response"])
        self.answer_button.text = "Play the answer again"

    def _share(self):
        o = self.d["item"]
        return json.dumps({"objection": o["objection"], "medium": catalog.chips(o)["medium"], "url": self.d["audio"]["q"],
                           "host": str(window.location.host)})

    @handle("copy_button", "click")
    def copy_button_click(self, **event_args):
        ok = window.SOT.copy(self.post_box.text)
        state.toast("Copied. Paste it into your own post." if ok else "Couldn't copy. Select the text and copy it yourself.", "ok" if ok else "error")

    @handle("image_button", "click")
    def image_button_click(self, **event_args):
        window.SOT.weekCard(self._share())
        self.share_note.text = "The picture is in your downloads."

    @handle("video_button", "click")
    def video_button_click(self, **event_args):
        self.video_button.enabled = False
        self.share_note.text = "Making the video. It plays once while it records, so keep this page open."
        r = str(window.SOT.weekVideo(self._share()))
        self.video_button.enabled = True
        self.share_note.text = "The video is in your downloads." if r == "ok" else r
