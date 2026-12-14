"""Headless checks. These do not assert compositor or GTK rendering behavior."""
import ast
import ctypes
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]


def methods(path, class_name, names):
    tree = ast.parse((ROOT / path).read_text())
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == class_name)
    cls.bases = []
    cls.body = [n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name in names]
    module = ast.Module(body=[ast.ImportFrom(module='__future__', names=[ast.alias(name='annotations')], level=0), cls], type_ignores=[])
    namespace = {'logger': SimpleNamespace(exception=lambda *a: None)}
    exec(compile(ast.fix_missing_locations(module), str(path), 'exec'), namespace)
    return namespace[class_name], namespace


class WindowTests(unittest.TestCase):
    def setUp(self):
        cls, self.globals = methods('ui/ulauncher_window.py', 'UlauncherWindow', {
            'update_compact_state', '_update_blur_region', '_stop_native_blur',
            'on_input_changed', 'show_results'})
        self.window = cls()
        self.text = ''
        self.classes = set()
        context = SimpleNamespace(add_class=self.classes.add, remove_class=self.classes.discard)
        context.remove_class = lambda name: self.classes.discard(name)
        self.size = [520, 74]
        self.window.theme_root = SimpleNamespace(get_style_context=lambda: context,
            translate_coordinates=lambda *a: (20, 20),
            get_allocated_width=lambda: self.size[0], get_allocated_height=lambda: self.size[1])
        self.window.prompt_input = SimpleNamespace(get_text=lambda: self.text)
        self.hidden = False
        self.window.results_view = SimpleNamespace(hide=lambda: setattr(self, 'hidden', True), render=lambda u: setattr(self, 'hidden', False))
        self.window.queue_draw = lambda: None
        self.calls = []
        self.stops = []
        self.window._native_blur = SimpleNamespace(set_region=lambda *a: self.calls.append(a), stop=lambda: self.stops.append(True))
        self.window._last_blur_geometry = None

    def test_transitions_and_late_results(self):
        self.window.update_compact_state()
        self.assertTrue(self.hidden)
        self.assertEqual(self.classes, {'compact'})
        self.text = 'firefox'
        self.window.show_results({})
        self.assertFalse(self.hidden)
        self.assertEqual(self.classes, {'expanded'})
        self.text = ''
        self.window.show_results({})  # A late result batch must not reveal the results.
        self.assertTrue(self.hidden)
        self.assertEqual(self.classes, {'compact'})
        self.text = ' '  # A nonempty query must not silently behave like an empty one.
        self.window.update_compact_state()
        self.assertEqual(self.classes, {'expanded'})

    def test_state_before_query_event(self):
        seen = []
        self.globals['events'] = SimpleNamespace(emit=lambda *a: seen.append((a, set(self.classes))))
        self.window.on_input_changed()
        self.assertEqual(seen, [(('app:query_changed', ''), {'compact'})])

    def test_geometry_offsets_radius_and_cache(self):
        self.window._update_blur_region()
        self.assertEqual(self.calls, [(520, 74, 20, 20, 37)])
        self.window._update_blur_region()
        self.assertEqual(len(self.calls), 1)
        self.text = 'x'  # Radius changes even if the window size did not change.
        self.window._update_blur_region()
        self.assertEqual(self.calls[-1], (520, 74, 20, 20, 28))
        self.size[1] = 400
        self.window._update_blur_region()
        self.assertEqual(self.calls[-1], (520, 400, 20, 20, 28))
        self.window._stop_native_blur()
        self.window._stop_native_blur()
        self.assertEqual(self.stops, [True])

    def test_failed_region_releases_effect(self):
        def fail(*a):
            raise TypeError('Old module API')
        self.window._native_blur.set_region = fail
        self.window._update_blur_region()
        self.assertIsNone(self.window._native_blur)
        self.assertEqual(self.stops, [True])


class NativeGeometryTests(unittest.TestCase):
    def test_actual_c_row_geometry(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'geometry.c'
            library = Path(directory) / 'geometry.so'
            source.write_text('#include "rounded_region.h"\nint inset(int h,double r,int y){return blur_row_inset(h,r,y);}\n')
            subprocess.run(['cc', '-shared', '-fPIC', '-I', str(ROOT / 'native'), str(source), '-lm', '-o', str(library)], check=True)
            f = ctypes.CDLL(str(library)).inset
            f.argtypes = [ctypes.c_int, ctypes.c_double, ctypes.c_int]
            f.restype = ctypes.c_int
            for width, height, radius in [(520, 74, 37), (519, 75, 37.5), (520, 400, 28), (40, 40, 20), (520, 74, 0)]:
                for row in range(height):
                    inset = f(height, radius, row)
                    self.assertGreaterEqual(inset, 0)
                    self.assertLessEqual(2 * inset, width)
                    self.assertEqual(inset, f(height, radius, height - row - 1))
                    dy = max(radius - row, row + 1 - (height - radius))
                    if dy > 0:
                        self.assertLessEqual(max(0, radius - inset) ** 2 + dy ** 2, radius ** 2 + 1e-8)
                    else:
                        self.assertEqual(inset, 0)


class ThemeTests(unittest.TestCase):
    def test_generated_css_uses_secondary_accent_with_solid_gray_outline(self):
        import re
        import gi
        gi.require_version('Gtk', '3.0')
        from gi.repository import Gtk
        cls, namespace = methods('ui/helpers/theme.py', 'Theme', {'get_css', 'get_css_path', 'get_shadow_css'})
        namespace.update(Path=Path, re=re, CSS_RESET='', read_secondary_accent=lambda: '#dfcab3', read_primary_accent=lambda: '#a1611d')
        theme = cls()
        theme.name = 'frosted-glass'
        theme.base_path = str(ROOT / 'config')
        css = theme.get_css(20)
        Gtk.CssProvider().load_from_data(css.encode())
        match = re.search(r'\.item-highlight,\s*\.selected\.item-box \.item-highlight\s*\{([^}]+)\}', css)
        self.assertIsNotNone(match)
        rule = match.group(1)
        self.assertIn('color: @item_highlight_fill;', rule)
        self.assertIn('@define-color item_accent_primary #a1611d;', css)
        self.assertIn('@define-color item_highlight_fill #dfcab3;', css)
        offsets = re.findall(r'(-?\d+)px\s+(-?\d+)px\s+0\s+#606060', rule)
        self.assertEqual({(int(x), int(y)) for x, y in offsets},
                         {(x, y) for x in (-1, 0, 1) for y in (-1, 0, 1) if x or y})
        for name in ('item_name', 'item_text', 'item_name_selected', 'item_text_selected'):
            self.assertIn(f'@define-color {name} #fff;', css)
        self.assertIn(str(ROOT / 'config/frosted-glass-gear.svg'), css)

    def test_css_with_generated_shadow(self):
        import gi
        gi.require_version('Gtk', '3.0')
        from gi.repository import Gtk
        cls, _ = methods('ui/helpers/theme.py', 'Theme', {'get_shadow_css', 'get_shadow_margin'})
        theme = cls()
        theme.name = 'frosted-glass'
        css = (ROOT / 'config/frosted-glass.css').read_text().replace('./frosted-glass-gear.svg', str(ROOT / 'config/frosted-glass-gear.svg')) + theme.get_shadow_css(20)
        Gtk.CssProvider().load_from_data(css.encode())
        self.assertIn('0 3px 16px rgba(0, 0, 0, 0.28)', css)
        margin = theme.get_shadow_margin('frosted-glass', 20)
        self.assertGreaterEqual(margin, 3 * 16 + 3 + 2)
        self.assertEqual(theme.get_shadow_margin('frosted-glass', 0), 0)
        self.assertEqual(theme.get_shadow_margin('light', 20), 20)
        # Content width and its center remain unchanged when margins grow.
        extra = margin - 20
        self.assertEqual((560 + 2 * extra) - 2 * margin, 560 - 2 * 20)
        theme.name = 'light'
        self.assertIn('rgba(0, 0, 0, 0.5)', theme.get_shadow_css(20))


if __name__ == '__main__':
    unittest.main()
