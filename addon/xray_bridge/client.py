"""Клиент протокола XRB (doc/protocol.md): TCP-команды + кадр в разделяемой памяти.

Без bpy: модуль проверяется вне Blender (tools/test_client.py против tools/fake_host.py).
"""
import json
import mmap
import os
import socket
import struct
import sys
import threading
import time

HEADER = struct.Struct("<5I2I2I2I1I2f2I")   # xrb_frame_header, 64 байта
FRAME_MAGIC = 0x46425258
FORMAT_RGBA32F = 1
assert HEADER.size == 64


class XrbError(RuntimeError):
    """fmt — английская строка-msgid (переводится в интерфейсе, см. i18n.py), args — подстановки."""

    def __init__(self, fmt, *args):
        self.fmt, self.fargs = str(fmt), args
        super().__init__(self.fmt % args if args else self.fmt)


def _open_mapping(name, size):
    """Открыть именованное отображение хоста. Windows: Local\\имя; иначе файл в /dev/shm (fake_host)."""
    if sys.platform == "win32":
        return mmap.mmap(-1, size, tagname=name)
    path = os.path.join("/dev/shm", name.replace("Local\\", ""))
    f = open(path, "r+b")
    try:
        return mmap.mmap(f.fileno(), size)
    finally:
        f.close()


class FrameMapping:
    """Чтение кадра из разделяемой памяти по имени из ответа `frame`."""

    def __init__(self):
        self.name = None
        self.mm = None
        self.capacity = 0

    def close(self):
        if self.mm is not None:
            try:
                self.mm.close()
            except BufferError:
                pass        # на буфер ещё ссылается memoryview — закроется сборщиком
        self.mm = None
        self.name = None

    def _ensure(self, name):
        if name == self.name and self.mm is not None:
            return
        self.close()
        probe = _open_mapping(name, HEADER.size)
        try:
            hdr = HEADER.unpack_from(probe, 0)
        finally:
            probe.close()
        if hdr[0] != FRAME_MAGIC:
            raise XrbError("shared memory: bad magic")
        header_size, capacity = hdr[2], hdr[3]
        self.mm = _open_mapping(name, header_size + 2 * capacity)
        self.name = name
        self.capacity = capacity

    def view(self, name, buf):
        """memoryview на float32 RGBA кадра `buf` (строки снизу вверх) и его размер."""
        self._ensure(name)
        hdr = HEADER.unpack_from(self.mm, 0)
        header_size, capacity, fmt = hdr[2], hdr[3], hdr[11]
        w, h = hdr[7 + buf], hdr[9 + buf]
        if fmt != FORMAT_RGBA32F:
            raise XrbError("shared memory: unsupported format %d", fmt)
        off = header_size + buf * capacity
        mv = memoryview(self.mm)[off:off + w * h * 16].cast("f")
        return w, h, mv


class XrbClient:
    """Одно соединение с хостом. Запросы с id ждут ответа; потокобезопасно."""

    def __init__(self, port, host="127.0.0.1", timeout=5.0):
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.sock.settimeout(None)
        self._rfile = self.sock.makefile("rb")
        self._lock = threading.Lock()
        self._next_id = 1
        self.frames = FrameMapping()

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass
        self.frames.close()

    def _send(self, msg, data=None):
        if data is not None:
            msg["bytes"] = len(data)
        line = (json.dumps(msg, ensure_ascii=True, separators=(",", ":")) + "\n").encode("ascii")
        self.sock.sendall(line if data is None else line + bytes(data))

    def send(self, cmd, data=None, **fields):
        """Команда без ответа."""
        fields["cmd"] = cmd
        with self._lock:
            self._send(fields, data)

    def request(self, cmd, data=None, timeout=30.0, **fields):
        """Команда с ответом; бросает XrbError при ok=false."""
        with self._lock:
            rid = self._next_id
            self._next_id += 1
            fields["cmd"] = cmd
            fields["id"] = rid
            self._send(fields, data)
            self.sock.settimeout(timeout)
            try:
                while True:
                    line = self._rfile.readline()
                    if not line:
                        raise XrbError("host closed connection")
                    reply = json.loads(line.decode("utf-8", "replace"))
                    if reply.get("id") != rid:
                        continue        # ответ на «потерянный» прошлый запрос
                    if not reply.get("ok", False):
                        raise XrbError(reply.get("error", "error"))
                    return reply
            except socket.timeout:
                raise XrbError("timeout waiting for '%s'", cmd)
            finally:
                self.sock.settimeout(None)

    def pipeline(self, reqs, timeout=300.0):
        """Пачка запросов без ожидания каждого: reqs = [(cmd, data, fields)]. Возвращает список ошибок."""
        errors = []
        with self._lock:
            ids = set()
            for cmd, data, fields in reqs:
                rid = self._next_id
                self._next_id += 1
                f = dict(fields)
                f["cmd"] = cmd
                f["id"] = rid
                self._send(f, data)
                ids.add(rid)
            self.sock.settimeout(timeout)
            try:
                while ids:
                    line = self._rfile.readline()
                    if not line:
                        raise XrbError("host closed connection")
                    reply = json.loads(line.decode("utf-8", "replace"))
                    rid = reply.get("id")
                    if rid in ids:
                        ids.discard(rid)
                        if not reply.get("ok", False):
                            errors.append(reply.get("error", "error"))
            except socket.timeout:
                raise XrbError("timeout: the host did not answer %d of %d requests", len(ids), len(reqs))
            finally:
                self.sock.settimeout(None)
        return errors

    # --- удобные обёртки

    def hello(self):
        return self.request("hello", client="xray_bridge", proto=0)

    def frame(self, w, h, settle=1, gamma=True, linear=True, timeout=30.0):
        """Запросить кадр; вернуть (w, h, memoryview float32, ответ)."""
        r = self.request("frame", w=int(w), h=int(h), settle=int(settle), gamma=1 if gamma else 0,
                         linear=1 if linear else 0, timeout=timeout)
        fw, fh, mv = self.frames.view(r["shm"], int(r["buf"]))
        return fw, fh, mv, r


def connect(port, wait=60.0, process=None):
    """Подключиться к хосту, ожидая его запуска до `wait` секунд (движок грузится долго)."""
    t_end = time.time() + wait
    last = None
    while time.time() < t_end:
        if process is not None and process.poll() is not None:
            raise XrbError("host exited with code %s", process.returncode)
        try:
            return XrbClient(port, timeout=2.0)
        except OSError as e:
            last = e
            time.sleep(0.25)
    raise XrbError("can't connect to host on port %d: %s", port, last)
