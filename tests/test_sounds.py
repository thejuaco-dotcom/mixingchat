import io
import unittest
import wave

from mixingchat.sounds import CENTER_HZ, cue_samples, to_wav_bytes


def _dominant_freq(samples, rate=48000):
    # Quita el silencio inicial y mide el primer pitido (antes del 2º, si hay).
    start = next(i for i, x in enumerate(samples) if x != 0.0)
    samples = samples[start:]
    half = samples[: len(samples) // 3]
    crossings = sum(1 for a, b in zip(half, half[1:]) if a < 0 <= b)
    return crossings * rate / len(half)


class SoundTests(unittest.TestCase):
    def test_wav_is_valid(self):
        data = to_wav_bytes(cue_samples(0.0, 0.5))
        with wave.open(io.BytesIO(data)) as w:
            self.assertEqual(w.getframerate(), 48000)
            self.assertEqual(w.getnchannels(), 2)
            frames = w.readframes(w.getnframes())
            # Izquierdo y derecho idénticos en cada muestra.
            for i in range(0, len(frames), 4):
                self.assertEqual(frames[i:i + 2], frames[i + 2:i + 4])
            self.assertGreater(w.getnframes(), 1000)

    def test_pitch_follows_position(self):
        chat = _dominant_freq(cue_samples(-0.5, 0.5))
        near_chat = _dominant_freq(cue_samples(-1 / 3, 0.5))
        near_game = _dominant_freq(cue_samples(1 / 3, 0.5))
        game = _dominant_freq(cue_samples(0.5, 0.5))
        self.assertLess(chat, near_chat)
        self.assertLess(near_chat, CENTER_HZ)
        self.assertLess(CENTER_HZ, near_game)
        self.assertLess(near_game, game)

    def test_center_is_distinct(self):
        center = cue_samples(0.0, 0.5)
        step = cue_samples(1 / 3, 0.5)
        # El centro es claramente más largo que un paso (acorde con cola).
        self.assertGreater(len(center), 2 * len(step))

    def test_extremes_are_double_beep(self):
        self.assertGreater(len(cue_samples(1.0, 0.5)), len(cue_samples(0.5, 0.5)))
        self.assertGreater(len(cue_samples(-1.0, 0.5)), len(cue_samples(-0.5, 0.5)))

    def test_no_clipping_and_soft_edges(self):
        for r in (-1.0, -2 / 3, -1 / 3, 0.0, 1 / 3, 2 / 3, 1.0):
            samples = cue_samples(r, 1.0)
            self.assertLessEqual(max(abs(x) for x in samples), 0.85)
            self.assertLess(abs(samples[-1]), 0.01)  # termina en silencio

    def test_highest_pitch_is_moderate(self):
        from mixingchat.sounds import position_freq
        self.assertLess(position_freq(1.0), 900)

    def test_volume_scales(self):
        quiet = max(abs(s) for s in cue_samples(0.0, 0.1))
        loud = max(abs(s) for s in cue_samples(0.0, 0.9))
        self.assertLess(quiet, loud)


if __name__ == "__main__":
    unittest.main()
