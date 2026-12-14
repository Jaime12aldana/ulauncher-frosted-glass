import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('deploy', ROOT / 'scripts/deploy.py')
deploy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(deploy)


class DeploymentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.site = self.root / 'site'
        self.config = self.root / 'config'
        self.config.mkdir()
        (self.config / 'settings.json').write_text(json.dumps({'theme_name': 'old', 'window_shadow': 5, 'hotkey': 'keep-me'}))
        suffix = deploy.sysconfig.get_config_var('EXT_SUFFIX')
        for name in ['ui/ulauncher_window.py', 'ui/helpers/theme.py', 'ui/helpers/system_accent.py', f'native/build/native_blur{suffix}', 'config/frosted-glass.css', 'config/frosted-glass-gear.svg']:
            source = self.root / name
            source.parent.mkdir(parents=True, exist_ok=True)
            source.write_text('new ' + name)
        for name in ['ulauncher/ui/ulauncher_window.py', 'ulauncher/ui/helpers/theme.py', f'native_blur{suffix}']:
            target = self.site / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text('old ' + name)
        (self.root / 'backups').mkdir()
        (self.root / 'backups/baseline.json').write_text('{}')
        self.before = {p: p.read_bytes() for p in [*self.site.rglob('*'), self.config / 'settings.json'] if p.is_file()}
        self.backup = self.root / 'backup'

    def run_deploy(self, action, *extra):
        args = ['deploy', action, '--backup', str(self.backup), *extra]
        if action == 'install':
            args += ['--config-dir', str(self.config)]
        with patch.object(deploy, 'ROOT', self.root), patch.object(deploy.sysconfig, 'get_path', return_value=str(self.site)), patch.object(sys, 'argv', args), contextlib.redirect_stdout(io.StringIO()):
            deploy.main()

    def assert_originals(self):
        for path, content in self.before.items():
            self.assertEqual(path.read_bytes(), content)
        self.assertFalse((self.config / 'user-themes/frosted-glass.css').exists())
        self.assertFalse((self.config / 'user-themes/frosted-glass-gear.svg').exists())
        self.assertFalse((self.site / 'ulauncher/ui/helpers/system_accent.py').exists())

    def test_preview_install_restore_and_conflict(self):
        self.run_deploy('install')
        self.assertFalse(self.backup.exists())
        self.assert_originals()
        self.run_deploy('install', '--approve')
        data = json.loads((self.config / 'settings.json').read_text())
        self.assertEqual(data['hotkey'], 'keep-me')
        self.assertEqual(data['theme_name'], 'frosted-glass')
        self.assertEqual(data['window_shadow'], 20)
        self.run_deploy('rollback')  # Preview must not restore.
        self.assertTrue((self.config / 'user-themes/frosted-glass.css').exists())
        self.run_deploy('rollback', '--approve')
        self.assert_originals()

    def test_existing_user_theme_is_installed_and_restored(self):
        target = self.config / 'user-themes/frosted-glass.css'
        target.parent.mkdir()
        original = b'existing frosted glass theme'
        target.write_bytes(original)
        self.run_deploy('install', '--approve')
        self.assertEqual(target.read_bytes(), (self.root / 'config/frosted-glass.css').read_bytes())
        self.assertFalse((self.config / 'themes').exists())
        manifest = json.loads((self.backup / 'manifest.json').read_text())
        self.assertIn(str(target), [entry['target'] for entry in manifest['files']])
        self.run_deploy('rollback', '--approve')
        self.assertEqual(target.read_bytes(), original)

    def test_upgrade_requires_matching_previous_manifest(self):
        baseline = {str(p): deploy.digest(p) for p in self.before if self.site in p.parents}
        (self.root / 'backups/baseline.json').write_text(json.dumps(baseline))
        self.run_deploy('install', '--approve')
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.run_deploy('install')
        new_backup = self.root / 'upgrade-backup'
        source = self.root / 'ui/helpers/theme.py'
        source.write_text('updated shadow')
        self.run_deploy('install', '--approve', '--previous-backup', str(self.backup), '--backup', str(new_backup))
        installed = self.site / 'ulauncher/ui/helpers/theme.py'
        self.assertEqual(installed.read_text(), 'updated shadow')
        self.run_deploy('rollback', '--approve', '--backup', str(new_backup))
        self.assertEqual(installed.read_text(), 'new ui/helpers/theme.py')

    def test_install_failure_recovers(self):
        original = deploy.replace_file
        calls = 0
        def fail_once(*args, **kwargs):
            nonlocal calls
            calls += 1
            if calls == 3:
                raise OSError('simulated write failure')
            return original(*args, **kwargs)
        with patch.object(deploy, 'replace_file', side_effect=fail_once):
            with self.assertRaisesRegex(OSError, 'simulated'):
                self.run_deploy('install', '--approve')
        self.assert_originals()

    def test_theme_only_preserves_system_files_and_preferences(self):
        self.run_deploy('install', '--theme-only', '--approve')
        for path, content in self.before.items():
            self.assertEqual(path.read_bytes(), content)
        target = self.config / 'user-themes/frosted-glass.css'
        self.assertEqual(target.read_bytes(), (self.root / 'config/frosted-glass.css').read_bytes())
        manifest = json.loads((self.backup / 'manifest.json').read_text())
        asset = self.config / 'user-themes/frosted-glass-gear.svg'
        self.assertEqual(asset.read_bytes(), (self.root / 'config/frosted-glass-gear.svg').read_bytes())
        self.assertEqual([entry['target'] for entry in manifest['files']], [str(target), str(asset)])
        self.run_deploy('rollback', '--approve')
        self.assert_originals()

    def test_changed_file_blocks_rollback_before_writes(self):
        self.run_deploy('install', '--approve')
        target = self.config / 'settings.json'
        target.write_text('edited later')
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.run_deploy('rollback', '--approve')
        self.assertEqual(target.read_text(), 'edited later')
        self.assertTrue((self.config / 'user-themes/frosted-glass.css').exists())

    def portable_manifest(self):
        (self.root / 'backups/baseline.json').unlink()
        result_view = self.site / 'ulauncher/ui/results_view.py'
        result_view.write_text('compatible result view')
        rules = {}
        for target in (*self.before, result_view):
            if self.site in target.parents:
                rules[str(target.relative_to(self.site))] = {
                    'required': True, 'allowed_sha256': [deploy.digest(target)]}
        folder = self.root / 'packaging'
        folder.mkdir()
        (folder / 'compatibility.json').write_text(json.dumps({'format': 1, 'files': rules}))
        return result_view

    def test_portable_install_without_old_machine_baseline(self):
        result_view = self.portable_manifest()
        self.run_deploy('install', '--approve')
        self.assertEqual(result_view.read_text(), 'compatible result view')
        self.run_deploy('rollback', '--approve')
        self.assert_originals()

    def test_portable_install_refuses_unknown_required_dependency(self):
        result_view = self.portable_manifest()
        result_view.write_text('another Ulauncher release')
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.run_deploy('install', '--approve')
        self.assertFalse(self.backup.exists())
        self.assert_originals()

    def test_missing_preferences_are_created_and_can_be_removed_by_rollback(self):
        settings = self.config / 'settings.json'
        settings.unlink()
        del self.before[settings]
        self.run_deploy('install', '--approve')
        self.assertEqual(json.loads(settings.read_text())['theme_name'], 'frosted-glass')
        self.run_deploy('rollback', '--approve')
        self.assertFalse(settings.exists())
        self.assert_originals()


if __name__ == '__main__':
    unittest.main()
