# SPDX-License-Identifier: MIT
import unittest

from localization import AUTHOR_LINKS, patch_author_credit, patch_live_labels
from native_mirror import patch_mirror_launch
from profiles import MAIN, V721


class LiveLabelTests(unittest.TestCase):
    def test_author_credit_preserves_vendor_version_actions(self):
        footer = 'l("div",{class:e.$["renew-bottom"]},[l("div",{class:e.$["bottom-content"]},['
        original = ('openBrowser(e,a){var i,n,t,o;return a} ' + footer
                    + 'l("button",{on:{click:e.upEdition}}),e._v("Copyright © vivo")])])')
        updated = patch_author_credit(original)
        self.assertIn("Разработчик русификатора — Евгений Иванов", updated)
        self.assertIn("click:e.upEdition", updated)
        self.assertIn("Copyright © vivo", updated)
        self.assertIn("openBrowser(e,a){var i,n,t,o;return a}", updated)
        for label, url in AUTHOR_LINKS:
            self.assertIn(f'href:"{url}"', updated)
            self.assertIn(f'e._v("{label}")', updated)
        with self.assertRaises(ValueError):
            patch_author_credit(updated)

    def test_existing_russian_installation_can_upgrade(self):
        old = '1518cd106308fd48fdc3cf23230b520f88663c9074cf769b0758dd93cf3f564f'
        self.assertEqual(V721.language(MAIN, old), 'ru-old')

    def test_recorder_categories_preserve_ids_and_non_ui_values(self):
        original = 'const msg={3:"无电话录音",4:"无应用通话录音"}[this.currentCategory];const filename="无电话录音";'
        updated = patch_live_labels("134.js", original)
        self.assertIn('{3:"Нет записей звонков",4:"Нет записей звонков в приложениях"}[this.currentCategory]', updated)
        self.assertIn('filename="无电话录音"', updated)

    def test_mirror_targets_only_the_two_known_call_sites(self):
        normal = 'i.default.spawn(H,se,V)'
        legacy = 'process.spawn(this.executePath,[e],this.processOptions),this.mirrorScreenExeIsRunning=!0'
        sibling = 'i.default.spawn(U,ee,F)'
        updated = patch_mirror_launch("app-connection.js", ';'.join([normal,legacy,sibling]))
        self.assertIn('spawn(H,se,vivoRussianMirrorOptions(H,V))', updated)
        self.assertIn(sibling, updated)
        self.assertEqual(patch_mirror_launch("renderer.js", normal), normal)
        with self.assertRaises(ValueError):
            patch_mirror_launch("app-connection.js", normal)
