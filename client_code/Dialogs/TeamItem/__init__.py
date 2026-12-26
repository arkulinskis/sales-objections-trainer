import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import TeamItemTemplate
from ... import catalog, sound, state

SPOT = "_own"   # where the new recording waits on this device until it is saved


class TeamItem(TeamItemTemplate):
    """The manager writes, or says, an objection the company really hears. Private to the team."""

    def __init__(self, oid="", **properties):
        super().__init__(**properties)
        self.oid = oid
        self.new_clip = False
        t = catalog.tax()
        self.medium_drop.items = [(v, k) for k, v in t["mediums"].items()]
        self.persona_drop.items = [(v, k) for k, v in t["personas"].items()]
        self.cat_drop.items = [(v, k) for k, v in t["categories"].items()]
        self.lang_drop.items = [("English", "en"), ("French", "fr-CA")]
        self.medium_drop.selected_value, self.persona_drop.selected_value, self.cat_drop.selected_value = "phone", "manager", "NEE"
        self.lang_drop.selected_value = "en"
        self.delete_button.visible = bool(oid)
        self.title.text = "Edit your objection" if oid else "Add an objection you really hear"
        self.has_clip = False
        if oid:
            r = state.call("team_item_get", oid)
            if r:
                o = r["item"]
                self.objection_box.text, self.situation_box.text = o["objection"], o["situation"]
                self.response_box.text, self.why_box.text = o["response"], o["why"]
                self.medium_drop.selected_value, self.persona_drop.selected_value = o["medium"], o["persona"]
                self.cat_drop.selected_value, self.lang_drop.selected_value = o["cat"], o["lang"]
                self.has_clip = o["clip"]
        self._clip_text()

    def _clip_text(self):
        self.clip_text.text = ("New recording ready. It is saved with the objection." if self.new_clip else
                               "Has a recording. Record again to replace it." if self.has_clip else
                               "No recording: the line is read out by the browser's own voice.")
        self.play_button.visible = self.new_clip
        self.drop_button.visible = self.new_clip or self.has_clip

    @handle("rec_button", "click")
    def rec_button_click(self, **event_args):
        if sound.recording():
            r = sound.rec_stop()
            self.rec_button.text = "Record again"
            self.new_clip = bool(r.get("ok"))
            self._clip_text()
            return
        r = sound.rec_start(SPOT, self.dom_nodes["meter"])
        if r.get("ok"):
            self.rec_button.text = "Stop"
            self.clip_text.text = "Recording. Say it the way the buyer does, then press Stop."
        else:
            state.toast(r.get("error") or "Recording failed.", "error")

    @handle("play_button", "click")
    def play_button_click(self, **event_args):
        sound.play_take(SPOT, 0)

    @handle("drop_button", "click")
    def drop_button_click(self, **event_args):
        self.new_clip = self.has_clip = False
        self._clip_text()

    def _close(self, value):
        if sound.recording():
            sound.rec_stop()
        sound.delete_takes(SPOT)
        self.raise_event("x-close-alert", value=value)

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self._close(None)

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        if sound.recording():
            self.rec_button_click()
        data = {"objection": self.objection_box.text, "situation": self.situation_box.text, "response": self.response_box.text,
                "why": self.why_box.text, "medium": self.medium_drop.selected_value, "persona": self.persona_drop.selected_value,
                "cat": self.cat_drop.selected_value, "lang": self.lang_drop.selected_value}
        media = sound.take_media(SPOT, 0) if self.new_clip else None
        self.save_button.enabled = False
        r = anvil.server.call("team_item_save", self.oid, data, media, not (self.new_clip or self.has_clip))
        self.save_button.enabled = True
        if not r.get("ok"):
            self.error.text, self.error.visible = r.get("error"), True
            return
        self._close(True)

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if window.confirm("Delete this objection for the whole team?") and state.call("team_item_delete", self.oid):
            self._close(True)
