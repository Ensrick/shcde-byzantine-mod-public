"""Actual codec/transaction controls; FakeTarget is the named native boundary.

These tests do not claim Blender normal recomputation, renderer ownership or
sprite fidelity. They prove exact transport, admission, rollback and sequencing.
"""
import dataclasses
import io
import json
from pathlib import Path
import struct
import subprocess
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pose_update_channel as subject


ROOTS = "a" * 64


def f32(*values):
    return struct.pack("<" + "f"*len(values), *values)


def frame(x=1., *, topology=0, roots=ROOTS, bad_normals=False):
    specs = tuple(sorted((
        subject.FieldSpec("mesh/position", "<f4", (1, 3), "mutable", "POINT", "FLOAT_VECTOR"),
        subject.FieldSpec("mesh/corner_normals", "<f4", (1, 3), "derived", "CORNER", "FLOAT_VECTOR"),
        subject.FieldSpec("mesh/UVMap", "<f4", (1, 2), "mutable", "CORNER", "FLOAT2"),
        subject.FieldSpec("mesh/CAT_Native_Coord_123456", "<f4", (1, 3), "mutable", "POINT", "FLOAT_VECTOR"),
        subject.FieldSpec("mesh/material_index", "<i4", (1,), "mutable", "FACE", "INT"),
        subject.FieldSpec("mesh/triangle", "<i4", (3,), "topology", "FACE", "INT_VECTOR"),
        subject.FieldSpec("mesh/color", "<f4", (1, 4), "mutable", "CORNER", "FLOAT_COLOR"),
        subject.FieldSpec("object/matrix_world", "<f8", (4, 4), "mutable", "OBJECT", "FLOAT4X4"),
    ), key=lambda s:s.name))
    values = {"mesh/position": f32(x, 2., 3.),
        "mesh/corner_normals": f32(-9. if bad_normals else x, 2., 3.),
        "mesh/UVMap": f32(.25, .75),
        "mesh/CAT_Native_Coord_123456": f32(x, 7., 8.),
        "mesh/material_index": struct.pack("<i", 0),
        "mesh/color": f32(1.,0.,0.,1.),
        "mesh/triangle": struct.pack("<iii", 0, 1, topology),
        "object/matrix_world": struct.pack("<16d", *([1., 0., 0., 0.]*4))}
    return subject.PoseFrame(specs, values, roots)


class FakeTarget:
    """Controlled public-native adapter boundary, not an emulation of Blender."""
    def __init__(self, first):
        self.values = dict(first.values)
        self.owned = True
        self.writes, self.reads, self.flushes = [], [], []
        self.fail_write_once = False
        self.break_rollback = False

    def guard(self):
        return self.owned

    def read(self, name):
        self.reads.append(name)
        return self.values[name]

    def write(self, name, data):
        self.writes.append(name)
        if self.break_rollback:
            raise RuntimeError("controlled native writer unavailable")
        self.values[name] = data
        if self.fail_write_once:
            self.fail_write_once = False
            raise RuntimeError("controlled failure after actual mutation")

    def flush(self, names):
        self.flushes.append(names)
        # Named deterministic derived-field boundary; no Blender inference.
        self.values["mesh/corner_normals"] = self.values["mesh/position"]


class FrameTests(unittest.TestCase):
    def test_validation_masks_are_chunk_bounded(self):
        import numpy as np
        actual=np.isfinite
        sizes=[]
        def observe(values):
            sizes.append(values.size)
            return actual(values)
        spec=subject.FieldSpec("bool","|b1",(3*subject.VALIDATION_SCRATCH_BYTES,),"mutable","POINT","BOOLEAN")
        with patch.object(np,"isfinite",observe):
            subject.check_bytes(spec,b"\x01"*spec.bytes)
        self.assertEqual(len(sizes),3)
        self.assertLessEqual(max(sizes),subject.VALIDATION_SCRATCH_BYTES)

    def test_frame_payload_maps_and_seals_cannot_change_after_validation(self):
        value=frame()
        for name in ("values", "seals", "by_name"):
            with self.subTest(name=name), self.assertRaises(TypeError):
                getattr(value,name)["mesh/position"]=b"changed"
        with self.assertRaises(dataclasses.FrozenInstanceError): value.digest="0"*64

    def test_complete_exact_fields_preserve_coordinate_names_and_immutable_bytes(self):
        first = frame()
        self.assertIn("mesh/CAT_Native_Coord_123456", first.values)
        source = dict(first.values)
        second = subject.PoseFrame(first.specs, source, ROOTS)
        source.clear()
        self.assertEqual(first.digest, second.digest)
        self.assertIs(first.values["mesh/position"], second.values["mesh/position"])

    def test_missing_duplicate_unsorted_wrong_layout_and_nonfinite_refuse(self):
        first = frame()
        for specs, values in ((first.specs[::-1], first.values),
                (first.specs+(first.specs[-1],), first.values),
                (first.specs, {k:v for k,v in first.values.items() if k!="mesh/UVMap"}),
                (first.specs, dict(first.values, **{"mesh/UVMap": b"bad"})),
                (first.specs, dict(first.values, **{"mesh/position": f32(float("nan"), 0., 0.)}))):
            with self.subTest(specs=len(specs)), self.assertRaises(ValueError):
                subject.PoseFrame(specs, values, ROOTS)
        with self.assertRaises(ValueError):
            subject.FieldSpec("huge", "<f4", (subject.MAX_FIELD_BYTES,), "mutable", "POINT", "FLOAT")
        spec = subject.FieldSpec("bool", "|b1", (1,), "mutable", "POINT", "BOOLEAN")
        with self.assertRaises(ValueError): subject.PoseFrame((spec,), {"bool": b"\x02"}, ROOTS)

    def test_topology_schema_or_immutable_roots_require_new_segment(self):
        sender = subject.PoseSender(frame())
        for changed in (frame(topology=1), frame(roots="b"*64)):
            with self.assertRaises(subject.RebuildRequired): sender.prepare(changed, "walk:97")
            self.assertIsNone(sender.pending)
            self.assertEqual(sender.sequence, 0)

    def test_equal_sized_native_domain_or_attribute_kind_change_requires_rebuild(self):
        initial=frame()
        for name,change in (("mesh/position",dict(domain="CORNER")),
                ("mesh/color",dict(native_type="QUATERNION"))):
            specs=tuple(dataclasses.replace(s,**change) if s.name==name else s for s in initial.specs)
            changed=subject.PoseFrame(specs,dict(initial.values),ROOTS)
            sender=subject.PoseSender(initial)
            with self.subTest(name=name),self.assertRaises(subject.RebuildRequired):
                sender.prepare(changed,"walk:97")
            self.assertIsNone(sender.pending)
            self.assertEqual(sender.sequence,0)
        for change in (dict(domain="UNKNOWN"),dict(native_type="")):
            with self.assertRaises(ValueError):dataclasses.replace(initial.specs[0],**change)


class WireTests(unittest.TestCase):
    def delta(self):
        return subject.PoseSender(frame()).prepare(frame(2.), "lance_walk:97")

    def test_actual_wire_roundtrip_and_short_reads_writes(self):
        delta = self.delta()
        class ShortWrite(io.BytesIO):
            def write(self, data): return super().write(data[:3])
        class ShortRead(io.BytesIO):
            def read(self, count=-1): return super().read(min(count, 2))
        output = ShortWrite()
        subject.write_delta(output, delta)
        result = subject.read_delta(ShortRead(output.getvalue()))
        self.assertEqual(result, delta)

    def test_truncation_corruption_wrong_magic_and_oversized_header_refuse(self):
        output = io.BytesIO()
        subject.write_delta(output, self.delta())
        raw = output.getvalue()
        for broken in (raw[:3], raw[:-1], raw[:-1]+bytes([raw[-1]^1]), b"BAD!"+raw[4:],
                subject.PREFIX.pack(subject.MAGIC, subject.MAX_HEADER_BYTES+1)):
            with self.subTest(length=len(broken)), self.assertRaises(ValueError):
                subject.read_delta(io.BytesIO(broken))

    def test_declared_payload_limit_checked_before_reading_data(self):
        delta = self.delta()
        header = subject.canonical(dict(sequence=delta.sequence, pose=delta.pose, schema=delta.schema,
            before=delta.before, after=delta.after,
            fields=[[str(i),subject.MAX_FIELD_BYTES,"0"*64] for i in range(3)]))
        raw = subject.PREFIX.pack(subject.MAGIC,len(header))+header
        with self.assertRaisesRegex(ValueError, "payload exceeds"):
            subject.read_delta(io.BytesIO(raw))


class TransactionTests(unittest.TestCase):
    def make(self, *, limit=subject.MAX_TRANSACTION_BYTES):
        first = frame()
        sender, target = subject.PoseSender(first), FakeTarget(first)
        receiver = subject.PoseReceiver(first, target, transaction_bytes=limit)
        target.reads.clear()
        return sender, target, receiver

    def test_real_transaction_updates_all_changed_fields_and_verifies_derived_normals(self):
        sender, target, receiver = self.make()
        desired = frame(2.)
        delta = sender.prepare(desired, "lance_walk:97")
        self.assertEqual(len(delta.changes), 3)
        ack = receiver.apply(delta)
        self.assertEqual(target.values, desired.values)
        self.assertNotIn("mesh/corner_normals", target.writes)
        self.assertIn("mesh/CAT_Native_Coord_123456", target.writes)
        sender.acknowledge(ack["sequence"], ack["observed_digest"])
        self.assertEqual(sender.current, desired.digest)
        self.assertEqual(receiver.current, sender.current)

    def test_zero_delta_still_verifies_target_and_advances_only_on_ack(self):
        sender, target, receiver = self.make()
        delta = sender.prepare(frame(), "lance_walk:96-repeat")
        self.assertEqual(delta.bytes, 0)
        self.assertEqual(sender.sequence, 0)
        ack = receiver.apply(delta)
        self.assertEqual(target.writes, [])
        self.assertEqual(receiver.sequence, 1)
        sender.acknowledge(**dict(sequence=ack["sequence"], observed_digest=ack["observed_digest"]))
        self.assertEqual(sender.sequence, 1)

    def test_wrong_ack_pending_overlap_abort_and_replay_refuse_without_hidden_advance(self):
        sender, target, receiver = self.make()
        delta = sender.prepare(frame(2.), "walk:97")
        with self.assertRaises(ValueError): sender.prepare(frame(3.), "walk:98")
        with self.assertRaises(ValueError): sender.acknowledge(1, "0"*64)
        self.assertEqual(sender.sequence, 0)
        receiver.apply(delta)
        old_writes = list(target.writes)
        with self.assertRaises(ValueError): receiver.apply(delta)
        self.assertEqual(target.writes, old_writes)
        sender.abort()
        self.assertEqual(sender.sequence, 0)

    def test_foreign_target_or_tampered_unchanged_field_refuses_before_write(self):
        for fault in ("owner", "field"):
            sender, target, receiver = self.make()
            if fault=="owner": target.owned=False
            else: target.values["mesh/UVMap"]=f32(.5,.5)
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                receiver.apply(sender.prepare(frame(2.), "walk:97"))
            self.assertEqual(target.writes, [])

    def test_budget_and_wrong_after_digest_refuse_before_native_mutation(self):
        sender, target, receiver = self.make(limit=1)
        delta = sender.prepare(frame(2.), "walk:97")
        with self.assertRaisesRegex(ValueError, "buffer bound"): receiver.apply(delta)
        self.assertEqual(target.writes, [])
        receiver.limit=subject.MAX_TRANSACTION_BYTES
        with self.assertRaisesRegex(ValueError, "resulting pose digest"):
            receiver.apply(dataclasses.replace(delta, after="0"*64))
        self.assertEqual(target.writes, [])

    def test_transaction_budget_includes_validation_scratch_before_mutation(self):
        sender,target,receiver=self.make()
        delta=sender.prepare(frame(2.),"walk:97")
        mutable=sum(len(b) for n,b in delta.changes if receiver.by_name[n].role=="mutable")
        exact=delta.bytes+mutable+max(s.bytes for s in receiver.specs)+subject.VALIDATION_SCRATCH_BYTES
        receiver.limit=exact-1
        with self.assertRaisesRegex(ValueError,"buffer bound"):receiver.apply(delta)
        self.assertEqual(target.writes,[])
        receiver.limit=exact
        receiver.apply(delta)
        self.assertEqual(receiver.timings[-1]["numeric_peak_bound"],exact)

    def test_mid_write_failure_rolls_back_exactly_and_keeps_previous_sequence(self):
        sender, target, receiver = self.make()
        before = dict(target.values)
        target.fail_write_once=True
        with self.assertRaises(subject.ApplyFailed): receiver.apply(sender.prepare(frame(2.), "walk:97"))
        self.assertEqual(target.values, before)
        self.assertFalse(receiver.poisoned)
        self.assertEqual(receiver.sequence, 0)

    def test_wrong_expected_normals_refuse_and_restore_prior_native_fields(self):
        sender, target, receiver = self.make()
        before = dict(target.values)
        with self.assertRaises(subject.ApplyFailed):
            receiver.apply(sender.prepare(frame(2.,bad_normals=True), "walk:97"))
        self.assertEqual(target.values, before)
        self.assertEqual(receiver.sequence, 0)

    def test_unrecoverable_target_poisoning_refuses_further_updates(self):
        sender, target, receiver = self.make()
        delta = sender.prepare(frame(2.), "walk:97")
        target.break_rollback=True
        with self.assertRaises(subject.RollbackFailed): receiver.apply(delta)
        self.assertTrue(receiver.poisoned)
        with self.assertRaisesRegex(ValueError, "poisoned"): receiver.apply(delta)

    def test_receiver_rejects_schema_change_before_any_native_write(self):
        sender, target, receiver = self.make()
        delta = dataclasses.replace(sender.prepare(frame(2.), "walk:97"), schema="b"*64)
        with self.assertRaises(subject.RebuildRequired): receiver.apply(delta)
        self.assertEqual(target.writes, [])

    def test_history_capacity_refuses_before_commit_or_native_mutation(self):
        sender,target,receiver=self.make()
        receiver.timings=[{}]*2048
        with self.assertRaisesRegex(ValueError,"history"):
            receiver.apply(sender.prepare(frame(2.),"walk:97"))
        self.assertEqual(target.writes,[])
        self.assertEqual(receiver.sequence,0)
        self.assertEqual(receiver.current,frame().digest)

    def test_ownership_loss_stops_rollback_writes_and_poisons_receiver(self):
        sender,target,receiver=self.make()
        original=target.flush
        def lose_owner(names):
            original(names)
            target.owned=False
        target.flush=lose_owner
        with self.assertRaises(subject.RollbackFailed):
            receiver.apply(sender.prepare(frame(2.),"walk:97"))
        # Two declared mutable fields were written while owned; no old-value
        # writes are permitted after flush invalidates the ownership proof.
        self.assertEqual(len(target.writes),2)
        self.assertTrue(receiver.poisoned)

    def test_late_readback_ownership_loss_prevents_ack_and_foreign_rollback_writes(self):
        sender,target,receiver=self.make()
        original=target.read
        def late_loss(name):
            data=original(name)
            if name==receiver.specs[-1].name and target.values["mesh/position"]==f32(2.,2.,3.):
                target.owned=False
            return data
        target.read=late_loss
        with self.assertRaises(subject.RollbackFailed):
            receiver.apply(sender.prepare(frame(2.),"walk:97"))
        self.assertEqual(len(target.writes),2)
        self.assertEqual(receiver.sequence,0)
        self.assertTrue(receiver.poisoned)

    def test_late_initial_readback_owner_loss_refuses_receiver(self):
        first=frame()
        target=FakeTarget(first)
        original=target.read
        def late_loss(name):
            data=original(name)
            if name==first.specs[-1].name: target.owned=False
            return data
        target.read=late_loss
        with self.assertRaisesRegex(ValueError,"ownership"):
            subject.PoseReceiver(first,target)
        self.assertEqual(target.writes,[])

    def test_late_rollback_readback_owner_loss_is_poisoned_not_reported_restored(self):
        sender,target,receiver=self.make()
        original=target.read
        def late_loss(name):
            data=original(name)
            if name==receiver.specs[-1].name and len(target.flushes)>=2: target.owned=False
            return data
        target.read=late_loss
        with self.assertRaises(subject.RollbackFailed):
            receiver.apply(sender.prepare(frame(2.,bad_normals=True),"walk:97"))
        self.assertTrue(receiver.poisoned)
        self.assertEqual(receiver.sequence,0)

    def test_base_exception_rollback_failure_preserves_both_causes(self):
        sender,target,receiver=self.make()
        def interrupted(name,data): raise KeyboardInterrupt("controlled interruption")
        target.write=interrupted
        with self.assertRaises(subject.RollbackFailed) as caught:
            receiver.apply(sender.prepare(frame(2.),"walk:97"))
        self.assertIsInstance(caught.exception.__cause__,BaseExceptionGroup)
        self.assertTrue(all(isinstance(x,KeyboardInterrupt) for x in caught.exception.__cause__.exceptions))
        self.assertTrue(receiver.poisoned)


class ImportTests(unittest.TestCase):
    def test_cold_import_does_not_load_blender_numpy_or_source_constructor(self):
        code="import runpy,sys;runpy.run_path(sys.argv[1],run_name='cold');assert 'bpy' not in sys.modules and 'numpy' not in sys.modules"
        result=subprocess.run([sys.executable,"-I","-B","-c",code,str(HERE/"pose_update_channel.py")],capture_output=True,text=True,timeout=15)
        self.assertEqual(result.returncode,0,result.stderr)


if __name__ == "__main__":
    unittest.main()
