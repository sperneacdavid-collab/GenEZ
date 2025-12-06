#!/usr/bin/env python3
"""Screen OCR utility

Capture the screen (full or a specified region) or read an image file and run OCR
using Tesseract via pytesseract.

Notes:
- Requires Tesseract installed on the system (e.g. `brew install tesseract` on macOS).
- On macOS you must grant Screen Recording permission for Python if you want
  to capture the screen.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional, Tuple

from PIL import Image
import threading
import os
import re
import subprocess

try:
	import tkinter as tk
	TK_AVAILABLE = True
except Exception:
	tk = None
	TK_AVAILABLE = False

try:
	import pyautogui
except Exception:  # pragma: no cover - imported at runtime
	pyautogui = None

try:
	import pytesseract
except Exception:  # pragma: no cover - runtime dependency
	pytesseract = None

# optional global hotkey listener (pynput)
try:
	from pynput import keyboard as _pynput_keyboard
	PYNPUT_AVAILABLE = True
except Exception:
	_pynput_keyboard = None
	PYNPUT_AVAILABLE = False


def parse_region(value: str) -> Tuple[int, int, int, int]:
	"""Parse region string of form x,y,w,h into ints."""
	parts = value.split(",")
	if len(parts) != 4:
		raise argparse.ArgumentTypeError("region must be x,y,w,h")
	return tuple(int(p) for p in parts)  # type: ignore[return-value]


# Suspicious phrases to flag as potential scams. Matching is case-insensitive substring.
SUSPICIOUS_PHRASES = [
	"your device is infected",
	"critical security alert",
	"immediate action required",
	"your computer is at risk",
	"virus detected",
	"system failure warning",
	"click here to fix now",
	"your password has been compromised",
	"your account will be suspended",
	"update required to continue",
	"do not close this window",
	"call this number for support",
	"your data is being stolen",
	"malware blocked",
	"windows security damaged",
	"mac security damaged",
	"you have won a prize",
	"congratulations! you are",
	"claim your reward",
	"suspicious activity detected",
	"free gift card",
	"windows support",
	"breach",
	"major security",
	"personal data",
	"banking information",
]


def detect_scam(text: str) -> Optional[str]:
	"""Return the matching suspicious phrase if any found in text (case-insensitive), else None."""
	if not text:
		return None

	# Normalize text: lowercase and replace non-alphanumeric with spaces
	normalized = re.sub(r"[^0-9a-z]+", " ", text.lower()).strip()
	if not normalized:
		return None

	for phrase in SUSPICIOUS_PHRASES:
		# normalize phrase the same way
		norm_phrase = re.sub(r"[^0-9a-z]+", " ", phrase.lower()).strip()
		if not norm_phrase:
			continue
		# require whole-word match using word boundaries on normalized text
		pattern = r"\b" + re.escape(norm_phrase) + r"\b"
		if re.search(pattern, normalized):
			return phrase
	return None


def _show_alert_thread(text: str, matched: str, url: Optional[str], duration: float) -> None:
	# Ignore text/url; show fixed warning and Exit instruction
	root = tk.Tk()
	root.overrideredirect(True)
	root.attributes("-topmost", True)

	frame = tk.Frame(root, bg="#cc2222", bd=2, relief="flat")
	frame.pack(fill="both", expand=True)

	header = tk.Label(frame, text="SUSPECTED SCAM", bg="#cc2222", fg="white", font=("Helvetica", 18, "bold"))
	header.pack(padx=12, pady=(12, 6))

	body = tk.Label(frame, text="EXIT Website immediately", bg="#cc2222", fg="white", font=("Helvetica", 12, "bold"))
	body.pack(padx=12, pady=(0, 10))

	btn = tk.Button(frame, text="Exit", command=lambda: os._exit(0), bg="#ffffff", fg="#000000")
	btn.pack(padx=8, pady=(0, 12))

	root.update_idletasks()
	screen_w = root.winfo_screenwidth()
	w = root.winfo_reqwidth()
	h = root.winfo_reqheight()
	margin = 10
	x = screen_w - w - margin
	y = margin
	root.geometry(f"{w}x{h}+{x}+{y}")

	def _close():
		try:
			root.destroy()
		except Exception:
			pass

	root.after(int(duration * 1000), _close)
	try:
		root.mainloop()
	except Exception:
		try:
			root.destroy()
		except Exception:
			pass


def show_alert_overlay(text: str, matched: str, duration: float = 5.0) -> None:
	if TK_AVAILABLE:
		t = threading.Thread(target=_show_alert_thread, args=(text, matched, None, duration), daemon=True)
		t.start()
	else:
		# Fallback: use macOS notification with fixed message
		safe_title = "SUSPECTED SCAM"
		safe_body = "EXIT Website immediately"
		try:
			subprocess.run(["osascript", "-e", f'display notification "{safe_body}" with title "{safe_title}"'], check=False)
		except Exception:
			print("[ALERT]", safe_title)
			print(safe_body)


def capture_screen(region: Optional[Tuple[int, int, int, int]] = None) -> Image.Image:
	if pyautogui is None:
		raise RuntimeError("pyautogui is not installed; install requirements.txt first")
	if region:
		x, y, w, h = region
		return pyautogui.screenshot(region=(x, y, w, h))
	return pyautogui.screenshot()


def image_ocr(image: Image.Image) -> str:
	if pytesseract is None:
		raise RuntimeError("pytesseract is not installed; install requirements.txt first")
	# Simple default: english
	return pytesseract.image_to_string(image)


def main(argv: Optional[list[str]] = None) -> int:
	parser = argparse.ArgumentParser(description="Screen capture + OCR utility")
	group = parser.add_mutually_exclusive_group(required=False)
	group.add_argument("--full", action="store_true", help="Capture the full screen")
	group.add_argument("--region", type=parse_region, help="Capture region as x,y,w,h")
	group.add_argument("--file", type=Path, help="Run OCR on an existing image file")
	# Optional positional start command: allow running `python main.py "Start Protection"`
	parser.add_argument("start_command", nargs="*", help=argparse.SUPPRESS)
	# live/watch mode: capture repeatedly
	parser.add_argument("--live", action="store_true", help="Continuously capture and OCR at --interval seconds")
	parser.add_argument("--interval", type=float, default=5.0, help="Seconds between captures in live mode (default: 5.0)")
	parser.add_argument("--changes-only", action="store_true", help="In live mode, only print OCR output when it changes from the previous capture")
	parser.add_argument("--out-dir", type=Path, help="Directory to save timestamped captures in live mode")
	parser.add_argument("--duration", type=float, help="Stop live mode after this many seconds (optional)")
	parser.add_argument("--out-image", type=Path, help="Save captured image to path")
	parser.add_argument("--lang", default="eng", help="Tesseract language (default: eng)")
	parser.add_argument("--save-text", type=Path, help="Save OCR text to file")
	parser.add_argument("--verbose", action="store_true")
	parser.add_argument("--overlay", type=Path, help="Path to an image to display at top-right when a suspected scam is detected (optional)")
	parser.add_argument("--overlay-duration", type=float, default=5.0, help="Seconds to show the overlay when a scam is detected (default: 5.0)")
	parser.add_argument("--manual", action="store_true", help="Manual capture mode: press ` (backtick) in the terminal to take a screenshot and run OCR (requires a TTY)")
	parser.add_argument("--hotkey", action="store_true", help="Enable global hotkey (backtick) to trigger screenshot+OCR (requires pynput and OS accessibility permissions)")

	args = parser.parse_args(argv)

	# If invoked with the exact start phrase (quoted if it contains spaces),
	# treat it as a shortcut to start live full-screen protection.
	start_phrase = None
	if getattr(args, "start_command", None):
		start_phrase = " ".join(args.start_command).strip()
		if start_phrase.lower() == "start":
			# enable live full-screen with defaults
			args.full = True
			args.live = True

	# Expand user (~) in path-like args so shell shortcuts work when passed to the script
	if args.file:
		args.file = Path(str(args.file)).expanduser()
	if args.out_image:
		args.out_image = Path(str(args.out_image)).expanduser()
	if args.save_text:
		args.save_text = Path(str(args.save_text)).expanduser()
	if args.out_dir:
		args.out_dir = Path(str(args.out_dir)).expanduser()

	# Auto-start behavior: when script is launched without any mode flags or positional
	# commands, begin live full-screen capture automatically. This makes `python main.py`
	# start protection immediately as requested.
	no_mode_selected = not any([
		args.file,
		args.live,
		getattr(args, 'manual', False),
		getattr(args, 'hotkey', False),
		getattr(args, 'watch_clipboard', False),
	]) and (not getattr(args, 'start_command', None))
	if no_mode_selected:
		args.full = True
		args.live = True
		# Save captures by default when auto-starting so screenshots are produced
		if not args.out_dir and not args.out_image:
			args.out_dir = Path("captures")
			# expand/ensure dir later in live loop
		if args.verbose:
			print("No mode specified — auto-starting live full-screen capture")

	# Validate dependencies
	if pytesseract is None:
		print("pytesseract not installed. See README and requirements.txt.")
		return 2
	if pyautogui is None and (not args.file):
		print("pyautogui not installed. See README and requirements.txt.")
		return 2

	# configure tesseract command if needed (user can override via env/PATH)
	pytesseract.pytesseract.tesseract_cmd = getattr(pytesseract.pytesseract, "tesseract_cmd", "tesseract")

	def do_ocr_on_image(image: Image.Image) -> str:
		# simple preprocessing: convert to RGB
		if image.mode != "RGB":
			image = image.convert("RGB")
		return pytesseract.image_to_string(image, lang=args.lang).strip()

	# Single-run modes (file or single capture)
	# Skip the single-run branch if manual or hotkey modes are requested.
	if args.file or ((not args.live) and (not getattr(args, 'manual', False)) and (not getattr(args, 'hotkey', False))):
		if args.file:
			if not args.file.exists():
				print(f"File not found: {args.file}")
				return 2
			image = Image.open(args.file)
		else:
			region = None if args.full else args.region
			if args.verbose:
				print(f"Capturing screen: region={region}")
			image = capture_screen(region)

		if args.out_image:
			image.save(args.out_image)
			if args.verbose:
				print(f"Saved capture to {args.out_image}")

		try:
			text = do_ocr_on_image(image)
		except Exception as exc:
			print("OCR failed:", exc)
			return 3

		if args.save_text:
			args.save_text.write_text(text, encoding="utf-8")
			if args.verbose:
				print(f"Saved OCR text to {args.save_text}")

		# detect suspicious phrases and flag
		matched = detect_scam(text)
		if matched:
			# Only show flagged information by default
			print("(Suspected Scam)")
			print(f"Matched phrase: {matched}")
			# show overlay alert
			try:
				show_alert_overlay(text, matched, getattr(args, 'overlay_duration', 5.0))
			except Exception:
				pass
		else:
			# When not matched, only print full OCR if verbose requested
			if args.verbose and not args.save_text:
				print(text)

		return 0

	# Manual mode: press backtick (`) in the terminal (TTY) to capture once per press
	if args.manual:
		# Manual mode requires a TTY to read single key presses
		if not sys.stdin.isatty():
			print("Manual mode requires a TTY (run from a terminal)")
			return 2
		region = None if args.full else args.region
		import termios
		import tty
		import select as _select
		fd = sys.stdin.fileno()
		old_attrs = termios.tcgetattr(fd)
		try:
			# set raw mode so we can read single key presses without Enter
			tty.setraw(fd)
			print("Manual mode: press ` (backtick) to capture. Type 'Stop' + Enter or press Ctrl-C to exit.")
			buf = ""
			while True:
				# non-blocking read with short timeout
				if _select.select([sys.stdin], [], [], 0.1)[0]:
					ch = sys.stdin.read(1)
					if ch == '`':
						if args.verbose:
							print("[manual] capturing screen...")
						image = capture_screen(region)
						if args.out_image:
							image.save(args.out_image)
						try:
							text = do_ocr_on_image(image)
						except Exception as exc:
							print("OCR failed:", exc)
							continue
						print(text)
						matched = detect_scam(text)
						if matched:
							print("(Suspected Scam)")
							print(f"Matched phrase: {matched}")
							try:
								show_alert_overlay(text, matched, getattr(args, 'overlay_duration', 5.0))
							except Exception:
								pass
					elif ch in ('\r', '\n'):
						if buf.strip().lower() == 'stop':
							if args.verbose:
								print("Received Stop command; exiting manual mode")
							break
						buf = ""
					else:
						# accumulate characters so user can type the word Stop followed by Enter
						buf += ch
		finally:
			termios.tcsetattr(fd, termios.TCSADRAIN, old_attrs)
		return 0

	# Global hotkey mode: listen for backtick (`) system-wide using pynput
	if args.hotkey:
		if not PYNPUT_AVAILABLE:
			print("pynput is not installed. Install requirements.txt or pip install pynput")
			return 2
		region = None if args.full else args.region
		def _handle_capture():
			try:
				image = capture_screen(region)
				if args.out_image:
					image.save(args.out_image)
				text = do_ocr_on_image(image)
				print(text)
				matched = detect_scam(text)
				if matched:
					print("(Suspected Scam)")
					print(f"Matched phrase: {matched}")
					try:
						show_alert_overlay(text, matched, getattr(args, 'overlay_duration', 5.0))
					except Exception:
						pass
			except Exception as exc:
				print("Hotkey capture failed:", exc)

		# track modifier keys so we can require Command + ` on macOS
		_mods = set()

		def _on_press(key):
			# track modifiers
			try:
				if key in (_pynput_keyboard.Key.cmd, _pynput_keyboard.Key.cmd_l, _pynput_keyboard.Key.cmd_r):
					_mods.add('cmd')
			except Exception:
				pass
			# character key handling
			try:
				ch = key.char
			except Exception:
				ch = None
			if ch == '`' and 'cmd' in _mods:
				if args.verbose:
					print("[hotkey] Command+` pressed — capturing...")
				threading.Thread(target=_handle_capture, daemon=True).start()

		def _on_release(key):
			# remove modifiers when released
			try:
				if key in (_pynput_keyboard.Key.cmd, _pynput_keyboard.Key.cmd_l, _pynput_keyboard.Key.cmd_r):
					_mods.discard('cmd')
			except Exception:
				pass

		print("Global hotkey mode: listening for Command+` (backtick). Press Ctrl-C to exit.")
		with _pynput_keyboard.Listener(on_press=_on_press, on_release=_on_release) as listener:
			try:
				listener.join()
			except KeyboardInterrupt:
				listener.stop()
				if args.verbose:
					print("Hotkey listener stopped")
		return 0

	# Live/watch mode
	region = None if args.full else args.region
	last_text: Optional[str] = None
	import time
	import datetime

	start_ts = time.time()
	import select

	# If running in a TTY, allow the user to type the word "Stop" (case-insensitive)
	# followed by Enter to stop live mode.
	interactive_stop = sys.stdin.isatty()
	if interactive_stop and args.verbose:
		print('Interactive mode: type "Stop" and press Enter to stop live protection')

	try:
		while True:
			if args.verbose:
				print(f"[live] Capturing screen: region={region}")
			image = capture_screen(region)
			# Save captures per-interval when --out-dir is provided
			if args.out_dir:
				args.out_dir.mkdir(parents=True, exist_ok=True)
				ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
				out_path = args.out_dir / f"capture-{ts}.png"
				image.save(out_path)
				if args.verbose:
					print(f"Saved live capture to {out_path}")
			elif args.out_image:
				# overwrite the out_image each interval if provided
				image.save(args.out_image)
			try:
				text = do_ocr_on_image(image)
			except Exception as exc:
				print("OCR failed:", exc)
				return 3

			if args.changes_only:
				matched = detect_scam(text)
				if text != last_text:
					if matched:
						print("(Suspected Scam)")
						print(f"Matched phrase: {matched}")
						try:
							show_alert_overlay(text, matched, getattr(args, 'overlay_duration', 5.0))
						except Exception:
							pass
					else:
						if args.verbose:
							print(text)
				last_text = text
			else:
				print(text)
				matched = detect_scam(text)
				if matched:
					print("(Suspected Scam)")
					# Always print which phrase matched
					print(f"Matched phrase: {matched}")
					try:
						show_alert_overlay(text, matched, getattr(args, 'overlay_duration', 5.0))
					except Exception:
						pass
				last_text = text

			# check duration
			if args.duration is not None and (time.time() - start_ts) >= args.duration:
				if args.verbose:
					print("Live OCR duration reached, stopping")
				break

			# check for interactive stop input without blocking
			try:
				if interactive_stop:
					rlist, _, _ = select.select([sys.stdin], [], [], 0)
					if rlist:
						line = sys.stdin.readline()
						if line and line.strip().lower() == "stop":
							if args.verbose:
								print('Received Stop command via stdin; stopping live mode')
							break

				# sleep for interval seconds, allow KeyboardInterrupt
				time.sleep(args.interval)
			except KeyboardInterrupt:
				if args.verbose:
					print("Live OCR interrupted by user (KeyboardInterrupt)")
				break
	except KeyboardInterrupt:
		if args.verbose:
			print("Live OCR stopped")

	return 0


if __name__ == "__main__":
	raise SystemExit(main())

