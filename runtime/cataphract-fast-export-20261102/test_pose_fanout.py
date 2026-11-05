"""Controlled source/foreach lifecycle boundaries, never Blender emulation."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np

import pose_fanout as subject
import pose_fanout_probe as worker
from render_catalog import RenderPiece
from test_pose_mesh_fields import Mesh


class ID:
    next_id = 100000
    def __init__(self, name, **values):
        ID.next_id += 1
        self.name, self.p, self.session_uid = name, ID.next_id, ID.next_id
        self.__dict__.update(values)
    def as_pointer(self): return self.p


class IDs:
    def __init__(self): self.values = {}
    def __iter__(self): return iter(tuple(self.values.values()))
    def get(self, name): return self.values.get(name)
    def add(self, value):
        if value.name in self.values: raise AssertionError("Fixture native name collision")
        self.values[value.name] = value
        return value
    def remove(self, value, **options):
        assert self.values.pop(value.name) is value


class ProtocolMesh(Mesh):
    """Array getter/setter fixture; caches/custom-normal math are not simulated."""
    next_id = 200000
    native = None
    def __init__(self):
        ProtocolMesh.next_id += 1
        super().__init__(ProtocolMesh.next_id)
    def copy(self):
        value = copy.deepcopy(self)
        ProtocolMesh.next_id += 1
        value.p = value.session_uid = ProtocolMesh.next_id
        value.name = "mesh_"+str(value.p)
        value.users = 0
        value.materials = list(self.materials)
        value.vertices.writes.clear()
        self.native.data.meshes.add(value)
        return value


class Capture:
    """Owns a replaceable input snapshot; actual rig/native guards are outside."""
    def __init__(self, native, *, source_count=170, source_failure=False, schema_failure=False):
        self.native, self.source_count = native, source_count
        self.source_failure, self.schema_failure = source_failure, schema_failure
        self.full_source = True
        self.names = tuple("logical_"+str(i).zfill(3) for i in range(source_count))
        self.sources = dict.fromkeys(self.names, object())
        self.clones = {}
        self._owned = {"meshes": {}}
        self._protected, self._parking = {"meshes": set()}, None
        self.base_cases = {"case_"+str(i).zfill(2): dict(role="core", objects=set(), groups={}, slots={}) for i in range(74)}
        self.mat_a = ID("Mat_A", node_tree=NS(nodes=[]))
        self.mat_b = ID("Mat_B", node_tree=NS(nodes=[]))
        self.close_calls = 0
        self.phase, self.face = None, None
        for i in range(min(162, source_count)):
            case = self.base_cases["case_"+str(i % 74).zfill(2)]
            self.add_case(case, self.names[i], self.mat_a)
        for i in range(min(75, source_count)):
            case = self.base_cases["case_"+str((i+1) % 74).zfill(2)]
            self.add_case(case, self.names[i], self.mat_b)
        self.cases = dict(self.base_cases)
        self.cases.update({"shadow_"+str(i): {} for i in range(4)})
        self.render_catalog = NS(pieces=self.pieces)
        self.coordinates, self.coordinate_matrices = {}, {}
        self.cam = NS(W=768, H=768, px=384, py=128, ppm=96., pivot_check=[384., 128.],
            R=np.array([1., 0., 0.]), U=np.array([0., 1., 0.]), D=np.array([0., 0., -1.]),
            C=np.array([0., 0., 3.]), right=(1., 0., 0.), up=(0., 1., 0.), d=(0., 0., -1.),
            loc=(0., 0., 3.), ground=(0., 0., 0.))
        self.cohort_coordinate_calls = 0

    def add_case(self, case, name, material):
        case["objects"].add(name); case["groups"][name] = "core"; case["slots"][name] = (material,)

    def pieces(self, case_key, entry):
        case = self.base_cases[case_key]
        return tuple(RenderPiece(name, self.clones[name], name, tuple(case["slots"][name]), True,
            name, ((name, tuple(m.as_pointer() for m in case["slots"][name])),)) for name in sorted(case["objects"]))

    def snapshot(self, frame):
        for ob in tuple(self.clones.values()):
            self.native.data.objects.remove(ob)
            ob.data.users -= 1
            self.native.data.meshes.remove(ob.data)
        self.clones = {}
        self.points, self.triangles, self.matrices, self._prototypes = {}, {}, {}, {}
        for i, name in enumerate(self.names):
            mesh = self.native.data.meshes.add(ProtocolMesh())
            mesh.materials = [self.mat_a]
            mesh.vertices.fields["co"][0, 0] = np.float32(.25 if frame == 97 else 0.)
            if self.schema_failure and frame == 97 and i == 0:
                mesh.attributes["UVMap"].domain = "POINT"
            mesh.update()
            mesh.users = 1
            ob = self.native.data.objects.add(ID(name, data=mesh))
            self.clones[name] = ob
            self.points[name] = mesh.vertices.fields["co"].astype("<f8")
            self.triangles[name] = mesh.loop_triangles.fields["vertices"].astype("<i4")
            self.matrices[name] = np.eye(4, dtype=np.float32)
            proto = {key: (0., 0., 0.) for key in worker_frame_transforms()}
            proto.update(rotation_mode="XYZ", rotation_quaternion=(1., 0., 0., 0.),
                rotation_axis_angle=(0., 0., 0., 1.), delta_rotation_quaternion=(1., 0., 0., 0.),
                scale=(1., 1., 1.), delta_scale=(1., 1., 1.))
            self._prototypes[name] = proto
        self.phase, self.face = frame, None

    def _own(self, kind, mesh):
        assert kind == "meshes" and mesh.as_pointer() not in self._owned[kind]
        self._owned[kind][mesh.as_pointer()] = mesh
        return mesh

    def _preflight_meshes(self, meshes, *, allow_slots):
        assert allow_slots is False
        for mesh in meshes:
            assert self._owned["meshes"].get(mesh.as_pointer()) is mesh
            assert self.native.data.meshes.get(mesh.name) is mesh and mesh.users == 0

    def _protected_geometry(self):
        return {ob.data.as_pointer() for ob in self.clones.values()}

    def _coordinate_attributes(self, name, mesh, case):
        # Coordinate numeric math is the maintained caller's API, not emulated.
        self.cohort_coordinate_calls += 1

    def verify(self):
        if self.source_failure and self.cohort_coordinate_calls:
            raise RuntimeError("Original source preservation failed")
        return dict(original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged=True)

    def close(self):
        assert not self._owned["meshes"], "Cannot close source while borrower meshes remain"
        self.close_calls += 1
        return dict(complete=True)


def worker_frame_transforms():
    from full_catalogue_probe import FRAME_TRANSFORMS
    return FRAME_TRANSFORMS


def make_capture(**options):
    native = NS(data=NS(meshes=IDs(), objects=IDs()))
    ProtocolMesh.native = native
    cap = Capture(native, **options)
    return cap, native


def fake_witness(mesh, np):
    # Controlled field-read boundary. The REAL maintained witness and Blender
    # behavior must pass Root's native gate before any native qualification.
    from pose_mesh_fields import MeshFieldEndpoint
    return MeshFieldEndpoint({"mesh": mesh}, validate=lambda mapping: True, roots="f"*64).frame().digest


def fake_material_roots(cap, plan):
    # Native complete tree/image witness remains a separately named boundary.
    return dict(sha256=subject.digest([(row.key, row.material_ids) for row in plan.cohorts]), materials=2, images=0)


class CensusTests(unittest.TestCase):
    def test_actual_full_scope_shape_counts_shadow_only_sources_and_stable_cross_pose_keys(self):
        cap, native = make_capture(); cap.snapshot(96)
        plan = subject.CohortPlan(cap, tuple(cap.base_cases))
        self.assertEqual((len(plan.sources), len(plan.covered), len(plan.cohorts), len(plan.source_only)), (170, 162, 237, 8))
        old = {name: ob.data.as_pointer() for name, ob in cap.clones.items()}
        cap.snapshot(97)
        self.assertTrue(all(cap.clones[name].data.as_pointer() != p for name, p in old.items()))
        self.assertTrue(plan.validate_current(cap)["complete"])
        with self.assertRaises(TypeError): plan.by_key["x"] = object()

    def test_material_identity_or_logical_coordinate_recipe_change_refuses_reuse(self):
        for failure in ("materials", "coordinate", "prototype"):
            cap, native = make_capture(); cap.snapshot(96)
            plan = subject.CohortPlan(cap, tuple(cap.base_cases))
            if failure == "materials":
                cap.mat_a.p += 1
            else:
                original = cap.render_catalog.pieces
                def changed(case, entry):
                    rows = list(original(case, entry))
                    first = rows[0]
                    rows[0] = RenderPiece(first.key, first.prototype if failure == "coordinate" else object(),
                        first.facing_anchor, first.materials, first.camera_visible,
                        "other" if failure == "coordinate" else first.coordinate_source, first.logical_assignments)
                    return rows
                cap.render_catalog.pieces = changed
            with self.subTest(failure=failure), self.assertRaises(RuntimeError): plan.validate_current(cap)

    def test_separate_auxiliary_fields_are_original_typed_exact_and_bounded(self):
        cap, native = make_capture(); cap.snapshot(96)
        first = subject.auxiliary_receipt(cap, np)
        cap.points[cap.names[0]][0, 0] = np.nextafter(0., 1.)
        changed = subject.auxiliary_receipt(cap, np)
        self.assertNotEqual(first["sha256"], changed["sha256"])
        cap.points[cap.names[0]] = cap.points[cap.names[0]].astype(np.float32)
        with self.assertRaisesRegex(RuntimeError, "original CPU"): subject.auxiliary_receipt(cap, np)
        cap.snapshot(96)
        with patch.object(subject, "MAX_AUX_BYTES", 1), self.assertRaisesRegex(RuntimeError, "96MiB"):
            subject.auxiliary_receipt(cap, np)

    def test_oversized_auxiliary_array_refuses_before_finite_mask_or_payload_copy(self):
        cap, native = make_capture(); cap.snapshot(96)
        small = np.zeros((1, 3), dtype="<f8")
        cap.points[cap.names[0]] = np.lib.stride_tricks.as_strided(small,
            shape=(subject.MAX_AUX_BYTES//24+1, 3), strides=(0, 8))
        with patch.object(np, "isfinite", side_effect=AssertionError("Oversized finite-mask allocation")), \
                self.assertRaisesRegex(RuntimeError, "96MiB"):
            subject.auxiliary_receipt(cap, np)


class LifecycleTests(unittest.TestCase):
    def experiment(self, cap, folder):
        return worker.RealPoseExperiment(cap, folder, tuple(cap.base_cases), {96: 96, 97: 97}, np, None, None,
            lambda *a, **k: None, mode="pbr2x", expected_job_bytes=worker.MAX_JOB_BYTES)

    def test_actual_three_phase_controller_all170_237_and_source_ack_after_full_closure(self):
        import frozen_pose
        cap, native = make_capture()
        cleanup_publications = []
        original_publish = worker.publish
        def observe(path, value):
            if "fanout_cleanup" in value and value["fanout_cleanup"].get("complete") is False:
                cleanup_publications.append(value["complete"])
            return original_publish(path, value)
        with tempfile.TemporaryDirectory() as folder, patch.dict("sys.modules", {"bpy": native}), \
                patch.object(frozen_pose, "_mesh", side_effect=fake_witness), \
                patch.object(subject, "cohort_material_roots", side_effect=fake_material_roots), \
                patch.object(worker, "publish", side_effect=observe):
            result = self.experiment(cap, folder).run()
        self.assertTrue(result["complete"], result.get("traceback"))
        self.assertTrue(cleanup_publications)
        self.assertFalse(any(cleanup_publications), "Partial cleanup was durably published as overall complete")
        self.assertEqual([r["phase"] for r in result["poses"]], [96, 97, 96])
        self.assertTrue(all(r["cohorts"]["cohorts"] == 237 and r["complete"] for r in result["poses"]))
        self.assertTrue(all(r.get("reference_delta", {"sender_acknowledged": True})["sender_acknowledged"] for r in result["poses"]))
        self.assertEqual(result["fanout_cleanup"]["removed_meshes"], 407)
        self.assertEqual(cap._owned["meshes"], {})
        self.assertEqual(len(tuple(native.data.meshes)), 170)
        self.assertEqual(cap.close()["complete"], True)

    def test_source_preservation_failure_never_exposes_phase_success_and_closes_borrower(self):
        import frozen_pose
        cap, native = make_capture(source_failure=True)
        with tempfile.TemporaryDirectory() as folder, patch.dict("sys.modules", {"bpy": native}), \
                patch.object(frozen_pose, "_mesh", side_effect=fake_witness), \
                patch.object(subject, "cohort_material_roots", side_effect=fake_material_roots):
            result = self.experiment(cap, folder).run()
        self.assertFalse(result["complete"])
        self.assertFalse(result["poses"][0]["complete"])
        self.assertEqual(result["fanout_cleanup"]["remaining_owned_ids"], 0)
        self.assertEqual(cap._owned["meshes"], {})
        cap.close()

    def test_actual_domain_schema_change_refuses_before_reference_update(self):
        import frozen_pose
        cap, native = make_capture(schema_failure=True)
        with tempfile.TemporaryDirectory() as folder, patch.dict("sys.modules", {"bpy": native}), \
                patch.object(frozen_pose, "_mesh", side_effect=fake_witness), \
                patch.object(subject, "cohort_material_roots", side_effect=fake_material_roots):
            result = self.experiment(cap, folder).run()
        self.assertFalse(result["complete"])
        self.assertTrue(result["poses"][0]["complete"])
        self.assertFalse(result["poses"][1]["complete"])
        self.assertNotIn("reference_delta", result["poses"][1])
        self.assertTrue(any("schema changed" in error for error in result["errors"]))
        self.assertEqual(cap._owned["meshes"], {})

    def test_partial_cohort_failure_withholds_source_sender_ack_and_exact_cleanup(self):
        import frozen_pose
        cap, native = make_capture()
        original = subject.FanoutArena.refresh_cohorts
        pending = []
        def fail(arena, phase):
            if phase == 97:
                pending.append(arena.reference_sender.pending)
                raise RuntimeError("cohort fault before whole-phase acknowledgement")
            return original(arena, phase)
        with tempfile.TemporaryDirectory() as folder, patch.dict("sys.modules", {"bpy": native}), \
                patch.object(frozen_pose, "_mesh", side_effect=fake_witness), \
                patch.object(subject, "cohort_material_roots", side_effect=fake_material_roots), \
                patch.object(subject.FanoutArena, "refresh_cohorts", fail):
            result = self.experiment(cap, folder).run()
        self.assertFalse(result["complete"])
        self.assertIsNotNone(pending[0])
        self.assertFalse(result["poses"][1]["reference_delta"]["sender_acknowledged"])
        self.assertEqual(cap._owned["meshes"], {})

    def test_failed_pool_registration_retires_verified_new_mesh_before_source_close(self):
        for after_registration in (False, True):
            cap, native = make_capture(); cap.snapshot(96)
            plan = subject.CohortPlan(cap, tuple(cap.base_cases))
            arena = subject.FanoutArena(cap, native, np, plan, "a"*64)
            original = cap._own
            def refuse(kind, mesh):
                if after_registration: original(kind, mesh)
                raise RuntimeError("injected registration failure")
            cap._own = refuse
            with self.assertRaisesRegex(RuntimeError, "registration failure"):
                arena.own_copy(cap.clones[cap.names[0]].data)
            self.assertEqual(len(arena.owned), 1)
            self.assertTrue(arena.close()["complete"])
            self.assertEqual(arena.unregistered, {})
            self.assertEqual(cap._owned["meshes"], {})
            self.assertEqual(len(tuple(native.data.meshes)), 170)
            cap.close()

    def test_unexpected_used_new_copy_is_owned_before_refusal_and_keeps_source_gate(self):
        from full_catalogue_probe import CaptureCloseLease
        cap, native = make_capture(); cap.snapshot(96)
        plan = subject.CohortPlan(cap, tuple(cap.base_cases))
        arena = subject.FanoutArena(cap, native, np, plan, "a"*64)
        lease = CaptureCloseLease(cap); lease.attach(arena)
        source = cap.clones[cap.names[0]].data
        original = source.copy
        def unexpectedly_used():
            new = original(); new.users = 1
            return new
        source.copy = unexpectedly_used
        with self.assertRaises(RuntimeError): arena.own_copy(source)
        self.assertEqual(len(arena.owned), 1)
        self.assertEqual(len(arena.unregistered), 1)
        with self.assertRaises(RuntimeError): lease.release()
        self.assertFalse(arena.closed)
        with self.assertRaisesRegex(RuntimeError, "cleanup deferred"): cap.close()
        self.assertEqual(cap.close_calls, 0)

    def test_failed_material_root_bookend_withholds_phase_sender_ack(self):
        import frozen_pose
        cap, native = make_capture()
        def roots(cap, plan):
            result = fake_material_roots(cap, plan)
            if cap.phase == 97 and cap.cohort_coordinate_calls >= 474:
                result["sha256"] = "f"*64
            return result
        with tempfile.TemporaryDirectory() as folder, patch.dict("sys.modules", {"bpy": native}), \
                patch.object(frozen_pose, "_mesh", side_effect=fake_witness), \
                patch.object(subject, "cohort_material_roots", side_effect=roots):
            result = self.experiment(cap, folder).run()
        self.assertFalse(result["complete"])
        self.assertEqual(result["poses"][1]["cohorts"]["cohorts"], 237)
        self.assertFalse(result["poses"][1]["reference_delta"]["sender_acknowledged"])
        self.assertEqual(cap._owned["meshes"], {})

    def test_foreign_owner_during_close_keeps_source_borrower_gate_installed(self):
        import frozen_pose
        cap, native = make_capture()
        original = subject.FanoutArena.close
        def refuse(arena):
            next(iter(arena.owned.values())).users = 1
            return original(arena)
        with tempfile.TemporaryDirectory() as folder, patch.dict("sys.modules", {"bpy": native}), \
                patch.object(frozen_pose, "_mesh", side_effect=fake_witness), \
                patch.object(subject, "cohort_material_roots", side_effect=fake_material_roots), \
                patch.object(subject.FanoutArena, "close", refuse):
            result = self.experiment(cap, folder).run()
        self.assertFalse(result["complete"])
        self.assertTrue(result["cleanup_errors"])
        with self.assertRaisesRegex(RuntimeError, "cleanup deferred"):
            cap.close()
        self.assertEqual(cap.close_calls, 0)


class EntryTests(unittest.TestCase):
    def test_actual_isolated_worker_reaches_source_pin_before_start_native_or_outputs(self):
        import os
        environment = dict(os.environ)
        environment.pop("PYTHONPATH", None); environment.pop("PYTHONHOME", None)
        code = "import runpy,sys; worker=sys.argv.pop(1); runpy.run_path(worker,run_name='__main__')"
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            root = Path(worker.__file__).resolve().parents[2]
            work = root/"_work/cataphract-fast-export-20261102"
            native_work = root/"_work/cataphract-full-variants-20261028"
            unique = "pose_fanout_cold_test_"+directory.name
            out, scratch = work/unique, native_work/unique
            result = subprocess.run([sys.executable, "-I", "-B", "-c", code, str(Path(worker.__file__).resolve()),
                "--", "--source-ref", "invalid", "--start-token", str(directory/"START.json"),
                "--out", str(out), "--scratch", str(scratch), "--full-inventory"],
                cwd=directory, env=environment, capture_output=True, text=True, timeout=20)
            self.assertEqual(list(directory.iterdir()), [])
            self.assertFalse(out.exists()); self.assertFalse(scratch.exists())
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("ModuleNotFoundError", result.stderr)
        self.assertIn("A complete committed source reference is required", result.stderr)

    def test_original_cpu_job_cap_refuses_before_actor_constructor(self):
        for limit in (True, 0, worker.MAX_JOB_BYTES+1):
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder)/"START.json"
                path.write_text(json.dumps(dict(jobCommitLimitBytes=limit)))
                with self.assertRaises(RuntimeError): worker.start_budget(path)


if __name__ == "__main__": unittest.main()
