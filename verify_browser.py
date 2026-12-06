# SPDX-License-Identifier: MIT
"""Run the offline cloud renderer regression against Chromium."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from cloud_webview import cloud_script

def main():
    choices = [shutil.which("chrome"),shutil.which("msedge"),
               Path(os.environ.get("ProgramFiles", "C:/Program Files"))/"Google/Chrome/Application/chrome.exe",
               Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)"))/"Microsoft/Edge/Application/msedge.exe"]
    browser = next((p for p in choices if p and Path(p).is_file()),None)
    if not browser:
        raise RuntimeError("Chromium browser required")
    fixture = Path(__file__).with_name("fixtures").joinpath("cloud.html").read_text("utf-8")
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder)
        page=root/"cloud.html"
        page.write_text(fixture.replace("/* ENGINE */",cloud_script()),"utf-8")
        result=subprocess.run([browser,"--headless","--disable-background-networking","--disable-extensions",
                               "--no-first-run","--user-data-dir="+str(root/"profile"),"--dump-dom",page.as_uri()],
                              capture_output=True,check=True,timeout=60)
        match=re.search(rb'<body[^>]*data-check-count="(\d+)/(\d+)"',result.stdout)
        if not match or match[1]!=match[2] or int(match[1])<21:
            raise RuntimeError("Cloud renderer fixture failed")
        print("Chromium assertions passed:", int(match[1]))

if __name__=="__main__":
    main()
