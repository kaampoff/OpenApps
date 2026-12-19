from PySide6.QtCore import QObject, Signal
from PySide6.QtNetwork import QLocalServer, QLocalSocket

SERVER_NAME = "OpenAppsSingleInstanceServer"


class SingleInstance(QObject):
    show_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._server = None

    def notify_existing(self) -> bool:
        socket = QLocalSocket()
        socket.connectToServer(SERVER_NAME)
        if socket.waitForConnected(300):
            socket.write(b"show")
            socket.flush()
            socket.waitForBytesWritten(300)
            socket.disconnectFromServer()
            return True
        return False

    def listen(self) -> bool:
        QLocalServer.removeServer(SERVER_NAME)
        self._server = QLocalServer(self)
        self._server.newConnection.connect(self._on_new_connection)
        return self._server.listen(SERVER_NAME)

    def _on_new_connection(self):
        socket = self._server.nextPendingConnection()
        if not socket:
            return
        socket.readyRead.connect(lambda: self._handle_socket(socket))
        socket.disconnected.connect(socket.deleteLater)

    def _handle_socket(self, socket):
        data = bytes(socket.readAll())
        if b"show" in data:
            self.show_requested.emit()