"""Main window. Talks only to the application layer."""
import threading
import time
import tkinter as tk

import customtkinter as ctk

from winsharecast import __app_name__, __version__
from winsharecast.application import CastService, DiscoveryService
from winsharecast.domain import CastOptions, Protocol
from winsharecast.domain.errors import WinShareCastError
from winsharecast.i18n import LANGUAGES, get_translator, t
from winsharecast.infrastructure.paths import resource_dir
from winsharecast.infrastructure.settings import Settings

from . import theme as th
from .widgets import DeviceCard, PillSegment

FILTERS = ["all", "dlna", "airplay", "chromecast", "miracast"]
QUALITIES = ["smooth", "standard", "hd", "ultra"]
FPS = ["24", "30", "60"]


class MainWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        self.settings = Settings.load()
        if self.settings.language:
            get_translator().set_language(self.settings.language)
        self.discovery, self.casting = DiscoveryService(), CastService()
        self.devices, self.cards, self.filter = [], [], "all"
        self.started_at, self.scanning = None, False

        self.title(f"{__app_name__}  v{__version__}")
        self.geometry("780x680")
        self.minsize(660, 560)
        self.configure(fg_color=th.BG)
        try:
            self.iconbitmap(str(resource_dir() / "assets" / "app.ico"))
        except tk.TclError:
            pass
        self._build()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(300, self.scan)

    # ------------------------------------------------------------ layout
    @property
    def font(self):
        return th.font_family(get_translator().lang)

    def _build(self):
        f = self.font
        self.progress = ctk.CTkProgressBar(self, mode="indeterminate", height=3,
                                           progress_color=th.ACCENT, fg_color=th.BG, corner_radius=0)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=32, pady=(28, 4))
        logo = ctk.CTkLabel(header, text="◢◤", width=44, height=44, corner_radius=12, fg_color=th.ACCENT,
                            text_color="white", font=(f, 16, "bold"))
        logo.pack(side="left")
        titles = ctk.CTkFrame(header, fg_color="transparent")
        titles.pack(side="left", padx=14)
        ctk.CTkLabel(titles, text=__app_name__, text_color=th.TEXT, font=(f, 24, "bold"),
                     anchor="w").pack(anchor="w")
        ctk.CTkLabel(titles, text=t("app.subtitle"), text_color=th.MUTED, font=(f, 12),
                     anchor="w").pack(anchor="w")

        names = list(LANGUAGES.values())
        self.lang_menu = ctk.CTkOptionMenu(
            header, values=names, width=150, height=34, corner_radius=17, font=(f, 12),
            fg_color=th.SURFACE_2, button_color=th.SURFACE_2, button_hover_color=th.SURFACE_HOVER,
            dropdown_fg_color=th.SURFACE, dropdown_hover_color=th.SURFACE_HOVER, text_color=th.TEXT,
            command=self._on_language)
        self.lang_menu.set("🌐  " + LANGUAGES[get_translator().lang])
        self.lang_menu.pack(side="right")
        self.scan_btn = ctk.CTkButton(header, text="⟳  " + t("btn.scan"), width=130, height=34,
                                      corner_radius=17, fg_color=th.SURFACE_2, hover_color=th.SURFACE_HOVER,
                                      text_color=th.TEXT, font=(f, 12), command=self.scan)
        self.scan_btn.pack(side="right", padx=10)

        labels = [t("tab.all")] + [t(f"proto.{p}") for p in FILTERS[1:]]
        self._filter_labels = dict(zip(labels, FILTERS))
        self.tabs = PillSegment(self, labels, f, command=lambda v: self._set_filter(self._filter_labels[v]))
        self.tabs.set(labels[FILTERS.index(self.filter)])
        self.tabs.pack(fill="x", padx=32, pady=(18, 8))

        self.list = ctk.CTkScrollableFrame(self, fg_color="transparent",
                                           scrollbar_button_color=th.SURFACE_2,
                                           scrollbar_button_hover_color=th.SURFACE_HOVER)
        self.list.pack(fill="both", expand=True, padx=24)

        opts = ctk.CTkFrame(self, fg_color=th.SURFACE, corner_radius=16, border_width=1, border_color=th.BORDER)
        opts.pack(fill="x", padx=32, pady=(10, 10))
        ctk.CTkLabel(opts, text=t("label.quality"), text_color=th.MUTED, font=(f, 12)).pack(
            side="left", padx=(18, 10), pady=14)
        q_labels = [t(f"q.{q}") for q in QUALITIES]
        self._q_map = dict(zip(q_labels, QUALITIES))
        self.quality = PillSegment(opts, q_labels, f, command=lambda v: self._save(quality=self._q_map[v]))
        self.quality.set(q_labels[QUALITIES.index(self.settings.quality)]
                         if self.settings.quality in QUALITIES else q_labels[2])
        self.quality.pack(side="left")
        ctk.CTkLabel(opts, text=t("label.fps"), text_color=th.MUTED, font=(f, 12)).pack(side="left", padx=(24, 10))
        self.fps = PillSegment(opts, FPS, f, command=lambda v: self._save(fps=int(v)))
        self.fps.set(str(self.settings.fps) if str(self.settings.fps) in FPS else "30")
        self.fps.pack(side="left")

        bar = ctk.CTkFrame(self, fg_color=th.SURFACE, corner_radius=16, border_width=1, border_color=th.BORDER)
        bar.pack(fill="x", padx=32, pady=(0, 28))
        self.dot = ctk.CTkLabel(bar, text="●", width=18, text_color=th.MUTED, font=(f, 14))
        self.dot.pack(side="left", padx=(18, 8), pady=16)
        self.status = ctk.CTkLabel(bar, text=t("status.ready"), anchor="w", text_color=th.TEXT, font=(f, 13))
        self.status.pack(side="left", fill="x", expand=True)
        self.stop_btn = ctk.CTkButton(bar, text="■  " + t("btn.stop"), height=36, corner_radius=18,
                                      fg_color=th.DANGER_BG, hover_color="#55262F", text_color=th.DANGER,
                                      text_color_disabled="#6B4A52", font=(f, 12, "bold"),
                                      command=self.stop, state="normal" if self.casting.current else "disabled")
        self.stop_btn.pack(side="right", padx=14)
        self._render()

    def _rebuild(self):
        for child in self.winfo_children():
            child.destroy()
        self.cards = []
        self._build()
        if self.casting.current:
            self._tick()

    # ------------------------------------------------------------ helpers
    def _save(self, **changes):
        for k, v in changes.items():
            setattr(self.settings, k, v)
        self.settings.save()

    def _set_status(self, text, color=th.MUTED):
        self.status.configure(text=text)
        self.dot.configure(text_color=color)

    def _busy(self, on):
        if on:
            self.progress.place(relx=0, rely=0, relwidth=1)
            self.progress.start()
        else:
            self.progress.stop()
            self.progress.place_forget()

    def _error_text(self, exc):
        if isinstance(exc, WinShareCastError):
            return t(exc.key, **exc.params)
        return str(exc) or exc.__class__.__name__

    # ------------------------------------------------------------ actions
    def _on_language(self, name):
        code = next(k for k, v in LANGUAGES.items() if v == name)
        get_translator().set_language(code)
        self._save(language=code)
        self._rebuild()

    def _set_filter(self, value):
        self.filter = value
        self._render()

    def scan(self):
        if self.scanning:
            return
        self.scanning = True
        self.scan_btn.configure(state="disabled", text=t("btn.scanning"))
        self._set_status(t("status.searching"), th.ACCENT)
        self._busy(True)

        def work():
            devices = self.discovery.scan()
            self.after(0, self._on_scanned, devices)
        threading.Thread(target=work, daemon=True).start()

    def _on_scanned(self, devices):
        self.scanning = False
        self._busy(False)
        self.devices = devices
        self.scan_btn.configure(state="normal", text="⟳  " + t("btn.scan"))
        self._render()
        if not self.casting.current:
            n = sum(d.protocol is not Protocol.MIRACAST for d in devices)
            self._set_status(t("status.found", n=n) if n else t("status.none"), th.SUCCESS if n else th.MUTED)

    def _render(self):
        for c in self.cards:
            c.destroy()
        self.cards = []
        for child in self.list.winfo_children():
            child.destroy()
        devices = [d for d in self.devices if self.filter in ("all", d.protocol.value)]
        f = self.font
        if not devices:
            box = ctk.CTkFrame(self.list, fg_color="transparent")
            box.pack(pady=60)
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

    def cast(self, device):
        opts = CastOptions(fps=self.settings.fps, quality=self.settings.quality,
                           audio_device=self.settings.audio_device or None)
        self._set_status(t("status.connecting", name=device.name), th.ACCENT)
        self._busy(True)

        def work():
            try:
                self.casting.start(device, opts)
                self.after(0, self._on_started, device)
            except Exception as e:
                self.after(0, self._on_failed, self._error_text(e))
        threading.Thread(target=work, daemon=True).start()

    def _on_started(self, device):
        self._busy(False)
        if device.protocol is Protocol.MIRACAST:
            self.casting.current = None
            self._set_status(t("status.miracast"), th.SUCCESS)
            return
        self.started_at = time.time()
        self.stop_btn.configure(state="normal")
        self._tick()

    def _tick(self):
        session = self.casting.current
        if not session:
            return
        s = int(time.time() - self.started_at)
        self._set_status(t("status.casting", name=session.device.name, time=f"{s // 60:02d}:{s % 60:02d}"),
                         th.SUCCESS)
        self.after(1000, self._tick)

    def _on_failed(self, msg):
        self._busy(False)
        self._set_status(t("status.failed", err=msg), th.DANGER)

    def stop(self):
        threading.Thread(target=self.casting.stop, daemon=True).start()
        self.casting.current = None
        self.stop_btn.configure(state="disabled")
        self._set_status(t("status.stopped"))

    def _on_close(self):
        try:
            self.casting.stop()
        finally:
            self.destroy()
