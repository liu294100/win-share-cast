"""Reusable widgets."""
import customtkinter as ctk

from . import theme as th


class DeviceCard(ctk.CTkFrame):
    def __init__(self, master, device, label, cast_text, font, on_select, on_cast):
        super().__init__(master, fg_color=th.SURFACE, corner_radius=16, border_width=1, border_color=th.BORDER)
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
