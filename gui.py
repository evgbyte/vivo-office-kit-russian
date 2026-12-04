# SPDX-License-Identifier: MIT
import ctypes
import os
from pathlib import Path
import queue
import threading
import winreg
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from install import operate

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
    root.minsize(630, 300)
    panel = ttk.Frame(root, padding=18)
    panel.pack(fill="both", expand=True)
    panel.columnconfigure(0, weight=1)
    panel.rowconfigure(4, weight=1)
    ttk.Label(panel, text="Vivo Office Kit 7.0.6 · смена языка").grid(row=0, columnspan=2, sticky="w")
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
        if not ctypes.windll.shell32.IsUserAnAdmin():
            messagebox.showerror("Vivo Russian Kit", "Запустите установщик от имени администратора.", parent=root)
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
                operate(folder, profile, mode, events.put,
                        lambda current, total, phase: events.put((current, total, phase)))
            except Exception as exc:
                events.put(f"Операция остановлена: {exc}")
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
    root.protocol("WM_DELETE_WINDOW", close)
    poll()
    root.mainloop()

if __name__ == "__main__":
    main()
