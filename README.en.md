# Local test build v0.6.0-alpha.3 for Office Kit 7.2.1 CN

The full Russian label for Privacy Protection fits in the settings sidebar.

# Local test build v0.6.0-alpha.2 for Office Kit 7.2.1 CN

The small action buttons in Sync, General settings and BlueLM now fit their Russian labels with padding on both sides.

# Local test build v0.6.0-alpha.1

This update for CN 7.2.1 fixes the verified recorder, settings, sync panel and photo backup captions. Screen mirroring launched from Office Kit uses a child-specific profile to select the built-in Russian catalog. The normal English rollback restores the original launch code. See [native details](VIVOSCREEN-RESEARCH.md).

---

# Vivo Russian Kit · v0.6.0-alpha

A Windows x64 test build for **Chinese Vivo Office Kit 7.0.6 and 7.2.1** with VivoControl 3.0.6. The patch localizes Electron and VivoControl. The Chinese edition still selects Chinese in vivoScreen and PCMode. A real phone session remains part of acceptance testing. [Русский README](README.md) · [Native research](VIVOSCREEN-RESEARCH.md)

Download **Vivo-Russian-Kit-v0.6.0-alpha-Windows-x64.zip** and extract the complete folder. Keep **Vivo Russian Kit.exe** beside **_internal**. The ready-to-run ZIP includes Python and Tcl/Tk. Installing the English patch, Node.js or a development environment is unnecessary.

1. Open Office Kit once under your usual Windows account, then exit Office Kit, VivoControl and mirroring, including the tray application.
2. Run the EXE as administrator under that account. Check the detected folder, version and archive languages.
3. Choose **Установить русский** (install Russian). Open Office Kit after the installer reports success.
4. Choose **Вернуть китайский** to restore Chinese. **Вернуть английский** restores a verified English pair saved for the selected version. Recheck compatibility after official updates.

The installer performs local hash verification, version-specific backups and journalled replacement. Installation is offline. The cloud services themselves require connectivity. [Compatibility](COMPATIBILITY.md) · [Verification](INSTALLER-VALIDATION.md) · [Troubleshooting](TROUBLESHOOTING.md)

Credits include DrDolomite's MIT-licensed locale patterns, Benhur2a's calendar research, and offline Argos Translate for some earlier dictionary work. [License](LICENSE) · [Benhur2a notice](LICENSE-BENHUR2A.txt) · [Build guide](BUILD.md)
