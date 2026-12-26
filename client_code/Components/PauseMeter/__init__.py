from anvil import *

from ._anvil_designer import PauseMeterTemplate


FR = {"d1": "Attente", "d2": "Parole", "c2": "en tout", "d3": "Plus long bout", "c3": "sans pause", "c4": "d'une demi-seconde ou plus",
      "k1": "attente", "k2": "parole", "k3": "pause", "s1": "Ce que ça mesure, et ce que ça ne mesure pas",
      "p1": "Mesure du son et du silence dans votre enregistrement, ici dans votre navigateur, à environ un dixième de seconde près. "
            "Impossible de savoir ce que vous avez dit, si c'était juste ou comment vous vous sentiez, et une pièce bruyante peut cacher une pause."}


def secs(v, fr=False):
    t = "%.1f" % float(v or 0)
    return (t.replace(".", ",") if fr else t) + " s"


class PauseMeter(PauseMeterTemplate):
    """What the pause meter measured in one recording (sound.measure): the wait, the talk, the pauses, the longest
    stretch, and a strip that shows where they fall. show_measure(None) hides it."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.visible = False

    def show_measure(self, m, limits=True, french=False, mine=True):
        if not mine:   # a manager reads somebody else's numbers
            self.dom_nodes["d1"].textContent, self.dom_nodes["d2"].textContent = "Waited", "Talked"
        if french:
            for k in ("d1", "d2", "c2", "d3", "c3", "c4", "k1", "k2", "k3", "s1", "p1"):
                self.dom_nodes[k].textContent = FR[k]
            self.dom_nodes["p2"].style.display = "none"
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
        self.wait.text = secs(m.get("wait"), french)
        self.wait_cap.text = {"beep": "after the beep", False: "after you pressed record"}.get(m.get("live", True), "after the buyer stopped")
        if french:
            self.wait_cap.text = {"beep": "après le bip", False: "après le début de l'enregistrement"}.get(m.get("live", True), "après l'acheteur")
        self.talk.text = secs(m.get("talk"), french)
        n = int(m.get("pauses") or 0)
        self.pauses.text = str(n)
        self.longest.text = secs(m.get("longest"), french)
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
