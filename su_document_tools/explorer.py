"""Per-user classic Explorer verb and local activation for the Qt desktop."""
import ctypes
import hashlib
from pathlib import Path
import sys

KEY = r"Software\Classes\*\shell\SU.DocumentTools.Convert"
LABEL = "SU Document Tools로 변환"
ENTRY = Path(__file__).with_name("explorer_entry.py").resolve()


def command(pythonw):
    native = ENTRY.parents[1] / "Filee" / "Filee.exe"
    if native.is_file() and "--filee-task" in sys.argv[1:2]:
        return f'"{native}" --convert "%1"'
    return f'"{pythonw}" -I "{ENTRY}" --convert "%1"'


def enabled():
    if sys.platform != "win32":
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY + r"\command") as key:
            return winreg.QueryValueEx(key, "")[0] == command(Path(sys.executable).with_name("pythonw.exe"))
    except FileNotFoundError:
        return False


def configure(enable):
    import winreg
    root = winreg.HKEY_CURRENT_USER
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    if enable:
        if not pythonw.is_file() or not ENTRY.is_file():
            raise FileNotFoundError("pythonw.exe 또는 탐색기 실행 파일을 찾지 못했습니다.")
        with winreg.CreateKey(root, KEY) as key:
            for name, value in (("MUIVerb", LABEL), ("MultiSelectModel", "Player"),
                                ("Icon", f'"{pythonw}",0')):
                winreg.SetValueEx(key, name, 0, winreg.REG_SZ, value)
            with winreg.CreateKey(key, "command") as action:
                winreg.SetValueEx(action, "", 0, winreg.REG_SZ, command(pythonw))
    elif enabled():
        winreg.DeleteKey(root, KEY + r"\command")
        winreg.DeleteKey(root, KEY)
    ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)


def activation(path):
    """Send to the running instance or become the listener. Windows named pipes only."""
    from PySide6.QtCore import QLockFile, QDir, QThread
    from PySide6.QtNetwork import QLocalServer, QLocalSocket
    name = "SU.DocumentTools." + hashlib.sha256(str(Path.home()).encode()).hexdigest()[:24]
    server = QLocalServer()
    server.setSocketOptions(QLocalServer.UserAccessOption)
    # Windows permits several listeners on a pipe. Elect a single desktop first.
    lock = QLockFile(QDir.tempPath() + "/" + name + ".lock")
    lock.setStaleLockTime(0)
    if lock.tryLock(0):
        if not server.listen(name):
            raise OSError(server.errorString())
        server.lock = lock
        return server
    client = QLocalSocket()
    for _ in range(20):
        client.connectToServer(name)
        if client.waitForConnected(100):
            break
        client.abort()
        QThread.msleep(40)
    else:
        raise OSError("기존 SU Document Tools에 연결할 수 없습니다.")
    client.write((path+"\n").encode("utf-8"))
    if client.bytesToWrite() and not client.waitForBytesWritten(2000):
        raise OSError("선택한 파일을 전달하지 못했습니다.")
    client.disconnectFromServer()
    return None


def listen(server, window):
    from PySide6.QtCore import QTimer
    from PySide6.QtGui import QCursor
    from PySide6.QtWidgets import QApplication
    pending = []
    delay = QTimer(window)
    delay.setSingleShot(True)

    def display():
        if QApplication.activeModalWidget():
            delay.start(300)
            return
        paths = pending.copy()
        pending.clear()
        window.desktop.ring.hide()
        if not paths:
            window.desktop.restore()
            return
        window.replace_files(paths)
        if window.sources:
            window.desktop.ring.popup(QCursor.pos())
        else:
            window.desktop.restore()

    def submit(path):
        if path and path not in pending:
            pending.append(path)
        delay.start(320 if path else 0)

    def receive(sock):
        if sock.canReadLine():
            data = bytes(sock.readLine()).decode("utf-8", errors="replace").rstrip("\n")
            if not data or (Path(data).is_absolute() and not data.startswith("\\\\")):
                submit(data)
            sock.disconnectFromServer()

    def accept():
        while server.hasPendingConnections():
            sock = server.nextPendingConnection()
            sock.setReadBufferSize(131072)
            sock.readyRead.connect(lambda s=sock: receive(s))
            sock.disconnected.connect(sock.deleteLater)
            receive(sock)

    delay.timeout.connect(display)
    server.newConnection.connect(accept)
    accept()
    return submit
