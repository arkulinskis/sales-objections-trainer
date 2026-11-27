"""Audio for the pages: a thin Python face on window.SOT (theme/assets/sot-audio.js).

Every call that waits returns when the sound or recording is done (a JS Promise handed to Python is awaited).
Results come back as plain dicts (the engine returns JSON text).
"""
import json

from anvil.js import window


def play(url, phone=False, rate=1.0):
    """Play a clip; returns 'ended', 'stopped' or 'error'."""
    return window.SOT.play(url, {"phone": bool(phone), "rate": rate})


def speak(text, rate=1.0):
    """The browser's own voice, used only when the recorded clips aren't available."""
    return window.SOT.speak(text, {"rate": rate})


def say(url, text, phone=False, rate=1.0):
    """The recorded clip when there is one, else the browser's voice. Returns 'ended', 'stopped' or 'error'."""
    if url:
        why = play(url, phone, rate)
        if why != "error":
            return why
    return speak(text, rate)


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


def rec_until_silence(oid, canvas, max_sec=90, quiet_sec=2.2):
    return json.loads(window.SOT.recUntilSilence(oid, canvas, max_sec, quiet_sec))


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
