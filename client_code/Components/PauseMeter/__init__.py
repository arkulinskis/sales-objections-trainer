from anvil import *

from ._anvil_designer import PauseMeterTemplate


def secs(v):
    return ("%.1f" % float(v or 0)) + " s"


class PauseMeter(PauseMeterTemplate):
    """What the pause meter measured in one recording (sound.measure): the wait, the talk, the pauses, the longest
    stretch, and a strip that shows where they fall. show_measure(None) hides it."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.visible = False

    def show_measure(self, m, limits=True):
        self.visible = m is not None
        if m is None:
            return
        heard = bool(m.get("heard", m.get("talk")))
        self.numbers.visible = heard
        self.nothing.visible = not heard
        self.limits.visible = limits and heard
        if not heard:
            self.nothing.text = ("This recording can't be read in this browser." if m.get("unreadable")
                                 else "No speech found in this recording, so there is nothing to measure. Move closer to the microphone and try again.")
            return
        self.wait.text = secs(m.get("wait"))
        self.wait_cap.text = {"beep": "after the beep", False: "after you pressed record"}.get(m.get("live", True), "after the buyer stopped")
        self.talk.text = secs(m.get("talk"))
        n = int(m.get("pauses") or 0)
        self.pauses.text = str(n)
        self.longest.text = secs(m.get("longest"))
        total = float(m.get("end") or 0)
        node = self.dom_nodes["strip"]
        if not total:   # a sent recording keeps the numbers, not the places
            node.style.display = "none"
            return
        node.style.display = ""
        bits, at = ['<i class="so-w" style="flex:%s"></i>' % max(0.05, float(m["wait"]))], float(m["wait"])
        for start, length in m.get("gaps") or []:
            bits.append('<i class="so-t" style="flex:%.2f"></i><i class="so-g" style="flex:%.2f"></i>' % (max(0.05, float(start) - at), float(length)))
            at = float(start) + float(length)
        bits.append('<i class="so-t" style="flex:%.2f"></i>' % max(0.05, total - at))
        node.innerHTML = "".join(bits)
