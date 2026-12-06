# SPDX-License-Identifier: MIT
"""Windows installer, local backups and recoverable file replacement."""
import argparse
import struct
from datetime import datetime, timezone
import json
import msvcrt
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import uuid

from asar import MAIN, CONTROL, Asar, build, sha
from profiles import CATALOG, V721, find_profile
from localization import VERSION
from winfiles import checked, probe, describe_error
from recovery import recover_control

LOCALES = {
    "ru": ("ru_RU", "1049", "vru"),
    "en": ("en_US", "1033", "vus"),
    "zh": ("zh_CN", "2052", "vzh_rCN"),
}

def settings(data, mode, kind):
    tag, number, region = LOCALES[mode]
    text = data.decode("utf-8-sig")
    if kind == "json":
        config = json.loads(text)
        if not isinstance(config, dict):
            raise ValueError("config.json должен содержать объект")
        config.update(currentLanguage=tag, vLang=region, isRtl=False)
        text = json.dumps(config, ensure_ascii=False, indent=2) + "\n"
    else:
        section = re.compile(r"(?mi)^\[PCSuite\][^\S\r\n]*\r?\n([^\[]*)")
        matches = list(section.finditer(text))
        if len(matches) != 1:
            raise ValueError("В config.ini нужна одна секция [PCSuite]")
        start, end = matches[0].span(1)
        body = text[start:end]
        nl = "\r\n" if "\r\n" in text else "\n"
        for key, value in (("LanguageTag", tag), ("LanguageID", number)):
            body, count = re.subn(rf"(?mi)^{key}=[^\r\n]*", f"{key}={value}", body)
            if count > 1:
                raise ValueError("Повтор параметра " + key)
            if count == 0:
                body = f"{key}={value}{nl}" + body
        text = text[:start] + body + text[end:]
    bom = data.startswith(b"\xef\xbb\xbf")
    return text.encode("utf-8-sig" if bom else "utf-8")

def processes(root):
    import csv
    import ctypes
    from ctypes import wintypes as w
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
    kernel.OpenProcess.restype = w.HANDLE
    kernel.QueryFullProcessImageNameW.argtypes = [w.HANDLE, w.DWORD, w.LPWSTR, ctypes.POINTER(w.DWORD)]
    kernel.CloseHandle.argtypes = [w.HANDLE]
    command = Path(os.environ["SystemRoot"]) / "System32/tasklist.exe"
    output = subprocess.run([command, "/FO", "CSV", "/NH"], capture_output=True, check=True,
                            creationflags=subprocess.CREATE_NO_WINDOW).stdout
    names = {"pcsuite.exe", "pcsuite_.exe", "vivocontrol.exe", "vivoscreen.exe", "vivoscreenlauncher.exe", "pcmode.exe"}
    found = {}
    for row in csv.reader(output.decode("mbcs", errors="replace").splitlines()):
        if len(row) < 2 or row[0].lower() not in names:
            continue
        pid = int(row[1])
        handle = kernel.OpenProcess(0x1000, False, pid)
        if handle:
            try:
                size = w.DWORD(32768)
                buf = ctypes.create_unicode_buffer(size.value)
                if kernel.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)) and root:
                    if not Path(buf.value).is_relative_to(root):
                        continue
            finally:
                kernel.CloseHandle(handle)
        found[pid] = row[0]
    return found

def no_processes(root=None):
    running = processes(root)
    if running:
        raise RuntimeError("Закройте Vivo через меню трея и окно трансляции. Работают: "
                           + ", ".join(f"{name} (PID {pid})" for pid,name in running.items()))

def request_close(root):
    """Ask the selected installation's top-level windows to close normally."""
    import ctypes
    from ctypes import wintypes as w
    pids = processes(root)
    user = ctypes.WinDLL("user32", use_last_error=True)
    callback_type = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    user.GetWindowThreadProcessId.argtypes = [w.HWND, ctypes.POINTER(w.DWORD)]
    user.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
    @callback_type
    def close_window(hwnd, _):
        pid = w.DWORD()
        user.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value in pids and user.IsWindowVisible(hwnd):
            user.PostMessageW(hwnd, 0x10, 0, 0)
        return True
    user.IsWindowVisible.argtypes = [w.HWND]
    user.EnumWindows.argtypes = [callback_type, w.LPARAM]
    user.EnumWindows(close_window, 0)


def require_space(folder, required):
    free = shutil.disk_usage(folder).free
    if free < required:
        raise OSError(f"Недостаточно места: нужно {required / 1024**3:.2f} ГБ, доступно {free / 1024**3:.2f} ГБ")


def write_new(path, data):
    with path.open("xb") as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())

def copy_new(source, target):
    with source.open("rb") as src, target.open("xb") as out:
        shutil.copyfileobj(src, out, length=1024**2)
        out.flush()
        os.fsync(out.fileno())

def snapshot(source, target, expected):
    if target.exists():
        if sha(target) != expected:
            raise ValueError(f"Повреждена резервная копия: {target.name}")
        return target
    temp = target.with_name(uuid.uuid4().hex + ".tmp")
    try:
        copy_new(source, temp)
        if sha(temp) != expected:
            raise ValueError(f"SHA‑256 резервной копии не совпадает: {target.name}")
        os.replace(temp, target)
    finally:
        temp.unlink(missing_ok=True)
    return target

class Transaction:
    def __init__(self, state, paths, version=None, root=None):
        self.journal = state / "pending.json"
        self.paths = paths
        self.version = version
        self.root = root

    @staticmethod
    def sidecar(path, stamp, kind):
        return path.with_name(f".vivo-ru-{stamp}-{path.name}-{kind}.tmp")

    def recover(self):
        if not self.journal.exists():
            return False
        record = json.loads(self.journal.read_bytes())
        if self.version and record.get("version", "7.0.6") != self.version:
            raise ValueError("После прерывания изменилась версия Vivo. Автоматический откат остановлен.")
        stamp = record["id"]
        if not re.fullmatch(r"[a-f0-9]{32}", stamp):
            raise ValueError("Повреждён журнал транзакции")
        entries = record["entries"]
        for key, (before, after) in entries.items():
            path = self.paths[key]
            probe(path)
            current = sha(path)
            if current not in (before, after):
                raise ValueError("Файл изменился после прерванной операции: " + path.name)
            if current != before and sha(self.sidecar(path, stamp, "before")) != before:
                raise ValueError("Повреждена копия для отката: " + path.name)
        for key, (before, _) in reversed(list(entries.items())):
            path = self.paths[key]
            if sha(path) != before:
                checked(lambda: os.replace(self.sidecar(path, stamp, "before"), path), path, "Восстановление файла")
        self.finish(stamp, entries)
        return True

    def finish(self, stamp, entries):
        self.journal.unlink()
        for key in entries:
            for kind in ("before", "after"):
                self.sidecar(self.paths[key], stamp, kind).unlink(missing_ok=True)

    def apply(self, changes, log, progress=None):
        stamp = uuid.uuid4().hex
        entries = {}
        temporary = []
        journal_temp = self.journal.with_suffix(".tmp")
        completed = 0
        total = 2 * len(changes)

        def advance(label):
            nonlocal completed
            completed += 1
            if progress is not None:
                progress(completed, total, label)

        try:
            for key, (prepare, expected) in changes.items():
                path = self.paths[key]
                before = self.sidecar(path, stamp, "before")
                after = self.sidecar(path, stamp, "after")
                temporary.extend((before, after))
                copy_new(path, before)
                if sha(before) != expected:
                    raise ValueError("Файл изменился во время подготовки: " + path.name)
                prepare(after)
                entries[key] = (expected, sha(after))
                advance("Подготовка файлов")
            log("Проверяю блокировки перед заменой файлов")
            no_processes(self.root)
            for key, (expected, _) in entries.items():
                probe(self.paths[key])
                if sha(self.paths[key]) != expected:
                    raise ValueError("Файл изменился перед заменой: " + self.paths[key].name)
            journal_temp.unlink(missing_ok=True)
            write_new(journal_temp, json.dumps({"id": stamp, "version": self.version, "entries": entries}).encode())
            os.replace(journal_temp, self.journal)
            try:
                for key, (expected, after) in entries.items():
                    path = self.paths[key]
                    if after != expected:
                        no_processes(self.root)
                        probe(path)
                        if sha(path) != expected:
                            raise ValueError(f"Файл изменился перед записью: {path.name}")
                        checked(lambda: os.replace(self.sidecar(path, stamp, "after"), path), path, "Замена файла")
                        log(f"Файл заменён: {key}")
                        if sha(path) != after:
                            raise ValueError("Проверка после записи не пройдена: " + path.name)
                    advance("Применение изменений")
            except Exception:
                log("Операция прервана. Восстанавливаю предыдущие файлы")
                self.recover()
                raise
            self.finish(stamp, entries)
        finally:
            if not self.journal.exists():
                for path in temporary:
                    path.unlink(missing_ok=True)
                journal_temp.unlink(missing_ok=True)

def identify(root):
    config = json.loads((root / "resources/build-config.json").read_bytes())
    if config.get("IS_EXPORT") is not False:
        raise ValueError("Этот установщик поддерживает китайские сборки Vivo Office Kit.")
    result = []
    for part, expected in ((MAIN, "pcsuite"), (CONTROL, "vcontrol")):
        path = root / part
        try:
            def read_package():
                with path.open("rb") as stream:
                    return json.loads(Asar(stream).read("package.json"))
            package = checked(read_package, path, "Определение версии")
        except (ValueError, KeyError, struct.error) as exc:
            raise ValueError(f"Повреждён заголовок или манифест {path}") from exc
        if not isinstance(package, dict) or package.get("name") != expected:
            raise ValueError(f"Неожиданный компонент в {path}")
        version = package.get("version")
        if not isinstance(version, str):
            raise ValueError(f"Не удалось определить версию компонента в {path}")
        result.append(version)
    return tuple(result)


def archive_hashes(root):
    return {key: checked(lambda: sha(root / part), root / part, "Проверка SHA-256")
            for key, part in (("main", MAIN), ("control", CONTROL))}


def require_adapter(root, version, control):
    adapter = find_profile(version, control)
    if adapter is None:
        hashes = archive_hashes(root)
        raise ValueError(f"Обнаружены Office Kit {version}, VivoControl {control}. "
                         f"Для этой пары нужен проверенный профиль {CATALOG}.\n"
                         f"main SHA-256 {hashes['main']}\ncontrol SHA-256 {hashes['control']}\n"
                         "Скопируйте диагностику для разработчика.")
    return adapter


def verify_archives(root, adapter):
    hashes = archive_hashes(root)
    for key, part in (("main", MAIN), ("control", CONTROL)):
        digest = hashes[key]
        if not adapter.language(part, digest):
            raise ValueError(f"Office Kit {adapter.version}, архив {root / part}: неизвестная SHA-256 {digest}. "
                             "Скопируйте диагностику для разработчика.")
    return hashes


def diagnose(root):
    adapter = require_adapter(root, *identify(root))
    return adapter, verify_archives(root, adapter)


def describe(adapter, hashes):
    names = {"zh":"китайский", "en":"английский", "ru":"русский", "ru-old":"предыдущий русский"}
    return (f"Office Kit {adapter.version} (CN), VivoControl {adapter.control_version}. Архивы: "
            + ", ".join(f"{key} — {names[adapter.language(part, hashes[key])]}" for key, part in (("main", MAIN),("control", CONTROL))))


def verified_copy(current, saved, legacy, expected):
    if expected is None:
        return None
    for path in (saved, current, *legacy):
        if path.is_file() and sha(path) == expected:
            return snapshot(path, saved, expected)
    return None


def operate(root, profile, mode, log=print, progress=None):
    if mode not in LOCALES:
        raise ValueError("Неизвестный язык")
    version, control_version = identify(root)
    adapter = require_adapter(root, version, control_version)
    if mode == "en" and not adapter.english:
        raise ValueError(f"Для Office Kit {version} ещё нет проверенного профиля восстановления английского.")
    paths = {"main": root / MAIN, "control": root / CONTROL,
             "json": profile / "config.json", "ini": profile / "config.ini"}
    state = root / ".vivo-russian-kit"
    if not (state / "pending.json").exists():
        # Reject unknown or damaged builds before creating installer state.
        verify_archives(root, adapter)
    for folder in (state, state / version):
        if folder.is_symlink() or folder.is_junction():
            raise ValueError(f"Каталог копий является ссылкой: {folder}")
    state.mkdir(exist_ok=True)
    with (state / "lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as exc:
            raise RuntimeError("Уже выполняется другая установка") from exc
        no_processes(root)
        tx = Transaction(state, paths, version, root)
        if tx.recover():
            log("Предыдущая незавершённая операция отменена")
        if identify(root) != (version, control_version):
            raise ValueError("Во время диагностики обновился Vivo Office Kit.")
        versions = verify_archives(root, adapter)
        log(describe(adapter, versions))
        for key,path in paths.items():
            probe(path)
            if key in ("ini", "json"):
                versions[key] = sha(path)
        archive_bytes = sum(paths[k].stat().st_size for k in ("main", "control"))
        settings_bytes = sum(paths[k].stat().st_size for k in ("ini", "json"))
        log("Проверяю свободное место")
        # Persistent backups, rollback copies and rebuilt ASARs can coexist.
        require_space(root, 5 * archive_bytes + 4 * settings_bytes)
        require_space(profile, 4 * settings_bytes)
        log("Создаю или проверяю резервные копии архивов")
        originals = {}
        english = {}
        vault = state / version
        vault.mkdir(exist_ok=True)
        for key, relative in (("main", MAIN), ("control", CONTROL)):
            current = paths[key]
            expected = adapter.original[relative]
            saved = vault / f"{key}-original.asar"
            legacy = [current.with_name("app.asar.en-kit.bak"), state / saved.name]
            originals[key] = verified_copy(current, saved, legacy, expected)
            if originals[key] is None and adapter == V721 and relative == CONTROL and versions[key] == adapter.english[relative]:
                temp = vault / (uuid.uuid4().hex + ".tmp")
                try:
                    recover_control(current, temp)
                    originals[key] = snapshot(temp, saved, expected)
                finally:
                    temp.unlink(missing_ok=True)
            if originals[key] is None:
                raise ValueError(f"Для {key} требуется проверенный китайский оригинал {version} (SHA-256 {expected}).")
            saved = vault / f"{key}-english.asar"
            found = verified_copy(current, saved, [state / saved.name], adapter.english.get(relative))
            if found:
                english[key] = found

        manifest = vault / "backups.json"
        records = {p.name: sha(p) for p in (*originals.values(), *english.values())}
        data = {"office":version, "control":control_version, "build":"CN", "kit":VERSION,
                "archives":records, "verified_utc":datetime.now(timezone.utc).isoformat()}
        if manifest.is_file():
            previous = json.loads(manifest.read_bytes())
            data["created_utc"] = previous.get("created_utc", data["verified_utc"])
        else:
            data["created_utc"] = data["verified_utc"]
        temporary = vault / (uuid.uuid4().hex + ".tmp")
        try:
            write_new(temporary, json.dumps(data, indent=2).encode())
            os.replace(temporary, manifest)
        finally:
            temporary.unlink(missing_ok=True)

        def russian(target, component, original):
            if build(original, target, component, adapter) != adapter.russian[component]:
                raise ValueError("Контрольная сумма русского архива не совпадает")
            with target.open("r+b") as file:
                os.fsync(file.fileno())

        changes = {}
        if mode == "ru":
            for key, component in (("main", MAIN), ("control", CONTROL)):
                if versions[key] != adapter.russian[component]:
                    changes[key] = (lambda target, part=component, src=originals[key]:
                                    russian(target, part, src), versions[key])
        if mode in ("en", "zh"):
            selected = english if mode == "en" else originals
            if len(selected) != 2:
                raise ValueError("Не найдена полная резервная копия английской версии")
            for key, source in selected.items():
                if versions[key] != sha(source):
                    changes[key] = (lambda target, src=source: copy_new(src, target), versions[key])
        for kind in ("json", "ini"):
            data = paths[kind].read_bytes()
            updated = settings(data, mode, kind)
            if updated != data:
                changes[kind] = (lambda target, value=updated: write_new(target, value), versions[kind])
        if changes:
            log("Подготавливаю файлы для смены языка")
            tx.apply(changes, log, progress)
        log("Готово. Можно открыть Vivo Office Kit.")

def main():
    parser = argparse.ArgumentParser(description="Смена языка поддерживаемых китайских сборок Vivo Office Kit")
    parser.add_argument("language", choices=LOCALES)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    try:
        operate(args.folder.resolve(), Path(os.environ["APPDATA"]) / "pcsuite", args.language)
    except Exception as exc:
        print(f"Операция остановлена: {describe_error(exc)}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())

