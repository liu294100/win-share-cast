"""Settings window: screen audio, iPhone mirroring full screen, proxy."""
import customtkinter as ctk

from winsharecast.i18n import t
from winsharecast.infrastructure import proxy

from . import theme as th
from .widgets import Card, style_entry


class SettingsDialog(ctk.CTkToplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app, self.f = app, app.font
        s = app.settings
        self.title(t("settings.title"))
        self.geometry("560x640")
        self.resizable(False, False)
        self.configure(fg_color=th.BG)
        self.transient(app)
        self.after(80, self._focus)

        card = Card(self)
        card.pack(fill="both", expand=True, padx=20, pady=(20, 10))
        self.audio = self._switch(card, t("settings.audio"), t("settings.audio.hint"), s.screen_audio)
        self.fullscreen = self._switch(card, t("settings.fullscreen"), t("settings.fullscreen.hint"),
                                       s.receiver_fullscreen)
        self.hls = self._switch(card, t("settings.hls"), t("settings.hls.hint"), s.airplay_hls)
        self.proxy_on = self._switch(card, t("settings.proxy"), t("settings.proxy.hint"), s.proxy_enabled)
        self.proxy = ctk.CTkEntry(card, width=260, **style_entry({"placeholder_text": "127.0.0.1:7890"}, self.f))
        self.proxy.insert(0, s.proxy)
        self.proxy.pack(anchor="w", padx=(62, 18), pady=(0, 6))
        self.error = ctk.CTkLabel(card, text="", text_color=th.DANGER, font=(self.f, 12))
        self.error.pack(anchor="w", padx=(62, 18))

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=20, pady=(0, 18))
        ctk.CTkButton(bar, text=t("settings.save"), width=120, height=36, corner_radius=18, fg_color=th.ACCENT,
                      hover_color=th.ACCENT_HOVER, font=(self.f, 13, "bold"), command=self._save).pack(side="right")

    def _focus(self):
        self.lift()
        self.focus_force()
        try:
            self.grab_set()
        except Exception:
            pass

    def _switch(self, parent, title, hint, value):
        var = ctk.BooleanVar(value=value)
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=(16, 4))
        ctk.CTkSwitch(row, text=title, variable=var, font=(self.f, 13, "bold"), text_color=th.TEXT,
                      progress_color=th.ACCENT, fg_color=th.SURFACE_2, button_color="white").pack(anchor="w")
        ctk.CTkLabel(row, text=hint, anchor="w", justify="left", wraplength=420, text_color=th.MUTED,
                     font=(self.f, 12)).pack(anchor="w", padx=(44, 0), pady=(2, 0))
        return var

    def _save(self):
        address = self.proxy.get().strip().removeprefix("http://").removeprefix("https://")
        if self.proxy_on.get() and not proxy.valid(address):
            self.error.configure(text=t("settings.proxy.invalid"))
            return
        self.app.save(screen_audio=self.audio.get(), receiver_fullscreen=self.fullscreen.get(),
                      airplay_hls=self.hls.get(),
                      proxy_enabled=self.proxy_on.get(), proxy=address or self.app.settings.proxy)
        self.app.settings_changed()
        self.destroy()
