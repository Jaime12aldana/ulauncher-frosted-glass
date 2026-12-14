#!/usr/bin/env python3
"""Build a reproducible, allowlisted source bundle. Never installs or publishes."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import tarfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = '1.0.0'
FILES = (
    'GUIA_INSTALACION.md', 'NOTICE.txt', 'AGENTS.md',
    'LICENSES/Ulauncher-NOTICE.txt', 'LICENSES/Ulauncher-AUTHORS.txt',
    'install.sh', 'rollback.sh', 'scripts/deploy.py', 'scripts/check_environment.py',
    'scripts/package.py', 'packaging/compatibility.json', 'packaging/README.md',
    'config/frosted-glass.css', 'config/frosted-glass-gear.svg', 'config/color-presets.json',
    'ui/ulauncher_window.py', 'ui/results_view.py', 'ui/helpers/theme.py',
    'ui/helpers/system_accent.py', 'native/build.sh', 'native/README.md',
    'native/rounded_region.h', 'tests/test_customization.py', 'tests/test_deploy.py',
    'tests/test_system_accent.py', 'tests/test_packaging.py',
)


def build_archive(destination: Path, version: str = VERSION) -> Path:
    if not re.fullmatch(r'[0-9][A-Za-z0-9._-]*', version):
        raise ValueError('Invalid release version')
    entries = {}
    for relative in FILES:
        source = ROOT / relative
        if source.is_symlink() or not source.is_file():
            raise ValueError(f'Missing or symlinked release source: {relative}')
        entries[relative] = source.read_bytes()
    compatibility = json.loads(entries['packaging/compatibility.json'])
    entries['release.json'] = (json.dumps({
        'name': 'ulauncher-frosted-glass', 'version': version, 'kind': 'source',
        'ulauncher_build': compatibility['ulauncher_build'],
        'requires_native_rebuild': True,
        'native_source_included': False,
    }, indent=2) + '\n').encode()
    entries['SHA256SUMS'] = ''.join(
        f'{hashlib.sha256(data).hexdigest()}  {name}\n' for name, data in sorted(entries.items())
    ).encode()
    destination.mkdir(parents=True, exist_ok=True)
    archive_path = destination / f'ulauncher-frosted-glass-{version}.tar.gz'
    prefix = f'ulauncher-frosted-glass-{version}'
    with archive_path.open('wb') as output:
        with gzip.GzipFile(fileobj=output, mode='wb', filename='', mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode='w') as archive:
                for relative, data in sorted(entries.items()):
                    info = tarfile.TarInfo(f'{prefix}/{relative}')
                    info.size = len(data)
                    info.mode = 0o755 if relative.endswith('.sh') else 0o644
                    info.mtime = 0
                    info.uid = info.gid = 0
                    archive.addfile(info, io.BytesIO(data))
    checksum = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    archive_path.with_name(archive_path.name + '.sha256').write_text(f'{checksum}  {archive_path.name}\n')
    return archive_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'dist')
    parser.add_argument('--version', default=VERSION)
    args = parser.parse_args()
    print(build_archive(args.output_dir, args.version))


if __name__ == '__main__':
    main()
