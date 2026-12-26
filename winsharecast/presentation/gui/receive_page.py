"""'Receive' page: let phones and other computers cast to this PC."""
import socket
import threading

import customtkinter as ctk

from winsharecast.domain import ReceiverKind
from winsharecast.i18n import t

from . import theme as th
from .widgets import ReceiverCard, style_entry

CARDS = [
    (ReceiverKind.AIRPLAY, "🍎", "#E5E7EB", "recv.airplay"),
    (ReceiverKind.DLNA, "📺", "#2DD4BF", "recv.dlna"),
    (ReceiverKind.ANDROID, "🤖", "#34D399", "recv.android"),
    (ReceiverKind.MIRACAST, "🖥", "#60A5FA", "recv.miracast"),
]


class ReceivePage(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app, self.f = app, app.font
        self.cards: dict[ReceiverKind, ReceiverCard] = {}
        self.android_label = None
        self._build()
        self._tick()

    def _build(self):
        f = self.f
        head = ctk.CTkFrame(self, fg_color="transparent")
        head.pack(fill="x", padx=32, pady=(14, 6))
        ctk.CTkLabel(head, text=t("recv.hint"), text_color=th.MUTED, font=(f, 12), anchor="w").pack(side="left")
        name_row = ctk.CTkFrame(self, fg_color="transparent")
        name_row.pack(fill="x", padx=32, pady=(0, 4))
        ctk.CTkLabel(name_row, text=t("label.name"), text_color=th.MUTED, font=(f, 12)).pack(side="left", padx=(0, 10))
        self.name = ctk.CTkEntry(name_row, width=260, **style_entry({}, f))
        self.name.insert(0, self.app.settings.receiver_name or f"WinShareCast-{socket.gethostname()}")
        self.name.pack(side="left")
        self.name.bind("<FocusOut>", lambda e: self.app.save(receiver_name=self.name.get().strip()))

        body = ctk.CTkScrollableFrame(self, fg_color="transparent", scrollbar_button_color=th.SURFACE_2,
                                      scrollbar_button_hover_color=th.SURFACE_HOVER)
        body.pack(fill="both", expand=True, padx=24, pady=(6, 0))
        for kind, icon, color, key in CARDS:
            card = ReceiverCard(body, icon, color, t(f"{key}.title"), t(f"{key}.desc"), f,
                                lambda k=kind: self._toggle(k))
            card.pack(fill="x", padx=8, pady=6)
            self.cards[kind] = card
            if kind is ReceiverKind.ANDROID:
                self._android_extra(card.extra)
        self._refresh_states()

    def _android_extra(self, parent):
        f = self.f
        self.android_label = ctk.CTkLabel(parent, text=t("recv.android.none"), anchor="w", justify="left",
                                          wraplength=520, text_color=th.MUTED, font=(f, 12))
        self.android_label.pack(fill="x", pady=(0, 6))
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=(0, 14))
        self.addr = ctk.CTkEntry(row, width=190, **style_entry({"placeholder_text": t("recv.android.addr")}, f))
        self.addr.pack(side="left")
        self.code = ctk.CTkEntry(row, width=110, **style_entry({"placeholder_text": t("recv.android.code")}, f))
        self.code.pack(side="left", padx=6)
        for text, cmd in ((t("recv.android.connect"), self._connect), (t("recv.android.refresh"), self._refresh_android)):
            ctk.CTkButton(row, text=text, width=80, height=40, corner_radius=20, font=(f, 12),
                          fg_color=th.SURFACE_2, hover_color=th.SURFACE_HOVER, text_color=th.TEXT,
                          command=cmd).pack(side="left", padx=2)
        self._refresh_android()

    # ------------------------------------------------------------ android helpers
    def _refresh_android(self):
        def work():
            try:
                devices = self.app.receiving.android_devices()
            except Exception as e:
                self.app.after(0, self.app.fail, e)
                return
            self.app.after(0, self._show_android, devices)
        threading.Thread(target=work, daemon=True).start()

    def _show_android(self, devices):
        if not self.android_label.winfo_exists():
            return
        if devices:
            text = t("recv.android.found", devices=", ".join(f"{m or s}" for s, m in devices))
            self.android_label.configure(text=text, text_color=th.SUCCESS)
        else:
            self.android_label.configure(text=t("recv.android.none"), text_color=th.MUTED)

    def _connect(self):
        address, code = self.addr.get().strip(), self.code.get().strip()
        if not address:
            return

        def work():
            try:
                msg = (self.app.receiving.android_pair(address, code) if code
                       else self.app.receiving.android_connect(address))
            except Exception as e:
                self.app.after(0, self.app.fail, e)
                return
            self.app.after(0, lambda: self.app.status(msg, th.ACCENT))
            self.app.after(0, self._refresh_android)
        threading.Thread(target=work, daemon=True).start()

    # ------------------------------------------------------------ start / stop
    def _toggle(self, kind: ReceiverKind):
        receiver = self.app.receiving.get(kind)
        if receiver.running:
            threading.Thread(target=lambda: self._after_stop(kind), daemon=True).start()
            return
        name = self.name.get().strip() or "WinShareCast"
        self.app.save(receiver_name=name)
        self.app.busy(True)

        def work():
            try:
                self.app.receiving.start(kind, name)
                self.app.after(0, self._started, kind)
            except Exception as e:
                self.app.after(0, self.app.fail, e)
        threading.Thread(target=work, daemon=True).start()

    def _after_stop(self, kind):
        self.app.receiving.stop(kind)
        self.app.after(0, self._refresh_states)

    def _started(self, kind):
        self.app.busy(False)
        key = next(k for kd, _, _, k in CARDS if kd is kind)
        if not self.app.receiving.get(kind).one_shot:
            self.app.status(t("recv.started", what=t(f"{key}.title")), th.SUCCESS)
        self._refresh_states()

    def _refresh_states(self):
        for kind, card in self.cards.items():
            if not card.winfo_exists():
                continue
            one_shot = self.app.receiving.get(kind).one_shot
            card.set_state(self.app.receiving.is_running(kind), t("recv.on"), t("recv.off"),
                           t("btn.open") if one_shot else t("btn.start"), t("btn.stop_recv"))
            if one_shot:
                card.chip.configure(text="")

    def _tick(self):
        if not self.winfo_exists():
            return
        self._refresh_states()
        self.after(2000, self._tick)
