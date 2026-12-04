# Vivo Russian Kit · v0.5.0-alpha

[Русский README](README.md)

An experimental Russian localization patch for the **China edition of Vivo Office Kit 7.0.6 (7.0.6.0)** and its **VivoControl 3.0.6** component on Windows x64.

## Use the portable installer

1. Download the Windows x64 ZIP from the v0.5.0-alpha draft release and extract the entire folder. Python and Tcl/Tk are bundled. Keep `_internal` beside `Vivo Russian Kit.exe`.
2. Launch Vivo Office Kit once under your usual Windows account, then close Office Kit and VivoControl, including their system tray windows.
3. Run `Vivo Russian Kit.exe` as administrator under that same Windows account. Select the Vivo installation folder if prompted.
4. Choose **Установить русский** (Install Russian). After the installer reports success, open Vivo Office Kit manually.
5. Choose **Вернуть китайский** (Restore Chinese) or **Вернуть английский** (Restore English) to undo. English restore requires a matching pair of saved English archives.

The installer checks the China build marker, both archive hashes and file locks. It saves verified originals and any matching English pair under `.vivo-russian-kit` inside the Vivo installation. Upgrades from the supported English patch use its original `app.asar.en-kit.bak` files. Allow about 3 GB of free space. If interrupted, open the installer again. Its local journal can recover the previous files when they are still in the expected state. Temporary settings copies can remain next to the Vivo profile after an interruption. Keep them local.

## Coverage and testing

The alpha fills missing or empty Chinese-baseline dictionary entries, adds the 183-key Recorder dictionary and activates VivoControl's built-in `vru` dictionary (156 keys). It also patches selected hard-coded labels in local windows. The [Russian README](README.md) contains the dictionary counts. Some additions are machine-translated and need review. Cloud pages, native windows and texts outside the audited resources can still contain Chinese.

Both archives were tested on copies of the matching originals, the supported English patch and the four earlier alpha releases. Tests exercised Russian install, repeat install, Chinese restore and English restore with SHA-256 verification. Modified JavaScript passed `node --check`. The isolated cloud WebView now translates verified controls for Contacts, Browser, Anti-spam, Cloud Drive and Find Device. The home cards, connection help and selected BlueLM welcome prompts have also been updated. Live navigation, scaling, phone pairing and cloud sync still need testing. The native vivoScreen menu remains outside this patch.

## Development

From a Windows x64 PowerShell prompt with Python 3.14 x64 and Tcl/Tk:

```powershell
python -m unittest -v
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install pyinstaller==6.22.3
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onedir --windowed --noupx --name "Vivo Russian Kit" --add-data "ru-supplement.json:." gui.py
```

Add both READMEs, VALIDATION.md, LOCALIZATION-AUDIT.md, GLOSSARY.md and both project license notices to `dist/Vivo Russian Kit`. Include the Python, Tcl/Tk and PyInstaller license notices before packaging that whole directory. To run directly from source, launch `Vivo Russian Kit.cmd` as administrator or run `python .\install.py ru "C:\Program Files (x86)\pcsuite"` in an elevated terminal. Use `en` or `zh` to restore. `audit.py` compares the archive dictionaries locally.

## Credits and privacy

Three locale-guard patterns were adapted from DrDolomite's MIT-licensed [vivo-office-kit-english](https://github.com/dr-dolomite/vivo-office-kit-english). The upstream copyright notice and MIT license are retained in [LICENSE](LICENSE). Some supplemental strings were translated offline with [Argos Translate](https://github.com/argosopentech/argos-translate) zh→en and en→ru models. No model files, Vivo archives, user profiles, credentials or backups are distributed. Please remove private details before sharing screenshots or issue reports.

[CHANGELOG](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Known issues and verification](VALIDATION.md)


[Architecture](ARCHITECTURE.md) · [Acceptance matrix](UI-DEFECTS.md) · [Known issues](KNOWN-ISSUES.md) · [Build and recovery](BUILD.md)
