"""Una sola instancia de MixingChat.

La primera instancia escucha en un puerto local (sólo 127.0.0.1). Si se
abre la app otra vez, la nueva instancia le avisa a la que ya corre para
que muestre su ventana, y se cierra sola.
"""

from __future__ import annotations

import socket
import threading
from typing import Callable

PORT = 47653
HELLO = b"MIXINGCHAT_SHOW\n"
ACK = b"MIXINGCHAT_OK\n"


def notify_running_instance(timeout: float = 0.6) -> bool:
    """True si ya hay una instancia corriendo (y se le pidió mostrarse)."""
    try:
        with socket.create_connection(("127.0.0.1", PORT), timeout=timeout) as s:
            s.sendall(HELLO)
            s.settimeout(timeout)
            return s.recv(64).startswith(ACK)
    except OSError:
        return False


class InstanceServer:
    """Escucha pedidos de 'mostrar ventana' de instancias nuevas."""

    def __init__(self, on_show: Callable[[], None]):
        self.on_show = on_show
        self._sock: socket.socket | None = None

    def start(self) -> bool:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):  # Windows: nadie más puede usar el puerto
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            sock.bind(("127.0.0.1", PORT))
            sock.listen(4)
        except OSError:
            return False
        self._sock = sock
        threading.Thread(target=self._serve, daemon=True).start()
        return True

    def _serve(self):
        while self._sock is not None:
            try:
                conn, _ = self._sock.accept()
            except OSError:
                return
            with conn:
                try:
                    conn.settimeout(1.0)
                    if conn.recv(64).startswith(HELLO):
                        conn.sendall(ACK)
                        self.on_show()
                except OSError:
                    pass

    def stop(self):
        sock, self._sock = self._sock, None
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass
