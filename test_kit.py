# SPDX-License-Identifier: MIT
import ctypes
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from asar import Asar, checksum, integrity, sha
from audit import bundled, compare
from install import Transaction, probe, settings

class ArchiveTests(unittest.TestCase):
    def test_header_and_integrity(self):
        data = b"abc"
        header = json.dumps({"files": {"a": {"offset": "0", "size": len(data)}}}).encode()
        pad = (-len(header)) % 4
        file = io.BytesIO(struct.pack("<4I", 4, len(header) + pad + 8, len(header) + pad + 4, len(header))
                          + header + bytes(pad) + data)
        self.assertEqual(Asar(file).read("a"), data)
        self.assertEqual(integrity(data, 2)["blocks"], [checksum(b"ab"), checksum(b"c")])

    def test_dictionary_audit(self):
        text = r'''{ "./unused": 0 };var m={"./framework.json":1};1:function(e){e.exports=JSON.parse('{"hi":"it's {0}"}')}'''
        text = text.replace("it's", r"it\'s")
        parsed = bundled(text)
        self.assertEqual(parsed["framework.json"], {"hi": "it's {0}"})
        self.assertEqual(compare({"hi": "a {1}", "bye": "b"}, parsed["framework.json"]),
                         (2, 1, 1, 1, 0, 0, 1))

class SettingsTests(unittest.TestCase):
    def test_ini_sections_and_bom(self):
        data = b"\xef\xbb\xbf[PCSuite]\r\nLanguageTag=en_US\r\n[Other]\r\nLanguageTag=en_US\r\n"
        self.assertEqual(settings(data, "ru", "ini"),
                         b"\xef\xbb\xbf[PCSuite]\r\nLanguageID=1049\r\nLanguageTag=ru_RU\r\n[Other]\r\nLanguageTag=en_US\r\n")

    def test_config_preserves_unrelated_values(self):
        for mode, tag in (("ru", "ru_RU"), ("en", "en_US"), ("zh", "zh_CN")):
            data = settings(b'{"other":{"currentLanguage":"nested"}}', mode, "json")
            self.assertEqual(json.loads(data)["other"]["currentLanguage"], "nested")
            self.assertEqual(json.loads(data)["currentLanguage"], tag)

class WindowsTests(unittest.TestCase):
    def test_detects_sharing_violation(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "app.asar"
            target.write_bytes(b"fixture")
            with target.open("rb"):
                with self.assertRaises(OSError):
                    probe(target)
            probe(target)

    def test_rollback_after_second_replacement_fails(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            paths = {key: root / key for key in ("first", "second")}
            for path in paths.values():
                path.write_bytes(b"original")
            tx = Transaction(root, paths)
            changes = {key: (lambda dest: dest.write_bytes(b"patch"), sha(path))
                       for key, path in paths.items()}
            from os import replace

            def fail_second(source, dest):
                if str(source).endswith("-after.tmp") and dest == paths["second"]:
                    raise PermissionError("test")
                return replace(source, dest)

            with patch("install.no_processes"), patch("install.os.replace", side_effect=fail_second):
                with self.assertRaises(PermissionError):
                    tx.apply(changes, lambda message: None)
            self.assertFalse(tx.journal.exists())
            self.assertEqual([p.read_bytes() for p in paths.values()], [b"original"] * 2)

    def test_resume_after_interrupt(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            target = root / "archive"
            target.write_bytes(b"before")
            tx = Transaction(root, {"a": target})
            from os import replace

            def interrupt(source, dest):
                replace(source, dest)
                if dest == target:
                    raise KeyboardInterrupt

            with patch("install.no_processes"), patch("install.os.replace", side_effect=interrupt):
                with self.assertRaises(KeyboardInterrupt):
                    tx.apply({"a": (lambda p: p.write_bytes(b"after"), sha(target))}, print)
            self.assertTrue(tx.journal.exists())
            self.assertTrue(tx.recover())
            self.assertEqual(target.read_bytes(), b"before")

if __name__ == "__main__":
    unittest.main()
