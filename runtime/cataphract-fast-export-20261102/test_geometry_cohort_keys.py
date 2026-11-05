"""Pure geometry-cohort control tests; no Blender import or array payload reads."""
import ast
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace as NS
import unittest

import catalogue_pool as subject
from exact_tile_materials import FIELD_KEYS, record_bytes
from render_catalog import RenderPiece
from test_catalogue_pool import fixture

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SEALED = ROOT / "_work/cataphract-fast-export-20261102/full_catalogue_20261104T201802Z/numeric"
MANIFEST_SHA = "980a6f9690b4a1e11de6525675ccffb27295fbe2032657e70427c4df83eaebeb"


def base_geometry_key(source=None):
    """Execute only the actual asset-free method, never import hybrid_batch."""
    source = (HERE / "hybrid_batch.py").read_text(encoding="utf-8") if source is None else source
    tree = ast.parse(source)
    pool = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "_Pool")
    method = next((node for node in pool.body if isinstance(node, ast.FunctionDef)
                   and node.name == "_geometry_key"), None)
    if method is None:
        raise AssertionError("Actual _Pool._geometry_key seam is absent")
    namespace = {}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[method], type_ignores=[])),
                 "actual_geometry_key", "exec"), namespace)
    return namespace["_geometry_key"]


class Pointer:
    def __init__(self, value): self.value = value
    def as_pointer(self): return self.value


def make_piece(*, source=100, logical="source", raw=(501,), primary=True):
    return RenderPiece(logical, NS(data=Pointer(source)), logical, (), primary, logical,
                       ((logical, raw),))


def compact_control(**options):
    existing, snapshot, module, material, _ = fixture()
    # Exercise the real compact constructor and override against the real base
    # key method. Only the existing tests' native-ID/reader facade is synthetic.
    module._Pool._geometry_key = base_geometry_key()
    material.name = "canonical_material"
    snapshot.bundle = NS(manifest={"fields": {"materials": {
        material.name: {key: {} for key in FIELD_KEYS}}}})
    snapshot.loader = NS(materials={material.name: material})
    cap = type(existing)(snapshot, encoder=lambda *a: None, stage=lambda *a, **k: None,
                         **options)
    return cap


class GeometryKeyTests(unittest.TestCase):
    def test_actual_base_key_preserves_exact_original_pointer_tuple(self):
        key = base_geometry_key()(None, make_piece(), [Pointer(7), None, Pointer(9)])
        self.assertEqual(key, (100, (7, 0, 9)))

    def test_stage_pool_uses_the_new_seam_for_every_piece(self):
        tree = ast.parse((HERE / "hybrid_batch.py").read_text(encoding="utf-8"))
        pool = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "_Pool")
        stage = next(node for node in pool.body if isinstance(node, ast.FunctionDef) and node.name == "_stage_pool")
        calls = [node for node in ast.walk(stage) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Attribute) and node.func.attr == "_geometry_key"]
        self.assertEqual(len(calls), 1)
        self.assertEqual([ast.unparse(arg) for arg in calls[0].args], ["piece", "colors"])

    def test_default_and_explicit_off_keep_the_original_key(self):
        for options in ({}, {"exact_tile_materials": True},
                        {"exact_tile_materials": True, "preserve_geometry_cohorts": False}):
            with self.subTest(options=options):
                cap = compact_control(**options)
                self.assertEqual(cap._geometry_key(make_piece(), [Pointer(7)]), (100, (7,)))

    def test_on_appends_the_exact_unmodified_logical_assignment(self):
        cap = compact_control(exact_tile_materials=True, preserve_geometry_cohorts=True)
        piece = make_piece(raw=(501, 0, 503))
        self.assertEqual(cap._geometry_key(piece, [Pointer(7), None, Pointer(9)]),
                         (100, (7, 0, 9), piece.logical_assignments))

    def test_on_separates_original_palettes_with_equal_derived_materials(self):
        off = compact_control(exact_tile_materials=True)
        on = compact_control(exact_tile_materials=True, preserve_geometry_cohorts=True)
        a, b = make_piece(raw=(501,)), make_piece(raw=(502,))
        colors = [Pointer(7)]
        self.assertEqual(off._geometry_key(a, colors), off._geometry_key(b, colors))
        self.assertNotEqual(on._geometry_key(a, colors), on._geometry_key(b, colors))

    def test_source_mesh_identity_still_separates_both_modes(self):
        for preserve in (False, True):
            cap = compact_control(exact_tile_materials=True, preserve_geometry_cohorts=preserve)
            self.assertNotEqual(cap._geometry_key(make_piece(source=100), [Pointer(7)]),
                                cap._geometry_key(make_piece(source=101), [Pointer(7)]))

    def test_visibility_does_not_change_a_geometry_cohort(self):
        cap = compact_control(exact_tile_materials=True, preserve_geometry_cohorts=True)
        self.assertEqual(cap._geometry_key(make_piece(primary=True), [Pointer(7)]),
                         cap._geometry_key(make_piece(primary=False), [Pointer(7)]))

    def test_constructor_requires_exact_bool_and_enabled_interner(self):
        for value in (None, 0, 1, "true", [], {}):
            with self.subTest(value=value), self.assertRaises(RuntimeError):
                compact_control(exact_tile_materials=True, preserve_geometry_cohorts=value)
        with self.assertRaises(RuntimeError): compact_control(preserve_geometry_cohorts=True)


class SealedGeometryCensusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = (SEALED / "CATALOGUE_INPUT.json").read_bytes()
        if len(raw) > 12 * 2**20 or hashlib.sha256(raw).hexdigest() != MANIFEST_SHA:
            raise AssertionError("Exact bounded sealed201802 metadata required")
        cls.manifest = json.loads(raw)
        cls.bindings = json.loads((SEALED / "CAPTURE_BINDINGS.json").read_text(encoding="utf-8"))

    def test_actual_170_sources_have_unique_named_mesh_ids(self):
        mesh_rows = {name: row for name, row in self.manifest["fields"]["objects"].items()
                     if row["type"] == "MESH"}
        self.assertEqual(len(mesh_rows), 170)
        self.assertEqual(len({row["data"] for row in mesh_rows.values()}), 170)
        logical = self.bindings["logical_objects"]
        self.assertEqual(len(logical), 170)
        self.assertEqual(len(set(logical.values())), 170)
        self.assertEqual(set(logical.values()), set(mesh_rows))

    def test_actual_palette_counts_are_237_original_188_off_237_control(self):
        materials = self.manifest["fields"]["materials"]
        groups, group_ids = {}, {}
        for name, record in materials.items():
            group_ids[name] = groups.setdefault(record_bytes(record), len(groups) + 1)
        original_ids = {name: index for index, name in enumerate(sorted(materials), 1)}
        reverse = {alias: name for name, alias in self.bindings["logical_objects"].items()}
        sources = {alias: index for index, alias in enumerate(sorted(reverse), 1)}
        off = compact_control(exact_tile_materials=True)
        on = compact_control(exact_tile_materials=True, preserve_geometry_cohorts=True)
        keys_off, keys_on, keys_original = set(), set(), set()
        self.assertEqual(len(self.bindings["color_case_order"]), 74)
        for case in self.bindings["color_case_order"]:
            for row in self.manifest["cases"][case]:
                palette = tuple(row["materials"])
                raw = tuple(original_ids[name] if name else 0 for name in palette)
                piece = make_piece(source=sources[row["object"]], logical=reverse[row["object"]],
                                   raw=raw, primary=row["visible_camera"])
                colors = [Pointer(group_ids[name]) if name else None for name in palette]
                keys_off.add(off._geometry_key(piece, colors))
                keys_on.add(on._geometry_key(piece, colors))
                keys_original.add((row["object"], palette))
        self.assertEqual((len(keys_original), len(keys_off), len(keys_on)), (237, 188, 237))


if __name__ == "__main__": unittest.main()
