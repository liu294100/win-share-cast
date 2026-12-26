"""Reusable widgets."""
import customtkinter as ctk

from . import theme as th


def style_entry(entry_kwargs: dict, font) -> dict:
    return dict(height=40, corner_radius=20, border_width=1, border_color=th.BORDER,
                fg_color=th.SURFACE_2, text_color=th.TEXT, placeholder_text_color=th.MUTED,
                font=(font, 13), **entry_kwargs)


class Card(ctk.CTkFrame):
    def __init__(self, master, **kw):
        super().__init__(master, fg_color=th.SURFACE, corner_radius=16, border_width=1,
                         border_color=th.BORDER, **kw)


class DeviceCard(Card):
    def __init__(self, master, device, label, cast_text, font, on_select, on_cast):
        super().__init__(master)
        self.device, self._selected = device, False
        icon, color = th.PROTOCOL_STYLE.get(device.protocol.value, ("•", th.MUTED))
        self.grid_columnconfigure(1, weight=1)
        badge = ctk.CTkLabel(self, text=icon, width=48, height=48, corner_radius=14,
                             fg_color=th.SURFACE_2, text_color=color, font=(font, 22))
        badge.grid(row=0, column=0, rowspan=2, padx=(16, 14), pady=14)
        title = ctk.CTkLabel(self, text=device.name, anchor="w", text_color=th.TEXT, font=(font, 15, "bold"))
        title.grid(row=0, column=1, sticky="sw", pady=(16, 0))
        meta = ctk.CTkFrame(self, fg_color="transparent")
        meta.grid(row=1, column=1, sticky="nw", pady=(2, 16))
        chip = ctk.CTkLabel(meta, text=f"  {label}  ", corner_radius=8, fg_color=th.SURFACE_2,
                            text_color=color, font=(font, 11, "bold"), height=20)
        chip.pack(side="left")
        addr = ctk.CTkLabel(meta, text=f"   {device.address}", text_color=th.MUTED, font=(font, 12))
        addr.pack(side="left")
        btn = ctk.CTkButton(self, text=cast_text, width=92, height=36, corner_radius=18,
                            fg_color=th.ACCENT, hover_color=th.ACCENT_HOVER, font=(font, 13, "bold"),
                            command=lambda: on_cast(device))
        btn.grid(row=0, column=2, rowspan=2, padx=16)
        for wdg in (self, badge, title, meta, chip, addr):
            wdg.bind("<Button-1>", lambda e: on_select(self))
            wdg.bind("<Double-1>", lambda e: on_cast(device))
            wdg.bind("<Enter>", lambda e: self._hover(True))
            wdg.bind("<Leave>", lambda e: self._hover(False))

    def _hover(self, on):
        if not self._selected:
            self.configure(fg_color=th.SURFACE_HOVER if on else th.SURFACE)

    def set_selected(self, on: bool):
        self._selected = on
        self.configure(fg_color=th.ACCENT_SOFT if on else th.SURFACE,
                       border_color=th.ACCENT if on else th.BORDER, border_width=2 if on else 1)


class PillSegment(ctk.CTkSegmentedButton):
    def __init__(self, master, values, font, **kw):
        super().__init__(master, values=values, font=(font, 12), height=32, corner_radius=16,
                         fg_color=th.SURFACE_2, selected_color=th.ACCENT, selected_hover_color=th.ACCENT_HOVER,
                         unselected_color=th.SURFACE_2, unselected_hover_color=th.SURFACE_HOVER,
                         text_color=th.TEXT, **kw)


class ReceiverCard(Card):
    """One receive option: icon, title, description, status chip and a start/stop button."""

    def __init__(self, master, icon, color, title, desc, font, on_toggle):
        super().__init__(master)
        self.font, self._on_toggle = font, on_toggle
        self.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(self, text=icon, width=48, height=48, corner_radius=14, fg_color=th.SURFACE_2,
                     text_color=color, font=(font, 22)).grid(row=0, column=0, rowspan=2, padx=(16, 14), pady=14)
        ctk.CTkLabel(self, text=title, anchor="w", text_color=th.TEXT,
                     font=(font, 15, "bold")).grid(row=0, column=1, sticky="sw", pady=(14, 0))
        self.desc = ctk.CTkLabel(self, text=desc, anchor="w", justify="left", text_color=th.MUTED, wraplength=400,
                                 font=(font, 12))
        self.desc.grid(row=1, column=1, sticky="nw", pady=(2, 14))
        self.bind("<Configure>", self._rewrap)
        self.chip = ctk.CTkLabel(self, text="", corner_radius=8, height=22, font=(font, 11, "bold"))
        self.chip.grid(row=0, column=2, padx=(8, 4), pady=(14, 0), sticky="e")
        self.btn = ctk.CTkButton(self, text="", width=100, height=34, corner_radius=17, font=(font, 12, "bold"),
                                 command=on_toggle)
        self.btn.grid(row=1, column=2, padx=(8, 16), pady=(0, 14), sticky="e")
        self._extra = None

    @property
    def extra(self):
        """Optional area under the card, created on first use (an empty frame would add 200px)."""
        if self._extra is None:
            self._extra = ctk.CTkFrame(self, fg_color="transparent")
            self._extra.grid(row=2, column=0, columnspan=3, sticky="ew", padx=16)
        return self._extra

    def _rewrap(self, event):
        width = max(220, int(event.width / self._get_widget_scaling()) - 250)
        if abs(width - self.desc.cget("wraplength")) > 8:
            self.desc.configure(wraplength=width)

    def set_state(self, running: bool, on_text: str, off_text: str, start_text: str, stop_text: str):
        if running:
            self.chip.configure(text=f"  ● {on_text}  ", fg_color="#12352B", text_color=th.SUCCESS)
            self.btn.configure(text=stop_text, fg_color=th.DANGER_BG, hover_color="#55262F", text_color=th.DANGER)
        else:
            self.chip.configure(text=f"  {off_text}  ", fg_color=th.SURFACE_2, text_color=th.MUTED)
            self.btn.configure(text=start_text, fg_color=th.ACCENT, hover_color=th.ACCENT_HOVER, text_color="white")
