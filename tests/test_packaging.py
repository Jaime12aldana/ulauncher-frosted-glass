import hashlib
import importlib.util
import json
from pathlib import Path
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('source_package', ROOT / 'scripts/package.py')
package = importlib.util.module_from_spec(spec)
spec.loader.exec_module(package)


class SourcePackageTests(unittest.TestCase):
    def test_archive_is_reproducible_and_contains_only_public_sources(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory)
            first = package.build_archive(destination / 'a')
            second = package.build_archive(destination / 'b')
            self.assertEqual(first.read_bytes(), second.read_bytes())
            with tarfile.open(first) as archive:
                members = archive.getmembers()
                self.assertTrue(all(member.isfile() and member.name.startswith('ulauncher-frosted-glass-1.0.0/') for member in members))
                names = [str(Path(member.name).relative_to('ulauncher-frosted-glass-1.0.0')) for member in members]
                self.assertNotIn('config/settings.json', names)
                self.assertFalse(any(name.startswith(('backups/', 'CapturasTemp/', '.git/', 'native/build/')) or name.endswith(('.so', '.pyc')) for name in names))
                archive.extractall(destination / 'extracted', filter='data')
            root = destination / 'extracted/ulauncher-frosted-glass-1.0.0'
            for line in (root / 'SHA256SUMS').read_text().splitlines():
                expected, name = line.split('  ', 1)
                self.assertEqual(hashlib.sha256((root / name).read_bytes()).hexdigest(), expected)
            self.assertEqual(json.loads((root / 'release.json').read_text())['kind'], 'source')
            self.assertTrue((root / 'GUIA_INSTALACION.md').is_file())
            checksum = first.with_name(first.name + '.sha256').read_text().split()[0]
            self.assertEqual(hashlib.sha256(first.read_bytes()).hexdigest(), checksum)

    def test_release_version_cannot_escape_destination(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                package.build_archive(Path(directory), '../outside')


if __name__ == '__main__':
    unittest.main()
