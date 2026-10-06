"""Small regression fixtures for independent axes and counterchanged tint."""
import importlib.util
import itertools
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
with patch.dict(sys.modules, {'bpy': SimpleNamespace()}):
    spec = importlib.util.spec_from_file_location('appearance_under_test', here / 'appearance.py')
    appearance = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(appearance)


class Input:
    default_value = 0
    source = None

    def value(self):
        return self.source.value() if self.source else self.default_value


class Output:
    def __init__(self, node):
        self.node = node

    def value(self):
        a, b = [s.value() for s in self.node.inputs[:2]]
        return {'SUBTRACT': lambda: a-b, 'ADD': lambda: a+b, 'MULTIPLY': lambda: a*b}[self.node.operation]()


class Nodes:
    def new(self, kind):
        assert kind == 'ShaderNodeMath'
        node = SimpleNamespace(inputs=[Input(), Input()], operation=None)
        node.outputs = [Output(node)]
        return node


class Links:
    def new(self, source, target):
        target.source = source


class Options(unittest.TestCase):
    def test_independent_axes(self):
        c = json.loads((here / 'catalog.json').read_text())
        choices = list(itertools.product(*(c[k] for k in ('crosses', 'patterns', 'shield_shapes', 'metal_finishes', 'neck_ornaments'))))
        self.assertEqual(len(choices), 108)
        self.assertEqual(len(set(choices)), 108)
        self.assertEqual(c['neutral_cloth_srgb']['black'], .13)
        self.assertEqual(c['mixed_shields'], dict.fromkeys(c['shield_shapes'], 1))
        self.assertIn('solid_team', c['outer_cloth']['quartered'])
        self.assertFalse(c.get('game_menu_enabled', False))

    def test_counterchanged_mask(self):
        for glyph in (0, .25, 1):
            for q in (0, 1):
                for pattern, expected in [('white_on_team', 1-glyph), ('team_on_white', glyph),
                                          ('quartered', q*(1-glyph)+(1-q)*glyph)]:
                    with self.subTest(glyph=glyph, q=q, pattern=pattern), patch.object(appearance, 'quarter', return_value=q):
                        signal = appearance.team_field(Nodes(), Links(), pattern, glyph)
                        result = signal.value() if hasattr(signal, 'value') else signal
                        self.assertAlmostEqual(result, expected)

    def test_unknown_pattern_rejected(self):
        with self.assertRaises(ValueError):
            appearance.team_field(Nodes(), Links(), 'wrong', 0)

    def test_dye_preserves_black_recipe(self):
        self.assertLess(appearance.linear(.26), appearance.linear(.32))
        self.assertAlmostEqual(appearance.linear(.13), .015325203320375)


if __name__ == '__main__':
    unittest.main()
