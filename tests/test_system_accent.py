"""Verify pale Breeze accent colors and file monitoring without modifying Plasma."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

from gi.repository import GLib

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('system_accent', ROOT / 'ui/helpers/system_accent.py')
accent = importlib.util.module_from_spec(spec)
spec.loader.exec_module(accent)


class SecondaryAccentTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / 'kdeglobals'

    def test_breeze_button_fill_over_white(self):
        self.path.write_text('[Colors:Button]\nDecorationHover=161,97,29\n[Colors:Window]\nBackgroundNormal=255,255,255\n[General]\nAccentColor=0,0,255\n')
        # The exact opaque fill sampled in the supplied screenshot.
        self.assertEqual(accent.read_secondary_accent(self.path), '#dfcab3')
        self.assertNotEqual(accent.read_secondary_accent(self.path), '#a1611d')

    def test_primary_accent_is_not_lightened(self):
        self.path.write_text('[General]\nAccentColor=161,97,29\n[Colors:Button]\nDecorationHover=0,0,255\n')
        self.assertEqual(accent.read_primary_accent(self.path), '#a1611d')
        self.path.write_text('[Colors:Selection]\nBackgroundNormal=40,180,90\n')
        self.assertEqual(accent.read_primary_accent(self.path), '#28b45a')

    def test_scheme_fallback_and_dark_background(self):
        self.path.write_text('[Colors:Selection]\nBackgroundNormal=0,0,255\n')
        self.assertEqual(accent.read_secondary_accent(self.path), '#aaaaff')
        self.path.write_text('[General]\nAccentColor=255,0,0\n[Colors:Window]\nBackgroundNormal=30,30,30\n')
        self.assertEqual(accent.read_secondary_accent(self.path), '#681414')

    def test_invalid_config_retains_previous_and_sky_blue_is_saved(self):
        self.assertEqual(accent.read_secondary_accent(self.path), '#87cefa')
        self.path.write_text('[General]\nAccentColor=999,-1,60\n')
        self.assertEqual(accent.read_secondary_accent(self.path, '#123456'), '#123456')
        self.path.write_text('not a valid configuration')
        self.assertEqual(accent.read_secondary_accent(self.path, '#123456'), '#123456')
        preset = json.loads((ROOT / 'config/color-presets.json').read_text())['saved_sky_blue']
        self.assertEqual(preset['match_color'], '#87cefa')
        self.assertEqual(preset['outline_color'], '#606060')

    def test_atomic_replace_updates_live_and_close_cancels(self):
        self.path.write_text('[General]\nAccentColor=161,97,29\n')
        colors = []
        loop = GLib.MainLoop()
        def changed():
            colors.append(accent.read_secondary_accent(self.path))
            loop.quit()
        monitor = accent.SystemAccentMonitor(changed, self.path)
        self.addCleanup(monitor.close)
        replacement = self.path.with_suffix('.new')
        replacement.write_text('[General]\nAccentColor=40,180,90\n')
        replacement.replace(self.path)
        expired = []
        def timeout():
            expired.append(True)
            loop.quit()
            return False
        timer = GLib.timeout_add(2500, timeout)
        loop.run()
        if not expired:
            GLib.source_remove(timer)
        self.assertEqual(colors, ['#b7e6c8'])
        monitor.close()
        monitor.close()
        self.assertTrue(monitor._monitor.is_cancelled())
        self.assertEqual(monitor._pending, 0)


if __name__ == '__main__':
    unittest.main()
