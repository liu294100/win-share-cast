"""Main window. Talks only to the application layer."""
import threading
import time
import tkinter as tk

import customtkinter as ctk

from winsharecast import __app_name__, __version__
from winsharecast.application import CastService, DiscoveryService, MediaService, ReceiveService
from winsharecast.domain import Protocol
from winsharecast.domain.errors import WinShareCastError
from winsharecast.i18n import LANGUAGES, get_translator, t
from winsharecast.infrastructure.paths import resource_dir
from winsharecast.infrastructure.settings import Settings

from . import theme as th
from .cast_page import CastPage
from .receive_page import ReceivePage
from .settings_dialog import SettingsDialog
from .widgets import PillSegment


class MainWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        self.settings = Settings.load()
        if self.settings.language:
            get_translator().set_language(self.settings.language)
        self.discovery, self.casting = DiscoveryService(), CastService()
        self.media, self.receiving = MediaService(), ReceiveService()
        self.devices: list = []
        self.page_name, self.scanning, self.started_at, self.timer_name = "cast", False, None, ""

        self.title(f"{__app_name__}  v{__version__}")
        self.geometry("820x760")
        self.minsize(700, 620)
        self.configure(fg_color=th.BG)
        try:
            self.iconbitmap(str(resource_dir() / "assets" / "app.ico"))
        except tk.TclError:
            pass
        self._build()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(300, self.scan)

    @property
    def font(self):
        return th.font_family(get_translator().lang)

    # ------------------------------------------------------------ layout
    def _build(self):
        f = self.font
        self.progress = ctk.CTkProgressBar(self, mode="indeterminate", height=3, progress_color=th.ACCENT,
                                           fg_color=th.BG, corner_radius=0)
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=32, pady=(26, 4))
        ctk.CTkLabel(header, text="◢◤", width=44, height=44, corner_radius=12, fg_color=th.ACCENT,
                     text_color="white", font=(f, 16, "bold")).pack(side="left")
        titles = ctk.CTkFrame(header, fg_color="transparent")
        titles.pack(side="left", padx=14)
        ctk.CTkLabel(titles, text=__app_name__, text_color=th.TEXT, font=(f, 24, "bold"), anchor="w").pack(anchor="w")
        ctk.CTkLabel(titles, text=t("app.subtitle"), text_color=th.MUTED, font=(f, 12), anchor="w").pack(anchor="w")
        self.lang_menu = ctk.CTkOptionMenu(
            header, values=list(LANGUAGES.values()), width=150, height=34, corner_radius=17, font=(f, 12),
            fg_color=th.SURFACE_2, button_color=th.SURFACE_2, button_hover_color=th.SURFACE_HOVER,
            dropdown_fg_color=th.SURFACE, dropdown_hover_color=th.SURFACE_HOVER, text_color=th.TEXT,
            command=self._on_language)
        self.lang_menu.set("🌐  " + LANGUAGES[get_translator().lang])
        self.lang_menu.pack(side="right")
        ctk.CTkButton(header, text="⚙", width=34, height=34, corner_radius=17, fg_color=th.SURFACE_2,
                      hover_color=th.SURFACE_HOVER, text_color=th.TEXT, font=(f, 16),
                      command=lambda: SettingsDialog(self)).pack(side="right", padx=(0, 8))

        pages = [t("page.cast"), t("page.receive")]
        self._page_map = dict(zip(pages, ["cast", "receive"]))
        self.nav = PillSegment(self, pages, f, command=lambda v: self.show_page(self._page_map[v]))
        self.nav.configure(height=38, corner_radius=19, font=(f, 13, "bold"))
        self.nav.set(pages[0 if self.page_name == "cast" else 1])
        self.nav.pack(fill="x", padx=32, pady=(14, 0))

        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.pack(fill="both", expand=True)

        bar = ctk.CTkFrame(self, fg_color=th.SURFACE, corner_radius=16, border_width=1, border_color=th.BORDER)
        bar.pack(fill="x", padx=32, pady=(8, 24))
        self.dot = ctk.CTkLabel(bar, text="●", width=18, text_color=th.MUTED, font=(f, 14))
        self.dot.pack(side="left", padx=(18, 8), pady=16)
        self.status_lbl = ctk.CTkLabel(bar, text=t("status.ready"), anchor="w", text_color=th.TEXT, font=(f, 13))
        self.status_lbl.pack(side="left", fill="x", expand=True)
        active = bool(self.casting.current or self.media.current)
        self.stop_btn = ctk.CTkButton(bar, text="■  " + t("btn.stop"), height=36, corner_radius=18,
                                      fg_color=th.DANGER_BG, hover_color="#55262F", text_color=th.DANGER,
                                      text_color_disabled="#6B4A52", font=(f, 12, "bold"), command=self.stop_everything,
                                      state="normal" if active else "disabled")
        self.stop_btn.pack(side="right", padx=14)
        self.cast_page = self.receive_page = None
        self.show_page(self.page_name)

    def show_page(self, name):
        self.page_name = name
        label = next((k for k, v in self._page_map.items() if v == name), None)
        if label and self.nav.get() != label:
            self.nav.set(label)
        for p in (self.cast_page, self.receive_page):
            if p is not None:
                p.pack_forget()
        if name == "cast":
            if self.cast_page is None:
                self.cast_page = CastPage(self.body, self)
            self.cast_page.pack(fill="both", expand=True)
        else:
            if self.receive_page is None:
                self.receive_page = ReceivePage(self.body, self)
            self.receive_page.pack(fill="both", expand=True)

    def _rebuild(self):
        for child in self.winfo_children():
            child.destroy()
        self._build()
        if self.casting.current:
            self._tick()

    # ------------------------------------------------------------ shared helpers for pages
    def save(self, **changes):
        for k, v in changes.items():
            setattr(self.settings, k, v)
        self.settings.save()

    def status(self, text, color=th.MUTED):
        self.status_lbl.configure(text=text)
        self.dot.configure(text_color=color)

    def busy(self, on):
        if on:
            self.progress.place(relx=0, rely=0, relwidth=1)
            self.progress.start()
        else:
            self.progress.stop()
            self.progress.place_forget()

    def fail(self, exc):
        self.busy(False)
        if isinstance(exc, WinShareCastError):
            detail = exc.params.get("detail", "")
            msg = t(f"err.{detail}") if detail in ("wireless_display_missing", "wifi_no_miracast") else t(exc.key, **exc.params)
        else:
            msg = str(exc) or exc.__class__.__name__
        self.status(t("status.failed", err=msg), th.DANGER)

    # ------------------------------------------------------------ scan
    def scan(self):
        if self.scanning:
            return
        self.scanning = True
        if self.cast_page:
            self.cast_page.set_scanning(True)
        self.status(t("status.searching"), th.ACCENT)
        self.busy(True)

        def work():
            devices = self.discovery.scan()
            self.after(0, self._on_scanned, devices)
        threading.Thread(target=work, daemon=True).start()

    def _on_scanned(self, devices):
        self.scanning = False
        self.busy(False)
        self.devices = devices
        if self.cast_page:
            self.cast_page.set_scanning(False)
            self.cast_page.refresh_devices()
        if not (self.casting.current or self.media.current):
            n = sum(d.protocol is not Protocol.MIRACAST for d in devices)
            self.status(t("status.found", n=n) if n else t("status.none"), th.SUCCESS if n else th.MUTED)

    # ------------------------------------------------------------ screen cast timer / stop
    def begin_timer(self, name):
        self.started_at, self.timer_name = time.time(), name
        self.stop_btn.configure(state="normal")
        self._tick()

    def _tick(self):
        if not self.casting.current:
            return
        s = int(time.time() - self.started_at)
        self.status(t("status.casting", name=self.timer_name or self.casting.current.device.name,
                      time=f"{s // 60:02d}:{s % 60:02d}"), th.SUCCESS)
        self.after(1000, self._tick)

    def stop_everything(self, silent=False):
        active = self.casting.current or self.media.current

        if active:
            screen, self.casting.current = self.casting.current, None
            media, self.media.current = self.media.current, None
            threading.Thread(target=lambda: (screen and screen.stop(), media and media.stop()), daemon=True).start()
        self.stop_btn.configure(state="disabled")
        if self.cast_page and self.cast_page.winfo_exists():
            self.cast_page._show_controls(False)
        if not silent:
            self.status(t("status.stopped"))

    def settings_changed(self):
        """Apply saved settings: refresh the audio switch and restart running receivers."""
        from winsharecast.domain import ReceiverKind
        if self.cast_page and self.cast_page.winfo_exists():
            self.cast_page.audio_var.set(self.settings.screen_audio)
        self.status(t("settings.saved"), th.SUCCESS)
        name = self.settings.receiver_name or "WinShareCast"

        def work():
            for kind in (ReceiverKind.AIRPLAY, ReceiverKind.DLNA):
                if self.receiving.is_running(kind):
                    try:
                        self.receiving.start(kind, name)
                    except Exception as e:
                        self.after(0, self.fail, e)
        threading.Thread(target=work, daemon=True).start()

    def _on_language(self, name):
        code = next(k for k, v in LANGUAGES.items() if v == name)
        get_translator().set_language(code)
        self.save(language=code)
        self._rebuild()

    def _on_close(self):
        try:
            self.casting.stop()
            self.media.stop()
            self.receiving.stop_all()
        finally:
            self.destroy()
