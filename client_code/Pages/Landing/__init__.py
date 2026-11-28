from anvil import *
from anvil.js.window import document

from ._anvil_designer import LandingTemplate
from ... import state

YT_VIDEO = "zq7mqg8AvTM"  # the pitch video on the Addanapp channel (APP_MAKER/youtube/manifest.json)


class Landing(LandingTemplate):
    """#landing, the front page for visitors (Persuade): the promise, the call-to-signature hero that plays a real
    objection, how it works, what's covered, mediums, the research, FAQ. Static copy lives in the template."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        me = state.me()
        self.guest_cta.visible = not me
        self.member_cta.visible = bool(me)
        if me:
            state.set_attr(self.band_link, "href", "#home")
        self.dom_nodes["yt_cover"].addEventListener("click", self._play)

    def _play(self, event):
        """Swap the cover for YouTube's privacy-enhanced player; nothing loads from YouTube before this click."""
        frame = self.dom_nodes["yt_frame"]
        f = document.createElement("iframe")
        f.setAttribute("src", "https://www.youtube-nocookie.com/embed/%s?autoplay=1&rel=0&playsinline=1" % YT_VIDEO)
        f.setAttribute("title", "Sales Objections Trainer video")
        f.setAttribute("allow", "autoplay; encrypted-media; picture-in-picture; fullscreen")
        f.setAttribute("allowfullscreen", "")
        f.setAttribute("referrerpolicy", "strict-origin-when-cross-origin")
        frame.replaceChildren(f)
