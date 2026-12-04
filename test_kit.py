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
from localization import patch_bundle, patch_visible, supplement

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

class LocalizationTests(unittest.TestCase):
    def test_patch_bundle_adds_record_module_and_preserves_existing_keys(self):
        chunk = ('(this.webpackJsonp=this.webpackJsonp||[]).push([[94],{'
                 """1:function(e){e.exports=JSON.parse('{"keep":"Оставить"}')},"""
                 '2:function(){var t={"./framework.json":1}}}]);')
        base = {"framework.json": {"keep": "keep", "btn": "button"}, "record.json": {"play": "play"}}
        translate = {"button": "Кнопка", "play": "Воспроизвести"}.get
        result = bundled(patch_bundle(chunk, base, translate))
        self.assertEqual(result["framework.json"], {"keep": "Оставить", "btn": "Кнопка"})
        self.assertEqual(result["record.json"], {"play": "Воспроизвести"})

    def test_does_not_drop_placeholders_or_change_internal_identifiers(self):
        self.assertEqual(supplement({"a": "x {0}"}, {"a": "До {0}"}, lambda _: "Без"),
                         {"a": "До {0}"})
        source = 'const kind="搜索";view._v("搜索");const opts={placeholder:"搜索"};'
        patched = patch_visible(source, {"搜索": "Поиск"}.get)
        self.assertIn('kind="搜索"', patched)
        self.assertIn('view._v("Поиск")', patched)
        self.assertIn('placeholder:"Поиск"', patched)

class Release02Tests(unittest.TestCase):
    def test_record_display_labels_keep_ids_and_icons(self):
        from reviewed import patch_reviewed
        source = 'const menu=[{id:"call",label:"电话",icon:"call",code:3}];const code="电话";'
        result = patch_reviewed("dist/electron/app-modules.js", source)
        self.assertIn('id:"call",label:"Телефонные разговоры",icon:"call",code:3', result)
        self.assertIn('const code="电话"', result)
        self.assertEqual(patch_reviewed("dist/electron/main.js", source), source)

    def test_insufficient_free_space(self):
        from install import require_space
        from types import SimpleNamespace
        with patch("install.shutil.disk_usage", return_value=SimpleNamespace(free=10)):
            with self.assertRaisesRegex(OSError, "Недостаточно места"):
                require_space(Path("."), 11)
            require_space(Path("."), 10)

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
