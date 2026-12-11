import io
import unittest
import wave

from mixingchat.sounds import CENTER_HZ, cue_samples, to_wav_bytes


def _dominant_freq(samples, rate=44100):
    # Cuenta cruces por cero ascendentes en la primera mitad (antes del 2º pitido).
    half = samples[: len(samples) // 3]
    crossings = sum(1 for a, b in zip(half, half[1:]) if a < 0 <= b)
    return crossings * rate / len(half)


class SoundTests(unittest.TestCase):
    def test_wav_is_valid(self):
        data = to_wav_bytes(cue_samples(0.0, 0.5))
        with wave.open(io.BytesIO(data)) as w:
            self.assertEqual(w.getframerate(), 44100)
            self.assertGreater(w.getnframes(), 1000)

    def test_pitch_follows_position(self):
        chat = _dominant_freq(cue_samples(-0.5, 0.5))
        center = _dominant_freq(cue_samples(0.0, 0.5))
        game = _dominant_freq(cue_samples(0.5, 0.5))
        self.assertLess(chat, center)
        self.assertLess(center, game)
        self.assertAlmostEqual(center, CENTER_HZ, delta=40)

    def test_extremes_are_double_beep(self):
        self.assertGreater(len(cue_samples(1.0, 0.5)), len(cue_samples(0.5, 0.5)))
        self.assertGreater(len(cue_samples(-1.0, 0.5)), len(cue_samples(-0.5, 0.5)))

    def test_volume_scales(self):
        quiet = max(abs(s) for s in cue_samples(0.0, 0.1))
        loud = max(abs(s) for s in cue_samples(0.0, 0.9))
        self.assertLess(quiet, loud)


if __name__ == "__main__":
    unittest.main()
