import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import PlaybookTemplate
from ... import catalog, router, state

SECTIONS = ("principles", "techniques", "mediums", "sources")
_cache: dict = {}


class Playbook(PlaybookTemplate):
    """#playbook[/<section>|/<technique id>]: the research behind the pack (sales-objections-pack/RESEARCH.md and
    playbook.json): principles, the 36 techniques (each linking to the objections that use it), the six mediums,
    and the sources. A technique id in the address opens that card and scrolls to it."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        catalog.ensure()
        state.heading(self.title, 1)
        state.set_control_attr(self.filter_box, "aria-label", "Filter techniques")
        if "pb" not in _cache:
            _cache["pb"] = anvil.server.call("get_playbook")
        pb = _cache["pb"]
        self.target = args[0] if args else ""
        self.principles_panel.items = [dict(p, n=i + 1) for i, p in enumerate(pb["principles"])]
        names = {s["n"]: s for s in pb["sources"]}
        self.techs = []
        for tid, t in pb["techniques"].items():
            src = ", ".join("%s (%s)" % (names[n]["publisher"], n) for n in t.get("sources", []) if n in names)
            self.techs.append(dict(t, id=tid, count=len(catalog.ids({"tech": tid})),
                                   source_text=("Sources: " + src) if src else "", open=tid == self.target))
        self.tech_panel.items = self.techs
        self.medium_panel.items = [dict(m, id=mid, count=len(catalog.ids({"medium": mid})))
                                   for mid, m in pb["mediums"].items()]
        self.sources_panel.items = pb["sources"]
        self.sources_text.text = ("%d sources, all read for this playbook. Figures are quoted only from pages we "
                                  "could read; a few techniques cite the closest related source." % len(pb["sources"]))

    @handle("", "show")
    def form_show(self, **event_args):
        t = self.target
        if not t:
            return
        el = None
        if t in SECTIONS:
            el = window.document.getElementById("pb-" + t)
        elif t in [x["id"] for x in self.techs]:
            el = window.document.getElementById("t-" + t)
        if el:
            el.scrollIntoView({"block": "start"})

    @handle("filter_box", "change")
    def filter_box_change(self, **event_args):
        q = (self.filter_box.text or "").strip().lower()
        self.tech_panel.items = [t for t in self.techs
                                 if not q or q in ("%s %s %s" % (t["name"], t["what"], t.get("school", ""))).lower()]
