"""Control de volumen por aplicación usando el mezclador de Windows (Core Audio).

Cada app que reproduce sonido tiene una "sesión de audio" con su propio
volumen (lo mismo que ves en el Mezclador de volumen de Windows). Aquí
clasificamos cada sesión como JUEGO, CHAT o IGNORADA y le aplicamos el nivel
que corresponde al balance actual.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass

GAME = "juego"
CHAT = "chat"
IGNORED = "ignorado"


@dataclass
class SessionInfo:
    pid: int
    name: str
    kind: str
    volume: float


def _norm(names) -> set[str]:
    return {str(n).strip().lower() for n in names if str(n).strip()}


def classify(name: str, cfg: dict) -> str:
    n = name.lower()
    if n in _norm(cfg.get("ignored_apps", [])):
        return IGNORED
    if n in _norm(cfg.get("chat_apps", [])):
        return CHAT
    if cfg.get("game_mode", "auto") == "list":
        return GAME if n in _norm(cfg.get("game_apps", [])) else IGNORED
    return GAME


class WindowsAudioBackend:
    """Backend real (Windows) basado en pycaw."""

    available = True

    def __init__(self):
        from pycaw.pycaw import AudioUtilities  # noqa: import tardío (sólo Windows)

        self._utils = AudioUtilities
        # pid -> volumen original, para restaurarlo al salir.
        self._original: dict[int, float] = {}

    def _sessions(self):
        try:
            return self._utils.GetAllSessions()
        except Exception:
            return []

    def apply(self, game: float, chat: float, cfg: dict) -> list[SessionInfo]:
        result: list[SessionInfo] = []
        own_pid = os.getpid()
        for s in self._sessions():
            proc = s.Process
            if proc is None:  # "Sonidos del sistema"
                continue
            try:
                name = proc.name()
                pid = s.ProcessId
                vol = s.SimpleAudioVolume
            except Exception:
                continue
            # Nunca tocar el volumen de MixingChat (sus pitidos deben oírse siempre).
            if pid == own_pid:
                continue
            kind = classify(name, cfg)
            try:
                current = vol.GetMasterVolume()
                if kind == IGNORED:
                    if pid in self._original:
                        vol.SetMasterVolume(self._original.pop(pid), None)
                        current = vol.GetMasterVolume()
                else:
                    # El nivel escala el volumen que la app tenía al detectarla,
                    # así respetamos tu mezcla base (p. ej. Discord al 70 %).
                    base = self._original.setdefault(pid, current)
                    target = base * (game if kind == GAME else chat)
                    if abs(current - target) > 0.004:
                        vol.SetMasterVolume(float(target), None)
                    current = target
            except Exception:
                continue
            result.append(SessionInfo(pid, name, kind, current))
        return result

    def restore(self) -> None:
        for s in self._sessions():
            try:
                pid = s.ProcessId
                if pid in self._original:
                    s.SimpleAudioVolume.SetMasterVolume(self._original[pid], None)
            except Exception:
                continue
        self._original.clear()


class DummyAudioBackend:
    """Backend de prueba para desarrollar la interfaz fuera de Windows."""

    available = False

    def __init__(self):
        self._fake = [
            (1111, "Game.exe"),
            (2222, "Discord.exe"),
            (3333, "Spotify.exe"),
            (4444, "chrome.exe"),
        ]

    def apply(self, game: float, chat: float, cfg: dict) -> list[SessionInfo]:
        out = []
        for pid, name in self._fake:
            kind = classify(name, cfg)
            vol = game if kind == GAME else chat if kind == CHAT else 1.0
            out.append(SessionInfo(pid, name, kind, vol))
        return out

    def restore(self) -> None:
        pass


def create_backend():
    if sys.platform == "win32":
        try:
            return WindowsAudioBackend()
        except Exception as exc:  # pragma: no cover
            print(f"[audio] No se pudo iniciar pycaw: {exc}", file=sys.stderr)
    return DummyAudioBackend()
