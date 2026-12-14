#!/usr/bin/env python3
"""Explicit, backed-up deployment. Defaults to a read-only preview."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sysconfig
import tempfile
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_compatibility(site, pairs, previous_hashes, manifest):
    """Validate relative paths, including a dependency we do not overwrite."""
    if manifest.get('format') != 1:
        raise ValueError('Unsupported compatibility manifest format')
    replacements = {str(target): source for source, target in pairs}
    suffix = sysconfig.get_config_var('EXT_SUFFIX')
    for relative, rule in manifest['files'].items():
        relative_path = Path(relative.replace('{EXT_SUFFIX}', suffix))
        if relative_path.is_absolute() or '..' in relative_path.parts:
            raise ValueError('Compatibility paths must stay inside site-packages')
        target = site / relative_path
        if not target.exists():
            if rule['required']:
                raise ValueError(f'Missing required Ulauncher file: {target}')
            continue
        allowed = set(rule['allowed_sha256'])
        if previous := previous_hashes.get(str(target)):
            allowed.add(previous)
        if source := replacements.get(str(target)):
            if not source.is_file():
                raise ValueError(f'Missing {source}; run bash native/build.sh first')
            allowed.add(digest(source))
        if digest(target) not in allowed:
            raise ValueError(f'Unsupported or modified Ulauncher file: {target}. '
                             'This bundle requires a reviewed compatible source version; no files changed.')


def replace_file(target, source, metadata=None):
    stat = metadata or (target.stat() if target.exists() else None)
    missing_dirs = []
    directory = target.parent
    while not directory.exists():
        missing_dirs.append(directory)
        directory = directory.parent
    target.parent.mkdir(parents=True, exist_ok=True)
    if stat:
        for directory in missing_dirs:
            os.chown(directory, stat.st_uid, stat.st_gid)
    fd, name = tempfile.mkstemp(prefix='.ulauncher-', dir=target.parent)
    os.close(fd)
    temp = Path(name)
    try:
        shutil.copyfile(source, temp)
        temp.chmod(stat.st_mode & 0o777 if stat else 0o644)
        if stat:
            os.chown(temp, stat.st_uid, stat.st_gid)
        temp.replace(target)
    finally:
        temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['install', 'rollback'])
    parser.add_argument('--config-dir', type=Path, help='Explicit Ulauncher config directory')
    parser.add_argument('--backup', type=Path, help='Backup directory (required for rollback)')
    parser.add_argument('--approve', action='store_true', help='Explicit authorization to write listed files')
    parser.add_argument('--theme-only', action='store_true', help='Install only the user CSS and theme assets, leaving Python, native blur and settings unchanged')
    parser.add_argument('--previous-backup', type=Path, help='Manifest of the previously installed customization, for upgrades')
    parser.add_argument('--force', action='store_true', help='Allow rollback over changes made after installation')
    args = parser.parse_args()
    if args.action == 'rollback':
        if not args.backup:
            parser.error('--backup is required')
        backup = args.backup.resolve()
        manifest = json.loads((backup / 'manifest.json').read_text())
        entries = manifest['files']
        for entry in entries:
            target = Path(entry['target'])
            print(f'Restore: {target}')
            if entry['existed']:
                source = backup / entry['backup_name']
                if digest(source) != entry['original_sha256']:
                    parser.error(f'Backup checksum mismatch: {source}')
            if not args.force and (not target.exists() or digest(target) != entry['installed_sha256']):
                parser.error(f'File changed since installation: {target}; review before using --force')
        if not args.approve:
            print('Preview only. Add --approve to restore. Close Ulauncher first.')
            return
        for entry in reversed(entries):
            target = Path(entry['target'])
            if entry['existed']:
                source = backup / entry['backup_name']
                if digest(source) != entry['original_sha256']:
                    raise RuntimeError(f'Backup checksum mismatch: {source}')
                replace_file(target, source)
                os.chmod(target, entry['mode'])
                os.chown(target, entry['uid'], entry['gid'])
            else:
                target.unlink(missing_ok=True)
        print('Restored. Restart Ulauncher manually.')
        return
    if not args.config_dir:
        parser.error('--config-dir is required; do not infer a user directory under root')
    config = args.config_dir.expanduser().resolve()
    settings = config / 'settings.json'
    if not config.is_dir():
        parser.error('Start Ulauncher once, close it completely, then provide its existing config directory')
    data = json.loads(settings.read_text()) if settings.exists() else {}
    if not isinstance(data, dict):
        parser.error('settings.json must contain a JSON object')
    # Preserve every other preference and do not replace settings with the workspace sample.
    data.update(theme_name='frosted-glass', window_shadow=20)
    site = Path(sysconfig.get_path('purelib'))
    suffix = sysconfig.get_config_var('EXT_SUFFIX')
    pairs = [
        (ROOT / 'ui/ulauncher_window.py', site / 'ulauncher/ui/ulauncher_window.py'),
        (ROOT / 'ui/helpers/theme.py', site / 'ulauncher/ui/helpers/theme.py'),
        (ROOT / f'native/build/native_blur{suffix}', site / f'native_blur{suffix}'),
        (ROOT / 'ui/helpers/system_accent.py', site / 'ulauncher/ui/helpers/system_accent.py'),
        (ROOT / 'config/frosted-glass.css', config / 'user-themes/frosted-glass.css'),
        (ROOT / 'config/frosted-glass-gear.svg', config / 'user-themes/frosted-glass-gear.svg'),
    ]
    if args.theme_only:
        pairs = pairs[-2:]
    baseline_path = ROOT / 'backups/baseline.json'
    baseline = json.loads(baseline_path.read_text()) if baseline_path.exists() else {}
    previous_hashes = {}
    if args.previous_backup:
        previous = json.loads((args.previous_backup.resolve() / 'manifest.json').read_text())
        previous_hashes = {entry['target']: entry['installed_sha256'] for entry in previous['files']}
    compatibility_path = ROOT / 'packaging/compatibility.json'
    if not args.theme_only and not compatibility_path.exists() and not baseline_path.exists():
        parser.error('Missing compatibility manifest; do not install an incomplete source bundle')
    if not args.theme_only and compatibility_path.exists():
        try:
            check_compatibility(site, pairs, previous_hashes, json.loads(compatibility_path.read_text()))
        except ValueError as error:
            parser.error(str(error))
    for source, target in pairs:
        if not source.is_file():
            parser.error(f'Missing {source}; run bash native/build.sh first')
        allowed_hashes = {baseline.get(str(target)), previous_hashes.get(str(target))}
        if not compatibility_path.exists() and str(target) in baseline and digest(target) not in allowed_hashes:
            parser.error(f'Installed version changed: {target}; review changes or supply --previous-backup for a known installed customization')
        print(f'{source} -> {target}')
    if not args.theme_only:
        print(f'Merge theme_name and window_shadow into {settings}')
    if not args.approve:
        print('Preview only. Close Ulauncher and add --approve to install.')
        return
    # Preflight permissions before making any backup or modifying any destination.
    for _, target in pairs + ([] if args.theme_only else [(settings, settings)]):
        parent = target.parent
        while not parent.exists():
            parent = parent.parent
        if not os.access(parent, os.W_OK):
            parser.error(f'No write permission for {parent}. Run manually with an authorized account; no sudo is invoked.')
    backup = (args.backup or ROOT / 'backups' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')).resolve()
    backup.mkdir(parents=True, exist_ok=False)
    if not args.theme_only:
        merged = backup / 'settings-merged.json'
        merged.write_text(json.dumps(data, indent=2) + '\n')
        pairs.append((merged, settings))
    entries = []
    # Back up ALL destinations before changing ANY of them.
    for i, (source, target) in enumerate(pairs):
        entry = {'target': str(target), 'existed': target.exists(), 'backup_name': f'{i}.original',
                 'installed_sha256': digest(source)}
        if target.exists():
            stat = target.stat()
            shutil.copy2(target, backup / entry['backup_name'])
            entry.update(original_sha256=digest(target), mode=stat.st_mode & 0o777,
                         uid=stat.st_uid, gid=stat.st_gid)
        entries.append(entry)
    (backup / 'manifest.json').write_text(json.dumps({'files': entries}, indent=2) + '\n')
    try:
        for source, target in pairs:
            # New theme files inherit the config owner's identity.
            replace_file(target, source, target.stat() if target.exists() else
                         (settings.stat() if settings.exists() else config.stat()))
    except Exception:
        # Recover partial installs immediately, using the complete backup.
        for entry in reversed(entries):
            target = Path(entry['target'])
            if entry['existed']:
                replace_file(target, backup / entry['backup_name'])
            else:
                target.unlink(missing_ok=True)
        raise
    print(f'Installed. Backup: {backup}\nRestart Ulauncher manually.')


if __name__ == '__main__':
    main()
