# SPDX-License-Identifier: MIT
"""Windows file access diagnostics. Restart Manager is used only for querying."""
import ctypes
from ctypes import wintypes as w
import time
from pathlib import Path

class Process(ctypes.Structure):
    _fields_ = [("pid", w.DWORD), ("start", w.FILETIME)]

class ProcessInfo(ctypes.Structure):
    _fields_ = [("process", Process), ("name", w.WCHAR * 256), ("service", w.WCHAR * 64),
                ("type", w.DWORD), ("status", w.DWORD), ("session", w.DWORD), ("restartable", w.BOOL)]

def holders(path):
    rm = ctypes.WinDLL("rstrtmgr")
    session = w.DWORD()
    key = ctypes.create_unicode_buffer(33)
    if rm.RmStartSession(ctypes.byref(session), 0, key):
        return []
    try:
        files = (w.LPCWSTR * 1)(str(path))
        if rm.RmRegisterResources(session, 1, files, 0, None, 0, None):
            return []
        needed, count, reason = w.UINT(), w.UINT(), w.DWORD()
        result = rm.RmGetList(session, ctypes.byref(needed), ctypes.byref(count), None, ctypes.byref(reason))
        if result != 234 or not 0 < needed.value <= 256:
            return []
        entries = (ProcessInfo * needed.value)()
        count.value = needed.value
        if rm.RmGetList(session, ctypes.byref(needed), ctypes.byref(count), entries, ctypes.byref(reason)):
            return []
        return [f"{p.name or p.service or 'Процесс'} (PID {p.process.pid})" for p in entries[:count.value]]
    finally:
        rm.RmEndSession(session)

def checked(action, path, stage):
    for delay in (0.15, 0.4, None):
        try:
            return action()
        except OSError as exc:
            code = exc.winerror
            if code is None:
                raise
            if code in (32, 33) and delay is not None:
                time.sleep(delay)
                continue
            hint = {2:"Файл отсутствует. Проверьте путь и один раз запустите Vivo.",
                    3:"Папка отсутствует. Проверьте выбранную установку.",
                    5:"Windows отказала в доступе. Проверьте права на папку.",
                    32:"Другой дескриптор запрещает совместный доступ. Закройте указанное приложение и повторите.",
                    33:"Часть файла заблокирована. Дождитесь окончания операции и повторите."}.get(code, str(exc))
            if code in (32, 33):
                try:
                    owners = holders(path)
                except OSError:
                    owners = []
                hint += " Владельцы: " + (", ".join(owners) if owners else "Windows не определила")
            raise OSError(exc.errno, f"{stage}. {hint}", str(Path(path).absolute()), code) from exc

def probe(path):
    if path.is_symlink() or path.is_junction():
        raise ValueError(f"Вместо обычного файла найдена ссылка: {path}")
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    open_file = kernel.CreateFileW
    open_file.argtypes = [w.LPCWSTR,w.DWORD,w.DWORD,w.LPVOID,w.DWORD,w.DWORD,w.HANDLE]
    open_file.restype = w.HANDLE
    close = kernel.CloseHandle
    close.argtypes = [w.HANDLE]
    close.restype = w.BOOL
    def exclusive():
        handle = open_file(str(path), 0xC0000000, 0, None, 3, 0x80, None)
        if handle == ctypes.c_void_p(-1).value:
            raise ctypes.WinError(ctypes.get_last_error())
        if not close(handle):
            raise ctypes.WinError(ctypes.get_last_error())
    checked(exclusive, path, "Проверка чтения и записи")

def describe_error(exc):
    if isinstance(exc, OSError) and exc.filename and exc.winerror is not None:
        return f"[WinError {exc.winerror}] {exc.strerror}\n{exc.filename}"
    return str(exc)
