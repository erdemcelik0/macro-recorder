# Macro Recorder & Player

A lightweight Windows macro recorder/player: captures mouse clicks/scrolls
and keyboard input with precise timing, saves them to JSON, and replays
them — including modifier-key hotkey combinations (Ctrl+C, Ctrl+Shift+Z,
etc.), which naive replay approaches usually get wrong.

## Key Features
- **Global hotkeys** — F6 start recording, F7 stop & save, F8 play,
  F9 stop playback, Esc to quit.
- **Timing-accurate playback** — replays actions at their original
  intervals, scaled by a configurable speed multiplier.
- **Correct modifier-key handling** — tracks held modifiers during
  recording and re-issues them as proper `pyautogui.hotkey()` combinations
  during playback, instead of naively replaying raw keydown/keyup events.
- **Configurable repeat count and playback speed.**
- **Fail-safe** — `pyautogui.FAILSAFE` enabled (move mouse to a screen
  corner to abort).

## Tech Stack
Python, `pynput` (recording), `pyautogui` (playback), `keyboard` (global
hotkeys).

## Installation & Usage
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

python macro_recorder.py
```
Press **F6** to start recording, perform the actions to capture, **F7** to
stop and save to `macro_recording.json`, then **F8** to play them back.
