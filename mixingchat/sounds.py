"""Aviso sonoro al mover el balance (útil en pantalla completa, donde no se ve el OSD).

El tono indica la posición sin mirar:
  - hacia el CHAT  -> tonos graves; FULL CHAT = doble pitido grave
  - CENTRO         -> "ding" de confirmación: acorde de dos notas con cola
                      larga, distinto a todo lo demás (centrado perfecto)
  - hacia el JUEGO -> tonos agudos; FULL JUEGO = doble pitido agudo
"""

from __future__ import annotations

import io
import math
import struct
import sys
import tempfile
import wave
from pathlib import Path

RATE = 48000  # frecuencia nativa de la mayoría de audífonos: Windows no re-muestrea
CENTER_HZ = 600.0
# Rango total: media octava hacia cada lado (FULL JUEGO ~850 Hz, FULL CHAT ~425 Hz).
# Más agudo que eso se vuelve chillón en audífonos cerrados.
OCTAVES_PER_SIDE = 0.5
LEAD_IN_MS = 20  # silencio inicial: evita el "pop" al abrir el dispositivo de audio


def _envelope(i: int, n: int, fade: int) -> float:
    """Rampa coseno (suave) al inicio y al final: sin chasquidos."""
    if i < fade:
        return 0.5 - 0.5 * math.cos(math.pi * i / fade)
    if i > n - 1 - fade:
        return 0.5 - 0.5 * math.cos(math.pi * (n - 1 - i) / fade)
    return 1.0


def _loudness(freq: float) -> float:
    """Los agudos se perciben más fuertes: se atenúan un poco para igualar."""
    return min(1.0, (CENTER_HZ / freq) ** 0.6)


def _tone(freq: float, ms: int, volume: float) -> list[float]:
    """Seno puro (sin armónicos) con rampas largas."""
    n = int(RATE * ms / 1000)
    fade = min(n // 2, int(RATE * 0.018))
    gain = volume * _loudness(freq) * 0.8
    return [gain * _envelope(i, n, fade) * math.sin(2 * math.pi * freq * i / RATE) for i in range(n)]


def _chime(freqs: list[float], ms: int, volume: float) -> list[float]:
    """Acorde tipo campana suave: ataque de 20 ms (sin golpe) y decaimiento lento."""
    n = int(RATE * ms / 1000)
    attack = int(RATE * 0.020)
    tail = int(RATE * 0.040)
    gain = volume * 0.6
    out = []
    for i in range(n):
        t = i / RATE
        env = math.exp(-max(0.0, t - attack / RATE) * 6.0)
        if i < attack:
            env *= 0.5 - 0.5 * math.cos(math.pi * i / attack)
        if i > n - 1 - tail:
            env *= 0.5 - 0.5 * math.cos(math.pi * (n - 1 - i) / tail)
        s = sum(math.sin(2 * math.pi * f * t) for f in freqs) / len(freqs)
        out.append(gain * env * s)
    return out


def _silence(ms: int) -> list[float]:
    return [0.0] * int(RATE * ms / 1000)


def position_freq(ratio: float) -> float:
    return CENTER_HZ * (2 ** (ratio * OCTAVES_PER_SIDE))


def cue_samples(ratio: float, volume: float) -> list[float]:
    """Muestras para la posición `ratio` (-1 full chat ... +1 full juego)."""
    volume = max(0.0, min(1.0, volume))
    lead = _silence(LEAD_IN_MS)
    if abs(ratio) < 1e-6:
        # Centro: dos golpes de acorde (quinta justa) en el tono medio.
        chord = [CENTER_HZ, CENTER_HZ * 1.5]
        return lead + _chime(chord, 170, volume) + _silence(20) + _chime(chord, 380, volume)
    freq = position_freq(ratio)
    if abs(ratio) >= 0.999:
        # Extremo: doble pitido al mismo tono (sin subir más).
        return lead + _tone(freq, 100, volume) + _silence(60) + _tone(freq, 130, volume)
    return lead + _tone(freq, 120, volume)


def to_wav_bytes(samples: list[float]) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        # Estéreo real (izq = der): así ningún driver/sonido espacial lo reparte mal.
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        frames = []
        for s in samples:
            v = struct.pack("<h", int(max(-1.0, min(1.0, s)) * 32767))
            frames.append(v + v)
        w.writeframes(b"".join(frames))
    return buf.getvalue()


class _StreamPlayer:
    """Salida de audio que queda abierta todo el tiempo (con silencio).

    Abrir y cerrar la salida en cada pitido (lo que hace PlaySound) provoca
    "pops" en muchos drivers. Con el stream siempre abierto, los pitidos se
    mezclan dentro de él y no hay aperturas ni cortes.
    """

    def __init__(self):
        import threading

        import numpy as np
        import sounddevice as sd

        self._np = np
        self._lock = threading.Lock()
        self._voices: list[list] = []  # [buffer estéreo, posición]
        self._stream = sd.OutputStream(
            samplerate=RATE, channels=2, dtype="float32", callback=self._callback, latency="low"
        )
        self._stream.start()

    def _callback(self, outdata, frames, _time, _status):
        outdata.fill(0)
        with self._lock:
            alive = []
            for voice in self._voices:
                buf, pos = voice
                chunk = buf[pos:pos + frames]
                outdata[: len(chunk)] += chunk
                voice[1] = pos + len(chunk)
                if voice[1] < len(buf):
                    alive.append(voice)
            self._voices = alive
        self._np.clip(outdata, -1.0, 1.0, out=outdata)

    def play(self, samples: list[float]) -> None:
        mono = self._np.asarray(samples, dtype=self._np.float32)
        stereo = self._np.repeat(mono[:, None], 2, axis=1)
        with self._lock:
            self._voices.append([stereo, 0])

    def close(self) -> None:
        try:
            self._stream.stop()
            self._stream.close()
        except Exception:
            pass


class SoundCue:
    """Reproduce los avisos sin bloquear la interfaz.

    Usa una salida persistente (sounddevice) si está disponible; si no,
    PlaySound de Windows como respaldo.
    """

    def __init__(self):
        self._dir = Path(tempfile.gettempdir()) / "MixingChat_sounds_v4"
        self._cache: dict[tuple, Path] = {}
        self._samples: dict[tuple, list[float]] = {}
        self._durations: dict[float, float] = {}
        self._stream = None
        self._winsound = None
        try:
            self._stream = _StreamPlayer()
        except Exception:
            self._stream = None
        if self._stream is None and sys.platform == "win32":
            try:
                import winsound

                self._winsound = winsound
            except Exception:
                pass

    @property
    def available(self) -> bool:
        return self._stream is not None or self._winsound is not None

    @property
    def engine(self) -> str:
        if self._stream is not None:
            return "continuo"
        return "PlaySound" if self._winsound is not None else "ninguno"

    def _samples_for(self, ratio: float, volume: float) -> list[float]:
        key = (round(ratio, 4), round(volume, 2))
        if key not in self._samples:
            self._samples[key] = cue_samples(ratio, volume)
        return self._samples[key]

    def _file_for(self, ratio: float, volume: float) -> Path:
        key = (round(ratio, 4), round(volume, 2))
        path = self._cache.get(key)
        if path is None or not path.exists():
            self._dir.mkdir(parents=True, exist_ok=True)
            path = self._dir / f"cue_{key[0]:+.4f}_{key[1]:.2f}.wav"
            path.write_bytes(to_wav_bytes(self._samples_for(ratio, volume)))
            self._cache[key] = path
        return path

    def duration(self, ratio: float, volume: float) -> float:
        """Duración del aviso en segundos (no depende del volumen)."""
        key = round(ratio, 4)
        if key not in self._durations:
            self._durations[key] = len(self._samples_for(ratio, volume)) / RATE
        return self._durations[key]

    def play(self, ratio: float, volume: float) -> None:
        try:
            if self._stream is not None:
                self._stream.play(self._samples_for(ratio, volume))
            elif self._winsound is not None:
                ws = self._winsound
                path = self._file_for(ratio, volume)
                ws.PlaySound(str(path), ws.SND_FILENAME | ws.SND_ASYNC | ws.SND_NODEFAULT)
        except Exception:
            pass

    def close(self) -> None:
        if self._stream is not None:
            self._stream.close()
