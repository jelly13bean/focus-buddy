import argparse
import os
import platform
import re
import shutil
import subprocess
import threading
import time
from collections import deque
from datetime import datetime
from pathlib import Path

import cv2
import mss
import numpy as np
import psutil
import pytesseract
import requests
try:
    import win32api, win32gui, win32con
except ImportError:
    win32api = win32gui = win32con = None
STUDY = {"study", "code", "research", "python", "django", "assignment", "project", "focus"}
DIST = {
    "youtube",
    "instagram",
    "reels",
    "game",
    "games",
    "food",
    "netflix",
    "shopping",
    "chat",
    "discord",
}


def _run_text_cmd(parts):
    try:
        completed = subprocess.run(parts, check=False, capture_output=True, text=True, timeout=1.2)
    except Exception:
        return ""
    return (completed.stdout or "").strip()


def configure_tesseract(tesseract_cmd=None):
    if tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
        return

    if os.name != "nt":
        return

    default_candidates = [
        Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
        Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
    ]
    for candidate in default_candidates:
        if candidate.exists():
            pytesseract.pytesseract.tesseract_cmd = str(candidate)
            return


class Rolling:
    def __init__(self, n=20):
        self.apps = deque(maxlen=n)
        self.sw = deque(maxlen=n)

    def update(self, app_name):
        self.sw.append(1 if self.apps and self.apps[-1] != app_name else 0)
        self.apps.append(app_name)

    def rate(self):
        return float(sum(self.sw) / len(self.sw)) if self.sw else 0.0


def shot_gray():
    with mss.mss() as s:
        img = np.array(s.grab(s.monitors[1]))
    return cv2.cvtColor(img, cv2.COLOR_BGRA2GRAY)


def ocr(gray):
    _, thr = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return pytesseract.image_to_string(thr)


def kw_score(text, app_name=""):
    toks = re.findall(r"[a-zA-Z]+", text.lower()) + re.findall(r"[a-zA-Z]+", app_name.lower())
    if not toks:
        return 0.0, []
    hs = [t for t in toks if t in STUDY]
    hd = [t for t in toks if t in DIST]
    score = max(0.0, min(1.0, 0.5 + ((len(hs) - len(hd)) / max(len(toks), 1)) * 8))
    return float(score), list(set(hs[:5] + hd[:5]))


def active_title():
    if win32gui is not None:
        return win32gui.GetWindowText(win32gui.GetForegroundWindow()) or "UnknownApp"

    system = platform.system().lower()
    if system == "linux" and shutil.which("xdotool"):
        title = _run_text_cmd(["xdotool", "getactivewindow", "getwindowname"])
        if title:
            return title[:255]
    if system == "darwin" and shutil.which("osascript"):
        title = _run_text_cmd(
            [
                "osascript",
                "-e",
                'tell application "System Events" to get name of first process whose frontmost is true',
            ]
        )
        if title:
            return title[:255]
    return "UnknownApp"


def idle():
    if win32api is not None:
        li = win32api.GetLastInputInfo()
        return max(0.0, (win32api.GetTickCount() - li) / 1000.0)

    system = platform.system().lower()
    if system == "linux" and shutil.which("xprintidle"):
        raw = _run_text_cmd(["xprintidle"])
        try:
            return max(0.0, float(raw) / 1000.0)
        except (TypeError, ValueError):
            return 0.0
    if system == "darwin" and shutil.which("ioreg"):
        raw = _run_text_cmd(["ioreg", "-c", "IOHIDSystem"])
        match = re.search(r'"HIDIdleTime" = (\d+)', raw)
        if not match:
            return 0.0
        try:
            return max(0.0, int(match.group(1)) / 1_000_000_000.0)
        except (TypeError, ValueError):
            return 0.0
    return 0.0


def show_popup(message, title="Focus Guardian", duration_seconds=5):
    def _run():
        try:
            import tkinter as tk

            root = tk.Tk()
            root.title(title)
            root.attributes("-topmost", True)
            root.resizable(False, False)
            root.configure(bg="#fff6fb")
            root.geometry("+60+60")
            frame = tk.Frame(root, bg="#fff6fb", padx=14, pady=12)
            frame.pack(fill="both", expand=True)
            tk.Label(
                frame,
                text=title,
                font=("Segoe UI", 10, "bold"),
                bg="#fff6fb",
                fg="#5d4057",
            ).pack(anchor="w")
            tk.Label(
                frame,
                text=message,
                justify="left",
                wraplength=320,
                bg="#fff6fb",
                fg="#3f3f3f",
                font=("Segoe UI", 9),
            ).pack(anchor="w", pady=(6, 0))
            root.after(max(1000, int(duration_seconds * 1000)), root.destroy)
            root.mainloop()
        except Exception:
            # Never crash monitoring loop for notification failures.
            pass

    threading.Thread(target=_run, daemon=True).start()


class LocalAppBlocker:
    def __init__(self, keywords=None, cooldown_seconds=25):
        self.keywords = set(k.lower() for k in (keywords or {"game", "games", "gaming"}))
        self.risky_context_tokens = {
            "youtube",
            "instagram",
            "netflix",
            "discord",
            "steam",
            "reels",
            "twitch",
            "reddit",
            "facebook",
            "x.com",
            "twitter",
            "chrome",
            "edge",
            "firefox",
            "opera",
            "brave",
        }
        self.protected_tokens = {"focus guardian", "visual studio code", "vscode", "cursor", "pycharm", "terminal"}
        self.cooldown_seconds = cooldown_seconds
        self.last_blocked_at = 0.0

    def should_block(self, app_title, matched_apps, matched_keywords):
        title = (app_title or "").lower()
        if not title:
            return False
        if any(token in title for token in self.protected_tokens):
            return False
        if any((name or "").lower() in title for name in (matched_apps or [])):
            return True
        keyword_hit = any((k or "").lower() in self.keywords for k in (matched_keywords or []))
        if keyword_hit and any(token in title for token in self.risky_context_tokens):
            return True
        return False

    def try_block(self):
        now = time.time()
        if now - self.last_blocked_at < self.cooldown_seconds:
            return False
        if win32gui is None or win32con is None:
            return False
        try:
            hwnd = win32gui.GetForegroundWindow()
            if not hwnd:
                return False
            current_title = (win32gui.GetWindowText(hwnd) or "").lower()
            if any(token in current_title for token in self.protected_tokens):
                return False
            win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
            self.last_blocked_at = now
            return True
        except Exception:
            return False


def loop(interval, api, popup_seconds=5, enable_local_block=True, block_keywords=None, block_cooldown=25):
    r = Rolling(20)
    blocker = LocalAppBlocker(keywords=block_keywords, cooldown_seconds=block_cooldown)
    while True:
        try:
            t = time.time()
            app = active_title()[:255]
            idl = idle()
            text = ocr(shot_gray())
            ks, kws = kw_score(text, app_name=app)
            r.update(app)
            payload = {
                "active_app": app,
                "idle_time_seconds": round(idl, 3),
                "app_switch_rate": round(r.rate(), 3),
                "keyword_score": round(ks, 3),
                "extracted_keywords": kws,
                "metadata": {
                    "timestamp": datetime.utcnow().isoformat(),
                    "cpu_percent": psutil.cpu_percent(interval=None),
                },
            }
            response = requests.post(f"{api}/activity", json=payload, timeout=10)
            response.raise_for_status()
            j = response.json()
            intervention_payload = j.get("intervention", {}) or {}
            triggered = bool(intervention_payload.get("triggered"))
            intervention_data = intervention_payload.get("intervention") or {}
            details = intervention_data.get("details", {}) if isinstance(intervention_data, dict) else {}
            matched_apps = details.get("matched_apps") or []
            matched_keywords = details.get("matched_keywords") or payload.get("extracted_keywords") or []
            message = intervention_data.get("message") or "Distracting activity detected. Back to study mode."
            active_app = details.get("active_app") or app

            if triggered:
                show_popup(message, title="Focus Guardian Alert", duration_seconds=popup_seconds)

            if enable_local_block and blocker.should_block(active_app, matched_apps, matched_keywords):
                if blocker.try_block():
                    show_popup(
                        "Blocked a distracting app/window based on your Focus Guardian rules.\nTake a short focus reset and continue studying.",
                        title="Distraction App Blocked",
                        duration_seconds=popup_seconds,
                    )

            print(
                f"[{datetime.now().isoformat()}] "
                f"score={j.get('focus_score', {}).get('smoothed', 0)} "
                f"intervention={triggered} app={app}"
            )
        except pytesseract.pytesseract.TesseractNotFoundError:
            print("Tesseract not found. Install it or pass --tesseract-cmd to the executable path.")
            break
        except Exception as e:
            print(f"Failed to post activity: {e}")
        time.sleep(max(0.2, interval - (time.time() - t)))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Run Focus Guardian monitoring agent")
    p.add_argument("--interval", type=int, default=8)
    p.add_argument("--api-base", default="http://127.0.0.1:8000/api")
    p.add_argument("--tesseract-cmd", default=None, help="Path to tesseract executable")
    p.add_argument("--popup-seconds", type=int, default=5, help="On-screen alert duration")
    p.add_argument(
        "--block-keywords",
        "--youtube-block-keywords",
        dest="block_keywords",
        default="game,games,gaming",
        help="Comma-separated keywords that trigger local distracting app/window close",
    )
    p.add_argument("--block-cooldown", type=int, default=25, help="Seconds between local block actions")
    p.add_argument("--disable-local-block", action="store_true", help="Disable local YouTube blocking behavior")
    a = p.parse_args()
    configure_tesseract(a.tesseract_cmd)
    kws = [k.strip().lower() for k in a.block_keywords.split(",") if k.strip()]
    loop(
        a.interval,
        a.api_base,
        popup_seconds=max(2, a.popup_seconds),
        enable_local_block=not a.disable_local_block,
        block_keywords=kws or ["game", "games", "gaming"],
        block_cooldown=max(5, a.block_cooldown),
    )
