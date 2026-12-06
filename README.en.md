# Vivo Russian Kit · v0.6.1-alpha.2

File category names fit alongside their counts in the Files sidebar of Office Kit 7.2.1.

This local build accepts verified profiles for future China builds from a `compatibility.json` file beside the EXE. Each future build requires a matching profile. The download links below point to the published v0.6.0-alpha.3. [Profile format and verification](VERSION-ADAPTERS.md)

[Русский README](README.md)

A preview of the Russian localization for the **China editions of Vivo Office Kit 7.2.1 and 7.0.6**, with **VivoControl 3.0.6**, on Windows x64. The installer verifies the Vivo file hashes before replacing any archives. [Vivo Office Kit website](https://pc.vivo.com/#/)

[Download the Windows x64 installer](https://github.com/evgbyte/vivo-office-kit-russian/releases/download/v0.6.0-alpha.3/Vivo-Russian-Kit-v0.6.0-alpha.3-Windows-x64.zip) · [Release notes and SHA-256](https://github.com/evgbyte/vivo-office-kit-russian/releases/tag/v0.6.0-alpha.3)

## Install or restore a language

1. Extract the entire ZIP. Keep `_internal` beside `Vivo Russian Kit.exe`. Python and Tcl/Tk are included.
2. If you have never opened Vivo Office Kit, launch it once under your usual Windows account. Then fully exit Office Kit, VivoControl and the mirroring window. Use the Office Kit tray icon to exit the app.
3. Run `Vivo Russian Kit.exe` as administrator under that same account. Select **«Проверить совместимость»** (Check compatibility), then **«Установить русский»** (Install Russian). Reopen Office Kit when the installer reports success.
4. To roll back, close Vivo and select **«Вернуть китайский»** (Restore Chinese) or **«Вернуть английский»** (Restore English). English restoration requires a verified pair of saved English archives.

Installation and rollback work offline. Backups are stored under `.vivo-russian-kit` in the Vivo installation folder. If installation is interrupted, open the installer again to check its state. Run the compatibility check again after an official Vivo update. If the update replaces the patched resources, you may need to reapply the Russian localization. [Troubleshooting](https://github.com/evgbyte/vivo-office-kit-russian/blob/v0.6.0-alpha.3/TROUBLESHOOTING.md)

## What changed in 7.2.1

- The full Privacy Protection label fits in the settings sidebar, and the Open, Change and Clear labels fit inside their buttons.
- Chinese captions were corrected in Recorder, the cloud sync panel, Settings and the photo backup card.
- **The vivoScreen mirroring window opens in Russian** when launched from Vivo Office Kit 7.2.1 CN on the tested setup. Its menu and locked-phone prompts are also in Russian.

The final build was checked in a running Office Kit 7.2.1 installation. The upgrade from alpha.2 and English rollback were tested on a copy. Install and rollback for 7.0.6 were tested on copies with an earlier build. A clean Windows x64 installation and PCMode still need hands-on testing. Server-rendered windows, some illustrations and phone data can still contain Chinese text. [Compatibility](https://github.com/evgbyte/vivo-office-kit-russian/blob/v0.6.0-alpha.3/COMPATIBILITY.md) · [Screen mirroring](https://github.com/evgbyte/vivo-office-kit-russian/blob/v0.6.0-alpha.3/VIVOSCREEN-RESEARCH.md)

## Source code and credits

The v0.6.0-alpha.3 tag contains the release source and build instructions. When reporting an issue, include the Vivo version, affected screen and steps to reproduce it. Remove account, device and personal file details from screenshots before sharing them. [Release source](https://github.com/evgbyte/vivo-office-kit-russian/tree/v0.6.0-alpha.3) · [Build guide](https://github.com/evgbyte/vivo-office-kit-russian/blob/v0.6.0-alpha.3/BUILD.md) · [Issues](https://github.com/evgbyte/vivo-office-kit-russian/issues)

The project adapts DrDolomite's MIT-licensed locale patterns and draws on Benhur2a's calendar research. Some earlier strings were translated offline with Argos Translate. The release contains no Vivo archives or user data. [DrDolomite](https://github.com/dr-dolomite/vivo-office-kit-english) · [Benhur2a](https://github.com/Benhur2a/vivo-office-kit-translator) · [License](LICENSE) · [Benhur2a notice](https://github.com/evgbyte/vivo-office-kit-russian/blob/v0.6.0-alpha.3/LICENSE-BENHUR2A.txt)
