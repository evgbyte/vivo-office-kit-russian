# SPDX-License-Identifier: MIT
"""Windows installer, local backups and recoverable file replacement."""
import argparse
import ctypes
from ctypes import wintypes
import json
import msvcrt
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import uuid

from asar import MAIN, CONTROL, ORIGINAL, ENGLISH, build, sha

PREVIOUS_RUSSIAN = "b6a2a898c11b2840ce312afaf035ad3ab91b06753306ce32bdc8dd840c8d14bf"
ALPHA_01_MAIN = "c4027d63144524007604dc1859a771f052dd2f0691102acc3cf96bc96c031ea6"
ALPHA_02 = {MAIN: "6b14787381885b3262e1efdf6d1458cbbd29d7b36800c794c4df25697b996d8c", CONTROL: "8764eed441c5f22a485324fda52ae0dfcb4afe35d6b846e81b5ff3c929f1cb22"}
ALPHA_03 = {
    MAIN: "c7e46f5c53be3005c7de698c2a2a8f430886d347040f3fea962686c4d9b73f05",
    CONTROL: "c200cb60a9a9722e1d92c149ae7725f4cf604a1f514ca215a26597caea558238",
}
ALPHA_04 = {
    MAIN: "ce80980c8c2ee3aa46c563fc1244b004bd324aeb68fc7e958ef9227b5b995172",
    CONTROL: ALPHA_03[CONTROL],
}
RUSSIAN = {
    MAIN: "5373597dee8e43cbcc0f32c68afdb2694252981f8dc91fa9dd01beb360721434",
    CONTROL: ALPHA_04[CONTROL],
}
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

def no_processes():
    system = Path(os.environ["SystemRoot"]) / "System32"
    result = subprocess.run([system / "tasklist.exe", "/FO", "CSV", "/NH"],
                            capture_output=True, check=True, creationflags=subprocess.CREATE_NO_WINDOW)
    if re.search(rb'^"(?:pcsuite_?|vivocontrol|vivoscreen(?:launcher)?)\.exe"', result.stdout, re.I | re.M):
        raise RuntimeError("Закройте Office Kit, VivoControl и окно трансляции. Если телефон запускает программу снова, временно разорвите подключение.")

def require_space(folder, required):
    free = shutil.disk_usage(folder).free
    if free < required:
        raise OSError(f"Недостаточно места: нужно {required / 1024**3:.2f} ГБ, доступно {free / 1024**3:.2f} ГБ")


def probe(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Ожидался обычный файл: {path.name}")
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    open_file = kernel.CreateFileW
    open_file.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                          wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    open_file.restype = wintypes.HANDLE
    close = kernel.CloseHandle
    close.argtypes = [wintypes.HANDLE]
    handle = open_file(str(path), 0x80000000, 0, None, 3, 0x80, None)
    if handle == ctypes.c_void_p(-1).value:
        error = ctypes.get_last_error()
        raise OSError(error, f"Файл занят или недоступен: {path.name}")
    close(handle)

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
    def __init__(self, state, paths):
        self.journal = state / "pending.json"
        self.paths = paths

    @staticmethod
    def sidecar(path, stamp, kind):
        return path.with_name(f".vivo-ru-{stamp}-{path.name}-{kind}.tmp")

    def recover(self):
        if not self.journal.exists():
            return False
        record = json.loads(self.journal.read_bytes())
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
                os.replace(self.sidecar(path, stamp, "before"), path)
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
            no_processes()
            for key, (expected, _) in entries.items():
                probe(self.paths[key])
                if sha(self.paths[key]) != expected:
                    raise ValueError("Файл изменился перед заменой: " + self.paths[key].name)
            journal_temp.unlink(missing_ok=True)
            write_new(journal_temp, json.dumps({"id": stamp, "entries": entries}).encode())
            os.replace(journal_temp, self.journal)
            try:
                for key, (expected, after) in entries.items():
                    path = self.paths[key]
                    if after != expected:
                        no_processes()
                        probe(path)
                        if sha(path) != expected:
                            raise ValueError(f"Файл изменился перед записью: {path.name}")
                        os.replace(self.sidecar(path, stamp, "after"), path)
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

def operate(root, profile, mode, log=print, progress=None):
    version = json.loads((root / "resources/build-config.json").read_bytes())
    if version.get("IS_EXPORT") is not False:
        raise ValueError("Поддерживается китайская сборка Office Kit")
    paths = {"main": root / MAIN, "control": root / CONTROL,
             "json": profile / "config.json", "ini": profile / "config.ini"}
    state = root / ".vivo-russian-kit"
    state.mkdir(exist_ok=True)
    with (state / "lock").open("a+b") as lock:
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as exc:
            raise RuntimeError("Уже выполняется другая установка") from exc
        no_processes()
        tx = Transaction(state, paths)
        if tx.recover():
            log("Предыдущая незавершённая операция отменена")
        for path in paths.values():
            probe(path)
        versions = {key: sha(path) for key, path in paths.items()}
        for key, relative in (("main", MAIN), ("control", CONTROL)):
            allowed = {ORIGINAL[relative], ENGLISH[relative], RUSSIAN[relative], ALPHA_02[relative], ALPHA_03[relative], ALPHA_04[relative]}
            if relative == MAIN:
                allowed.update((PREVIOUS_RUSSIAN, ALPHA_01_MAIN))
            if versions[key] not in allowed:
                raise ValueError(f"Неподдерживаемый архив {key}. Нужна проверенная версия 7.0.6")
        archive_bytes = sum(paths[k].stat().st_size for k in ("main", "control"))
        settings_bytes = sum(paths[k].stat().st_size for k in ("ini", "json"))
        log("Проверяю свободное место")
        # Persistent backups, rollback copies and rebuilt ASARs can coexist.
        require_space(root, 5 * archive_bytes + 4 * settings_bytes)
        require_space(profile, 4 * settings_bytes)
        log("Создаю или проверяю резервные копии архивов")
        originals = {}
        english = {}
        for key, relative in (("main", MAIN), ("control", CONTROL)):
            current = paths[key]
            original = current if versions[key] == ORIGINAL[relative] else current.with_name("app.asar.en-kit.bak")
            saved = state / f"{key}-original.asar"
            originals[key] = snapshot(original, saved, ORIGINAL[relative])
            saved = state / f"{key}-english.asar"
            if versions[key] == ENGLISH[relative] or saved.exists():
                english[key] = snapshot(current, saved, ENGLISH[relative])

        def russian(target, component, original):
            if build(original, target, component) != RUSSIAN[component]:
                raise ValueError("Контрольная сумма русского архива не совпадает")
            with target.open("r+b") as file:
                os.fsync(file.fileno())

        changes = {}
        if mode == "ru":
            for key, component in (("main", MAIN), ("control", CONTROL)):
                if versions[key] != RUSSIAN[component]:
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
    parser = argparse.ArgumentParser(description="Смена языка Vivo Office Kit 7.0.6")
    parser.add_argument("language", choices=LOCALES)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    try:
        operate(args.folder.resolve(), Path(os.environ["APPDATA"]) / "pcsuite", args.language)
    except Exception as exc:
        print(f"Операция остановлена: {exc}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())

