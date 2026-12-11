"""Aviso sonoro al mover el balance (útil en pantalla completa, donde no se ve el OSD).

El tono indica la posición sin mirar:
  - hacia el CHAT  -> tonos graves; FULL CHAT = doble pitido grave descendente
  - CENTRO         -> "ding" de confirmación: acorde de dos notas con cola
                      larga, distinto a todo lo demás (centrado perfecto)
  - hacia el JUEGO -> tonos agudos; FULL JUEGO = doble pitido agudo ascendente
"""

from __future__ import annotations

import io
import math
import struct
import sys
import tempfile
import wave
from pathlib import Path

RATE = 44100
CENTER_HZ = 660.0


def _tone(freq: float, ms: int, volume: float) -> list[float]:
    n = int(RATE * ms / 1000)
    fade = max(1, int(RATE * 0.008))  # rampas de 8 ms para evitar "clicks"
    out = []
    for i in range(n):
        env = min(1.0, i / fade, (n - 1 - i) / fade)
        s = math.sin(2 * math.pi * freq * i / RATE)
        s += 0.25 * math.sin(4 * math.pi * freq * i / RATE)  # algo de cuerpo
        out.append(volume * env * s / 1.25)
    return out


def _chime(freqs: list[float], ms: int, volume: float) -> list[float]:
    """Acorde tipo campana: ataque rápido y decaimiento exponencial."""
    n = int(RATE * ms / 1000)
    attack = max(1, int(RATE * 0.004))
    out = []
    for i in range(n):
        t = i / RATE
        env = min(1.0, i / attack) * math.exp(-t * 9.0)
        s = sum(math.sin(2 * math.pi * f * t) for f in freqs) / len(freqs)
        out.append(volume * env * s)
    tail = max(1, int(RATE * 0.01))
    for i in range(tail):  # cierre suave
        out[n - 1 - i] *= i / tail
    return out


def _silence(ms: int) -> list[float]:
    return [0.0] * int(RATE * ms / 1000)


def cue_samples(ratio: float, volume: float) -> list[float]:
    """Muestras para la posición `ratio` (-1 full chat ... +1 full juego)."""
    volume = max(0.0, min(1.0, volume))
    if abs(ratio) < 1e-6:
        # Centro: dos golpes de acorde (quinta justa) en el tono medio.
        chord = [CENTER_HZ, CENTER_HZ * 1.5]
        return _chime(chord, 140, volume) + _chime(chord, 320, volume)
    # Una octava hacia cada lado según la posición.
    freq = CENTER_HZ * (2 ** (ratio * 0.75))
    if abs(ratio) >= 0.999:
        second = freq * (2 ** (0.25 if ratio > 0 else -0.25))
        return _tone(freq, 80, volume) + _silence(35) + _tone(second, 110, volume)
    return _tone(freq, 110, volume)


def to_wav_bytes(samples: list[float]) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1.0, min(1.0, s)) * 32767)) for s in samples))
    return buf.getvalue()


class SoundCue:
    """Reproduce los avisos de forma asíncrona (no bloquea la interfaz)."""

    def __init__(self):
        self._dir = Path(tempfile.gettempdir()) / "MixingChat_sounds"
        self._cache: dict[tuple, Path] = {}
        self._winsound = None
        if sys.platform == "win32":
            try:
                import winsound

                self._winsound = winsound
            except Exception:
                pass

    @property
    def available(self) -> bool:
        return self._winsound is not None

    def _file_for(self, ratio: float, volume: float) -> Path:
        key = (round(ratio, 4), round(volume, 2))
        path = self._cache.get(key)
        if path is None or not path.exists():
            self._dir.mkdir(parents=True, exist_ok=True)
            path = self._dir / f"cue_{key[0]:+.4f}_{key[1]:.2f}.wav"
            path.write_bytes(to_wav_bytes(cue_samples(ratio, volume)))
            self._cache[key] = path
        return path

    def play(self, ratio: float, volume: float) -> None:
        if self._winsound is None:
            return
        try:
            path = self._file_for(ratio, volume)
            ws = self._winsound
            ws.PlaySound(str(path), ws.SND_FILENAME | ws.SND_ASYNC | ws.SND_NODEFAULT)
        except Exception:
            pass
