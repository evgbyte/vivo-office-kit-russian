# SPDX-License-Identifier: MIT
import ctypes
import json
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from asar import MAIN, CONTROL, sha
from install import diagnose, operate, require_space
from localization import standalone_russian, tiny_messages
from audit import bundled
from profiles import V706, V721, PROFILES, load_catalog
from winfiles import checked, probe, describe_error


def package(path, name, version):
    value = json.dumps({"name": name, "version": version}).encode()
    header = json.dumps({"files":{"package.json":{"offset":"0", "size":len(value)}}}).encode()
    n = len(header)
    pad = -n % 4
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(struct.pack("<4I",4,n+pad+8,n+pad+4,n)+header+bytes(pad)+value)


class ProfileTests(unittest.TestCase):
    def test_new_build_needs_verified_catalog_and_exact_archive_pair(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            catalog = root / "compatibility.json"
            package(root / MAIN, "pcsuite", "8.0.0")
            package(root / CONTROL, "vcontrol", "4.0.0")
            (root / "resources/build-config.json").write_text('{"IS_EXPORT":false}')
            main, control = sha(root / MAIN), sha(root / CONTROL)
            entry = {"office": "8.0.0", "control": "4.0.0", "tiny": V721.tiny,
                     "css": V721.css, "chunks": V721.chunks,
                     "original": {"main": main, "control": control},
                     "russian": {"main": "1" * 64, "control": "2" * 64}}
            with patch("profiles.catalog_path", return_value=catalog):
                with self.assertRaisesRegex(ValueError, "control SHA-256 " + control):
                    operate(root, root / "profile", "ru")
                catalog.write_text(json.dumps({"schema": 1, "profiles": [entry]}), encoding="utf8")
                adapter, hashes = diagnose(root)
                self.assertEqual(adapter.control_version, "4.0.0")
                self.assertEqual(hashes, {"main": main, "control": control})
                self.assertFalse(adapter.english)
                with self.assertRaisesRegex(ValueError, "восстановления английского"):
                    operate(root, root / "profile", "en")
                with (root / CONTROL).open("ab") as archive:
                    archive.write(b"changed")
                with self.assertRaisesRegex(ValueError, "неизвестная SHA-256"):
                    operate(root, root / "profile", "ru")
                package(root / CONTROL, "vcontrol", "4.0.1")
                with self.assertRaisesRegex(ValueError, "проверенный профиль"):
                    operate(root, root / "profile", "ru")
                self.assertFalse((root / ".vivo-russian-kit").exists())

    def test_catalog_cannot_override_builtin_or_supply_archive_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "compatibility.json"
            entry = {"office": "7.2.1", "control": "3.0.6", "tiny": V721.tiny,
                     "css": V721.css, "chunks": V721.chunks,
                     "original": {"main": "1" * 64, "control": "2" * 64},
                     "russian": {"main": "3" * 64, "control": "4" * 64}}
            path.write_text(json.dumps({"schema": 1, "profiles": [entry]}), encoding="utf8")
            with self.assertRaisesRegex(ValueError, "новая версия"):
                load_catalog(path)
            entry["office"] = "8.0.0"
            entry["css"] = {**V721.css, next(iter(V721.css)): "../other.css"}
            path.write_text(json.dumps({"schema": 1, "profiles": [entry]}), encoding="utf8")
            with self.assertRaisesRegex(ValueError, "карта CSS"):
                load_catalog(path)

    def test_hashes_and_component_pair(self):
        for profile in PROFILES.values():
            for kind in (profile.original, profile.english, profile.russian):
                for part in (MAIN, CONTROL):
                    self.assertRegex(kind[part], r"^[0-9a-f]{64}$")
                    self.assertIsNotNone(profile.language(part, kind[part]))
            other = V706 if profile == V721 else V721
            self.assertIsNone(profile.language(CONTROL, other.original[CONTROL]))

    def test_unknown_corrupt_and_mixed_archives_leave_no_state(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            package(root/MAIN, "pcsuite", "8.0.0")
            package(root/CONTROL, "vcontrol", "3.0.6")
            (root/"resources/build-config.json").write_text('{"IS_EXPORT":false}')
            for version, error in (("8.0.0","Обнаружены"), ("7.2.1","неизвестная SHA")):
                package(root/MAIN, "pcsuite", version)
                with self.assertRaisesRegex(ValueError,error):
                    operate(root,root/"profile","ru")
                self.assertFalse((root/".vivo-russian-kit").exists())
            (root/MAIN).write_bytes(b"broken")
            with self.assertRaisesRegex(ValueError,"Повреждён"):
                diagnose(root)

    def test_export_build_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            (root/"resources").mkdir()
            (root/"resources/build-config.json").write_text('{"IS_EXPORT":true}')
            with self.assertRaisesRegex(ValueError,"китайские"):
                diagnose(root)

    def test_access_denied_is_not_retried(self):
        with patch("winfiles.time.sleep") as delay:
            with self.assertRaises(OSError) as exc:
                checked(lambda: (_ for _ in ()).throw(ctypes.WinError(5)), Path("fixture"), "Подготовка")
            self.assertEqual(exc.exception.winerror,5)
            self.assertIn("Подготовка",str(exc.exception))
            delay.assert_not_called()

    def test_transient_share_retries_only_the_failed_operation(self):
        from unittest.mock import Mock
        action=Mock(side_effect=[ctypes.WinError(32), True])
        with patch("winfiles.time.sleep"):
            self.assertTrue(checked(action,Path("fixture"),"Проверка"))
        self.assertEqual(action.call_count,2)

    def test_missing_file_code_and_path(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"missing.asar"
            with self.assertRaises(OSError) as exc:
                probe(path)
            self.assertEqual(exc.exception.winerror,2)
            self.assertIn(str(path),describe_error(exc.exception))

    def test_low_space_prevents_prepare(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(OSError,"места"):
                require_space(Path(temp),2**80)

    def test_split_catalog_references_private_modules(self):
        index='(this.webpackJsonp=[]).push([[100],{77:function(){return {"./framework.json":602}}}]);'
        source={"framework.json":{"g":"示例 {0}"},"record.json":{"a":"记录"}}
        updated=standalone_russian(index,source,{"framework.json":{"g":"Пример {0}"}},
                                   lambda s:{"记录":"Запись"}.get(s))
        self.assertEqual(bundled(updated),{"framework.json":{"g":"Пример {0}"},"record.json":{"a":"Запись"}})
        self.assertNotIn('"./framework.json":602',updated)

    def test_trailing_comma_in_editor_dictionary(self):
        self.assertEqual(tiny_messages('add("ru",{"key":"a,}",});'),{"key":"a,}"})
