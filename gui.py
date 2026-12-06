# SPDX-License-Identifier: MIT
import ctypes
import os
from pathlib import Path
import queue
import threading
import sys
import winreg
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from install import diagnose, describe, operate, request_close
from localization import VERSION
from winfiles import describe_error

def find_installation():
    default = Path(os.environ["ProgramFiles(x86)"]) / "pcsuite"
    for view in (winreg.KEY_WOW64_32KEY, winreg.KEY_WOW64_64KEY):
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\pcsuite",
                                0, winreg.KEY_READ | view) as key:
                folder = Path(winreg.QueryValueEx(key, "InstallLocation")[0].strip('"'))
                if (folder / "resources" / "app.asar").is_file():
                    return folder
        except (OSError, ValueError):
            continue
    return default


def main():
    root = tk.Tk()
    root.title("Vivo Russian Kit")
    root.minsize(760, 350)
    panel = ttk.Frame(root, padding=18)
    panel.pack(fill="both", expand=True)
    panel.columnconfigure(0, weight=1)
    panel.rowconfigure(4, weight=1)
    ttk.Label(panel, text=f"Vivo Russian Kit {VERSION} · Office Kit 7.0.6 и 7.2.1").grid(row=0, columnspan=2, sticky="w")
    ttk.Label(panel, text="Перед сменой языка полностью закройте Office Kit и VivoControl.").grid(
        row=1, columnspan=2, sticky="w", pady=(6, 12))
    location = tk.StringVar(value=str(find_installation()))
    actions = []
    entry = ttk.Entry(panel, textvariable=location)
    entry.grid(row=2, column=0, sticky="ew")

    def browse():
        selected = filedialog.askdirectory(initialdir=location.get(), parent=root)
        if selected:
            location.set(selected)

    browse_button = ttk.Button(panel, text="Обзор…", command=browse)
    browse_button.grid(row=2, column=1, padx=(8, 0))
    buttons = ttk.Frame(panel)
    buttons.grid(row=3, columnspan=2, sticky="w", pady=12)
    status = tk.Text(panel, height=8, state="disabled", wrap="word")
    status.grid(row=4, columnspan=2, sticky="nsew")
    progress = ttk.Progressbar(panel, mode="indeterminate")
    progress.grid(row=5, columnspan=2, sticky="ew", pady=(8, 0))
    events = queue.Queue()
    working = False

    def append(message):
        status.configure(state="normal")
        status.insert("end", message + "\n")
        status.see("end")
        status.configure(state="disabled")

    def start(mode):
        nonlocal working
        if mode not in ("check", "close") and not ctypes.windll.shell32.IsUserAnAdmin():
            messagebox.showerror("Vivo Russian Kit", "Запустите установщик от имени администратора.", parent=root)
            return
        if mode == "close" and not messagebox.askyesno("Закрыть окна Vivo?",
                "Сохраните работу в Vivo. Отправить его окнам обычный запрос на закрытие?", parent=root):
            return
        folder = Path(location.get()).resolve()
        profile = Path(os.environ["APPDATA"]) / "pcsuite"
        working = True
        progress.configure(mode="indeterminate", value=0)
        progress.start(15)
        for widget in [entry, browse_button, *actions]:
            widget.configure(state="disabled")

        def worker():
            try:
                if mode == "check":
                    adapter, hashes = diagnose(folder)
                    events.put(describe(adapter, hashes))
                    events.put("SHA-256 main " + hashes["main"] + "\nSHA-256 control " + hashes["control"])
                    vault = folder / ".vivo-russian-kit" / adapter.version
                    events.put("Резервные копии этой версии: " + (", ".join(p.name for p in sorted(vault.glob("*.asar"))) or "пока нет"))
                    return
                if mode == "close":
                    request_close(folder)
                    events.put("Запрос отправлен. Если Vivo свернулся, выберите «Выход» в его трее.")
                    return
                operate(folder, profile, mode, events.put,
                        lambda current, total, phase: events.put((current, total, phase)))
            except Exception as exc:
                events.put(f"Операция остановлена: {describe_error(exc)}")
            finally:
                events.put(None)

        threading.Thread(target=worker, daemon=False).start()

    def poll():
        nonlocal working
        while not events.empty():
            item = events.get_nowait()
            if item is None:
                working = False
                if progress["mode"] == "indeterminate":
                    progress.stop()
                for widget in [entry, browse_button, *actions]:
                    widget.configure(state="normal")
            elif isinstance(item, tuple):
                current, total, phase = item
                if progress["mode"] == "indeterminate":
                    progress.stop()
                    progress.configure(mode="determinate", maximum=total)
                    append(phase)
                progress.configure(value=current)
            else:
                append(item)
        root.after(100, poll)

    def close():
        if working:
            messagebox.showinfo("Vivo Russian Kit", "Дождитесь завершения операции.", parent=root)
        else:
            root.destroy()

    for mode, title in (("ru", "Установить русский"), ("en", "Вернуть английский"), ("zh", "Вернуть китайский")):
        button = ttk.Button(buttons, text=title, command=lambda lang=mode: start(lang))
        button.pack(side="left", padx=(0, 6))
        actions.append(button)
    tools = ttk.Frame(panel)
    tools.grid(row=6, columnspan=2, sticky="w", pady=6)
    for mode, title in (("check", "Проверить совместимость"), ("close", "Закрыть окна Vivo…")):
        button = ttk.Button(tools, text=title, command=lambda action=mode: start(action))
        button.pack(side="left", padx=(0,6))
        actions.append(button)
    def copy_report():
        root.clipboard_clear()
        root.clipboard_append(status.get("1.0", "end-1c"))
    ttk.Button(tools, text="Скопировать журнал", command=copy_report).pack(side="left")
    root.after(100, lambda: start("check"))
    root.protocol("WM_DELETE_WINDOW", close)
    poll()
    root.mainloop()

def command_line():
    import argparse
    parser = argparse.ArgumentParser(description="Смена языка и диагностика Vivo Office Kit")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--diagnose", action="store_true")
    action.add_argument("--language", choices=("ru", "zh", "en"))
    parser.add_argument("--folder", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=Path(os.environ["APPDATA"]) / "pcsuite")
    parser.add_argument("--report", type=Path, required=True, help="Новый текстовый файл журнала")
    args = parser.parse_args()
    with args.report.open("x", encoding="utf-8") as report:
        def log(message):
            print(message, file=report, flush=True)
        try:
            if args.diagnose:
                adapter, hashes = diagnose(args.folder.resolve())
                log(describe(adapter, hashes))
                for key, digest in hashes.items():
                    log(key + " SHA-256 " + digest)
            else:
                operate(args.folder.resolve(), args.profile.resolve(), args.language, log=log)
        except Exception as exc:
            log(f"Операция остановлена: {describe_error(exc)}")
            return 1
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sys.exit(command_line())
    main()
