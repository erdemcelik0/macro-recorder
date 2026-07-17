"""
Macro Recorder & Player
=======================
Usage:
  python macro_recorder.py

Hotkeys:
  F6  -> Start recording
  F7  -> Stop recording and save
  F8  -> Play the macro
  F9  -> Stop playback
  ESC -> Quit

Install:
  pip install pynput pyautogui keyboard
"""

import json
import os
import sys
import threading
import time

import pyautogui
import keyboard
from pynput import mouse, keyboard as kb

# -----------------------------------------------------------------------------
# Settings
# -----------------------------------------------------------------------------
RECORDING_FILE = "macro_recording.json"
PLAYBACK_SPEED = 1.0   # 1.0 = original timing, 0.5 = 2x faster, 2.0 = half speed
REPEAT_COUNT = 0       # how many times to replay (0 = loop forever)
PLAYBACK_START_DELAY = 1  # seconds to wait before playback starts

pyautogui.FAILSAFE = True  # move mouse to a screen corner to abort
pyautogui.PAUSE = 0.01

# -----------------------------------------------------------------------------
# Global state
# -----------------------------------------------------------------------------
events = []
recording = False
playing = False
record_start_time = 0.0

# -----------------------------------------------------------------------------
# Recording
# -----------------------------------------------------------------------------

def start_recording():
    global events, recording, record_start_time
    events = []
    recording = True
    record_start_time = time.time()
    print("\nRecording started! (F7 to stop)\n")


def stop_recording():
    global recording
    if not recording:
        return
    recording = False
    with open(RECORDING_FILE, "w", encoding="utf-8") as f:
        json.dump(events, f, indent=2, ensure_ascii=False)
    print(f"\nRecording stopped. {len(events)} events saved -> '{RECORDING_FILE}'\n")


def elapsed():
    return round(time.time() - record_start_time, 4)

# -----------------------------------------------------------------------------
# Mouse listener
# -----------------------------------------------------------------------------

def on_mouse_move(x, y):
    # Continuous move events would bloat the recording file; only clicks and
    # scrolls are captured. Enable here if move tracking is ever needed.
    pass


def on_mouse_click(x, y, button, pressed):
    if recording:
        events.append({
            "type": "mouse_click",
            "x": x,
            "y": y,
            "button": str(button),
            "pressed": pressed,
            "time": elapsed(),
        })
        state = "down" if pressed else "up"
        print(f"  mouse ({x}, {y}) {button} {state}  [{elapsed()}s]")


def on_mouse_scroll(x, y, dx, dy):
    if recording:
        events.append({
            "type": "mouse_scroll",
            "x": x,
            "y": y,
            "dx": dx,
            "dy": dy,
            "time": elapsed(),
        })
        print(f"  scroll ({x},{y}) dx={dx} dy={dy}  [{elapsed()}s]")

# -----------------------------------------------------------------------------
# Keyboard listener
# -----------------------------------------------------------------------------

def on_key_press(key):
    if not recording:
        return
    try:
        value = key.char
        event_type = "key_char"
    except AttributeError:
        value = str(key)
        event_type = "key_special"

    events.append({
        "type": event_type,
        "value": value,
        "action": "press",
        "time": elapsed(),
    })
    print(f"  key '{value}' pressed  [{elapsed()}s]")


def on_key_release(key):
    if not recording:
        return
    try:
        value = key.char
        event_type = "key_char"
    except AttributeError:
        value = str(key)
        event_type = "key_special"

    events.append({
        "type": event_type,
        "value": value,
        "action": "release",
        "time": elapsed(),
    })

# -----------------------------------------------------------------------------
# Playback
# -----------------------------------------------------------------------------

SPECIAL_KEY_MAP = {
    "Key.space": "space",
    "Key.enter": "enter",
    "Key.backspace": "backspace",
    "Key.tab": "tab",
    "Key.shift": "shift",
    "Key.shift_r": "shift",
    "Key.ctrl_l": "ctrl",
    "Key.ctrl_r": "ctrl",
    "Key.alt_l": "alt",
    "Key.alt_r": "alt",
    "Key.caps_lock": "capslock",
    "Key.delete": "delete",
    "Key.home": "home",
    "Key.end": "end",
    "Key.page_up": "pageup",
    "Key.page_down": "pagedown",
    "Key.up": "up",
    "Key.down": "down",
    "Key.left": "left",
    "Key.right": "right",
    "Key.f1": "f1", "Key.f2": "f2", "Key.f3": "f3",
    "Key.f4": "f4", "Key.f5": "f5", "Key.f6": "f6",
    "Key.f7": "f7", "Key.f8": "f8", "Key.f9": "f9",
    "Key.f10": "f10", "Key.f11": "f11", "Key.f12": "f12",
    "Key.esc": "esc",
    "Key.cmd": "winleft",
}

# Modifier keys — tracked so key combos can be replayed as proper hotkeys
MODIFIER_KEYS = {"ctrl", "shift", "alt", "winleft"}


def translate_key(value):
    return SPECIAL_KEY_MAP.get(value, value)


def key_name(event):
    """Return the pyautogui key name for a recorded event."""
    if event["type"] == "key_char":
        value = event.get("value", "")
        if not value:
            return ""
        # Map control characters back to their letter:
        # Ctrl+A = \x01, Ctrl+B = \x02, ..., Ctrl+Z = \x1A
        if len(value) == 1 and ord(value) < 32:
            return chr(ord(value) + 64).lower()  # \x01->'a', \x03->'c', \x16->'v'
        return value.lower()
    elif event["type"] == "key_special":
        return translate_key(event.get("value", ""))
    return ""


def play_macro(path=RECORDING_FILE, repeat=REPEAT_COUNT, speed=PLAYBACK_SPEED):
    global playing

    if not os.path.exists(path):
        print(f"\nRecording file not found: '{path}'\n")
        return

    with open(path, "r", encoding="utf-8") as f:
        recorded_events = json.load(f)

    if not recorded_events:
        print("\nRecording is empty!\n")
        return

    print(f"\nPlayback starting in {PLAYBACK_START_DELAY} second(s)...")
    print("   (press F9 to stop)\n")
    time.sleep(PLAYBACK_START_DELAY)

    playing = True
    loop = 0

    while playing:
        loop += 1
        print(f"Loop {loop} started ({len(recorded_events)} events)")
        prev_time = 0.0
        held_modifiers = set()  # modifiers currently held down

        for event in recorded_events:
            if not playing:
                break

            # Reproduce the original timing, scaled by the speed multiplier
            delay = (event["time"] - prev_time) * speed
            if delay > 0:
                time.sleep(delay)
            prev_time = event["time"]

            event_type = event["type"]
            action = event.get("action", "")

            if event_type == "mouse_click":
                button = pyautogui.PRIMARY if "left" in event["button"] else \
                         pyautogui.SECONDARY if "right" in event["button"] else \
                         pyautogui.MIDDLE
                if event["pressed"]:
                    pyautogui.mouseDown(event["x"], event["y"], button=button)
                else:
                    pyautogui.mouseUp(event["x"], event["y"], button=button)

            elif event_type == "mouse_scroll":
                pyautogui.scroll(event["dy"], x=event["x"], y=event["y"])

            elif event_type in ("key_char", "key_special"):
                key = key_name(event)
                if not key:
                    continue

                if key in MODIFIER_KEYS:
                    if action == "press":
                        held_modifiers.add(key)
                    else:
                        held_modifiers.discard(key)
                    try:
                        if action == "press":
                            pyautogui.keyDown(key)
                        else:
                            pyautogui.keyUp(key)
                    except Exception:
                        pass

                else:
                    # Regular key — if modifiers are held, replay as a hotkey
                    # combo (e.g. ctrl+c) instead of raw keydown/keyup events,
                    # which pyautogui does not combine reliably.
                    if action == "press":
                        if held_modifiers:
                            combo = [k for k in list(held_modifiers) + [key] if k]
                            if not combo or not combo[-1]:
                                continue
                            print(f"  hotkey: {'+'.join(combo)}")
                            try:
                                for mod in held_modifiers:
                                    pyautogui.keyUp(mod)
                                pyautogui.hotkey(*combo)
                                for mod in held_modifiers:
                                    pyautogui.keyDown(mod)
                            except Exception as exc:
                                print(f"  hotkey error: {exc}")
                        else:
                            try:
                                pyautogui.keyDown(key)
                            except Exception:
                                pass
                    else:
                        if not held_modifiers:
                            try:
                                pyautogui.keyUp(key)
                            except Exception:
                                pass

        # Release any modifiers still held at the end of the loop
        for mod in list(held_modifiers):
            try:
                pyautogui.keyUp(mod)
            except Exception:
                pass
        held_modifiers.clear()

        print(f"Loop {loop} finished.")

        if repeat != 0 and loop >= repeat:
            break

    playing = False
    print("\nPlayback finished.\n")


def stop_playback():
    global playing
    playing = False
    print("\nPlayback stopped.\n")

# -----------------------------------------------------------------------------
# Hotkey handler
# -----------------------------------------------------------------------------

def register_hotkeys():
    keyboard.add_hotkey("f6", start_recording)
    keyboard.add_hotkey("f7", stop_recording)
    keyboard.add_hotkey("f8", lambda: threading.Thread(
        target=play_macro, daemon=True).start())
    keyboard.add_hotkey("f9", stop_playback)

# -----------------------------------------------------------------------------
# Listeners
# -----------------------------------------------------------------------------

def start_listeners():
    mouse_listener = mouse.Listener(
        on_click=on_mouse_click,
        on_scroll=on_mouse_scroll,
    )
    keyboard_listener = kb.Listener(
        on_press=on_key_press,
        on_release=on_key_release,
    )
    mouse_listener.start()
    keyboard_listener.start()
    return mouse_listener, keyboard_listener

# -----------------------------------------------------------------------------
# Main
# -----------------------------------------------------------------------------

def main():
    print("=" * 50)
    print("  MACRO RECORDER & PLAYER")
    print("=" * 50)
    print("  F6  -> Start recording")
    print("  F7  -> Stop recording and save")
    print(f"  F8  -> Play macro ({REPEAT_COUNT}x, {PLAYBACK_SPEED}x speed)")
    print("  F9  -> Stop playback")
    print("  ESC -> Quit")
    print("=" * 50)
    print(f"\n  Recording file : {RECORDING_FILE}")
    print(f"  Playback speed : {PLAYBACK_SPEED}x")
    print(f"  Repeat count   : {'infinite' if REPEAT_COUNT == 0 else REPEAT_COUNT}x")
    print("\n  Ready. Press a hotkey...\n")

    register_hotkeys()
    mouse_listener, keyboard_listener = start_listeners()

    try:
        keyboard.wait("esc")
    except KeyboardInterrupt:
        pass

    print("\nExiting...")
    mouse_listener.stop()
    keyboard_listener.stop()
    sys.exit(0)


if __name__ == "__main__":
    main()
