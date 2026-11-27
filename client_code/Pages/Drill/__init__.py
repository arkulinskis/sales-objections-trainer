import anvil.js
import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import DrillTemplate
from ... import catalog, router, sound, state

WRITTEN = ("email", "rfp", "chat")
BOX_DAYS = {1: 1, 2: 3, 3: 7, 4: 16, 5: 35}


def _clock(secs):
    secs = int(secs)
    return "%d:%02d" % (secs // 60, secs % 60)


class Drill(DrillTemplate):
    """#drill/<id>[/auto]: one objection, four steps. 1 hear the buyer (recorded clip, words can be hidden, phone-line
    sound for phone calls), 2 record your answer (takes stay in the browser) or type it for written mediums, 3 hear
    the model answer with why it works, 4 rate yourself (spaced repetition). Notes and a star on the side.
    Hands-free: hear, beep, record until you go quiet, model answer, rate, next (the "auto" address part keeps it on
    across objections). Locked objections show the teaser and the way to the full pack."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.oid = args[0] if args else ""
        self.auto = len(args) > 1 and args[1] == "auto"
        self._alive = True
        self._timer = 0
        self._save_t = 0
        self._t0 = 0
        self._last_seconds = 0
        self._playing = False
        self._auto_rec = False
        self._data: dict = {}
        self._show_words = bool(state.store_get("sot.words", True))
        self._tick_fn = anvil.js.report_exceptions(self._tick)
        self._save_fn = anvil.js.report_exceptions(self._save_note)
        self._cycle_fn = anvil.js.report_exceptions(self._auto_cycle)
        self._next_fn = anvil.js.report_exceptions(self._go_next)
        self.takes_panel.add_event_handler("x-play", self._play_take)
        self._load()

    # ------------------------------------------------------------------ loading
    def _load(self):
        catalog.ensure()
        if not self.oid:
            first = catalog.ids({"freeFirst": True})
            self.oid = first[0] if first else ""
        r = anvil.server.call("get_objection", self.oid)
        for part in (self.open_part, self.locked_part, self.missing_part, self.side_part):
            part.visible = False
        if not r.get("ok"):
            self.missing_part.visible = True
            state.heading(self.title_label, 1)
            return
        self._data = r
        o = r["item"]
        ch = catalog.chips(o)
        self.cat_chip.text = ch["cat"]
        self.medium_chip.text = ch["medium"]
        self.deal_chip.text = ch["deal"]
        self.persona_chip.text = ch["persona"]
        self.level_chip.text = ch["level"]
        self.title_label.text = "%s · %s" % (o["id"], ch["stage"])
        self.situation.text = o["situation"]
        q = catalog.queue()
        if self.oid in q and len(q) > 1:
            self.queue_label.text = "%d of %d%s" % (q.index(self.oid) + 1, len(q),
                                                     (" · " + catalog.queue_title()) if catalog.queue_title() else "")
        else:
            self.queue_label.text = ""
        if r["locked"]:
            self.locked_part.visible = True
            self.locked_quote.text = "“%s”" % o["objection"]
            state.heading(self.locked_quote, 1)
            p = catalog.pack()
            self.locked_text.text = ("The model answer, the coaching notes and both voice clips for this objection come "
                                     "with the full pack: %s objections for software, SaaS and services sales. "
                                     "%d are free to practise now." % (catalog.num(p["total"]), p["free"]))
            return
        self.open_part.visible = True
        self.side_part.visible = True
        self.objection_text.text = "“%s”" % o["objection"]
        state.heading(self.objection_text, 1)
        self._words()
        self.phone_check.visible = o["medium"] == "phone"
        self.phone_check.checked = bool(state.store_get("sot.phone", True))
        self.written_part.visible = o["medium"] in WRITTEN
        if o["medium"] in WRITTEN:
            self.typed_box.text = sound.typed(self.oid)
            self.hear_button.text = "Hear the message read out"
        self.model_part.visible = False
        self.rate_part.visible = False
        self.next_button.visible = False
        self.rate_result.visible = False
        signed = bool(r["signed_in"])
        self.notes_member.visible = signed
        self.notes_guest.visible = not signed
        self.star_button.visible = signed
        self.note_box.text = r.get("note") or ""
        state.set_control_attr(self.note_box, "aria-label", "Your notes on this objection")
        self.note_status.text = "Saved" if r.get("note") else ""
        self._star((r.get("practice") or {}).get("starred"))
        self._load_takes()
        self._auto_ui()
        if self.auto:
            window.setTimeout(self._cycle_fn, 500)

    def leave(self):
        """router.show() calls this when another page opens: stop sounds, recordings, timers; keep the note."""
        self._alive = False
        self.auto = False
        if self._save_t:
            window.clearTimeout(self._save_t)
            self._save_note()
        if self._timer:
            window.clearInterval(self._timer)
            self._timer = 0
        sound.stop()
        if sound.recording():
            sound.rec_stop()

    # ------------------------------------------------------------------ 1. the buyer
    def _words(self):
        self.objection_text.visible = self._show_words
        self.words_button.text = "Hide the words" if self._show_words else "Show the words"
        state.set_control_attr(self.words_button, "aria-pressed", "true" if self._show_words else "false")

    @handle("words_button", "click")
    def words_button_click(self, **event_args):
        self._show_words = not self._show_words
        state.store_set("sot.words", self._show_words)
        self._words()

    @handle("phone_check", "change")
    def phone_check_change(self, **event_args):
        state.store_set("sot.phone", bool(self.phone_check.checked))

    def _hear(self):
        o = self._data["item"]
        audio = self._data.get("audio") or {}
        self._playing = True
        self.hear_button.text = "Stop"
        why = sound.say(audio.get("q"), o["objection"], phone=bool(self.phone_check.checked) and o["medium"] == "phone")
        self._playing = False
        if self._alive:
            self.hear_button.text = "Hear it again"
        return why

    @handle("hear_button", "click")
    def hear_button_click(self, **event_args):
        if self._playing:
            sound.stop()
            return
        self._hear()

    # ------------------------------------------------------------------ 2. your answer
    def _tick(self):
        if not self._alive:
            return
        self.rec_label.text = "Recording " + _clock((window.Date.now() - self._t0) / 1000)

    def _timer_on(self):
        self._t0 = window.Date.now()
        self.rec_label.text = "Recording 0:00"
        self.rec_button.text = "Stop"
        self.rec_button.role = ["btn", "btn-danger", "btn-solid", "ic-stop"]
        self._timer = window.setInterval(self._tick_fn, 250)

    def _timer_off(self, seconds):
        if self._timer:
            window.clearInterval(self._timer)
            self._timer = 0
        self.rec_button.text = "Record again"
        self.rec_button.role = ["btn", "btn-primary", "ic-mic"]
        self._last_seconds = seconds or 0
        self.rec_label.text = ("Saved: %s. Play it back below, then hear the model answer." % _clock(seconds)
                               if seconds else "")

    @handle("rec_button", "click")
    def rec_button_click(self, **event_args):
        if self._auto_rec:
            sound.stop()  # ends the hands-free recording early (it saves the take)
            return
        if sound.recording():
            r = sound.rec_stop()
            self._timer_off(r.get("seconds") if r.get("ok") else 0)
            self._load_takes()
            return
        sound.stop()
        r = sound.rec_start(self.oid, self.dom_nodes["meter"])
        if not r.get("ok"):
            state.toast(r.get("error") or "Recording failed.", "error")
            return
        self._timer_on()

    def _load_takes(self):
        rows = sound.takes(self.oid)
        n = len(rows)
        self.takes_panel.items = [{"oid": self.oid, "i": t["i"], "seconds": t["seconds"], "when": t["when"],
                                   "label": "Take %d · %s · %s" % (n - k, _clock(t["seconds"]), state.ago(t["when"]))}
                                  for k, t in enumerate(rows)]

    def _play_take(self, i=0, **event_args):
        sound.play_take(self.oid, i)

    @handle("typed_box", "lost_focus")
    def typed_box_lost_focus(self, **event_args):
        sound.typed(self.oid, self.typed_box.text or "")

    # ------------------------------------------------------------------ 3. what works
    def _reveal(self, play=True):
        if self._data.get("locked"):
            return
        d = self._data.get("details")
        o = self._data["item"]
        self.model_part.visible = True
        self.rate_part.visible = True
        self.reveal_button.visible = False
        self.missing_text.visible = not d
        for c in (self.response_text, self.replay_button, self.why_text, self.next_text, self.avoid_text, self.tip_text):
            c.visible = bool(d)
        if not d:
            return
        self.response_text.text = d.get("response") or ""
        self.why_text.text = d.get("why") or ""
        self.next_text.text = d.get("next_step") or ""
        self.avoid_text.text = d.get("avoid") or ""
        self.tip_title.text = catalog.label("medium", o["medium"]) + " tip"
        self.tip_text.text = d.get("tip") or ""
        self.tech_panel.items = [{"id": t, "name": catalog.label("tech", t)} for t in (d.get("techniques") or [])]
        if play:
            self._play_answer()

    def _play_answer(self):
        d = self._data.get("details") or {}
        audio = self._data.get("audio") or {}
        self.replay_button.text = "Stop"
        why = sound.say(audio.get("a"), d.get("response") or "")
        if self._alive:
            self.replay_button.text = "Play it again"
        return why

    @handle("reveal_button", "click")
    def reveal_button_click(self, **event_args):
        if sound.recording():
            r = sound.rec_stop()
            self._timer_off(r.get("seconds") if r.get("ok") else 0)
            self._load_takes()
        self._reveal(True)

    @handle("replay_button", "click")
    def replay_button_click(self, **event_args):
        if self.replay_button.text == "Stop":
            sound.stop()
            return
        self._play_answer()

    # ------------------------------------------------------------------ 4. rate
    def _rate(self, rating):
        self.next_button.visible = True
        self.rate_result.visible = True
        if not state.me():
            self.rate_result.text = "Create a free account and the ones you miss come back for review on their own."
        else:
            mode = "run" if self.oid in catalog.queue() and len(catalog.queue()) > 1 else "drill"
            r = state.call("practice_rate", self.oid, rating, self._last_seconds, mode)
            if r is None:
                return
            box = r.get("box") or 1
            if rating == "nailed":
                self.rate_result.text = "Strong. It comes back in %s to keep it sharp." % state.plural(BOX_DAYS[box], "day")
            elif rating == "close":
                self.rate_result.text = "Close is good. It comes back in %s." % (
                    "12 hours" if box == 1 else state.plural(BOX_DAYS[box] // 2 or 1, "day"))
            else:
                self.rate_result.text = "No problem: that's what practice is for. It comes back in 10 minutes."
        if self.auto:
            self.auto_label.text = "Next objection in a moment..."
            window.setTimeout(self._next_fn, 1400)

    @handle("nailed_button", "click")
    def nailed_button_click(self, **event_args):
        self._rate("nailed")

    @handle("close_button", "click")
    def close_button_click(self, **event_args):
        self._rate("close")

    @handle("missed_button", "click")
    def missed_button_click(self, **event_args):
        self._rate("missed")

    def _next_id(self):
        q = catalog.queue()
        if self.oid in q:
            i = q.index(self.oid)
            if i + 1 < len(q):
                return q[i + 1]
            return None if self.auto else q[0]
        ids = catalog.ids({} if catalog.pack().get("has_pack") else {"free": True})
        if not ids:
            return None
        if self.oid in ids:
            return ids[(ids.index(self.oid) + 1) % len(ids)]
        return ids[0]

    def _go_next(self):
        if not self._alive:
            return
        nid = self._next_id()
        if nid is None:
            self.auto = False
            self._auto_ui()
            state.toast("That was the last one in this run. Well done!", "ok")
            return
        if self.auto:
            router.go("drill", nid, "auto")
        else:
            router.go("drill", nid)

    @handle("next_button", "click")
    def next_button_click(self, **event_args):
        self._go_next()

    @handle("free_button", "click")
    def free_button_click(self, **event_args):
        free = catalog.ids({"free": True})
        if free:
            router.go("drill", free[0])

    # ------------------------------------------------------------------ notes + star
    @handle("note_box", "change")
    def note_box_change(self, **event_args):
        self.note_status.text = "Typing..."
        if self._save_t:
            window.clearTimeout(self._save_t)
        self._save_t = window.setTimeout(self._save_fn, 1200)

    @handle("note_box", "lost_focus")
    def note_box_lost_focus(self, **event_args):
        if self._save_t:
            window.clearTimeout(self._save_t)
            self._save_note()

    def _save_note(self):
        self._save_t = 0
        if not state.me() or self._data.get("locked") or not self._data:
            return
        r = anvil.server.call_s("note_save", self.oid, self.note_box.text or "")
        if self._alive:
            if r.get("ok"):
                self.note_status.text = "" if r.get("empty") else "Saved"
            else:
                self.note_status.text = r.get("error") or "Not saved"

    def _star(self, on):
        self.star_button.text = "Starred" if on else "Star"
        self.star_button.role = ["btn", "btn-sm", "btn-ghost", "ic-star", "star-on"] if on else ["btn", "btn-sm", "btn-ghost", "ic-star"]
        state.set_control_attr(self.star_button, "aria-pressed", "true" if on else "false")

    @handle("star_button", "click")
    def star_button_click(self, **event_args):
        r = state.call("star_toggle", self.oid)
        if r:
            self._star(r["starred"])

    # ------------------------------------------------------------------ hands-free
    def _auto_ui(self):
        self.auto_button.text = "Stop hands-free" if self.auto else "Start hands-free"
        self.auto_button.role = (["btn", "btn-block", "btn-primary", "ic-stop"] if self.auto
                                 else ["btn", "btn-block", "ic-headphones"])
        if not self.auto:
            self.auto_label.text = ""

    @handle("auto_button", "click")
    def auto_button_click(self, **event_args):
        if self.auto:
            self.auto = False
            sound.stop()
            self._auto_ui()
            return
        self.auto = True
        self._auto_ui()
        self._auto_cycle()

    def _auto_cycle(self):
        if not (self.auto and self._alive) or self._data.get("locked"):
            return
        self._auto_ui()
        self.auto_label.text = "The buyer is speaking..."
        why = self._hear()
        if not (self.auto and self._alive) or why == "stopped":
            return
        sound.beep()
        self.auto_label.text = "Your turn. Answer out loud; stop talking when you're done."
        self._timer_on()
        self._auto_rec = True
        r = sound.rec_until_silence(self.oid, self.dom_nodes["meter"], 90, 2.2)
        self._auto_rec = False
        if not self._alive:
            return
        self._timer_off(r.get("seconds") if r.get("ok") else 0)
        self._load_takes()
        if not r.get("ok"):
            state.toast(r.get("error") or "Recording failed.", "error")
            self.auto = False
            self._auto_ui()
            return
        if r.get("why") == "nothing":
            self.auto = False
            self._auto_ui()
            self.auto_label.text = "No answer heard, so hands-free paused. Press Start when you're ready."
            return
        if not self.auto:
            return
        self.auto_label.text = "Here's what works..."
        self._reveal(True)
        if self.auto and self._alive:
            self.auto_label.text = "Rate your answer to move on."
