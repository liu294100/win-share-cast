"""'Cast out' page: screen mirroring or video / m3u8 casting to TVs and boxes."""
import threading
import time
import tkinter as tk
from tkinter import filedialog

import customtkinter as ctk

from winsharecast.domain import ALL_MONITORS, CastOptions, Protocol
from winsharecast.domain.errors import WinShareCastError
from winsharecast.domain.timefmt import fmt_time
from winsharecast.i18n import t
from winsharecast.infrastructure.display import list_monitors

from . import theme as th
from .widgets import DeviceCard, PillSegment, style_entry

FILTERS = ["all", "dlna", "airplay", "chromecast", "miracast"]
QUALITIES = ["smooth", "standard", "hd", "ultra"]
FPS = ["24", "30", "60"]
VIDEO_TYPES = [("Video", "*.mp4 *.mkv *.avi *.mov *.webm *.flv *.wmv *.ts *.m3u8 *.mp3 *.flac *.m4a *.wav"),
               ("All", "*.*")]


class CastPage(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app, self.f = app, app.font
        self.filter, self.mode, self.cards = "all", "screen", []
        self._seeking = False
        self._build()
        self.refresh_devices()
        if self.app.media.current or self.app.casting.current:
            self._show_controls(bool(self.app.media.current))
            self._poll()

    # ------------------------------------------------------------ layout
    def _build(self):
        f, s = self.f, self.app.settings
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=32, pady=(14, 4))
        modes = [t("mode.screen"), t("mode.video")]
        self._mode_map = dict(zip(modes, ["screen", "video"]))
        self.mode_btn = PillSegment(top, modes, f, command=lambda v: self._set_mode(self._mode_map[v]))
        self.mode_btn.set(modes[0 if self.mode == "screen" else 1])
        self.mode_btn.pack(side="left")
        self.scan_btn = ctk.CTkButton(top, text="⟳  " + t("btn.scan"), width=130, height=32, corner_radius=16,
                                      fg_color=th.SURFACE_2, hover_color=th.SURFACE_HOVER, text_color=th.TEXT,
                                      font=(f, 12), command=self.app.scan)
        self.scan_btn.pack(side="right")

        labels = [t("tab.all")] + [t(f"proto.{p}") for p in FILTERS[1:]]
        self._filter_map = dict(zip(labels, FILTERS))
        self.tabs = PillSegment(self, labels, f, command=lambda v: self._set_filter(self._filter_map[v]))
        self.tabs.set(labels[FILTERS.index(self.filter)])
        self.tabs.pack(fill="x", padx=32, pady=(8, 6))

        self.list = ctk.CTkScrollableFrame(self, fg_color="transparent", scrollbar_button_color=th.SURFACE_2,
                                           scrollbar_button_hover_color=th.SURFACE_HOVER)
        self.list.pack(fill="both", expand=True, padx=24)

        # --- video source panel -------------------------------------------------
        self.media_panel = ctk.CTkFrame(self, fg_color=th.SURFACE, corner_radius=16, border_width=1,
                                        border_color=th.BORDER)
        row = ctk.CTkFrame(self.media_panel, fg_color="transparent")
        row.pack(fill="x", padx=14, pady=(14, 8))
        self.source = ctk.CTkEntry(row, **style_entry({"placeholder_text": t("media.placeholder")}, f))
        self.source.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(row, text=t("media.browse"), width=90, height=40, corner_radius=20, font=(f, 12),
                      fg_color=th.SURFACE_2, hover_color=th.SURFACE_HOVER, text_color=th.TEXT,
                      command=self._browse).pack(side="left", padx=(8, 0))

        self.controls = ctk.CTkFrame(self.media_panel, fg_color="transparent")
        skip_style = dict(width=40, height=34, corner_radius=17, font=(f, 12), fg_color=th.SURFACE_2,
                          hover_color=th.SURFACE_HOVER, text_color=th.TEXT)
        self.back_btn = ctk.CTkButton(self.controls, text="⏪", command=lambda: self._skip(-15), **skip_style)
        self.back_btn.pack(side="left", padx=(0, 4))
        self.play_btn = ctk.CTkButton(self.controls, text="⏸", width=40, height=34, corner_radius=17,
                                      fg_color=th.ACCENT, hover_color=th.ACCENT_HOVER, font=(f, 14),
                                      command=self._toggle_pause)
        self.play_btn.pack(side="left")
        self.fwd_btn = ctk.CTkButton(self.controls, text="⏩", command=lambda: self._skip(30), **skip_style)
        self.fwd_btn.pack(side="left", padx=(4, 0))
        self.pos_lbl = ctk.CTkLabel(self.controls, text="0:00:00", width=60, text_color=th.MUTED, font=(f, 12))
        self.pos_lbl.pack(side="left", padx=(8, 0))
        self.seek = ctk.CTkSlider(self.controls, from_=0, to=1, height=16, progress_color=th.ACCENT,
                                  button_color=th.ACCENT, button_hover_color=th.ACCENT_HOVER, fg_color=th.SURFACE_2)
        self.seek.set(0)
        self.seek.pack(side="left", fill="x", expand=True, padx=8)
        self.seek.bind("<ButtonPress-1>", lambda e: setattr(self, "_seeking", True))
        self.seek.bind("<ButtonRelease-1>", self._commit_seek)
        self.dur_lbl = ctk.CTkLabel(self.controls, text="0:00:00", width=60, text_color=th.MUTED, font=(f, 12))
        self.dur_lbl.pack(side="left")
        ctk.CTkLabel(self.controls, text="🔊", font=(f, 13)).pack(side="left", padx=(12, 4))
        self.volume = ctk.CTkSlider(self.controls, from_=0, to=100, width=90, height=16, progress_color=th.ACCENT,
                                    button_color=th.ACCENT, button_hover_color=th.ACCENT_HOVER,
                                    fg_color=th.SURFACE_2, command=self._on_volume)
        self.volume.set(60)
        self.volume.pack(side="left")

        # --- screen options -----------------------------------------------------
        self.opts = ctk.CTkFrame(self, fg_color=th.SURFACE, corner_radius=16, border_width=1, border_color=th.BORDER)
        r1 = ctk.CTkFrame(self.opts, fg_color="transparent")
        r1.pack(fill="x", padx=18, pady=(12, 6))
        r2 = ctk.CTkFrame(self.opts, fg_color="transparent")
        r2.pack(fill="x", padx=18, pady=(0, 12))
        ctk.CTkLabel(r1, text=t("label.quality"), text_color=th.MUTED, font=(f, 12)).pack(side="left", padx=(0, 10))
        q_labels = [t(f"q.{q}") for q in QUALITIES]
        self._q_map = dict(zip(q_labels, QUALITIES))
        self.quality = PillSegment(r1, q_labels, f, command=lambda v: self.app.save(quality=self._q_map[v]))
        self.quality.set(q_labels[QUALITIES.index(s.quality)] if s.quality in QUALITIES else q_labels[2])
        self.quality.pack(side="left")
        ctk.CTkLabel(r1, text=t("label.fps"), text_color=th.MUTED, font=(f, 12)).pack(side="left", padx=(24, 10))
        self.fps = PillSegment(r1, FPS, f, command=lambda v: self.app.save(fps=int(v)))
        self.fps.set(str(s.fps) if str(s.fps) in FPS else "30")
        self.fps.pack(side="left")

        ctk.CTkLabel(r2, text=t("label.display"), text_color=th.MUTED, font=(f, 12)).pack(side="left", padx=(0, 10))
        self.monitors = list_monitors()
        names = [t("display.all")] + [
            t("display.item", n=m.index + 1, w=m.width, h=m.height) + (" ★" if m.primary else "") for m in self.monitors]
        self._mon_map = dict(zip(names, [ALL_MONITORS] + [m.index for m in self.monitors]))
        self.monitor = ctk.CTkOptionMenu(
            r2, values=names, width=210, height=32, corner_radius=16, font=(f, 12),
            fg_color=th.SURFACE_2, button_color=th.SURFACE_2, button_hover_color=th.SURFACE_HOVER,
            dropdown_fg_color=th.SURFACE, dropdown_hover_color=th.SURFACE_HOVER, text_color=th.TEXT,
            command=lambda v: self.app.save(monitor=self._mon_map[v]))
        current = next((k for k, v in self._mon_map.items() if v == s.monitor), names[1] if len(names) > 1 else names[0])
        self.monitor.set(current)
        self.monitor.pack(side="left")
        self.audio_var = ctk.BooleanVar(value=s.screen_audio)
        ctk.CTkSwitch(r2, text=t("label.audio"), variable=self.audio_var, font=(f, 12), text_color=th.TEXT,
                      progress_color=th.ACCENT, fg_color=th.SURFACE_2, button_color="white",
                      command=lambda: self.app.save(screen_audio=self.audio_var.get())).pack(side="left", padx=(24, 0))
        ctk.CTkLabel(r2, text="🔊", font=(f, 13)).pack(side="left", padx=(14, 4))
        self.screen_vol = ctk.CTkSlider(r2, from_=0, to=150, number_of_steps=30, width=110, height=16,
                                        progress_color=th.ACCENT, button_color=th.ACCENT,
                                        button_hover_color=th.ACCENT_HOVER, fg_color=th.SURFACE_2,
                                        command=self._on_screen_volume)
        self.screen_vol.set(s.screen_volume)
        self.screen_vol.pack(side="left")
        self.vol_lbl = ctk.CTkLabel(r2, text=f"{s.screen_volume}%", width=42, text_color=th.MUTED, font=(f, 12))
        self.vol_lbl.pack(side="left", padx=(4, 0))
        self._layout_bottom()

    def _layout_bottom(self):
        self.media_panel.pack_forget()
        self.opts.pack_forget()
        panel = self.media_panel if self.mode == "video" else self.opts
        panel.pack(fill="x", padx=32, pady=(10, 4))

    def _show_controls(self, on: bool):
        if on:
            self.controls.pack(fill="x", padx=14, pady=(0, 14))
        else:
            self.controls.pack_forget()

    # ------------------------------------------------------------ devices
    def _set_filter(self, value):
        self.filter = value
        self.refresh_devices()

    def _set_mode(self, mode):
        self.mode = mode
        self._layout_bottom()
        self.refresh_devices()

    def set_scanning(self, on: bool):
        self.scan_btn.configure(state="disabled" if on else "normal",
                                text=t("btn.scanning") if on else "⟳  " + t("btn.scan"))

    def refresh_devices(self):
        for c in self.cards:
            c.destroy()
        self.cards = []
        for child in self.list.winfo_children():
            child.destroy()
        devices = [d for d in self.app.devices if self.filter in ("all", d.protocol.value)]
        if self.mode == "video":
            devices = [d for d in devices if d.protocol is not Protocol.MIRACAST]
        f = self.f
        if not devices:
            box = ctk.CTkFrame(self.list, fg_color="transparent")
            box.pack(pady=50)
            ctk.CTkLabel(box, text="📡", font=(f, 44)).pack()
            ctk.CTkLabel(box, text=t("empty.title"), text_color=th.TEXT, font=(f, 16, "bold")).pack(pady=(10, 4))
            ctk.CTkLabel(box, text=t("empty.hint"), text_color=th.MUTED, font=(f, 12)).pack()
            return
        for d in devices:
            card = DeviceCard(self.list, d, t(f"proto.{d.protocol.value}"), t("btn.cast"), f,
                              self._select, self.cast)
            card.pack(fill="x", padx=8, pady=6)
            self.cards.append(card)

    def _select(self, card):
        for c in self.cards:
            c.set_selected(c is card)

    # ------------------------------------------------------------ casting
    def _on_screen_volume(self, value):
        v = int(value)
        self.vol_lbl.configure(text=f"{v}%")
        self.app.settings.screen_volume = v
        if self.app.casting.current:
            self.app.casting.current.set_volume(v)
        if getattr(self, "_vol_job", None):
            self.after_cancel(self._vol_job)
        self._vol_job = self.after(400, lambda: self.app.save(screen_volume=v))

    def _browse(self):
        path = filedialog.askopenfilename(filetypes=VIDEO_TYPES)
        if path:
            self.source.delete(0, "end")
            self.source.insert(0, path)

    def cast(self, device):
        if self.mode == "video":
            self._cast_media(device)
        else:
            self._cast_screen(device)

    def _cast_screen(self, device):
        s = self.app.settings
        opts = CastOptions(fps=s.fps, quality=s.quality, audio_device=s.audio_device or None, monitor=s.monitor,
                           system_audio=s.screen_audio, volume=s.screen_volume)
        self.app.stop_everything(silent=True)
        self.app.status(t("status.connecting", name=device.name), th.ACCENT)
        self.app.busy(True)

        def work():
            try:
                self.app.casting.start(device, opts)
                self.app.after(0, self._screen_started, device)
            except Exception as e:
                self.app.after(0, self.app.fail, e)
        threading.Thread(target=work, daemon=True).start()

    def _screen_started(self, device):
        self.app.busy(False)
        if device.protocol is Protocol.MIRACAST:
            self.app.casting.current = None
            self.app.status(t("status.miracast"), th.SUCCESS)
            return
        self.app.begin_timer(device.name)
        self._show_controls(False)

    def _cast_media(self, device):
        text = self.source.get().strip()
        if not text:
            self.app.status(t("media.need_source"), th.DANGER)
            return
        self.app.stop_everything(silent=True)
        self.app.status(t("status.connecting", name=device.name), th.ACCENT)
        self.app.busy(True)

        def progress(label):
            self.app.after(0, lambda: self.app.status(t("media.trying", method=label), th.ACCENT))

        def work():
            try:
                session = self.app.media.start(device, text, progress)
                self.app.after(0, self._media_started, device, session)
            except Exception as e:
                self.app.after(0, self.app.fail, e)
        threading.Thread(target=work, daemon=True).start()

    def _media_started(self, device, session):
        self.app.busy(False)
        self.app.status(t("media.playing", title=session.source.title, name=device.name), th.SUCCESS)
        self.app.stop_btn.configure(state="normal")
        self._show_controls(True)
        self.play_btn.configure(text="⏸")
        state = "normal" if session.seekable else "disabled"
        for w in (self.seek, self.back_btn, self.fwd_btn):
            w.configure(state=state)
        self._poll()

    # ------------------------------------------------------------ controls
    def _toggle_pause(self):
        session = self.app.media.current
        if not session:
            return
        paused = self.play_btn.cget("text") == "▶"

        def work():
            try:
                session.resume() if paused else session.pause()
                self.app.after(0, lambda: self.play_btn.configure(text="⏸" if paused else "▶"))
            except WinShareCastError as e:
                self.app.after(0, self.app.fail, e)
            except Exception:
                pass
        threading.Thread(target=work, daemon=True).start()

    def _commit_seek(self, _event):
        session = self.app.media.current
        if session and session.seekable:
            self._run_seek(session.seek, self.seek.get())
        else:
            self._seeking = False

    def _skip(self, delta):
        session = self.app.media.current
        if session and session.seekable:
            self._seeking = True
            target = max(0.0, min(self.seek.get() + delta, session.duration - 1))
            self.seek.set(target)
            self.pos_lbl.configure(text=fmt_time(target))
            self._run_seek(session.seek, target)

    def _run_seek(self, fn, target):
        self.app.status(t("media.seeking", time=fmt_time(target)), th.ACCENT)

        def work():
            try:
                fn(target)
            except Exception as e:
                self.app.after(0, self.app.fail, e)
            finally:
                time.sleep(1.5)                 # let the receiver report the new position first
                self._seeking = False
        threading.Thread(target=work, daemon=True).start()

    def _on_volume(self, value):
        session = self.app.media.current
        if session:
            threading.Thread(target=lambda: self._safe(session.set_volume, int(value)), daemon=True).start()

    @staticmethod
    def _safe(fn, *args):
        try:
            fn(*args)
        except Exception:
            pass

    def _poll(self):
        session = self.app.media.current
        if not session or not self.winfo_exists():
            return

        def work():
            try:
                st = session.status()
            except Exception:
                st = None
            self.app.after(0, self._apply_status, session, st)
        threading.Thread(target=work, daemon=True).start()

    def _apply_status(self, session, st):
        if session is not self.app.media.current or not self.winfo_exists():
            return
        if st and not self._seeking:
            if self.app.status_lbl.cget("text").startswith(t("media.seeking", time="").split("{")[0][:4]):
                self.app.status(t("media.playing", title=session.source.title, name=session.device.name), th.SUCCESS)
            dur = max(st.duration, 1.0)
            self.seek.configure(to=dur)
            self.seek.set(min(st.position, dur))
            self.pos_lbl.configure(text=fmt_time(st.position))
            self.dur_lbl.configure(text=fmt_time(st.duration))
            self.play_btn.configure(text="⏸" if st.playing else "▶")
        self.after(1000, self._poll)
