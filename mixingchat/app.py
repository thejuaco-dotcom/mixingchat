"""MixingChat: balance Juego <-> Chat de voz con los botones laterales del mouse."""

from __future__ import annotations

import queue
import sys
import time
import tkinter as tk
from tkinter import ttk

from .audio import CHAT, GAME, IGNORED, create_backend
from .balance import Balance
from .config import config_path, load_config, save_config
from .inputs import InputListener
from .single_instance import InstanceServer, notify_running_instance
from .sounds import SoundCue
from .window import apply_icon, apply_native_icon, asset_path, set_app_id, style_titlebar

# ---------------------------------------------------------------- paleta
BG = "#121418"
PANEL = "#1b1e24"
PANEL_2 = "#242832"
FG = "#e8eaf0"
MUTED = "#8a90a0"
GAME_C = "#35d08a"
CHAT_C = "#8f7bff"
CENTER_C = "#f2f4f8"

POSITIONS = {"7 (3 por lado + centro)": 3, "9 (4 por lado + centro)": 4, "11 (5 por lado + centro)": 5}
MIN_STEPS = 3  # 7 posiciones como mínimo
APPLY_MS = 800
POLL_MS = 25
# Los cambios de volumen se hacen en rampa (no de golpe) para no generar
# "clics" en el audio del juego/chat que esté sonando en ese momento.
RAMP_MS = 160
RAMP_TICK_MS = 12


class MixingChatApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.cfg = load_config()
        # Configs antiguas (3 o 5 posiciones) pasan a 7.
        self.cfg["steps_per_side"] = max(MIN_STEPS, int(self.cfg["steps_per_side"]))
        if abs(self.cfg["position"]) > self.cfg["steps_per_side"]:
            self.cfg["position"] = 0
        self.balance = Balance(
            steps=self.cfg["steps_per_side"],
            min_volume=self.cfg["min_volume"],
            position=self.cfg["position"] if self.cfg["remember_position"] else 0,
        )
        self.backend = create_backend()
        self.sound = SoundCue()
        self.events: queue.Queue = queue.Queue()
        self.inputs = InputListener(self.cfg, lambda a: self.events.put(("action", a)))
        self.tray = None
        self._osd = None
        self._osd_job = None
        self._sessions = []
        lv = self.balance.levels()
        self._levels_now = (lv.game, lv.chat)  # niveles aplicados ahora mismo
        self._ramp_job = None
        self._cue_job = None
        self._cue_busy_until = 0.0
        self._last_cue_ratio = None

        self._setup_window()
        self._build_ui()
        self.inputs.start()
        self._setup_tray()
        # Si abres el .exe otra vez, esta instancia muestra su ventana.
        self.instance_server = InstanceServer(lambda: self.events.put(("show", None)))
        self.instance_server.start()
        self._tray_hint_shown = False
        self._refresh_status()
        self._render_balance()

        self.root.after(POLL_MS, self._poll_events)
        self.root.after(50, self._apply_loop)
        if self.cfg.get("start_minimized"):
            self.root.after(200, self._hide_window)

    # ================================================================= UI
    def _setup_window(self):
        r = self.root
        r.title("MixingChat")
        r.configure(bg=BG)
        apply_icon(r)
        # Barra de título oscura con los colores de la app (Windows 10/11).
        r.after(10, self._style_native_window)
        r.geometry("500x720")
        r.minsize(460, 680)
        r.protocol("WM_DELETE_WINDOW", self._on_close)

        style = ttk.Style(r)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(".", background=BG, foreground=FG, fieldbackground=PANEL_2,
                        bordercolor=PANEL_2, lightcolor=PANEL, darkcolor=PANEL)
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", background=PANEL, foreground=MUTED, padding=(14, 6))
        style.map("TNotebook.Tab", background=[("selected", PANEL_2)], foreground=[("selected", FG)])
        style.configure("TFrame", background=BG)
        style.configure("Panel.TFrame", background=PANEL)
        style.configure("TLabel", background=BG, foreground=FG)
        style.configure("Panel.TLabel", background=PANEL, foreground=FG)
        style.configure("Muted.TLabel", background=PANEL, foreground=MUTED)
        style.configure("TCheckbutton", background=PANEL, foreground=FG)
        style.map("TCheckbutton", background=[("active", PANEL)])
        style.configure("TRadiobutton", background=PANEL, foreground=FG)
        style.map("TRadiobutton", background=[("active", PANEL)])
        style.configure("TButton", background=PANEL_2, foreground=FG, padding=(10, 6), borderwidth=0)
        style.map("TButton", background=[("active", "#30343f")])
        style.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=FG,
                        rowheight=26, borderwidth=0)
        style.configure("Treeview.Heading", background=PANEL_2, foreground=MUTED, borderwidth=0)
        style.map("Treeview", background=[("selected", "#2f3646")])
        style.configure("TCombobox", arrowcolor=FG, foreground=FG, background=PANEL_2)
        style.map("TCombobox", fieldbackground=[("readonly", PANEL_2)], foreground=[("readonly", FG)],
                  selectbackground=[("readonly", PANEL_2)], selectforeground=[("readonly", FG)])
        style.configure("Horizontal.TScale", background=PANEL, troughcolor=PANEL_2)

    def _style_native_window(self):
        apply_native_icon(self.root)
        style_titlebar(self.root, caption=BG, text=FG, border="#2c313c")

    def _build_ui(self):
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=18, pady=(14, 4))
        try:
            self._header_icon = tk.PhotoImage(file=str(asset_path("icon_64.png"))).subsample(2)
            tk.Label(header, image=self._header_icon, bg=BG).pack(side="left", padx=(0, 10))
        except tk.TclError:
            pass
        tk.Label(header, text="MixingChat", bg=BG, fg=FG, font=("Segoe UI", 18, "bold")).pack(side="left")
        tk.Label(header, text="Juego ⇄ Chat", bg=BG, fg=MUTED, font=("Segoe UI", 11)).pack(side="left", padx=(10, 0), pady=(6, 0))
        self.status_lbl = tk.Label(self.root, text="", bg=BG, fg=MUTED, font=("Segoe UI", 9), anchor="w")
        self.status_lbl.pack(fill="x", padx=20)

        nb = ttk.Notebook(self.root)
        nb.pack(fill="both", expand=True, padx=12, pady=(6, 12))
        self._build_mix_tab(nb)
        self._build_apps_tab(nb)
        self._build_controls_tab(nb)

    # ------------------------------------------------------------- Mezcla
    def _build_mix_tab(self, nb):
        tab = ttk.Frame(nb, style="Panel.TFrame", padding=16)
        nb.add(tab, text="Mezcla")

        self.pos_lbl = tk.Label(tab, text="CENTRO", bg=PANEL, fg=FG, font=("Segoe UI", 22, "bold"))
        self.pos_lbl.pack(pady=(4, 8))

        self.track = tk.Canvas(tab, height=90, bg=PANEL, highlightthickness=0)
        self.track.pack(fill="x", pady=(0, 8))
        self.track.bind("<Configure>", lambda e: self._render_balance())
        self.track.bind("<Button-1>", self._on_track_click)

        btns = tk.Frame(tab, bg=PANEL)
        btns.pack(fill="x", pady=(4, 14))
        for col in range(3):
            btns.columnconfigure(col, weight=1)
        ttk.Button(btns, text="◀  Chat", command=lambda: self._do("chat")).grid(row=0, column=0, sticky="ew", padx=4)
        ttk.Button(btns, text="Centro", command=lambda: self._do("center")).grid(row=0, column=1, sticky="ew", padx=4)
        ttk.Button(btns, text="Juego  ▶", command=lambda: self._do("game")).grid(row=0, column=2, sticky="ew", padx=4)

        self.game_bar = self._level_bar(tab, "🎮  Juego", GAME_C)
        self.chat_bar = self._level_bar(tab, "🎧  Chat de voz", CHAT_C)

        self.hint_lbl = tk.Label(tab, text="", bg=PANEL, fg=MUTED, font=("Segoe UI", 9),
                                 justify="left", wraplength=420)
        self.hint_lbl.pack(fill="x", pady=(14, 0))
        self.last_input_lbl = tk.Label(tab, text="Último botón: —", bg=PANEL, fg=MUTED, font=("Segoe UI", 9))
        self.last_input_lbl.pack(anchor="w", pady=(6, 0))

    def _level_bar(self, parent, title, color):
        frame = tk.Frame(parent, bg=PANEL)
        frame.pack(fill="x", pady=5)
        top = tk.Frame(frame, bg=PANEL)
        top.pack(fill="x")
        tk.Label(top, text=title, bg=PANEL, fg=FG, font=("Segoe UI", 10, "bold")).pack(side="left")
        pct = tk.Label(top, text="100%", bg=PANEL, fg=color, font=("Segoe UI", 10, "bold"))
        pct.pack(side="right")
        canvas = tk.Canvas(frame, height=12, bg=PANEL_2, highlightthickness=0)
        canvas.pack(fill="x", pady=(4, 0))
        bar = {"canvas": canvas, "pct": pct, "color": color, "value": 1.0}
        # Al cambiar de tamaño (y al mostrarse por primera vez) se redibuja con el ancho real.
        canvas.bind("<Configure>", lambda e, b=bar: self._draw_level(b, b["value"]))
        return bar

    def _draw_level(self, bar, value):
        bar["value"] = value
        c = bar["canvas"]
        c.delete("all")
        w = max(c.winfo_width(), 1)
        c.create_rectangle(0, 0, w * value, 12, fill=bar["color"], width=0)
        bar["pct"].configure(text=f"{round(value * 100)}%")

    def _render_balance(self):
        c = self.track
        c.delete("all")
        w = max(c.winfo_width(), 300)
        pad = 48
        y = 42
        steps = self.balance.steps
        n = steps * 2 + 1
        xs = [pad + i * (w - 2 * pad) / (n - 1) for i in range(n)]
        self._notch_xs = xs

        # Pista con degradado chat -> blanco -> juego (aprox. por segmentos)
        c.create_line(xs[0], y, xs[steps], y, fill=CHAT_C, width=6, capstyle="round")
        c.create_line(xs[steps], y, xs[-1], y, fill=GAME_C, width=6, capstyle="round")
        for i, x in enumerate(xs):
            r = 6 if i in (0, steps, n - 1) else 4
            c.create_oval(x - r, y - r, x + r, y + r, fill=PANEL_2, outline=MUTED)

        knob_x = xs[self.balance.position + steps]
        color = GAME_C if self.balance.position > 0 else CHAT_C if self.balance.position < 0 else CENTER_C
        c.create_oval(knob_x - 14, y - 14, knob_x + 14, y + 14, fill=color, outline=BG, width=3)

        c.create_text(xs[0], y + 32, text="FULL CHAT", fill=CHAT_C, font=("Segoe UI", 9, "bold"))
        c.create_text(xs[steps], y + 32, text="CENTRO", fill=CENTER_C, font=("Segoe UI", 9, "bold"))
        c.create_text(xs[-1], y + 32, text="FULL JUEGO", fill=GAME_C, font=("Segoe UI", 9, "bold"))

        lv = self.balance.levels()
        self.pos_lbl.configure(text=self.balance.label(), fg=color)
        self.root.update_idletasks()
        self._draw_level(self.game_bar, lv.game)
        self._draw_level(self.chat_bar, lv.chat)

    def _on_track_click(self, event):
        xs = getattr(self, "_notch_xs", None)
        if not xs:
            return
        idx = min(range(len(xs)), key=lambda i: abs(xs[i] - event.x))
        self.balance.position = idx - self.balance.steps
        self._after_move(show_osd=False)

    # --------------------------------------------------------------- Apps
    def _build_apps_tab(self, nb):
        tab = ttk.Frame(nb, style="Panel.TFrame", padding=12)
        nb.add(tab, text="Apps")
        ttk.Label(tab, style="Muted.TLabel", wraplength=440, justify="left",
                  text="Apps que están reproduciendo audio ahora. Selecciona una y elige "
                       "cómo tratarla. Si el juego tiene chat de voz propio (in-game), ese "
                       "audio sale del mismo proceso que el juego y no se puede separar.").pack(fill="x")

        cols = ("app", "tipo", "vol")
        self.tree = ttk.Treeview(tab, columns=cols, show="headings", height=10, selectmode="browse")
        self.tree.heading("app", text="Aplicación")
        self.tree.heading("tipo", text="Tipo")
        self.tree.heading("vol", text="Volumen")
        self.tree.column("app", width=220)
        self.tree.column("tipo", width=100, anchor="center")
        self.tree.column("vol", width=80, anchor="center")
        self.tree.tag_configure(GAME, foreground=GAME_C)
        self.tree.tag_configure(CHAT, foreground=CHAT_C)
        self.tree.tag_configure(IGNORED, foreground=MUTED)
        self.tree.pack(fill="both", expand=True, pady=10)

        row = tk.Frame(tab, bg=PANEL)
        row.pack(fill="x")
        for col in range(3):
            row.columnconfigure(col, weight=1)
        ttk.Button(row, text="🎮 Es juego", command=lambda: self._reclassify(GAME)).grid(row=0, column=0, sticky="ew", padx=3)
        ttk.Button(row, text="🎧 Es chat", command=lambda: self._reclassify(CHAT)).grid(row=0, column=1, sticky="ew", padx=3)
        ttk.Button(row, text="🚫 Ignorar", command=lambda: self._reclassify(IGNORED)).grid(row=0, column=2, sticky="ew", padx=3)

        mode = tk.Frame(tab, bg=PANEL)
        mode.pack(fill="x", pady=(12, 0))
        self.game_mode_var = tk.StringVar(value=self.cfg["game_mode"])
        ttk.Radiobutton(mode, text="Todo lo que no sea chat cuenta como juego (recomendado)",
                        value="auto", variable=self.game_mode_var,
                        command=self._on_settings_changed).pack(anchor="w")
        ttk.Radiobutton(mode, text="Sólo las apps marcadas como juego",
                        value="list", variable=self.game_mode_var,
                        command=self._on_settings_changed).pack(anchor="w")

    def _reclassify(self, kind):
        sel = self.tree.selection()
        if not sel:
            return
        name = self.tree.item(sel[0], "values")[0]
        low = name.lower()
        for key in ("chat_apps", "game_apps", "ignored_apps"):
            self.cfg[key] = [n for n in self.cfg[key] if n.lower() != low]
        target = {GAME: "game_apps", CHAT: "chat_apps", IGNORED: "ignored_apps"}[kind]
        self.cfg[target].append(name)
        save_config(self.cfg)
        self._apply_now()

    def _render_sessions(self):
        selected = None
        sel = self.tree.selection()
        if sel:
            selected = self.tree.item(sel[0], "values")[0]
        self.tree.delete(*self.tree.get_children())
        seen = set()
        for s in sorted(self._sessions, key=lambda s: (s.kind, s.name.lower())):
            if s.name.lower() in seen:
                continue
            seen.add(s.name.lower())
            iid = self.tree.insert("", "end", values=(s.name, s.kind.upper(), f"{round(s.volume * 100)}%"),
                                   tags=(s.kind,))
            if s.name == selected:
                self.tree.selection_set(iid)

    # ---------------------------------------------------------- Controles
    def _build_controls_tab(self, nb):
        tab = ttk.Frame(nb, style="Panel.TFrame", padding=14)
        nb.add(tab, text="Controles")

        def section(text):
            tk.Label(tab, text=text, bg=PANEL, fg=FG, font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(10, 4))

        section("Botones laterales del mouse")
        self.mouse_enabled_var = tk.BooleanVar(value=self.cfg["mouse_enabled"])
        ttk.Checkbutton(tab, text="Usar botones laterales (Botón 4 / Botón 5)",
                        variable=self.mouse_enabled_var, command=self._on_input_changed).pack(anchor="w")
        self.game_button_var = tk.StringVar(value=self.cfg["mouse_button_game"])
        ttk.Radiobutton(tab, text="Delantero → Juego   ·   Trasero → Chat", value="x2",
                        variable=self.game_button_var, command=self._on_input_changed).pack(anchor="w")
        ttk.Radiobutton(tab, text="Trasero → Juego   ·   Delantero → Chat", value="x1",
                        variable=self.game_button_var, command=self._on_input_changed).pack(anchor="w")
        self.block_var = tk.BooleanVar(value=self.cfg["block_mouse_buttons"])
        ttk.Checkbutton(tab, text="Bloquear su función original (Atrás / Adelante)",
                        variable=self.block_var, command=self._on_input_changed).pack(anchor="w")

        section("Teclas alternativas (p. ej. asignadas en Razer Synapse)")
        self.keys_enabled_var = tk.BooleanVar(value=self.cfg["keys_enabled"])
        ttk.Checkbutton(tab, text="Usar teclas", variable=self.keys_enabled_var,
                        command=self._on_input_changed).pack(anchor="w")
        keys = tk.Frame(tab, bg=PANEL)
        keys.pack(fill="x", pady=2)
        self.key_vars = {}
        for i, (k, label) in enumerate((("key_chat", "Chat"), ("key_center", "Centro"), ("key_game", "Juego"))):
            tk.Label(keys, text=label, bg=PANEL, fg=MUTED).grid(row=0, column=i * 2, padx=(0, 4))
            var = tk.StringVar(value=self.cfg[k])
            ent = tk.Entry(keys, textvariable=var, width=7, bg=PANEL_2, fg=FG, insertbackground=FG,
                           relief="flat")
            ent.grid(row=0, column=i * 2 + 1, padx=(0, 14))
            ent.bind("<FocusOut>", lambda e: self._on_input_changed())
            ent.bind("<Return>", lambda e: self._on_input_changed())
            self.key_vars[k] = var

        section("Mezcla")
        r1 = tk.Frame(tab, bg=PANEL)
        r1.pack(fill="x", pady=2)
        tk.Label(r1, text="Posiciones", bg=PANEL, fg=FG).pack(side="left")
        inv = {v: k for k, v in POSITIONS.items()}
        self.steps_var = tk.StringVar(value=inv.get(self.cfg["steps_per_side"], next(iter(POSITIONS))))
        cb = ttk.Combobox(r1, values=list(POSITIONS), textvariable=self.steps_var, state="readonly", width=24)
        cb.pack(side="right")
        cb.bind("<<ComboboxSelected>>", lambda e: self._on_settings_changed())

        r2 = tk.Frame(tab, bg=PANEL)
        r2.pack(fill="x", pady=2)
        tk.Label(r2, text="Volumen mínimo en el extremo", bg=PANEL, fg=FG).pack(side="left")
        self.min_lbl = tk.Label(r2, text=f"{round(self.cfg['min_volume'] * 100)}%", bg=PANEL, fg=MUTED, width=5)
        self.min_lbl.pack(side="right")
        self.min_var = tk.DoubleVar(value=self.cfg["min_volume"] * 100)
        ttk.Scale(r2, from_=0, to=60, variable=self.min_var, length=140,
                  command=lambda v: self._on_settings_changed()).pack(side="right", padx=6)

        section("Otros")
        self.osd_var = tk.BooleanVar(value=self.cfg["show_osd"])
        ttk.Checkbutton(tab, text="Mostrar aviso en pantalla al cambiar", variable=self.osd_var,
                        command=self._on_settings_changed).pack(anchor="w")
        self.sound_var = tk.BooleanVar(value=self.cfg["sound_feedback"])
        ttk.Checkbutton(tab, text="Aviso sonoro al cambiar (se oye en pantalla completa)",
                        variable=self.sound_var, command=self._on_settings_changed).pack(anchor="w")
        r3 = tk.Frame(tab, bg=PANEL)
        r3.pack(fill="x", pady=2)
        tk.Label(r3, text="    Volumen del aviso", bg=PANEL, fg=FG).pack(side="left")
        ttk.Button(r3, text="Probar", command=self._test_sound).pack(side="right")
        self.sound_vol_lbl = tk.Label(r3, text=f"{round(self.cfg['sound_volume'] * 100)}%", bg=PANEL, fg=MUTED, width=5)
        self.sound_vol_lbl.pack(side="right")
        self.sound_vol_var = tk.DoubleVar(value=self.cfg["sound_volume"] * 100)
        ttk.Scale(r3, from_=5, to=100, variable=self.sound_vol_var, length=120,
                  command=lambda v: self._on_settings_changed()).pack(side="right", padx=6)
        self.remember_var = tk.BooleanVar(value=self.cfg["remember_position"])
        ttk.Checkbutton(tab, text="Recordar la posición al reiniciar", variable=self.remember_var,
                        command=self._on_settings_changed).pack(anchor="w")
        self.minimized_var = tk.BooleanVar(value=self.cfg["start_minimized"])
        ttk.Checkbutton(tab, text="Iniciar minimizado", variable=self.minimized_var,
                        command=self._on_settings_changed).pack(anchor="w")

        tk.Label(tab, text=f"Config: {config_path()}", bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 8), wraplength=440, justify="left").pack(anchor="w", pady=(12, 0))

    # ============================================================ lógica
    def _do(self, action: str, source: str | None = None):
        if action == "game":
            self.balance.toward_game()
        elif action == "chat":
            self.balance.toward_chat()
        elif action == "center":
            self.balance.center()
        if source:
            self.last_input_lbl.configure(text=f"Último botón: {source}")
        self._after_move(show_osd=source is not None)

    def _after_move(self, show_osd: bool):
        self._render_balance()
        self._start_ramp()
        if show_osd and self.cfg.get("show_osd"):
            self._show_osd()
        if show_osd and self.cfg.get("sound_feedback"):
            self._request_cue()
        if self.cfg.get("remember_position"):
            self.cfg["position"] = self.balance.position
            save_config(self.cfg)

    def _apply_levels(self, game: float, chat: float, render: bool = True):
        try:
            self._sessions = self.backend.apply(game, chat, self.cfg)
        except Exception as exc:
            self.status_lbl.configure(text=f"Error de audio: {exc}")
            self._sessions = []
        self._levels_now = (game, chat)
        if render:
            self._render_sessions()

    def _apply_now(self):
        if self._ramp_job is not None:
            return  # la rampa en curso ya aplica los niveles
        lv = self.balance.levels()
        self._apply_levels(lv.game, lv.chat)

    # ---- rampa de volumen ------------------------------------------------
    def _start_ramp(self):
        if self._ramp_job is not None:
            self.root.after_cancel(self._ramp_job)
            self._ramp_job = None
        start = self._levels_now
        lv = self.balance.levels()
        target = (lv.game, lv.chat)
        if start == target:
            self._apply_levels(*target)
            return
        t0 = time.monotonic()

        def tick():
            k = min(1.0, (time.monotonic() - t0) * 1000 / RAMP_MS)
            k_s = k * k * (3 - 2 * k)  # curva suave (smoothstep)
            g = start[0] + (target[0] - start[0]) * k_s
            c = start[1] + (target[1] - start[1]) * k_s
            done = k >= 1.0
            self._apply_levels(g, c, render=done)
            self._ramp_job = None if done else self.root.after(RAMP_TICK_MS, tick)

        self._ramp_job = self.root.after(0, tick)

    # ---- aviso sonoro sin cortes -----------------------------------------
    def _request_cue(self):
        """Nunca corta un pitido a la mitad (eso produce un chasquido).

        Si ya está sonando uno, se espera a que termine y se toca sólo la
        posición final: al presionar rápido oyes dónde quedaste.
        """
        if self._cue_job is not None:
            self.root.after_cancel(self._cue_job)
            self._cue_job = None
        wait_ms = int((self._cue_busy_until - time.monotonic()) * 1000)
        if wait_ms <= 0:
            self._play_cue()
        else:
            self._cue_job = self.root.after(wait_ms + 15, lambda: self._play_cue(deferred=True))

    def _play_cue(self, deferred: bool = False):
        self._cue_job = None
        ratio = self.balance.ratio
        if deferred and ratio == self._last_cue_ratio:
            return  # ya se anunció esta posición
        self._last_cue_ratio = ratio
        vol = self.cfg.get("sound_volume", 0.35)
        self.sound.play(ratio, vol)
        self._cue_busy_until = time.monotonic() + self.sound.duration(ratio, vol)

    def _apply_loop(self):
        # Reaplica periódicamente: así se ajustan apps/juegos que abras después.
        self._apply_now()
        self.root.after(APPLY_MS, self._apply_loop)

    def _poll_events(self):
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "action":
                    names = {"game": "→ Juego", "chat": "→ Chat", "center": "→ Centro"}
                    self._do(payload, source=names.get(payload, payload))
                elif kind == "show":
                    self._show_window()
                elif kind == "quit":
                    self._quit()
                    return
        except queue.Empty:
            pass
        self.root.after(POLL_MS, self._poll_events)

    def _on_settings_changed(self):
        self.cfg["game_mode"] = self.game_mode_var.get()
        steps = POSITIONS.get(self.steps_var.get(), MIN_STEPS)
        self.cfg["steps_per_side"] = steps
        self.balance.set_steps(steps)
        mv = round(self.min_var.get()) / 100
        self.cfg["min_volume"] = mv
        self.balance.min_volume = mv
        self.min_lbl.configure(text=f"{round(mv * 100)}%")
        self.cfg["show_osd"] = self.osd_var.get()
        self.cfg["sound_feedback"] = self.sound_var.get()
        sv = round(self.sound_vol_var.get()) / 100
        self.cfg["sound_volume"] = sv
        self.sound_vol_lbl.configure(text=f"{round(sv * 100)}%")
        self.cfg["remember_position"] = self.remember_var.get()
        self.cfg["start_minimized"] = self.minimized_var.get()
        self.cfg["position"] = self.balance.position
        save_config(self.cfg)
        self._render_balance()
        self._apply_now()

    def _test_sound(self):
        """Reproduce la secuencia chat -> centro -> juego para reconocer los tonos."""
        vol = self.cfg.get("sound_volume", 0.35)
        t = 0.0
        for r in (-1.0, 0.0, 1.0):
            self.root.after(int(t * 1000), lambda r=r: self.sound.play(r, vol))
            t += self.sound.duration(r, vol) + 0.15

    def _on_input_changed(self):
        self.cfg["mouse_enabled"] = self.mouse_enabled_var.get()
        game_btn = self.game_button_var.get()
        self.cfg["mouse_button_game"] = game_btn
        self.cfg["mouse_button_chat"] = "x1" if game_btn == "x2" else "x2"
        self.cfg["block_mouse_buttons"] = self.block_var.get()
        self.cfg["keys_enabled"] = self.keys_enabled_var.get()
        for k, var in self.key_vars.items():
            self.cfg[k] = var.get().strip().lower()
        save_config(self.cfg)
        self.inputs.restart()
        self._refresh_status()

    def _refresh_status(self):
        audio = "Audio: Windows" if self.backend.available else "Audio: modo demo (no es Windows)"
        inp = "Entrada: OK" if not self.inputs.error else "Entrada: error"
        snd = f"Sonido: {self.sound.engine}"
        self.status_lbl.configure(text=f"{audio}  ·  {inp}  ·  {snd}")
        g = "delantero" if self.cfg["mouse_button_game"] == "x2" else "trasero"
        c = "trasero" if g == "delantero" else "delantero"
        hint = (f"Botón lateral {g} → más JUEGO · botón {c} → más CHAT. "
                f"Teclas: {self.cfg['key_chat'].upper()} chat · {self.cfg['key_center'].upper()} centro · "
                f"{self.cfg['key_game'].upper()} juego.")
        if self.inputs.error:
            hint += f"\n⚠ No se pudo escuchar el mouse/teclado: {self.inputs.error}"
        self.hint_lbl.configure(text=hint)

    # ================================================================ OSD
    # Tamaño FIJO del aviso: no cambia con el texto ni con la posición.
    OSD_W, OSD_H = 380, 118
    OSD_KEY = "#010203"  # color que Windows vuelve transparente (esquinas redondeadas)

    def _build_osd(self):
        osd = tk.Toplevel(self.root)
        osd.overrideredirect(True)
        osd.withdraw()
        rounded = False
        try:
            osd.attributes("-topmost", True)
            if sys.platform == "win32":
                osd.attributes("-transparentcolor", self.OSD_KEY)
                rounded = True
        except tk.TclError:
            pass
        bg = self.OSD_KEY if rounded else PANEL
        osd.configure(bg=bg)
        cv = tk.Canvas(osd, width=self.OSD_W, height=self.OSD_H, bg=bg,
                       highlightthickness=0, bd=0)
        cv.pack()
        self._osd, self._osd_canvas, self._osd_rounded = osd, cv, rounded
        self._osd_alpha_job = None

    @staticmethod
    def _round_rect(cv, x1, y1, x2, y2, r, **kw):
        pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
               x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
        return cv.create_polygon(pts, smooth=True, **kw)

    def _draw_osd(self):
        cv, W, H = self._osd_canvas, self.OSD_W, self.OSD_H
        cv.delete("all")
        if self._osd_rounded:
            self._round_rect(cv, 1, 1, W - 2, H - 2, 22, fill=PANEL, outline="#2c313c", width=2)
        else:
            cv.create_rectangle(0, 0, W - 1, H - 1, fill=PANEL, outline="#2c313c", width=2)

        lv = self.balance.levels()
        pos, steps = self.balance.position, self.balance.steps
        color = GAME_C if pos > 0 else CHAT_C if pos < 0 else CENTER_C

        # Fila superior: chat a la izquierda, estado al centro, juego a la derecha.
        y_top = 30
        cv.create_text(24, y_top - 8, text="CHAT", anchor="w", fill=MUTED, font=("Segoe UI", 8, "bold"))
        cv.create_text(24, y_top + 10, text=f"{round(lv.chat * 100)}%", anchor="w",
                       fill=CHAT_C, font=("Segoe UI", 14, "bold"))
        cv.create_text(W - 24, y_top - 8, text="JUEGO", anchor="e", fill=MUTED, font=("Segoe UI", 8, "bold"))
        cv.create_text(W - 24, y_top + 10, text=f"{round(lv.game * 100)}%", anchor="e",
                       fill=GAME_C, font=("Segoe UI", 14, "bold"))
        cv.create_text(W / 2, y_top + 2, text=self.balance.label(), fill=color,
                       font=("Segoe UI", 15, "bold"))

        # Pista con una marca por posición; se rellena desde el centro hasta el cursor.
        y = 82
        x0, x1 = 34, W - 34
        n = steps * 2 + 1
        xs = [x0 + i * (x1 - x0) / (n - 1) for i in range(n)]
        xc, xk = xs[steps], xs[pos + steps]
        cv.create_line(x0, y, x1, y, fill=PANEL_2, width=6, capstyle="round")
        if pos != 0:
            cv.create_line(xc, y, xk, y, fill=color, width=6, capstyle="round")
        for i, x in enumerate(xs):
            if i == steps:
                cv.create_line(x, y - 11, x, y + 11, fill=CENTER_C if pos == 0 else MUTED, width=2)
            else:
                filled = min(xc, xk) <= x <= max(xc, xk) and pos != 0
                cv.create_oval(x - 3, y - 3, x + 3, y + 3, width=0,
                               fill=BG if filled else MUTED)
        cv.create_oval(xk - 11, y - 11, xk + 11, y + 11, fill=color, outline=PANEL, width=3)

    def _set_osd_alpha(self, value):
        try:
            self._osd.attributes("-alpha", value)
        except tk.TclError:
            pass

    def _fade_osd(self, value):
        """Desvanece el aviso en vez de hacerlo desaparecer de golpe."""
        if value <= 0.05:
            self._osd.withdraw()
            self._osd_alpha_job = None
            return
        self._set_osd_alpha(value)
        self._osd_alpha_job = self.root.after(16, self._fade_osd, value - 0.08)

    def _show_osd(self):
        if self._osd is None or not self._osd.winfo_exists():
            self._build_osd()
        if self._osd_alpha_job:
            self.root.after_cancel(self._osd_alpha_job)
            self._osd_alpha_job = None
        self._draw_osd()

        osd = self._osd
        sw, sh = osd.winfo_screenwidth(), osd.winfo_screenheight()
        x = (sw - self.OSD_W) // 2
        y = int(sh * 0.86) - self.OSD_H
        osd.geometry(f"{self.OSD_W}x{self.OSD_H}+{x}+{y}")
        self._set_osd_alpha(0.94)
        osd.deiconify()
        osd.lift()
        if self._osd_job:
            self.root.after_cancel(self._osd_job)
        self._osd_job = self.root.after(int(self.cfg.get("osd_seconds", 1.2) * 1000),
                                        lambda: self._fade_osd(0.94))

    # ========================================================== bandeja
    def _setup_tray(self):
        try:
            import pystray
            from PIL import Image

            img = Image.open(asset_path("icon.png"))
        except Exception:
            return
        put = self.events.put
        menu = pystray.Menu(
            pystray.MenuItem("Mostrar", lambda: put(("show", None)), default=True),
            pystray.MenuItem("Full juego", lambda: put(("action", "game"))),
            pystray.MenuItem("Centro", lambda: put(("action", "center"))),
            pystray.MenuItem("Full chat", lambda: put(("action", "chat"))),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Salir", lambda: put(("quit", None))),
        )
        try:
            self.tray = pystray.Icon("MixingChat", img, "MixingChat", menu)
            self.tray.run_detached()
        except Exception:
            self.tray = None

    def _hide_window(self):
        if self.tray is not None:
            self.root.withdraw()
        else:
            self.root.iconify()

    def _show_window(self):
        if self.root.state() == "iconic":
            self.root.state("normal")
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def _on_close(self):
        # Con bandeja: cerrar = ocultar (sigue funcionando en segundo plano).
        if self.tray is not None:
            self.root.withdraw()
            if not self._tray_hint_shown:
                self._tray_hint_shown = True
                try:
                    self.tray.notify("Sigue funcionando en la bandeja. Para cerrarla: "
                                     "clic derecho en el ícono → Salir.", "MixingChat")
                except Exception:
                    pass
        else:
            self._quit()

    def _quit(self):
        self.instance_server.stop()
        self.inputs.stop()
        self.sound.close()
        try:
            self.backend.restore()
        except Exception:
            pass
        if self.tray is not None:
            try:
                self.tray.stop()
            except Exception:
                pass
        self.root.destroy()


def main():
    if sys.platform == "win32":
        try:  # nitidez en pantallas con escalado
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    # Si ya está abierta, sólo se le pide que muestre su ventana.
    if notify_running_instance():
        return
    set_app_id()  # antes de crear la ventana: ícono propio en la barra de tareas
    root = tk.Tk()
    MixingChatApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
