# SPDX-License-Identifier: MIT
"""Use the vendor's built-in Russian QM only for the verified 7.2.1 mirror process."""

# This helper executes in the existing Electron main process. Windows Qt resolves
# RoamingAppData from the child's USERPROFILE on the tested host. Keep APPDATA,
# LOCALAPPDATA, IPC arguments, process credentials and the Office Kit profile intact.
OPTIONS = """
function vivoRussianMirrorOptions(executable, options) {
    if (process.platform !== "win32") return options;
    const fs = require("fs"), path = require("path"), crypto = require("crypto");
    try {
        const name = path.basename(executable).toLowerCase();
        const expected = {
            "vivoscreen.exe": "0ede74a5a4bb5afbef285ec55ef2a1a0d600506348c467265f0e88edaebbb460",
            "vivoscreenlauncher.exe": "5a7592625564dbb4345bd4781aadb3837a6c09e100c6b24b8f504801b6d5ba0f"
        };
        if (!Object.prototype.hasOwnProperty.call(expected, name)) return options;
        const hash = file => crypto.createHash("sha256").update(fs.readFileSync(file)).digest("hex");
        if (hash(executable) !== expected[name] ||
            hash(path.join(path.dirname(executable), "vivoScreenUI.dll")) !==
                "dafc9a1bd19ad429026189207351e5e33603f145e7cf565bf9013f6e576afd9d") return options;
        const env = options.env || process.env;
        if (!env.LOCALAPPDATA || !path.isAbsolute(env.LOCALAPPDATA)) return options;
        const home = path.join(env.LOCALAPPDATA, "Vivo-Russian-Kit", "mirror-7.2.1");
        const folder = path.join(home, "AppData", "Roaming", "pcsuite");
        const config = path.join(folder, "config.json");
        const contents = JSON.stringify({isExport:true, currentLanguage:"ru_RU", isRtl:false});
        fs.mkdirSync(folder, {recursive:true});
        try {
            fs.writeFileSync(config, contents, {flag:"wx", encoding:"utf8"});
        } catch (error) {
            if (error.code !== "EEXIST" || fs.readFileSync(config, "utf8") !== contents) return options;
        }
        return {...options, env:{...env, USERPROFILE:home}};
    } catch (error) {
        return options;
    }
}
"""

# Match spawn sites, not IPC names, arguments, or unrelated native applications.
def patch_mirror_launch(leaf, text):
    current = {
        "main.js": ('i.default.spawn(j,oe,U)', 'i.default.spawn(j,oe,vivoRussianMirrorOptions(j,U))'),
        "app-connection.js": ('i.default.spawn(H,se,V)', 'i.default.spawn(H,se,vivoRussianMirrorOptions(H,V))'),
    }
    if leaf not in current:
        return text
    old_legacy = '],this.processOptions),this.mirrorScreenExeIsRunning=!0'
    new_legacy = '],vivoRussianMirrorOptions(this.executePath,this.processOptions)),this.mirrorScreenExeIsRunning=!0'
    for old, new in (current[leaf], (old_legacy, new_legacy)):
        if text.count(old) != 1:
            raise ValueError("Не совпала точка запуска vivoScreen в " + leaf)
        text = text.replace(old, new)
    return text + "\n;" + OPTIONS
