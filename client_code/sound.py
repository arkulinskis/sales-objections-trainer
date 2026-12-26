"""Audio for the pages: a thin Python face on window.SOT (theme/assets/sot-audio.js).

Every call that waits returns when the sound or recording is done (a JS Promise handed to Python is awaited).
Results come back as plain dicts (the engine returns JSON text).
"""
import json

from anvil.js import window


def play(url, phone=False, rate=1.0):
    """Play a clip; returns 'ended', 'stopped' or 'error'."""
    return window.SOT.play(url, {"phone": bool(phone), "rate": rate})


def speak(text, rate=1.0, lang=""):
    """The browser's own voice, used only when the recorded clips aren't available."""
    return window.SOT.speak(text, {"rate": rate, "lang": lang})


def has_voice(lang):
    """Does this device have a voice for this language? (French ones are read out only when it does.)"""
    return bool(window.SOT.hasVoice(lang))


def say(url, text, phone=False, rate=1.0, lang=""):
    """The recorded clip when there is one, else the browser's voice. Returns 'ended', 'stopped' or 'error'."""
    if url:
        why = play(url, phone, rate)
        if why != "error":
            return why
    return speak(text, rate, lang)


def hear_then_record(oid, canvas, url, text, phone=False, lang=""):
    """The buyer speaks and recording starts the moment they stop, so the wait that is measured is a real wait."""
    return json.loads(window.SOT.hearThenRecord(oid, canvas, url or "", text, bool(phone), lang))


def measure(oid, i=0):
    """The pause meter for one take: {heard, wait, talk, longest, pauses, gaps, total, live} (seconds)."""
    return json.loads(window.SOT.measureTake(oid, i))


def last_pause():
    """The newest measured answer on this device ({wait, talk, when, oid}), or None. Never sent anywhere."""
    text = window.SOT.lastPause()
    return json.loads(text) if text else None


def take_media(oid, i):
    """A take as an Anvil Media object, only for a send button the person presses."""
    import anvil.js
    blob = window.SOT.takeBlob(oid, i)
    return anvil.js.to_media(blob) if blob else None


def delete_take(oid, i):
    window.SOT.deleteTake(oid, i)


def stop():
    window.SOT.stop()


def beep():
    window.SOT.beep()


def recording():
    return bool(window.SOT.recording())


def rec_start(oid, canvas):
    return json.loads(window.SOT.recStart(oid, canvas))


def rec_stop():
    return json.loads(window.SOT.recStop())


def rec_until_silence(oid, canvas, max_sec=90, quiet_sec=2.2, opened=False):
    return json.loads(window.SOT.recUntilSilence(oid, canvas, max_sec, quiet_sec, opened))


def load_clip(media):
    """Put one recording on the page's player (SOT.clip): {ok, seconds}."""
    return json.loads(window.SOT.clip.load(media.get_bytes(), media.content_type or "audio/webm"))


def takes(oid):
    return json.loads(window.SOT.takes(oid))


def play_take(oid, i):
    return window.SOT.playTake(oid, i)


def delete_takes(oid):
    window.SOT.deleteTakes(oid)


def typed(oid, text=None):
    if text is None:
        return str(window.SOT.typed(oid) or "")
    return window.SOT.typed(oid, text)
