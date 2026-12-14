#!/usr/bin/env python3
"""Read-only checks for building the source kit on Arch Linux."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import sysconfig


def main():
    failures = []
    if sys.prefix != sys.base_prefix:
        failures.append('Use system Python, outside a virtual environment')
    print(f'Python: {sys.version.split()[0]} ({sys.executable})')
    print(f'Desktop: {os.environ.get("XDG_CURRENT_DESKTOP", "unknown")}')
    print(f'Session: {os.environ.get("XDG_SESSION_TYPE", "unknown")}')
    for command in ('cc', 'pkg-config', 'wayland-scanner', 'python3-config'):
        available = shutil.which(command)
        print(f'{command}: {available or "MISSING"}')
        if not available:
            failures.append(command)
    if shutil.which('pkg-config'):
        for module in ('gtk+-3.0', 'gdk-wayland-3.0', 'pygobject-3.0', 'wayland-client'):
            result = subprocess.run(['pkg-config', '--exists', module], check=False)
            print(f'{module}: {"OK" if result.returncode == 0 else "MISSING"}')
            if result.returncode:
                failures.append(module)
    protocol = Path('/usr/share/wayland-protocols/staging/ext-background-effect/ext-background-effect-v1.xml')
    if not protocol.is_file():
        failures.append(str(protocol))
    site = Path(sysconfig.get_path('purelib'))
    if not (site / 'ulauncher/ui/ulauncher_window.py').is_file():
        failures.append('Ulauncher 6 installation')
    header = Path(sysconfig.get_path('include')) / 'Python.h'
    if not header.is_file():
        failures.append(str(header))
    if failures:
        print('Missing prerequisites: ' + ', '.join(failures))
        return 1
    print('Build prerequisites found. The installer separately verifies source compatibility.')
    print('KWin protocol capability and appearance still require a live graphical session.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
