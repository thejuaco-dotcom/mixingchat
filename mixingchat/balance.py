"""Lógica pura del balance Juego <-> Chat (sin dependencias de Windows).

La posición es un entero en [-steps, +steps]:
    -steps  -> FULL CHAT  (el juego baja al mínimo)
     0      -> CENTRO     (ambos al 100 %)
    +steps  -> FULL JUEGO (el chat baja al mínimo)

Con steps = 1 hay exactamente 3 posiciones: Chat / Centro / Juego.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Levels:
    game: float  # 0.0 - 1.0
    chat: float  # 0.0 - 1.0


def clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


class Balance:
    def __init__(self, steps: int = 1, min_volume: float = 0.0, position: int = 0):
        self.steps = max(1, int(steps))
        self.min_volume = clamp(float(min_volume), 0.0, 1.0)
        self.position = int(clamp(position, -self.steps, self.steps))

    # ---- movimiento -------------------------------------------------------
    def toward_game(self) -> int:
        self.position = min(self.steps, self.position + 1)
        return self.position

    def toward_chat(self) -> int:
        self.position = max(-self.steps, self.position - 1)
        return self.position

    def center(self) -> int:
        self.position = 0
        return self.position

    def set_steps(self, steps: int) -> None:
        """Cambia la resolución conservando la proporción de la posición."""
        steps = max(1, int(steps))
        ratio = self.position / self.steps
        self.steps = steps
        self.position = int(round(ratio * steps))

    # ---- lectura ----------------------------------------------------------
    @property
    def ratio(self) -> float:
        """-1.0 (full chat) ... 0.0 (centro) ... +1.0 (full juego)."""
        return self.position / self.steps

    def levels(self) -> Levels:
        r = self.ratio
        span = 1.0 - self.min_volume
        game = 1.0 if r >= 0 else self.min_volume + span * (1.0 + r)
        chat = 1.0 if r <= 0 else self.min_volume + span * (1.0 - r)
        return Levels(game=round(game, 4), chat=round(chat, 4))

    def label(self) -> str:
        if self.position == 0:
            return "CENTRO"
        if self.position == self.steps:
            return "FULL JUEGO"
        if self.position == -self.steps:
            return "FULL CHAT"
        pct = round(abs(self.ratio) * 100)
        return f"JUEGO {pct}%" if self.position > 0 else f"CHAT {pct}%"
