"""Finite extraction mapping/ordering controls; no Blender or native execution."""
import ast
from contextlib import contextmanager
from dataclasses import dataclass
import importlib.util
import io
import json
from pathlib import Path
import sys
import subprocess
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("shield_frozen_extract_subject", HERE / "shield_frozen_extract.py")
subject = importlib.util.module_from_spec(spec); spec.loader.exec_module(subject)


class Native(NS):
    def __init__(self, **fields):
        super().__init__(name="fixture", library=None, animation_data=None, parent=None, data=None,
            type="MESH", modifiers=(), constraints=(), particle_systems=(), instance_type="NONE", instance_collection=None)
        self.__dict__.update(fields)
    def as_pointer(self): return id(self)


@dataclass
class Binding:
    source: object
    materials: tuple
    visible_camera: bool = True


@dataclass
class Case:
    key: str
    bindings: tuple


@dataclass
class Pose:
    scene: object
    objects: tuple
    cases: tuple
    coordinates: tuple = ()
    lights: tuple = ()
    name: str = "owned"
    def validate(self): return self


def fixture():
    material = Native(name="original", node_tree=NS(nodes=[Native(name="PBR", type="BSDF_PRINCIPLED")]))
    yellow = Native(name="yellow", node_tree=NS(nodes=[Native(name="PBR", type="BSDF_PRINCIPLED")]))
    render_materials = {id(m): Native(name="render_" + m.name, node_tree=m.node_tree) for m in (material, yellow)}
    common = {"actor_" + str(i) for i in range(34)}
    names = common | {"base0", "base1", "yellow0", "yellow1"}
    clones = {name: Native(name=name, data=Native(), material_slots=[NS()]) for name in names}
    cases = {}
    for key, parts, mat in zip(subject.CASES, (("base0", "base1"), ("yellow0", "yellow1")), (material, yellow)):
        members = common | set(parts)
        cases[key] = dict(objects=members, role="shield",
            groups={n: "shield" if n in parts else "horse" if n in ("actor_0", "actor_1", "actor_2") else "core" for n in members},
            slots={n: (mat if n in parts else material,) for n in members})
    render = NS(use_border=False, use_crop_to_border=False, border_min_x=0., border_max_x=1., border_min_y=0., border_max_y=1.)
    scene = Native(render=render, sequence_editor=None, view_layers=[Native(name="ViewLayer")],
        camera=Native(name="original_camera", type="CAMERA", data=Native()), world=Native(name="original_world"))
    events = []
    cap = NS(cases=cases, clones=clones, sources=dict(clones), coordinates={}, source_lights=(Native(name="key"), Native(name="fill")),
        material=lambda m: render_materials[id(m)], s=scene, cam=NS(W=768, H=768), points={}, phase=96,
        restore_single=lambda: events.append("restore_single"),
        facing=lambda face: events.append(("facing", face)))
    return cap, events


class MappingTests(unittest.TestCase):
    api = NS(FrozenBinding=Binding, FrozenCase=Case, FrozenPoseSpec=Pose)

    def test_both_original_material_sets_keep_all_secondary_meshes_and_visibility(self):
        cap, _ = fixture(); pose = subject.fixed_spec(cap, self.api)
        self.assertEqual(len(pose.objects), 38)
        self.assertEqual(pose.coordinates, ())
        self.assertIs(pose.scene, cap.s); self.assertEqual(pose.lights, cap.source_lights)
        for case in pose.cases:
            self.assertEqual(len(case.bindings), 36)
            self.assertEqual(sum(b.visible_camera for b in case.bindings), 2)
            for binding in case.bindings:
                name = binding.source.name
                self.assertIs(binding.source, cap.clones[name])  # Already evaluated object, not a reconstruction.
                self.assertEqual(binding.materials, tuple(cap.material(m) for m in cap.cases[case.key]["slots"][name]))
                if name.startswith("actor_"): self.assertFalse(binding.visible_camera)
        self.assertNotEqual(pose.cases[0].bindings, pose.cases[1].bindings)

    def test_mapping_satisfies_the_actual_current_public_spec_api(self):
        import frozen_pose as api
        cap, _ = fixture()
        pose = subject.fixed_spec(cap, api)
        self.assertIsInstance(pose, api.FrozenPoseSpec)
        self.assertIs(pose.validate(), pose)
        self.assertEqual(len(pose.objects), 38)

    def test_missing_secondary_extra_source_and_changed_secondary_material_refuse(self):
        for fault in ("missing", "extra", "material"):
            cap, _ = fixture()
            if fault == "missing": cap.cases[subject.CASES[0]]["objects"].remove("actor_1")
            elif fault == "extra": cap.clones["unknown"] = Native(); cap.sources["unknown"] = cap.clones["unknown"]
            else: cap.cases[subject.CASES[1]]["slots"]["actor_1"] = (Native(),)
            with self.subTest(fault=fault), self.assertRaises(RuntimeError): subject.fixed_spec(cap, self.api)

    def test_existing_box_seam_requires_exact_case_crops(self):
        cap, _ = fixture()
        def boxes(proxy, keys):
            self.assertIs(proxy.points, cap.points); self.assertEqual(proxy.entry_views, {key: (key, 0) for key in keys})
            return {key: (10, 20, 30, 40) for key in keys}
        crop = subject.fixed_crop(cap, boxes)
        self.assertEqual(crop["origin"], [10, 20]); self.assertEqual(crop["width"], 30)
        self.assertEqual(crop["border"]["border_min_y"], (768 - 20 - 40 + .001) / 768)
        with self.assertRaisesRegex(RuntimeError, "crops differ"):
            subject.fixed_crop(cap, lambda *args: {subject.CASES[0]: (10, 20, 30, 40), subject.CASES[1]: (11, 20, 30, 40)})

    def test_selected_face_reaches_original_crop_proxy_and_native_pose_name(self):
        cap, _ = fixture()
        def boxes(proxy, keys):
            self.assertEqual(proxy.entry_views, {key: (key, 5) for key in subject.CASES})
            return {key: (10, 20, 30, 40) for key in keys}
        crop = subject.fixed_crop(cap, boxes, face=5)
        self.assertEqual(crop["origin"], [10, 20])
        self.assertEqual(subject.fixed_spec(cap, self.api, face=5).name, "CAT_Shield_Original_P96_F5")
        self.assertEqual(subject.fixed_spec(cap, self.api).name, "CAT_Shield_Original_P96_F0")
        for value in (True, False, -1, 8, 1., "5"):
            with self.assertRaisesRegex(RuntimeError, "facing0..7"): subject.validate_face(value)
        self.assertEqual([subject.validate_face(value) for value in range(8)], list(range(8)))

    def test_default_import_and_extraction_source_have_no_render_or_evaluation_call(self):
        tree = ast.parse((HERE / "shield_frozen_extract.py").read_bytes())
        calls = [ast.unparse(n.func) for n in ast.walk(tree) if isinstance(n, ast.Call)]
        self.assertNotIn("cap.render", calls); self.assertNotIn("bpy.ops.render.render", calls)
        self.assertFalse(any(c.endswith(("new_from_object", "evaluated_get", "to_mesh")) for c in calls))
        self.assertEqual(calls.count("staged.StagedNativeCapture.snapshot"), 1)
        self.assertEqual(subject.MAX_JOB_BYTES, 3 * 2**30)

    def test_shader_fields_dependency_is_pinned_before_start_and_frozen_import(self):
        tree = ast.parse((HERE / "shield_frozen_extract.py").read_bytes())
        main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main")
        extra = next(node for node in main.body if isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id == "extra" for target in node.targets))
        names = [node.value for node in extra.value.generators[0].iter.elts]
        self.assertEqual(names, ["shield_frozen_extract.py", "shield_response_probe.py", "frozen_pose.py",
            "frozen_shader_fields.py", "cycles_callback_probe.py", "variant_field_probe.py",
            "variant_materials.py", "native_node_groups.py"])
        pin = next(node for node in ast.walk(main) if isinstance(node, ast.Call) and ast.unparse(node.func) == "pin_sources")
        start = next(node for node in ast.walk(main) if isinstance(node, ast.Call) and ast.unparse(node.func) == "await_start")
        frozen_import = next(node for node in main.body if isinstance(node, ast.Import)
            and any(alias.name == "frozen_pose" for alias in node.names))
        self.assertEqual(ast.unparse(pin.keywords[0].value), "source_paths() + extra")
        self.assertLess(extra.lineno, pin.lineno); self.assertLess(pin.lineno, start.lineno)
        self.assertLess(start.lineno, frozen_import.lineno)

    def test_hard_job_budget_refuses_booleans_and_more_than_the_root_cpu_cap(self):
        self.assertEqual(subject.validate_budget(3 * 2**30), 3 * 2**30)
        for value in (True, False, 0, -1, 3 * 2**30 + 1, float(2**30)):
            with self.subTest(value=value), self.assertRaises(RuntimeError): subject.validate_budget(value)

    def test_cli_cannot_select_another_action_phase_invalid_facing_or_render(self):
        args = ["extract", "--", "--start-token", "unused", "--out", "unused", "--scratch", "unused",
            "--cache", "unused", "--metadata-oracle", "unused", "--source-ref", "unused"]
        for extra in (["--phase", "97"], ["--face", "8"], ["--face", "-1"], ["--action", "mace_walk"], ["--render"]):
            with self.subTest(extra=extra), patch.object(sys, "argv", args + extra), patch.object(sys, "stderr", io.StringIO()):
                with self.assertRaises(SystemExit) as raised: subject.main()
                self.assertEqual(raised.exception.code, 2)


class LifecycleTests(unittest.TestCase):
    def run_extract(self, *, build_fails=False, close_fails=False, face=0):
        cap, events = fixture(); original_crop = vars(cap.s.render).copy()
        @contextmanager
        def override(**kwargs):
            self.assertIs(kwargs["scene"], cap.s)
            yield
        class Observations:
            def __init__(self, *args): events.append("observations_open")
            def install(self): events.append("observations_install"); return {"complete": True}
            def close(self): events.append("observations_close"); return {"complete": True}
        test = self
        class Builder:
            def __init__(self, bpy, np, pose): events.append("builder_open")
            def build(self):
                events.append("builder_build")
                saved = json.loads((out / "SHIELD_FROZEN_EXTRACT.json").read_text())
                test.assertEqual(saved["stage"], "before_frozen_builder")
                test.assertEqual(len(saved["dependencies"]["mesh_objects"]), 38)
                test.assertTrue(all(saved["dependencies"]["scene_contract"]["original_guard_predicates"].values()))
                if build_fails: raise RuntimeError("Unsupported frozen node: GROUP")
                return {"complete": True}
            def write(self, path):
                events.append("builder_write"); return dict(schema="cat-frozen-pose-input/1",
                    file=dict(bytes=17, sha256="0" * 64), conservative_input_bytes=32)
            def close(self):
                events.append("builder_close")
                if close_fails: raise RuntimeError("Unresolved builder ownership")
                return {"complete": True}
        api = NS(FrozenBinding=Binding, FrozenCase=Case, FrozenPoseSpec=Pose, FrozenPoseBuilder=Builder)
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory); result = dict(errors=[], cleanup_errors=[])
            complete = subject.freeze_evaluated(cap, NS(context=NS(temp_override=override)), np, out, result,
                lambda name, **kw: events.append(name), api=api, observations_type=Observations,
                boxes=lambda *args: {key: (10, 20, 30, 40) for key in subject.CASES}, face=face)
            failure = (out / "FAILED.log").read_text() if (out / "FAILED.log").exists() else None
            return complete, result, events, vars(cap.s.render), original_crop, failure

    def test_native_write_and_builder_close_precede_observation_cleanup(self):
        complete, result, events, crop, original, _ = self.run_extract()
        self.assertTrue(complete); self.assertTrue(result["source_cleanup_allowed"])
        self.assertLess(events.index("observations_install"), events.index("builder_open"))
        self.assertLess(events.index("restore_single"), events.index(("facing", 0)))
        self.assertLess(events.index(("facing", 0)), events.index("builder_open"))
        self.assertLess(events.index("builder_write"), events.index("builder_close"))
        self.assertLess(events.index("builder_close"), events.index("observations_close"))
        self.assertEqual(crop, original)

    def test_face5_uses_existing_rotation_once_after_restore_before_builder(self):
        complete, result, events, crop, original, _ = self.run_extract(face=5)
        self.assertTrue(complete)
        self.assertEqual([value for value in events if isinstance(value, tuple)], [("facing", 5)])
        self.assertLess(events.index("restore_single"), events.index(("facing", 5)))
        self.assertLess(events.index(("facing", 5)), events.index("builder_open"))
        self.assertEqual(crop, original)

    def test_unsupported_graph_preserves_original_error_and_staged_numeric_receipt(self):
        complete, result, events, crop, original, failure = self.run_extract(build_fails=True)
        self.assertFalse(complete); self.assertIn("Unsupported frozen node", failure)
        self.assertNotIn("builder_write", events); self.assertIn("builder_close", events)
        self.assertIn("observations_close", events); self.assertEqual(crop, original)
        self.assertEqual(result["cleanup_errors"], [])

    def test_unresolved_builder_preserves_its_protected_source_state(self):
        complete, result, events, crop, original, failure = self.run_extract(build_fails=True, close_fails=True)
        self.assertFalse(complete); self.assertFalse(result["source_cleanup_allowed"])
        self.assertIn("Unsupported frozen node", failure)  # Primary failure survives later cleanup failure.
        self.assertNotIn("observations_close", events); self.assertNotEqual(crop, original)
        self.assertIn("builder_cleanup", result["cleanup_errors"][0])


class SceneDiagnosticTests(unittest.TestCase):
    def animation(self, *, drivers=(), tracks=(), action=None):
        return Native(action=action, drivers=drivers, nla_tracks=tracks)

    def test_each_failed_scene_predicate_is_reported_without_mutation(self):
        for field, predicate in (("library", "library_is_none"), ("animation_data", "animation_data_is_none"),
                                 ("sequence_editor", "sequence_editor_is_none"), ("view_layers", "exactly_one_view_layer")):
            cap, _ = fixture(); scene = cap.s
            value = self.animation() if field == "animation_data" else Native(strips=())
            if field == "view_layers": value = [Native(name="one"), Native(name="two")]
            setattr(scene, field, value)
            before = vars(scene).copy()
            report = subject.scene_contract(scene)
            self.assertFalse(report["original_guard_predicates"][predicate])
            self.assertEqual(sum(not v for v in report["original_guard_predicates"].values()), 1)
            self.assertEqual(vars(scene), before)
            self.assertIs(getattr(scene, field), value)

    def test_empty_animation_container_is_observed_and_failed_original_guard_still_rejects(self):
        cap, _ = fixture(); animation = cap.s.animation_data = self.animation()
        report = subject.scene_contract(cap.s)
        self.assertTrue(report["animation_data"]["present"])
        self.assertIsNone(report["animation_data"]["action"])
        self.assertEqual((report["animation_data"]["driver_count"], report["animation_data"]["nla_track_count"]), (0, 0))
        old = subprocess.check_output(["git", "show", "400321a3f316d42605ea429bd75d5d6ddadad745:runtime/cataphract-fast-export-20261102/frozen_pose.py"], cwd=HERE.parents[1])
        guard = next(node for node in ast.walk(ast.parse(old)) if isinstance(node, ast.Call)
            and any(isinstance(arg, ast.Constant) and arg.value == "Frozen Scene has unsupported library/animation/sequencer/layers" for arg in node.args))
        self.assertFalse(eval(compile(ast.Expression(guard.args[0]), "actual_failed_scene_guard", "eval"), dict(s=cap.s)))
        self.assertIs(cap.s.animation_data, animation)

    def test_driver_nla_and_sequencer_records_have_finite_row_and_string_bounds(self):
        cap, _ = fixture(); action = Native(name="action" * 100)
        curve = NS(data_path="x" * 1000, array_index=2)
        strip = Native(name="strip" * 100, action=action)
        track = Native(name="track" * 100, strips=[strip] * 1000)
        cap.s.animation_data = self.animation(drivers=[curve] * 1000, tracks=[track] * 1000, action=action)
        cap.s.sequence_editor = Native(strips=[strip] * 1000)
        report = subject.scene_contract(cap.s); animation = report["animation_data"]
        self.assertEqual((animation["driver_count"], animation["nla_track_count"]), (1000, 1000))
        self.assertEqual(len(animation["drivers"]), 8); self.assertEqual(len(animation["nla_tracks"]), 8)
        self.assertEqual(len(animation["nla_tracks"][0]["strips"]), 8)
        self.assertEqual(len(animation["drivers"][0]["data_path"]), 192)
        self.assertEqual(len(report["sequencer"]["strip_names"]), 8)
        self.assertLess(len(json.dumps(report)), 32 * 1024)

    def test_targeted_static_diagnostics_never_read_lazy_property_groups(self):
        class Trap(Native):
            def forbidden(self): raise AssertionError("Lazy property getter must not run")
            cycles = cycles_visibility = field = light_linking = property(forbidden)
        cap, _ = fixture(); pose = subject.fixed_spec(cap, MappingTests.api)
        for ob in (*pose.objects, *pose.lights, pose.scene.camera): ob.__class__ = Trap
        pose.scene.world.__class__ = Trap
        report = subject.static_contract(pose)
        self.assertEqual(len(report["mesh_objects"]), 38)
        self.assertEqual(len(report["lights"]), 2)
        self.assertEqual(report["unobserved_lazy_getters"], ["cycles", "cycles_visibility", "field", "light_linking"])

    def test_face_option_preserves_default_extraction_and_cleanup_contract(self):
        old = subprocess.check_output(["git", "show", "5c0614d398fffd28afe4f6d16c8c8cc5b5056c14:runtime/cataphract-fast-export-20261102/shield_frozen_extract.py"], cwd=HERE.parents[1])
        class DefaultFace(ast.NodeTransformer):
            def visit_FunctionDef(self, node):
                node = self.generic_visit(node)
                kept = [(arg, default) for arg, default in zip(node.args.kwonlyargs, node.args.kw_defaults) if arg.arg != "face"]
                node.args.kwonlyargs = [row[0] for row in kept]; node.args.kw_defaults = [row[1] for row in kept]
                node.body = [row for row in node.body if not (isinstance(row, ast.Assign) and
                    any(isinstance(target, ast.Name) and target.id == "face" for target in row.targets))]
                return node
            def visit_Name(self, node):
                return ast.Constant(0) if node.id == "face" and isinstance(node.ctx, ast.Load) else node
            def visit_Attribute(self, node):
                return ast.Constant(0) if isinstance(node.value, ast.Name) and node.value.id == "args" and node.attr == "face" else self.generic_visit(node)
            def visit_Expr(self, node):
                if isinstance(node.value, ast.Call) and any(isinstance(arg, ast.Constant) and arg.value == "--face" for arg in node.value.args): return None
                return self.generic_visit(node)
            def visit_Call(self, node):
                node = self.generic_visit(node); node.keywords = [kw for kw in node.keywords if kw.arg != "face"]
                if isinstance(node.func, ast.Name) and node.func.id == "validate_face": return node.args[0]
                if isinstance(node.func, ast.Name) and node.func.id == "str" and len(node.args) == 1 and isinstance(node.args[0], ast.Constant) and node.args[0].value == 0: return ast.Constant("0")
                return node
            def visit_BinOp(self, node):
                node = self.generic_visit(node)
                if isinstance(node.op, ast.Add) and isinstance(node.left, ast.Constant) and isinstance(node.right, ast.Constant) and isinstance(node.left.value, str) and isinstance(node.right.value, str): return ast.Constant(node.left.value + node.right.value)
                return node
        def contracts(source):
            tree = DefaultFace().visit(ast.parse(source))
            return {n.name: ast.dump(n, include_attributes=False) for n in tree.body
                    if isinstance(n, ast.FunctionDef) and n.name in ("main", "freeze_evaluated", "fixed_spec", "fixed_crop")}
        self.assertEqual(contracts(old), contracts((HERE / "shield_frozen_extract.py").read_bytes()))


class OutputContractTests(unittest.TestCase):
    def test_split_native_witness_keeps_full_lossless_payload_out_of8m_report(self):
        value = dict(schema="cat-frozen-pose-input/1", file=dict(bytes=62314883, sha256="e" * 64),
            conservative_input_bytes=287292835, case_fields={"base": {"controlled_large_field": "x" * (8 * 2**20)}})
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            reference = subject.write_frozen_input(out, value)
            self.assertGreater(reference["bytes"], subject.MAX_RECEIPT_BYTES)
            self.assertLess(reference["bytes"], subject.MAX_FROZEN_INPUT_BYTES)
            self.assertEqual(json.loads((out / reference["file"]).read_bytes()), value)
            import hashlib
            self.assertEqual(hashlib.sha256((out / reference["file"]).read_bytes()).hexdigest(), reference["sha256"])
            result = dict(complete=True, errors=[], cleanup_errors=[], stage="closed", frozen_input=reference)
            subject.publish_final(out, result)
            self.assertEqual(json.loads((out / "SHIELD_FROZEN_EXTRACT.json").read_bytes()), result)
            milestone = json.loads((out / "FINAL_MILESTONE.json").read_bytes())
            self.assertEqual(milestone["full_report_status"], "published")
            self.assertEqual(milestone["frozen_input"], reference)
            self.assertLess(milestone["full_report"]["bytes"], 2048)

    def test_actual_utf8_including_newline_bound_refuses_before_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory); path = out / "SHIELD_FROZEN_EXTRACT.json"
            path.write_bytes(b"prior")
            value = dict(field="abc")
            compact = json.dumps(value, separators=(",", ":"), allow_nan=False).encode()
            with patch.object(subject, "MAX_RECEIPT_BYTES", len(compact)), self.assertRaisesRegex(RuntimeError, "8MiB"):
                subject.publish(out, value)
            self.assertEqual(path.read_bytes(), b"prior")
            self.assertFalse(path.with_suffix(".pending").exists())

    def test_oversize_final_keeps_independent_closed_milestone_and_old_report(self):
        result = dict(complete=False, freeze_complete=True, stage="closed", errors=["primary failure"],
            cleanup_errors=["image failure"], source_cleanup_allowed=True,
            builder_cleanup=dict(complete=True), main_owner_bookend=dict(complete=True),
            image_bookend_after=dict(preserved=False, large_inventory=["omit"] * 1000),
            source_files={"source.py": {"bytes": 2, "sha256": "0" * 64}},
            execution_inputs=dict(bookends=[dict(unchanged=True)], last_failure=None),
            controlled_large_body="x" * 10000)
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory); path = out / "SHIELD_FROZEN_EXTRACT.json"; path.write_bytes(b"prior")
            with patch.object(subject, "MAX_RECEIPT_BYTES", 1024), self.assertRaisesRegex(RuntimeError, "8MiB"):
                subject.publish_final(out, result)
            row = json.loads((out / "FINAL_MILESTONE.json").read_bytes())
            self.assertEqual(row["full_report_status"], "failed")
            self.assertFalse(row["complete"]); self.assertEqual(row["errors"], result["errors"])
            self.assertEqual(row["cleanup_errors"], result["cleanup_errors"])
            self.assertEqual(row["image_bookend_after"], dict(preserved=False))
            self.assertEqual(row["source_files"], result["source_files"])
            self.assertEqual(path.read_bytes(), b"prior")

    def test_native_input_bound_and_existing_witness_are_fail_closed(self):
        value = dict(schema="cat-frozen-pose-input/1", file=dict(bytes=1), conservative_input_bytes=1)
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            with patch.object(subject, "MAX_FROZEN_INPUT_BYTES", 1), self.assertRaisesRegex(RuntimeError, "128MiB"):
                subject.write_frozen_input(out, value)
            self.assertFalse((out / "FROZEN_INPUT.json").exists())
            subject.write_frozen_input(out, value)
            before = (out / "FROZEN_INPUT.json").read_bytes()
            with self.assertRaisesRegex(RuntimeError, "Preserve existing"):
                subject.write_frozen_input(out, value)
            self.assertEqual((out / "FROZEN_INPUT.json").read_bytes(), before)


if __name__ == "__main__": unittest.main()
