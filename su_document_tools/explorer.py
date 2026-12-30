"""Per-user classic Explorer verb and local activation for the Qt desktop."""
import ctypes
import hashlib
from pathlib import Path
import sys

KEY = r"Software\Classes\*\shell\SU.DocumentTools.Convert"
LABEL = "SU Document Tools로 변환"
ENTRY = Path(__file__).with_name("explorer_entry.py").resolve()


def command(pythonw):
    native = ENTRY.parents[1] / "build" / "desktop" / "SU-Docs.exe"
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


def activation(path, *, companion=False):
    """Send to the running instance or become the listener. Windows named pipes only."""
    from PySide6.QtCore import QLockFile, QDir, QThread
    from PySide6.QtNetwork import QLocalServer, QLocalSocket
    name = "SU.DocumentTools." + hashlib.sha256(str(Path.home()).encode()).hexdigest()[:24]
    if companion:
        name += ".OCR." + hashlib.sha256(str(ENTRY).encode()).hexdigest()[:16]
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
    payload = (path+"\n").encode("utf-8")
    if len(payload)>131072:
        raise OSError("파일 수를 줄여서 다시 실행하세요.")
    # Windows named pipes can finish only after Qt dispatches the write event.
    from PySide6.QtCore import QEventLoop, QTimer
    loop = QEventLoop()
    timeout = QTimer()
    timeout.setSingleShot(True)
    timeout.timeout.connect(loop.quit)
    client.errorOccurred.connect(loop.quit)
    client.disconnected.connect(loop.quit)
    client.bytesWritten.connect(lambda _: loop.quit() if not client.bytesToWrite() else None)
    if client.write(payload) != len(payload):
        raise OSError("선택한 파일을 전달하지 못했습니다.")
    if client.bytesToWrite():
        timeout.start(2000)
        loop.exec(QEventLoop.ExcludeUserInputEvents)
        timeout.stop()
    if client.bytesToWrite() or client.error() != QLocalSocket.UnknownSocketError:
        raise OSError("선택한 파일을 전달하지 못했습니다.")
    client.disconnectFromServer()
    return None


def listen(server, window, *, companion=False):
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
        if companion:
            if pending:
                task, paths, output = pending.pop(0)
                window.output_rule = output
                window.handle_filee(task,paths)
            if pending:
                delay.start(0)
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
        if companion:
            import json
            try:
                task, paths, output = json.loads(path)
                if (not isinstance(task,str) or not isinstance(paths,list)
                    or not all(isinstance(p,str) and Path(p).is_absolute() for p in paths)
                    or not isinstance(output,list) or len(output)!=2
                    or not all(isinstance(s,str) for s in output)):
                    return
            except (TypeError, ValueError, RecursionError):
                return
            pending.append((task,paths,output))
            delay.start(0)
            return
        if path and path not in pending:
            pending.append(path)
        delay.start(320 if path else 0)

    def receive(sock):
        if sock.canReadLine():
            data = bytes(sock.readLine()).decode("utf-8", errors="replace").rstrip("\n")
            if companion or not data or (Path(data).is_absolute() and not data.startswith("\\\\")):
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
