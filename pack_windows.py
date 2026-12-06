# SPDX-License-Identifier: MIT
import io
import re
import struct
import sys
import zipfile
from pathlib import Path
from PyInstaller.archive.readers import CArchiveReader

stage, dest = map(Path, sys.argv[1:])
allow = {'.terms','.exe','.dll','.pyd','.txt','.md','.json','.zip','.tcl','.msg','.enc','.tm','.gif','.png','.test','.html'}
deny_path = re.compile(rb'(?i)(?:[a-z]:[\\/](?:users|documents and settings)[\\/][^\\/\x00\r\n"<>]{1,60}|/home/[a-z][a-z0-9_-]+|/mnt/data/|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)')
def scan(name, data):
    if deny_path.search(data) or deny_path.search(data.replace(b'\x00', b'')):
        raise ValueError(f'Unexpected local path or secret marker in {name}')
def scan_zip(name, content):
    with zipfile.ZipFile(content) as z:
        assert z.testzip() is None
        for item in z.infolist():
            assert not item.filename.lower().endswith(('.asar','.webp','.bundle'))
            if not item.is_dir():
                scan(f'{name}/{item.filename}', z.read(item))
        return len(z.infolist())
exe = stage / 'Vivo Russian Kit.exe'
binary = exe.read_bytes()
pe = struct.unpack_from('<I', binary, 0x3c)[0]
assert binary[pe:pe+4] == b'PE\x00\x00'
assert struct.unpack_from('<H', binary, pe+4)[0] == 0x8664
reader = CArchiveReader(exe)
for name in reader.toc:
    scan(name, reader.extract(name))
    if name.endswith('.pyz'):
        pyz = reader.open_embedded_archive(name)
        for module in pyz.toc:
            scan(module, pyz.extract(module, raw=True))
        assert {'desktop','install','localization','reviewed','surfaces','cloud_webview','extra_windows','profiles','winfiles','recovery','native_mirror'} <= pyz.toc.keys()
with zipfile.ZipFile(dest, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=8) as z:
    for source in sorted(stage.rglob('*')):
        if not source.is_file():
            continue
        rel = source.relative_to(stage)
        assert not source.is_symlink() and (source.suffix.lower() in allow or rel.as_posix() == "LICENSE"), rel
        assert source.name.lower() not in {'pcsuite.exe','vivoscreen.exe','vivocontrol.exe'}, rel
        if source.suffix.lower() == '.zip':
            print('Nested ZIP', rel, scan_zip(str(rel), io.BytesIO(source.read_bytes())))
        z.write(source, Path(stage.name) / rel)
print('ZIP entries verified:', scan_zip('installer', dest), flush=True)
