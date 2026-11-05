"""Actual cleanup orchestration with named fake RNA/removal boundaries only."""
import ast
from pathlib import Path
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import bounded_mesh_cleanup as subject


class Mesh:
    def __init__(self, p):
        self.p = self.session_uid = p
        self.name, self.users, self.library = "mesh_"+str(p), 0, None
        self.use_fake_user = self.use_extra_user = False
    def as_pointer(self): return self.p


class IDs:
    def __init__(self):
        self.values, self.passes, self.removals = {}, 0, []
        self.remove_hook = None
    def __iter__(self):
        self.passes += 1
        return iter(tuple(self.values.values()))
    def get(self, name): return self.values.get(name)
    def add(self, value):
        self.values[value.name] = value
        return value
    def remove(self, mesh, *, do_unlink):
        if do_unlink is not False: raise AssertionError("Implicit native unlink")
        if self.remove_hook: self.remove_hook(mesh)
        self.values.pop(mesh.name)
        self.removals.append(mesh.p)


def fixture(count=33, *, provisional=False):
    bpy = NS(data=NS(meshes=IDs(), objects=IDs()))
    owned = {p: bpy.data.meshes.add(Mesh(p)) for p in range(1, count+1)}
    registered = {} if provisional else dict(owned)
    unregistered = {p: (m, m.session_uid) for p, m in owned.items()} if provisional else {}
    capture = NS(_owned={"meshes": registered}, _protected={"meshes": set()}, _parking=None)
    capture.protection_calls = 0
    def protected():
        capture.protection_calls += 1
        return set()
    capture._protected_geometry = protected
    identities = {p: subject.MeshIdentity.capture(mesh) for p, mesh in owned.items()}
    return bpy, capture, owned, unregistered, identities


class CleanupTests(unittest.TestCase):
    def run_cleanup(self, parts, **kwargs): return subject.retire_owned(*parts, **kwargs)

    def test_oversized_owned_map_refuses_before_materializing_keys(self):
        parts = list(fixture(513))
        class IterationBomb(dict):
            def __iter__(self): raise AssertionError("Oversized ownership map materialized")
        parts[2] = IterationBomb(parts[2])
        with self.assertRaisesRegex(RuntimeError, "bounded"):
            self.run_cleanup(parts)
        self.assertEqual(parts[0].data.meshes.removals, [])

    def test_selection_iterator_stops_at_first_over_limit(self):
        parts = fixture(1)
        consumed = []
        def selected():
            for ordinal in range(514):
                consumed.append(ordinal)
                yield 1
            raise AssertionError("Unbounded selection tail consumed")
        with self.assertRaisesRegex(RuntimeError, "bounded"):
            self.run_cleanup(parts, selected=selected())
        self.assertEqual(len(consumed), 513)
        self.assertEqual(parts[0].data.meshes.removals, [])

    def test_407_ids_need_one_combined_plus26_chunk_censuses_and_no_mesh_scan(self):
        parts = fixture(407)
        result = self.run_cleanup(parts)
        bpy, cap, owned, provisional, identities = parts
        self.assertTrue(result["complete"])
        self.assertEqual((result["ownership_censuses"], bpy.data.objects.passes, cap.protection_calls), (27, 27, 27))
        self.assertEqual(bpy.data.meshes.passes, 0)
        self.assertEqual((result["removed_meshes"], result["remaining_owned_ids"]), (407, 0))
        self.assertFalse(owned or provisional or identities or cap._owned["meshes"])

    def test_all_owned_census_finds_late_foreign_owner_before_first_delete(self):
        parts = fixture()
        bpy, cap, owned, _, _ = parts
        bpy.data.objects.add(NS(name="foreign", type="MESH", data=owned[33], as_pointer=lambda: 1000))
        # Explicit object-owner census catches even a corrupt users==0 fixture.
        with self.assertRaises(subject.MeshCleanupError) as raised:
            self.run_cleanup(parts)
        self.assertEqual(raised.exception.receipt["removed_meshes"], 0)
        self.assertEqual(len(owned), 33)
        self.assertFalse(bpy.data.meshes.removals)

    def test_foreign_injection_between_chunks_preserves_remaining_and_retry(self):
        parts = fixture()
        bpy, cap, owned, _, _ = parts
        def inject(receipt):
            if receipt["stage"] == "after_chunk" and receipt["removed_meshes"] == 16:
                holder = NS(name="foreign", type="MESH", data=owned[17], as_pointer=lambda: 1000)
                bpy.data.objects.add(holder)
        with self.assertRaises(subject.MeshCleanupError) as raised:
            self.run_cleanup(parts, checkpoint=inject)
        self.assertEqual((raised.exception.receipt["removed_meshes"], len(owned)), (16, 17))
        self.assertEqual(set(owned), set(range(17, 34)))
        bpy.data.objects.values.clear()  # Fixture owner removes its holder.
        self.assertEqual(self.run_cleanup(parts)["removed_meshes"], 17)

    def test_cancel_after_chunk_reports_exact16_and_retry17(self):
        parts = fixture()
        def cancel(receipt): return receipt["stage"] != "after_chunk"
        with self.assertRaisesRegex(subject.MeshCleanupError, "cancelled") as raised:
            self.run_cleanup(parts, checkpoint=cancel)
        self.assertEqual((raised.exception.receipt["removed_meshes"], raised.exception.receipt["remaining_owned_ids"]), (16, 17))
        self.assertEqual(self.run_cleanup(parts)["removed_meshes"], 17)

    def test_scalar_change_inside_chunk_refuses_next_id_without_unlink(self):
        for field, value in (("users", 1), ("use_fake_user", True), ("use_extra_user", True),
                ("library", object()), ("session_uid", 99), ("name", "renamed"), ("p", 99)):
            parts = fixture(2)
            bpy, cap, owned, _, _ = parts
            def mutate(mesh):
                if mesh.p == 1: setattr(owned[2], field, value)
            bpy.data.meshes.remove_hook = mutate
            with self.subTest(field=field), self.assertRaises(subject.MeshCleanupError) as raised:
                self.run_cleanup(parts)
            self.assertEqual(raised.exception.receipt["removed_meshes"], 1)
            self.assertEqual(set(owned), {2})

    def test_native_remove_failure_keeps_exact_partial_ledgers(self):
        parts = fixture(3)
        bpy, cap, owned, provisional, identities = parts
        def fail(mesh):
            if mesh.p == 2: raise RuntimeError("native removal fault")
        bpy.data.meshes.remove_hook = fail
        with self.assertRaisesRegex(subject.MeshCleanupError, "native removal fault") as raised:
            self.run_cleanup(parts)
        self.assertEqual(raised.exception.receipt["removed_ids"], [1])
        self.assertEqual(set(owned), {2, 3})
        self.assertEqual(set(cap._owned["meshes"]), set(identities))

    def test_delete_then_raise_is_reconciled_without_dereferencing_removed_wrapper(self):
        parts = fixture(3)
        bpy, cap, owned, _, _ = parts
        original = bpy.data.meshes.remove
        def delete_then_raise(mesh, *, do_unlink):
            original(mesh, do_unlink=do_unlink)
            mesh.as_pointer = lambda: (_ for _ in ()).throw(AssertionError("Freed RNA read"))
            raise RuntimeError("post-delete native error")
        bpy.data.meshes.remove = delete_then_raise
        with self.assertRaises(subject.MeshCleanupError) as raised:
            self.run_cleanup(parts)
        self.assertEqual(raised.exception.receipt["removed_ids"], [1])
        self.assertEqual(set(owned), {2, 3})
        self.assertEqual(raised.exception.receipt["uncertain_ids"], [])

    def test_rename_then_raise_is_not_mistaken_for_deletion(self):
        parts = fixture(1)
        bpy, cap, owned, _, _ = parts
        def rename_then_raise(mesh):
            bpy.data.meshes.values.pop(mesh.name)
            mesh.name = "still_live"
            bpy.data.meshes.add(mesh)
            raise RuntimeError("native rename fault")
        bpy.data.meshes.remove_hook = rename_then_raise
        with self.assertRaises(subject.MeshCleanupError) as raised:
            self.run_cleanup(parts)
        self.assertEqual(raised.exception.receipt["removed_meshes"], 0)
        self.assertEqual(set(owned), {1})

    def test_source_borrowed_parking_or_factory_protection_refuses_even_when_unused(self):
        for protection in ("source", "factory", "parking"):
            parts = fixture(1)
            bpy, cap, owned, _, _ = parts
            if protection == "source": cap._protected_geometry = lambda: {1}
            elif protection == "factory": cap._protected["meshes"] = {1}
            else: cap._parking = owned[1]
            with self.subTest(protection=protection), self.assertRaises(subject.MeshCleanupError):
                self.run_cleanup(parts)
            self.assertEqual(len(owned), 1)

    def test_provisional_copies_are_exactly_owned_and_foreign_ids_never_admitted(self):
        parts = fixture(2, provisional=True)
        self.assertEqual(self.run_cleanup(parts)["removed_meshes"], 2)
        parts = fixture(1)
        bpy, cap, owned, provisional, identities = parts
        cap._owned["meshes"].clear()
        with self.assertRaises(subject.MeshCleanupError): self.run_cleanup(parts)
        provisional[1] = (owned[1], 99)
        with self.assertRaises(subject.MeshCleanupError): self.run_cleanup(parts)
        self.assertEqual(len(owned), 1)

    def test_deadline_stops_between_removals_without_false_complete(self):
        parts = fixture(3)
        ticks = [0.]
        def tick(): return ticks[0]
        parts[0].data.meshes.remove_hook = lambda mesh: ticks.__setitem__(0, ticks[0]+1.)
        with self.assertRaisesRegex(subject.MeshCleanupError, "deadline") as raised:
            self.run_cleanup(parts, clock=tick, deadline=1.)
        self.assertEqual((raised.exception.receipt["removed_meshes"], raised.exception.receipt["remaining_owned_ids"]), (1, 2))
        self.assertFalse(raised.exception.receipt["complete"])

    def test_checkpoint_receipts_are_detached_and_never_run_inside_scalar_remove_pair(self):
        parts = fixture(17)
        reports = []
        result = self.run_cleanup(parts, checkpoint=lambda row: reports.append(row))
        self.assertEqual(reports[0]["removed_ids"], [])
        self.assertEqual(result["removed_ids"], list(range(1, 18)))
        self.assertEqual([row["stage"] for row in reports],
            ["before_preflight", "before_chunk", "after_chunk", "before_chunk", "after_chunk"])

    def test_real_hybrid_preflight_computes_protection_once_for_whole_selection(self):
        path = Path(__file__).with_name("hybrid_batch.py")
        tree = ast.parse(path.read_text(encoding="utf8"))
        methods = [node for parent in tree.body if isinstance(parent, ast.ClassDef)
            for node in parent.body if isinstance(node, ast.FunctionDef)
            and node.name in ("_preflight_meshes", "_mesh_owners")]
        namespace = dict(ownership=subject.ownership, bpy=fixture(1)[0])
        exec(compile(ast.Module(body=methods, type_ignores=[]), str(path), "exec"), namespace)
        parts = fixture(407)
        bpy, cap, owned, _, _ = parts
        namespace["bpy"] = bpy
        cap.sources = cap.clones = {}
        cap._slots = []
        cap._mesh_owners = namespace["_mesh_owners"].__get__(cap)
        namespace["_preflight_meshes"](cap, list(owned.values()), allow_slots=False)
        self.assertEqual((cap.protection_calls, bpy.data.objects.passes), (1, 1))


class ArenaLeaseTests(unittest.TestCase):
    def test_partial_close_prunes_only_retired_roots_and_keeps_source_lease_until_retry(self):
        import numpy as np
        from full_catalogue_probe import CaptureCloseLease
        from pose_fanout import CohortPlan, FanoutArena
        from test_pose_fanout import make_capture
        cap, bpy = make_capture(source_count=1); cap.snapshot(96)
        arena = FanoutArena(cap, bpy, np, CohortPlan(cap, tuple(cap.base_cases)), "a"*64)
        source = next(iter(cap.clones.values())).data
        for ordinal in range(33):
            mesh = arena.own_copy(source)
            (arena.references if ordinal < 17 else arena.cohorts)[str(ordinal)] = mesh
        arena.reference_endpoint = NS(meshes=dict(arena.references))
        arena.reference_sender = arena.reference_receiver = object()
        arena.clients = {"client": (NS(meshes=dict(arena.cohorts)), object())}
        lease = CaptureCloseLease(cap); lease.attach(arena)
        arena.cleanup_checkpoint = lambda row: row["stage"] != "after_chunk"
        with self.assertRaises(subject.MeshCleanupError): lease.release()
        self.assertEqual((len(arena.owned), len(arena.references), len(arena.cohorts)), (17, 1, 16))
        self.assertIsNone(arena.reference_endpoint)
        self.assertFalse(arena.clients)
        self.assertFalse(arena.closed)
        with self.assertRaisesRegex(RuntimeError, "cleanup deferred"): cap.close()
        with self.assertRaisesRegex(RuntimeError, "closing"): arena.own_copy(source)
        arena.cleanup_checkpoint = None
        self.assertTrue(lease.release()["python_roots_released"])
        self.assertTrue(arena.closed)
        self.assertFalse(arena.references or arena.cohorts or arena.clients)
        self.assertTrue(arena.close()["already_closed"])
        cap.close()


if __name__ == "__main__": unittest.main()
