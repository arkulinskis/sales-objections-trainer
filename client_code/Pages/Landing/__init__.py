from anvil import *
from anvil.js.window import document

from ._anvil_designer import LandingTemplate
from ... import state

YT_VIDEO = "BdfxH0x8Sas"  # the pitch video on the Addanapp channel (APP_MAKER/youtube/manifest.json)
# The step-by-step how-to video (APP_MAKER/youtube/watch_both.py), the second frame in the Watch section.
YT_HOWTO = "xpX3uM6xHlM"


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
        self.hero.buyer.start("cfo")
        self.dom_nodes["yt_cover"].addEventListener("click", self._play)
        self.dom_nodes["yt_cover_howto"].addEventListener("click", self._play_howto)

    def leave(self):
        self.hero.close()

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


    def _play_howto(self, event):
        """Swap the cover for YouTube's privacy-enhanced player; nothing loads from YouTube before this click."""
        frame = self.dom_nodes["yt_frame_howto"]
        f = document.createElement("iframe")
        f.setAttribute("src", "https://www.youtube-nocookie.com/embed/%s?autoplay=1&rel=0&playsinline=1" % YT_HOWTO)
        f.setAttribute("title", "Sales Objections Trainer how-to video")
        f.setAttribute("allow", "autoplay; encrypted-media; picture-in-picture; fullscreen")
        f.setAttribute("allowfullscreen", "")
        f.setAttribute("referrerpolicy", "strict-origin-when-cross-origin")
        frame.replaceChildren(f)