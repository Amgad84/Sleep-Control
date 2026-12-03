"""
VICE CITY // SLEEP CONTROL
A Windows Sleep timer with a neon, Miami-night interface inspired by GTA VI.
No third-party packages required. Uses Tkinter + Windows PowrProf API.
"""

import ctypes
import json
import os
import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox
from ctypes import wintypes


# ----------------------------- Visual theme -----------------------------
BG_TOP = "#1a1030"
BG_BOTTOM = "#080d19"
PANEL = "#15152a"
PANEL_DARK = "#101323"
PANEL_ALT = "#202039"
PINK = "#ff4f9a"
PINK_LIGHT = "#ff83b7"
CYAN = "#5ce1e6"
GOLD = "#ffbd69"
TEXT = "#f4eff7"
MUTED = "#a9a4bb"
BORDER = "#39304f"
GREEN = "#9ce6b0"
RED = "#ff6d79"

APP_DIR = Path(os.environ.get("APPDATA", str(Path.home()))) / "ViceCitySleepControl"
SETTINGS_FILE = APP_DIR / "settings.json"
DEFAULT_DURATION = 15
MAX_DURATION = 99 * 3600 + 59 * 60 + 59


class ViceCitySleep:
    def __init__(self, root):
        self.root = root
        self.root.title("VICE CITY // SLEEP CONTROL")
        self.root.geometry("1020x790")
        self.root.minsize(860, 700)
        self.root.configure(bg=BG_BOTTOM)

        self.deadline = None
        self.paused_remaining = None
        self.total_duration = 0
        self.running = False
        self.paused = False
        self.after_id = None
        self.clock_job = None
        self._updating_fields = False

        self.initial_duration = self._load_last_duration()
        self.hours_var = tk.StringVar(value="00")
        self.minutes_var = tk.StringVar(value="00")
        self.seconds_var = tk.StringVar(value="15")

        self._set_time_vars(self.initial_duration)
        self._build_background()
        self._build_ui()
        self._update_clock()
        self._update_timer_preview()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self._set_status("AUTO START  •  COUNTDOWN WILL BEGIN", GOLD)
        self.root.after(700, self._auto_start_on_launch)

    # ----------------------------- Settings -----------------------------
    def _load_last_duration(self):
        try:
            data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
            value = int(data.get("last_duration", DEFAULT_DURATION))
            if 1 <= value <= MAX_DURATION:
                return value
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            pass
        return DEFAULT_DURATION

    def _save_last_duration(self, seconds):
        try:
            APP_DIR.mkdir(parents=True, exist_ok=True)
            SETTINGS_FILE.write_text(
                json.dumps({"last_duration": int(seconds)}, indent=2),
                encoding="utf-8"
            )
        except OSError:
            # The timer still works if settings cannot be persisted.
            pass

    def _set_time_vars(self, seconds):
        seconds = max(0, min(int(seconds), MAX_DURATION))
        h, rem = divmod(seconds, 3600)
        m, s = divmod(rem, 60)
        self._updating_fields = True
        self.hours_var.set(f"{h:02d}")
        self.minutes_var.set(f"{m:02d}")
        self.seconds_var.set(f"{s:02d}")
        self._updating_fields = False

    # ----------------------------- Background -----------------------------
    def _build_background(self):
        self.bg = tk.Canvas(self.root, highlightthickness=0, bd=0)
        self.bg.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.root.bind("<Configure>", self._on_resize)

    def _on_resize(self, event):
        if event.widget is self.root:
            self._paint_background(event.width, event.height)

    def _paint_background(self, width, height):
        self.bg.delete("all")
        width = max(width, 860)
        height = max(height, 700)
        top = (26, 16, 48)
        bottom = (8, 13, 25)
        bands = 90
        for i in range(bands):
            t = i / max(1, bands - 1)
            rgb = tuple(int(top[c] * (1 - t) + bottom[c] * t) for c in range(3))
            color = "#%02x%02x%02x" % rgb
            y1 = int(height * i / bands)
            y2 = int(height * (i + 1) / bands) + 1
            self.bg.create_rectangle(0, y1, width, y2, fill=color, outline=color)

        cx, cy = int(width * 0.84), int(height * 0.19)
        radius = min(112, int(width * 0.12))
        for inset, color in [(0, "#7f315e"), (12, "#a33d68"), (24, "#d35a79"),
                             (36, "#f08a82"), (48, "#ffbd83")]:
            r = radius - inset
            if r > 0:
                self.bg.create_oval(cx-r, cy-r, cx+r, cy+r, fill=color, outline=color)
        for y in range(cy + 10, cy + radius, 10):
            self.bg.create_rectangle(cx-radius, y, cx+radius, y+3,
                                     fill=BG_TOP, outline=BG_TOP)

        horizon = int(height * 0.31)
        x = 0
        buildings = [48, 76, 35, 92, 54, 68, 42, 84, 55, 74, 40, 60, 90, 45]
        for i, bw in enumerate(buildings):
            bh = 28 + (i * 19) % 76
            self.bg.create_rectangle(x, horizon-bh, x+bw, horizon+12,
                                     fill="#11172a", outline="#22213b")
            for wy in range(horizon-bh+12, horizon-6, 18):
                self.bg.create_line(x+7, wy, x+bw-7, wy, fill="#3b2850", width=1)
            x += bw + 8
            if x > width:
                break

        self.bg.create_line(0, horizon+12, width, horizon+12, fill="#6c376d", width=2)
        van_x = int(width * 0.72)
        for i in range(-10, 11):
            self.bg.create_line(van_x, horizon+12, van_x+i*95, height,
                                fill="#252343", width=1)
        for j in range(1, 9):
            y = horizon + 12 + int((height-horizon) * (j/9) ** 1.65)
            self.bg.create_line(0, y, width, y, fill="#24213d", width=1)

        for px, py, scale, direction in [
            (int(width*0.055), int(height*0.40), 1.0, 1),
            (int(width*0.95), int(height*0.43), 0.82, -1),
        ]:
            self.bg.create_line(px, py+145*scale, px+12*scale, py,
                               fill="#080d18", width=max(4, int(8*scale)))
            for k in range(7):
                end_x = px + direction * (k-3) * 47 * scale
                end_y = py - (30 + (3-abs(k-3))*10) * scale
                mid_x = px + direction * (k-3) * 24 * scale
                mid_y = py - (12 + (3-abs(k-3))*7) * scale
                self.bg.create_line(px, py, mid_x, mid_y, end_x, end_y,
                                    fill="#080d18", width=max(2, int(4*scale)),
                                    smooth=True)
        self.bg.lower()

    # ----------------------------- UI -----------------------------
    def _build_ui(self):
        self.shell = tk.Frame(self.root, bg=BG_BOTTOM)
        self.shell.place(relx=0.5, rely=0.5, anchor="center",
                         relwidth=0.91, relheight=0.91)

        header = tk.Frame(self.shell, bg=BG_BOTTOM)
        header.pack(fill="x", pady=(5, 18))
        left = tk.Frame(header, bg=BG_BOTTOM)
        left.pack(side="left", anchor="w")
        tk.Label(left, text="VICE CITY  /  PERSONAL POWER TERMINAL",
                 bg=BG_BOTTOM, fg=CYAN, font=("Segoe UI", 9, "bold")).pack(anchor="w")
        tk.Label(left, text="SLEEP CONTROL",
                 bg=BG_BOTTOM, fg=TEXT, font=("Segoe UI Semibold", 28)).pack(anchor="w", pady=(3, 0))
        tk.Label(left, text="NIGHT OPERATIONS  •  WINDOWS SYSTEM",
                 bg=BG_BOTTOM, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(1, 0))

        right = tk.Frame(header, bg=BG_BOTTOM)
        right.pack(side="right", anchor="e")
        tk.Label(right, text="AFTER HOURS  /  06",
                 bg=BG_BOTTOM, fg=GOLD, font=("Consolas", 10, "bold")).pack(anchor="e")
        self.clock_label = tk.Label(right, text="--:--:--",
                 bg=BG_BOTTOM, fg=TEXT, font=("Consolas", 20, "bold"))
        self.clock_label.pack(anchor="e", pady=(4, 0))
        tk.Label(right, text="LOCAL SYSTEM TIME",
                 bg=BG_BOTTOM, fg=MUTED, font=("Segoe UI", 8)).pack(anchor="e")

        self.card = tk.Frame(self.shell, bg=PANEL, highlightbackground=BORDER,
                             highlightthickness=1, bd=0)
        self.card.pack(fill="both", expand=True)

        card_top = tk.Frame(self.card, bg=PANEL)
        card_top.pack(fill="x", padx=28, pady=(22, 0))
        tk.Label(card_top, text="SLEEP SEQUENCE",
                 bg=PANEL, fg=PINK, font=("Segoe UI", 11, "bold")).pack(side="left")
        tk.Label(card_top, text="SYSTEM POWER  //  SUSPEND",
                 bg=PANEL, fg=MUTED, font=("Consolas", 9)).pack(side="right")
        tk.Label(self.card, text="Set a destination time. Your system will enter Sleep automatically.",
                 bg=PANEL, fg=MUTED, font=("Segoe UI", 10)).pack(anchor="w", padx=28, pady=(8, 7))

        timer_box = tk.Frame(self.card, bg=PANEL_DARK, highlightbackground="#493052",
                             highlightthickness=1)
        timer_box.pack(fill="x", padx=28, pady=(8, 12))
        self.digital_label = tk.Label(timer_box, text="00:00:15",
                 bg=PANEL_DARK, fg=TEXT, font=("Consolas", 42, "bold"))
        self.digital_label.pack(pady=(13, 0))
        tk.Label(timer_box, text="HOURS                     MINUTES                    SECONDS",
                 bg=PANEL_DARK, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(pady=(0, 12))

        fields_area = tk.Frame(self.card, bg=PANEL)
        fields_area.pack(pady=(0, 8))
        self.hour_spin = self._make_spinbox(fields_area, self.hours_var, "HH", 0, 99)
        self.min_spin = self._make_spinbox(fields_area, self.minutes_var, "MM", 0, 59)
        self.sec_spin = self._make_spinbox(fields_area, self.seconds_var, "SS", 0, 59)
        self.hour_spin.grid(row=0, column=0, padx=8)
        self.min_spin.grid(row=0, column=1, padx=8)
        self.sec_spin.grid(row=0, column=2, padx=8)
        for var in (self.hours_var, self.minutes_var, self.seconds_var):
            var.trace_add("write", self._on_time_field_change)

        adjust = tk.Frame(self.card, bg=PANEL)
        adjust.pack(pady=(2, 12))
        tk.Label(adjust, text="QUICK ADJUST", bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 13))
        self._small_button(adjust, "− 5 MIN", lambda: self.adjust_time(-300), PANEL_ALT, TEXT).pack(side="left", padx=4)
        self._small_button(adjust, "− 1 MIN", lambda: self.adjust_time(-60), PANEL_ALT, TEXT).pack(side="left", padx=4)
        self._small_button(adjust, "− 1 SEC", lambda: self.adjust_time(-1), PANEL_ALT, TEXT).pack(side="left", padx=4)
        self._small_button(adjust, "+ 1 SEC", lambda: self.adjust_time(1), "#29304a", CYAN).pack(side="left", padx=4)
        self._small_button(adjust, "+ 1 MIN", lambda: self.adjust_time(60), "#29304a", CYAN).pack(side="left", padx=4)
        self._small_button(adjust, "+ 5 MIN", lambda: self.adjust_time(300), "#38243f", PINK_LIGHT).pack(side="left", padx=4)

        preset_area = tk.Frame(self.card, bg=PANEL)
        preset_area.pack(fill="x", padx=28, pady=(0, 12))
        tk.Label(preset_area, text="QUICK PRESETS", bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(0, 7))
        preset_row = tk.Frame(preset_area, bg=PANEL)
        preset_row.pack(fill="x")
        presets = [("5 SEC", 5), ("10 SEC", 10), ("15 SEC", 15), ("20 SEC", 20),
                   ("30 SEC", 30), ("45 SEC", 45), ("1 MIN", 60), ("5 MIN", 300),
                   ("10 MIN", 600), ("15 MIN", 900), ("30 MIN", 1800), ("1 HOUR", 3600)]
        for idx, (label, seconds) in enumerate(presets):
            btn = self._small_button(preset_row, label,
                     lambda value=seconds: self.apply_preset(value),
                     "#211d36", PINK_LIGHT if seconds in (15, 900) else TEXT)
            btn.configure(width=7)
            btn.grid(row=idx // 6, column=idx % 6, padx=3, pady=3, sticky="ew")
        for idx in range(6):
            preset_row.grid_columnconfigure(idx, weight=1)

        status_area = tk.Frame(self.card, bg=PANEL)
        status_area.pack(fill="x", padx=28, pady=(0, 10))
        self.status_label = tk.Label(status_area, text="READY  •  STANDBY",
                 bg=PANEL, fg=CYAN, font=("Consolas", 10, "bold"))
        self.status_label.pack(anchor="center", pady=(1, 8))
        self.progress_canvas = tk.Canvas(status_area, height=7, bg="#29243e",
                                         highlightthickness=0, bd=0)
        self.progress_canvas.pack(fill="x")
        self.progress_bar = self.progress_canvas.create_rectangle(0, 0, 0, 7,
                                            fill=PINK, outline="")

        controls = tk.Frame(self.card, bg=PANEL)
        controls.pack(fill="x", padx=28, pady=(12, 14))
        self.start_button = self._action_button(controls, "START COUNTDOWN",
                       self.start_countdown, PINK, "#190d22")
        self.start_button.pack(side="left", fill="x", expand=True, padx=(0, 7))
        self.pause_button = self._action_button(controls, "PAUSE",
                       self.pause_or_resume, "#26364b", TEXT)
        self.pause_button.pack(side="left", fill="x", expand=True, padx=7)
        self.reset_button = self._action_button(controls, "RESET",
                       self.reset_timer, "#29283b", TEXT)
        self.reset_button.pack(side="left", fill="x", expand=True, padx=7)
        self.sleep_button = self._action_button(controls, "SLEEP NOW",
                       self.sleep_now, "#4a263b", "#ffd9e7")
        self.sleep_button.pack(side="left", fill="x", expand=True, padx=(7, 0))

        footer = tk.Frame(self.shell, bg=BG_BOTTOM)
        footer.pack(fill="x", pady=(12, 0))
        tk.Label(footer, text="TIP: Save your work before starting a Sleep sequence.",
                 bg=BG_BOTTOM, fg=MUTED, font=("Segoe UI", 9)).pack(side="left")
        tk.Label(footer, text="VICE CITY // NEON NIGHT EDITION",
                 bg=BG_BOTTOM, fg="#786b91", font=("Segoe UI", 8, "bold")).pack(side="right")
        self._update_controls()

    def _make_spinbox(self, parent, variable, label, low, high):
        box = tk.Frame(parent, bg=PANEL_ALT, highlightbackground=BORDER, highlightthickness=1)
        tk.Label(box, text=label, bg=PANEL_ALT, fg=CYAN,
                 font=("Segoe UI", 8, "bold")).pack(pady=(5, 0))
        spin = tk.Spinbox(box, from_=low, to=high, increment=1, wrap=True,
                 textvariable=variable, width=4, justify="center",
                 format="%02.0f", bg=PANEL_ALT, fg=TEXT,
                 buttonbackground="#38314e", relief="flat", bd=0,
                 insertbackground=PINK, font=("Consolas", 17, "bold"),
                 highlightthickness=0)
        spin.pack(padx=8, pady=(0, 5))
        return box

    def _small_button(self, parent, text, command, bg, fg):
        return tk.Button(parent, text=text, command=command,
                bg=bg, fg=fg, activebackground=PINK, activeforeground="#160d22",
                relief="flat", bd=0, padx=10, pady=8,
                cursor="hand2", font=("Segoe UI", 8, "bold"))

    def _action_button(self, parent, text, command, bg, fg):
        return tk.Button(parent, text=text, command=command,
                bg=bg, fg=fg, activebackground=CYAN, activeforeground="#101323",
                relief="flat", bd=0, padx=12, pady=13,
                cursor="hand2", font=("Segoe UI", 9, "bold"))

    # ----------------------------- Time handling -----------------------------
    def _get_field_seconds(self):
        try:
            h, m, s = int(self.hours_var.get()), int(self.minutes_var.get()), int(self.seconds_var.get())
            if not (0 <= h <= 99 and 0 <= m <= 59 and 0 <= s <= 59):
                return None
            return h * 3600 + m * 60 + s
        except (ValueError, tk.TclError):
            return None

    def _set_fields(self, seconds):
        self._set_time_vars(seconds)
        self.digital_label.configure(text=self._format(seconds))

    def _on_time_field_change(self, *_):
        if self._updating_fields or self.running or self.paused:
            return
        value = self._get_field_seconds()
        if value is not None:
            self.digital_label.configure(text=self._format(value))
            self._save_last_duration(value)

    def _format(self, seconds):
        seconds = max(0, int(seconds))
        h, rem = divmod(seconds, 3600)
        m, s = divmod(rem, 60)
        return f"{h:02d}:{m:02d}:{s:02d}"

    def _update_timer_preview(self):
        value = self._get_field_seconds()
        if value is not None:
            self.digital_label.configure(text=self._format(value))

    def apply_preset(self, seconds):
        self._save_last_duration(seconds)
        if self.running:
            self.total_duration = seconds
            self.deadline = time.monotonic() + seconds
            self._cancel_tick()
            self._set_status("COUNTDOWN REPLACED  •  PRESET APPLIED", GOLD)
            self._tick_countdown()
        elif self.paused:
            self.paused_remaining = seconds
            self.total_duration = seconds
            self._set_fields(seconds)
            self._set_status("PAUSED  •  PRESET UPDATED", GOLD)
            self._draw_progress(0)
        else:
            self._set_fields(seconds)
            self._set_status("PRESET LOADED  •  READY", CYAN)
            self.start_countdown()

    def adjust_time(self, delta):
        if self.running:
            remaining = max(1, int(self.deadline - time.monotonic()) + delta)
            self.total_duration = max(1, self.total_duration + delta)
            self.deadline = time.monotonic() + remaining
            self._cancel_tick()
            self._set_status("COUNTDOWN ADJUSTED", GOLD)
            self._tick_countdown()
            self._save_last_duration(self.total_duration)
        elif self.paused:
            self.paused_remaining = max(1, int(self.paused_remaining) + delta)
            self.total_duration = max(1, self.total_duration + delta)
            self.digital_label.configure(text=self._format(self.paused_remaining))
            self._set_status("PAUSED  •  TIME ADJUSTED", GOLD)
            self._save_last_duration(self.total_duration)
        else:
            current = self._get_field_seconds()
            if current is None:
                current = 0
            new_value = max(0, min(current + delta, MAX_DURATION))
            self._set_fields(new_value)
            self._save_last_duration(new_value)

    # ----------------------------- Countdown -----------------------------
    def _auto_start_on_launch(self):
        if self.running or self.paused:
            return
        total = self.initial_duration if self.initial_duration > 0 else DEFAULT_DURATION
        self._set_fields(total)
        self._save_last_duration(total)
        self._begin_countdown(total)

    def start_countdown(self):
        if self.running:
            return
        if self.paused:
            self.resume_countdown()
            return
        total = self._get_field_seconds()
        if total is None or total <= 0:
            messagebox.showerror("Invalid duration",
                "Set a duration greater than zero. Minutes and seconds must be from 00 to 59.")
            return
        self._save_last_duration(total)
        self._begin_countdown(total)

    def _begin_countdown(self, total):
        self.total_duration = total
        self.deadline = time.monotonic() + total
        self.running = True
        self.paused = False
        self.paused_remaining = None
        self._set_status("COUNTDOWN ACTIVE  •  SYSTEM ARMED", PINK_LIGHT)
        self._update_controls()
        self._tick_countdown()

    def _tick_countdown(self):
        if not self.running or self.deadline is None:
            return
        remaining = max(0, self.deadline - time.monotonic())
        self.digital_label.configure(text=self._format(remaining))
        self._draw_progress(1 - remaining / max(1, self.total_duration))
        if remaining <= 0:
            self.running = False
            self.deadline = None
            self._set_status("SLEEP SEQUENCE COMPLETE  •  POWERING DOWN", GOLD)
            self._update_controls()
            self.root.after(500, self._enter_windows_sleep)
            return
        self._update_controls()
        self.after_id = self.root.after(100, self._tick_countdown)

    def pause_or_resume(self):
        if self.running:
            self.paused_remaining = max(0, self.deadline - time.monotonic())
            self.running = False
            self.paused = True
            self.deadline = None
            self._cancel_tick()
            self.digital_label.configure(text=self._format(self.paused_remaining))
            self._set_status("PAUSED  •  SEQUENCE ON HOLD", GOLD)
        elif self.paused:
            self.resume_countdown()
        self._update_controls()

    def resume_countdown(self):
        if not self.paused:
            return
        self.deadline = time.monotonic() + max(1, self.paused_remaining)
        self.paused = False
        self.running = True
        self._set_status("COUNTDOWN RESUMED  •  SYSTEM ARMED", PINK_LIGHT)
        self._update_controls()
        self._tick_countdown()

    def reset_timer(self):
        self._cancel_tick()
        self.running = False
        self.paused = False
        self.deadline = None
        self.paused_remaining = None
        value = self._get_field_seconds()
        if value is None:
            value = 0
        self._set_fields(value)
        self._draw_progress(0)
        self._set_status("READY  •  STANDBY", CYAN)
        self._update_controls()

    def _cancel_tick(self):
        if self.after_id is not None:
            try:
                self.root.after_cancel(self.after_id)
            except tk.TclError:
                pass
            self.after_id = None

    def _draw_progress(self, fraction):
        self.progress_canvas.update_idletasks()
        width = self.progress_canvas.winfo_width()
        if width < 2:
            width = 500
        self.progress_canvas.coords(self.progress_bar, 0, 0,
                                    max(0, width * max(0, min(1, fraction))), 7)

    def _set_status(self, text, color=CYAN):
        self.status_label.configure(text=text, fg=color)

    def _update_controls(self):
        self.pause_button.configure(text="RESUME" if self.paused else "PAUSE")
        self.pause_button.configure(state="normal" if (self.running or self.paused) else "disabled")
        self.start_button.configure(text="RESUME COUNTDOWN" if self.paused else "START COUNTDOWN")
        spin_state = "disabled" if self.running or self.paused else "normal"
        for frame in (self.hour_spin, self.min_spin, self.sec_spin):
            for child in frame.winfo_children():
                if isinstance(child, tk.Spinbox):
                    child.configure(state=spin_state)

    # ----------------------------- Windows Sleep -----------------------------
    def sleep_now(self):
        if not messagebox.askyesno("Enter Windows Sleep now?",
                "Your computer will enter Windows Sleep immediately.\\n\\nSave your work before continuing."):
            return
        self._cancel_tick()
        self.running = False
        self.paused = False
        self.deadline = None
        self.paused_remaining = None
        self._set_status("INITIATING WINDOWS SLEEP...", GOLD)
        self._update_controls()
        self.root.after(350, self._enter_windows_sleep)

    def _enter_windows_sleep(self):
        try:
            if os.name != "nt":
                raise OSError("This function is available only on Windows.")
            powrprof = ctypes.WinDLL("PowrProf.dll", use_last_error=True)
            set_suspend = powrprof.SetSuspendState
            set_suspend.argtypes = [wintypes.BOOLEAN, wintypes.BOOLEAN, wintypes.BOOLEAN]
            set_suspend.restype = wintypes.BOOLEAN
            result = set_suspend(False, False, False)
            if not result:
                error_code = ctypes.get_last_error()
                detail = ctypes.FormatError(error_code).strip() if error_code else "Windows did not accept the Sleep request."
                raise OSError(detail)
            self._set_status("SLEEP REQUEST SENT  •  SEE YOU SOON", GREEN)
        except Exception as exc:
            self._set_status("SLEEP REQUEST FAILED", RED)
            messagebox.showerror("Sleep request failed",
                f"Windows could not enter Sleep.\\n\\n{exc}\\n\\nCheck Windows power settings and device sleep support.")
            self._set_status("READY  •  STANDBY", CYAN)
        self._update_controls()

    # ----------------------------- Misc -----------------------------
    def _update_clock(self):
        self.clock_label.configure(text=time.strftime("%H:%M:%S"))
        self.clock_job = self.root.after(500, self._update_clock)

    def _on_close(self):
        self.running = False
        self.paused = False
        self.deadline = None
        self.paused_remaining = None
        self._cancel_tick()
        if self.clock_job:
            try:
                self.root.after_cancel(self.clock_job)
            except tk.TclError:
                pass
        self.root.destroy()


def main():
    root = tk.Tk()
    ViceCitySleep(root)
    root.mainloop()


if __name__ == "__main__":
    main()
