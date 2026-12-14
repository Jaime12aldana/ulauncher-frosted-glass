"""Follow Plasma primary and pale Breeze accent colors without Qt."""
from __future__ import annotations

from configparser import ConfigParser, Error
import logging
import os
from pathlib import Path
from typing import Callable

from gi.repository import Gio, GLib

logger = logging.getLogger(__name__)
DEFAULT_ACCENT = "#87cefa"
BUTTON_TINT_ALPHA = 0.333


def kde_colors_path() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "kdeglobals"


def _parse_color(value: str) -> str | None:
    value = value.strip()
    if len(value) == 7 and value.startswith("#"):
        try:
            int(value[1:], 16)
            return value.lower()
        except ValueError:
            return None
    try:
        channels = [int(channel.strip()) for channel in value.split(",")]
    except ValueError:
        return None
    if len(channels) not in (3, 4) or any(not 0 <= channel <= 255 for channel in channels):
        return None
    return "#" + "".join(f"{channel:02x}" for channel in channels[:3])


def _read_accent(path: Path | None, fallback: str, *, pale: bool) -> str:
    config = ConfigParser(interpolation=None, strict=False)
    try:
        with (path or kde_colors_path()).open(encoding="utf-8") as stream:
            config.read_file(stream)
    except (OSError, UnicodeError, Error):
        return fallback
    accent = None
    primary_sources = (("General", "AccentColor"), ("Colors:Button", "DecorationHover"))
    sources = tuple(reversed(primary_sources)) if pale else primary_sources
    for section, key in (*sources, ("Colors:Selection", "BackgroundNormal")):
        accent = _parse_color(config.get(section, key, fallback=""))
        if accent:
            break
    if accent is None:
        return fallback
    if not pale:
        return accent
    background = _parse_color(config.get("Colors:Window", "BackgroundNormal", fallback="")) or "#ffffff"
    # Breeze GTK's switch:checked uses alpha(decoration_hover, 0.333).
    # Flatten it over the window color so the result is an opaque text color,
    # independent of the wallpaper behind Ulauncher's translucent surface.
    result = []
    for offset in (1, 3, 5):
        channel = int(accent[offset:offset + 2], 16)
        base = int(background[offset:offset + 2], 16)
        result.append(int(base + (channel - base) * BUTTON_TINT_ALPHA))
    return "#" + "".join(f"{channel:02x}" for channel in result)


def read_secondary_accent(path: Path | None = None, fallback: str = DEFAULT_ACCENT) -> str:
    return _read_accent(path, fallback, pale=True)


def read_primary_accent(path: Path | None = None, fallback: str = DEFAULT_ACCENT) -> str:
    return _read_accent(path, fallback, pale=False)


class SystemAccentMonitor:
    def __init__(self, callback: Callable[[], None], path: Path | None = None) -> None:
        self.path = path or kde_colors_path()
        self._callback = callback
        self._colors = (read_primary_accent(self.path), read_secondary_accent(self.path))
        self._pending = 0
        self._closed = False
        # Watch the directory: Plasma may save kdeglobals using atomic replacement.
        self._monitor = Gio.File.new_for_path(str(self.path.parent)).monitor_directory(
            Gio.FileMonitorFlags.WATCH_MOVES, None
        )
        self._monitor.connect("changed", self._on_changed)

    def _on_changed(self, _monitor, file, other_file, _event) -> None:
        if self._closed or not any(
            candidate and candidate.get_basename() == self.path.name for candidate in (file, other_file)
        ):
            return
        if self._pending:
            GLib.source_remove(self._pending)
        self._pending = GLib.timeout_add(150, self._refresh)

    def _refresh(self) -> bool:
        self._pending = 0
        colors = (
            read_primary_accent(self.path, fallback=self._colors[0]),
            read_secondary_accent(self.path, fallback=self._colors[1]),
        )
        if not self._closed and colors != self._colors:
            self._colors = colors
            try:
                self._callback()
            except Exception:
                logger.exception("Unable to refresh the system accent color")
        return False

    def close(self) -> None:
        self._closed = True
        if self._pending:
            GLib.source_remove(self._pending)
            self._pending = 0
        self._monitor.cancel()
        self._callback = lambda: None
