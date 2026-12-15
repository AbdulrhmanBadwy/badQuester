"""QLocalServer single-instance guard with Win32 foreground handoff and installer AppMutex."""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal
from PySide6.QtNetwork import QLocalServer, QLocalSocket

from src.ui_qt.platform.windows import (
    allow_set_foreground_window,
    create_app_mutex,
    release_app_mutex,
)
from src.ui_shared.app_identity import APP_MUTEX_NAME, SINGLE_INSTANCE_KEY


class SingleInstanceGuard(QObject):
    """Coordinates single-instance startup and focus handoff via QLocalServer/QLocalSocket."""

    activated = Signal()

    ACTIVATE_PAYLOAD: bytes = b"activate\n"
    ACK_PAYLOAD: bytes = b"ok\n"

    def __init__(
        self,
        key: str = SINGLE_INSTANCE_KEY,
        *,
        mutex_name: str | None = APP_MUTEX_NAME,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._key = str(key)
        self._mutex_name = mutex_name
        self._server: QLocalServer | None = None
        self._owns_mutex: bool = False

    @property
    def key(self) -> str:
        return self._key

    @property
    def is_listening(self) -> bool:
        return self._server is not None and self._server.isListening()

    def forward_to_primary(self, timeout_ms: int = 300) -> bool:
        """Attempt to signal an existing primary instance to raise itself to the foreground.

        Returns True when a live primary instance accepted the activation message.
        """
        sock = QLocalSocket(self)
        sock.connectToServer(self._key)
        if not sock.waitForConnected(max(50, int(timeout_ms))):
            sock.abort()
            sock.deleteLater()
            return False

        allow_set_foreground_window()
        sock.write(self.ACTIVATE_PAYLOAD)
        sock.flush()
        sock.waitForBytesWritten(max(50, int(timeout_ms)))
        # Wait briefly for the primary instance's ack when running across separate processes
        sock.waitForReadyRead(min(150, max(50, int(timeout_ms))))
        sock.disconnectFromServer()
        sock.deleteLater()
        return True

    def listen(self) -> bool:
        """Start listening as the primary instance, clearing any stale crashed socket."""
        if self.is_listening:
            return True

        if self._mutex_name:
            handle = create_app_mutex(self._mutex_name)
            self._owns_mutex = handle is not None

        QLocalServer.removeServer(self._key)
        server = QLocalServer(self)
        server.newConnection.connect(self._on_new_connection)
        if not server.listen(self._key):
            server.deleteLater()
            return False

        self._server = server
        return True

    def _on_new_connection(self) -> None:
        if self._server is None:
            return
        while self._server.hasPendingConnections():
            sock = self._server.nextPendingConnection()
            if sock is None:
                continue
            emitted = {"done": False}

            def _consume(s: QLocalSocket = sock, flag: dict[str, bool] = emitted) -> None:
                if flag["done"]:
                    return
                data = bytes(s.readAll())
                if b"activate" in data:
                    flag["done"] = True
                    s.write(self.ACK_PAYLOAD)
                    s.flush()
                    self.activated.emit()
                    s.disconnectFromServer()

            def _on_disconnected(s: QLocalSocket = sock, flag: dict[str, bool] = emitted) -> None:
                if not flag["done"] and s.bytesAvailable() > 0:
                    _consume(s, flag)
                s.deleteLater()

            sock.readyRead.connect(_consume)
            sock.disconnected.connect(_on_disconnected)
            if sock.bytesAvailable() > 0:
                _consume()

    def close(self) -> None:
        """Stop the local server, remove its socket entry, and release our AppMutex if owned."""
        if self._server is not None:
            try:
                self._server.close()
            except Exception:
                pass
            try:
                self._server.deleteLater()
            except Exception:
                pass
            self._server = None
            QLocalServer.removeServer(self._key)

        if self._owns_mutex:
            release_app_mutex()
            self._owns_mutex = False
