"""Escucha global de los botones laterales del mouse y de teclas de atajo.

Razer Mamba Wireless: los dos botones del lado izquierdo son, por defecto,
"Botón 4" (x1, trasero / Atrás) y "Botón 5" (x2, delantero / Adelante).
Funcionan aunque el juego tenga el foco.
"""

from __future__ import annotations

import sys
from typing import Callable

# Mensajes Win32 del hook de bajo nivel.
WM_XBUTTONDOWN = 0x020B
WM_XBUTTONUP = 0x020C
XBUTTON_IDS = {"x1": 1, "x2": 2}

Action = Callable[[str], None]  # recibe "game" | "chat" | "center"


class InputListener:
    def __init__(self, cfg: dict, on_action: Action):
        self.cfg = cfg
        self.on_action = on_action
        self._mouse = None
        self._keyboard = None
        self.error: str | None = None

    # ------------------------------------------------------------------ mouse
    def _mouse_map(self) -> dict[int, str]:
        mapping = {}
        g = XBUTTON_IDS.get(self.cfg.get("mouse_button_game", "x2"))
        c = XBUTTON_IDS.get(self.cfg.get("mouse_button_chat", "x1"))
        if g:
            mapping[g] = "game"
        if c:
            mapping[c] = "chat"
        return mapping

    def _start_mouse(self):
        from pynput import mouse

        if sys.platform == "win32":
            # En Windows usamos el filtro del hook: permite además bloquear la
            # acción original del botón (Atrás/Adelante) si se desea.
            listener_ref: dict = {}

            def win32_filter(msg, data):
                if msg not in (WM_XBUTTONDOWN, WM_XBUTTONUP):
                    return True
                xbutton = (data.mouseData >> 16) & 0xFFFF
                action = self._mouse_map().get(xbutton)
                if action is None:
                    return True
                if msg == WM_XBUTTONDOWN:
                    self.on_action(action)
                if self.cfg.get("block_mouse_buttons"):
                    listener_ref["l"].suppress_event()
                return False

            listener = mouse.Listener(win32_event_filter=win32_filter)
            listener_ref["l"] = listener
        else:
            buttons = {"x1": getattr(mouse.Button, "x1", None) or getattr(mouse.Button, "button8", None),
                       "x2": getattr(mouse.Button, "x2", None) or getattr(mouse.Button, "button9", None)}

            def on_click(_x, _y, button, pressed):
                if not pressed:
                    return
                for name, action in (("mouse_button_game", "game"), ("mouse_button_chat", "chat")):
                    if button is not None and button == buttons.get(self.cfg.get(name)):
                        self.on_action(action)

            listener = mouse.Listener(on_click=on_click)

        listener.daemon = True
        listener.start()
        self._mouse = listener

    # --------------------------------------------------------------- teclado
    @staticmethod
    def _parse_key(name: str):
        from pynput import keyboard

        name = (name or "").strip().lower()
        if not name:
            return None
        if hasattr(keyboard.Key, name):
            return getattr(keyboard.Key, name)
        if len(name) == 1:
            return keyboard.KeyCode.from_char(name)
        return None

    def _start_keyboard(self):
        from pynput import keyboard

        bindings = {}
        for cfg_key, action in (("key_game", "game"), ("key_chat", "chat"), ("key_center", "center")):
            k = self._parse_key(self.cfg.get(cfg_key, ""))
            if k is not None:
                bindings[k] = action

        def on_press(key):
            action = bindings.get(key)
            if action is None and isinstance(key, keyboard.KeyCode) and key.char:
                action = bindings.get(keyboard.KeyCode.from_char(key.char.lower()))
            if action:
                self.on_action(action)

        listener = keyboard.Listener(on_press=on_press)
        listener.daemon = True
        listener.start()
        self._keyboard = listener

    # ----------------------------------------------------------------- ciclo
    def start(self) -> None:
        self.stop()
        self.error = None
        try:
            if self.cfg.get("mouse_enabled", True):
                self._start_mouse()
            if self.cfg.get("keys_enabled", True):
                self._start_keyboard()
        except Exception as exc:  # p. ej. sin pynput o sin servidor gráfico
            self.error = str(exc)

    def stop(self) -> None:
        for listener in (self._mouse, self._keyboard):
            if listener is not None:
                try:
                    listener.stop()
                except Exception:
                    pass
        self._mouse = None
        self._keyboard = None

    def restart(self) -> None:
        self.start()
