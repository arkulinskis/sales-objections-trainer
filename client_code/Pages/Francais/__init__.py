import anvil.server
from anvil import *

from ._anvil_designer import FrancaisTemplate
from ... import catalog, router, state


class Francais(FrancaisTemplate):
    """#francais: the objections written in Québec business French. The whole page is in French. Shows how many are really
    here: the free ones, plus what an admin has imported."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        catalog.ensure()
        d = anvil.server.call("get_french")
        self.all, self.has = d["items"], d["has_pack"]
        catalog.add(self.all)
        n, free = d["total"], d["free"]
        self.count.text = ("%d objections, dont %d gratuites." % (n, free) if n > free else
                           "%d objections gratuites pour commencer. La suite arrive avec la banque complète." % free)
        cats = sorted({o["cat"] for o in self.all}, key=lambda c: list(catalog.FR["cat"]).index(c))
        self.cat_drop.items = [("Toutes les catégories", "")] + [(catalog.FR["cat"][c], c) for c in cats]
        self.filter_part.visible = n > free
        self.pack_part.visible = n > free and not self.has
        self._draw()

    def _draw(self):
        c = self.cat_drop.selected_value
        items = []
        for o in sorted(self.all, key=lambda o: (not o.get("free"), o["id"])):
            if c and o["cat"] != c:
                continue
            ch = catalog.chips(o)
            items.append(dict(o, _meta=" · ".join([ch["cat"], ch["medium"], ch["persona"], ch["level"]]), _locked=not (self.has or o.get("free"))))
        self.items = items
        self.rows.items = items

    @handle("cat_drop", "change")
    def cat_drop_change(self, **event_args):
        self._draw()

    @handle("run_button", "click")
    def run_button_click(self, **event_args):
        ids = [o["id"] for o in self.items if not o["_locked"]]
        if ids:
            catalog.set_queue(ids, "En français")
            router.go("drill", ids[0])
