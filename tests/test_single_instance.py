import threading
import unittest

from mixingchat import single_instance as si


class SingleInstanceTests(unittest.TestCase):
    def setUp(self):
        self._port = si.PORT
        si.PORT = 47999  # puerto de prueba

    def tearDown(self):
        si.PORT = self._port

    def test_second_instance_shows_first(self):
        shown = threading.Event()
        server = si.InstanceServer(shown.set)
        self.assertTrue(server.start())
        try:
            self.assertTrue(si.notify_running_instance())
            self.assertTrue(shown.wait(2))
            # Una segunda instancia no puede tomar el mismo puerto.
            self.assertFalse(si.InstanceServer(lambda: None).start())
        finally:
            server.stop()

    def test_no_instance_running(self):
        self.assertFalse(si.notify_running_instance(timeout=0.2))


if __name__ == "__main__":
    unittest.main()
