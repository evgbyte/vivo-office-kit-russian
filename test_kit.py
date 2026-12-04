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
        self.assertIn('id:"call",label:"Записи звонков",icon:"call",code:3', result)
        self.assertIn('const code="电话"', result)
        self.assertEqual(patch_reviewed("dist/electron/main.js", source), source)

    def test_insufficient_free_space(self):
        from install import require_space
        from types import SimpleNamespace
        with patch("install.shutil.disk_usage", return_value=SimpleNamespace(free=10)):
            with self.assertRaisesRegex(OSError, "Недостаточно места"):
                require_space(Path("."), 11)
            require_space(Path("."), 10)


class Release03Tests(unittest.TestCase):
    def test_tray_uses_russian_fallbacks_and_preserves_actions(self):
        from desktop import patch_desktop

        source = (
            'const menu=[{label:entry.winRightMenuTitle1?entry.winRightMenuTitle1:"打开主窗口",click:show},'
            '{label:entry.winRightMenuTitle2?entry.winRightMenuTitle2:"退出应用",click:quit}];'
            'tray.setToolTip(entry.winRightMenuTitle3?entry.winRightMenuTitle3:"vivo办公套件");'
        )
        result = patch_desktop("dist/electron/main.js", source)
        self.assertIn('winRightMenuTitle1:"Открыть главное окно",click:show', result)
        self.assertIn('winRightMenuTitle2:"Выйти из приложения",click:quit', result)
        self.assertIn('winRightMenuTitle3:"Vivo Office Kit"', result)

    def test_rendered_labels_keep_region_setting_and_ids(self):
        from desktop import patch_desktop

        source = (
            'let f={name:"同步设置",key:"sync",title:"一周开始日"};'
            'let o={label:"中国农历",labelText:"",value:1};'
            'window.__buildConfig__.IS_EXPORT=false;'
            'this.placeholder="搜索办公套件、电脑和已连接设备的文件";'
            'const data={folderName:"全部项目",clientBucketDisplayName:"全部项目"};'
            'let caption=sys.isEx?vm.$t("common.loading"):"正在加载";'
        )
        result = patch_desktop("dist/electron/renderer.js", source)
        for part in ('name:"Синхронизация",key:"sync"', 'title:"Первый день недели"',
                     'label:"Китайский лунный",labelText:"",value:1', 'IS_EXPORT=false',
                     'this.placeholder="Поиск файлов', 'folderName:"全部项目"',
                     'clientBucketDisplayName:"Все элементы"', ':"Загрузка…"'):
            self.assertIn(part, result)

    def test_backup_button_geometry_preserves_handler(self):
        from desktop import patch_desktop

        source = ('a("VButton",{staticStyle:{width:"48px","margin-inline-end":"5px"},'
                  'attrs:{primary:"",plain:"",small:""},on:{click:function(e){'
                  'return l.toFileFn(l.backupDir)}}},[l._v("浏览")]);')
        result = patch_desktop("dist/electron/renderer.js", source)
        self.assertIn('staticStyle:{minWidth:"68px",paddingInline:"8px"}', result)
        self.assertIn('return l.toFileFn(l.backupDir)', result)
        self.assertIn('l._v("Открыть")', result)
        self.assertFalse(any(ord(char) < 32 for char in result))

    def test_progress_reports_prepared_and_verified_file(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            target = root / "archive"
            target.write_bytes(b"before")
            tx = Transaction(root, {"archive": target})
            events = []

            def report(current, total, phase):
                events.append((current, total, phase, target.read_bytes()))

            with patch("install.no_processes"):
                tx.apply({"archive": (lambda dest: dest.write_bytes(b"after"), sha(target))},
                         lambda message: None, report)
            self.assertEqual(events, [
                (1, 2, "Подготовка файлов", b"before"),
                (2, 2, "Применение изменений", b"after"),
            ])

    def test_restart_between_replacements_rolls_back_first_file(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            paths = {key: root / key for key in ("first", "second")}
            for path in paths.values():
                path.write_bytes(b"before")
            tx = Transaction(root, paths)
            changes = {key: (lambda dest: dest.write_bytes(b"after"), sha(path))
                       for key, path in paths.items()}
            with patch("install.no_processes", side_effect=[None, None, RuntimeError("restart")]):
                with self.assertRaisesRegex(RuntimeError, "restart"):
                    tx.apply(changes, lambda message: None)
            self.assertFalse(tx.journal.exists())
            self.assertEqual([path.read_bytes() for path in paths.values()], [b"before"] * 2)


class Release04Tests(unittest.TestCase):
    def run_js(self, expressions):
        import shutil
        import subprocess

        node = shutil.which("node")
        if node is None:
            self.skipTest("Node.js is required only for JavaScript regression tests")
        program = "console.log(JSON.stringify([" + ",".join(expressions) + "]));"
        result = subprocess.run([node, "-"], input=program, encoding="utf-8",
                                capture_output=True, check=True)
        return json.loads(result.stdout)

    def test_dynamic_sync_time_and_storage_units(self):
        from surfaces import SYNC_TIME, SPACE_SIZE

        now = 1760000000000
        intervals = [0, 60, 120, 300, 3600, 7200, 86400, 172800, 432000]
        results = self.run_js(
            [f"({SYNC_TIME})({now - interval * 1000},{now})" for interval in intervals] +
            [f"({SPACE_SIZE})({json.dumps(value)})" for value in ("6.6GB", "5 GB", "0 B", "12,25MB", "unknown")]
        )
        self.assertEqual(results, [
            "Только что", "1 минуту назад", "2 минуты назад", "5 минут назад",
            "1 час назад", "2 часа назад", "1 день назад", "2 дня назад", "5 дней назад",
            "6,6 ГБ", "5 ГБ", "0 Б", "12,25 МБ", "unknown",
        ])

    def test_album_display_uses_builtin_kind_without_renaming_folders(self):
        from surfaces import album_label
        fixture = [
            {"folderName": "全部项目", "navType": 1, "changeable": False},
            {"folderName": "导入项目", "navType": 5, "changeable": False},
            {"folderName": "最近删除", "navType": 6, "changeable": False},
            {"folderName": "最近删除", "navType": 4, "changeable": True},
            {"folderName": "constructor", "navType": 6, "changeable": False},
        ]
        expressions = [f"(t=>[{album_label('t')},t.folderName])({json.dumps(item)})" for item in fixture]
        self.assertEqual(self.run_js(expressions), [
            ["Все элементы", "全部项目"], ["Импорт", "导入项目"],
            ["Недавно удалённые", "最近删除"], ["最近删除", "最近删除"],
            ["constructor", "constructor"],
        ])

    def test_cloud_sync_keeps_names_used_by_original_actions(self):
        from surfaces import patch_surface
        js = 'const route={"原子笔记":"note"};const e={name:"原子笔记"};'
        renderer = 'a("span",{staticClass:"module-name"},[l._v(l._s(e.name))]);'
        patched = patch_surface("renderer.js", js + renderer)
        self.assertIn(js, patched)
        self.assertIn('"原子笔记":"Заметки"', patched)
        self.assertIn('e.name', patched)

    def test_embedded_qt_message_catalog(self):
        from inspect_native import QM_MAGIC, inspect_catalogs
        content = "解锁手机".encode("utf-16be")
        catalog = QM_MAGIC + bytes([0x69]) + len(content).to_bytes(4, "big") + content
        self.assertEqual(list(inspect_catalogs(b"PE" + catalog)), [(2, len(content), ["unlock_title"])])
        self.assertEqual(list(inspect_catalogs(catalog[:-1])), [])


class Release05Tests(unittest.TestCase):
    def evaluate_cloud(self, program):
        import shutil
        import subprocess
        from cloud_webview import cloud_script

        node = shutil.which("node")
        if node is None:
            self.skipTest("Node.js is required only for JavaScript regression tests")
        source = cloud_script() + program
        result = subprocess.run([node, "-"], input=source, encoding="utf-8",
                                capture_output=True, check=True)
        return json.loads(result.stdout)

    def test_cloud_only_targets_verified_origins_and_routes(self):
        results = self.evaluate_cloud("""
            const urls = [
                "https://yun.vivo.com.cn/contacts", "https://yun.vivo.com.cn/clouddisk/all",
                "https://yun.vivo.com.cn/findphone/bound", "https://yun.vivo.com.cn/browser/",
                "https://yun.vivo.com.cn/messageIntercept", "http://yun.vivo.com.cn/contacts",
                "https://yun.vivo.com.cn.invalid/contacts", "https://yun.vivo.com.cn/login",
                "https://user@yun.vivo.com.cn/contacts", "https://yun.vivo.com.cn/constructor"
            ];
            console.log(JSON.stringify(urls.map(translation.surface)));
        """)
        self.assertEqual(results, [
            "contacts", "disk", "find", "browser", "antispam", None, None, None, None, None,
        ])

    def test_cloud_translation_preserves_contact_content_and_input_values(self):
        results = self.evaluate_cloud("""
            const text = data => ({nodeType:3, data});
            const label = text("所有联系人（12）");
            const privateText = text("所有联系人（12）");
            const contact = text("联系人");
            const input = {
                value:"测试联系人",
                placeholder:"搜索联系人",
                getAttribute(key){ return this[key]; },
                setAttribute(key,value){ this[key]=value; }
            };
            const elements = new Map([
                [".itemcontent > .icon-all + p", [
                    {childNodes:[label],closest:()=>false},
                    {childNodes:[privateText],closest:()=>true}
                ]],
                [".personal-data", [{childNodes:[contact],closest:()=>false}]],
                ["input[placeholder]", [input]]
            ]);
            const doc = {title:"联系人", querySelectorAll: selector => elements.get(selector) || []};
            const url = "https://yun.vivo.com.cn/contacts";
            translation.apply(doc, url, "zh_CN");
            const original = label.data;
            translation.apply(doc, url, "ru_RU");
            translation.apply(doc, url, "ru_RU");
            console.log(JSON.stringify([
                original, label.data, privateText.data, contact.data, input.value, input.placeholder, doc.title
            ]));
        """)
        self.assertEqual(results, [
            "所有联系人（12）", "Все контакты (12)", "所有联系人（12）", "联系人",
            "测试联系人", "Поиск контактов", "Контакты",
        ])

    def test_cloud_date_only_reformats_the_display_value(self):
        results = self.evaluate_cloud("""
            console.log(JSON.stringify([
              translation.localDate("2026年10月02日 12:57"),
              translation.localDate("10月2日 2:05"),
              translation.localDate("测试位置")
            ]));
        """)
        self.assertEqual(results, ["02.10.2026 12:57", "02.10 02:05", "测试位置"])

    def test_blueml_translates_only_welcome_recommendation_labels(self):
        from extra_windows import patch_local

        source = ('return t.recommendSend(a,e)}}},[i("span",[t._v(t._s(e.content))])]'
                  ');let keep=t._v(t._s(t.source.data.text));')
        patched = patch_local("135.js", source)
        self.assertIn("return t.recommendSend(a,e)", patched)
        self.assertIn('"welcome"===t.type?', patched)
        self.assertIn('Как сохранить романтику в отношениях?', patched)
        self.assertIn('let keep=t._v(t._s(t.source.data.text))', patched)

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
                    tx.apply({"a": (lambda p: p.write_bytes(b"after"), sha(target))}, lambda _: None)
            self.assertTrue(tx.journal.exists())
            self.assertTrue(tx.recover())
            self.assertEqual(target.read_bytes(), b"before")

if __name__ == "__main__":
    unittest.main()
