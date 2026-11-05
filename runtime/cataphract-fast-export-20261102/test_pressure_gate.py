"""Pure file-protocol controls; no native/Job/pressure allocation is exercised."""
from copy import deepcopy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import pressure_gate as subject


class GateTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.allowed = Path(self.temporary.name).resolve()
        self.runroot = self.allowed/"run"; self.runroot.mkdir()
        self.token = self.runroot/"START.json"
        self.start = dict(schema="cat-fast-pilot-start/1",pid=os.getpid(),supervisorPid=os.getppid(),
            issuedUtc=datetime.now(timezone.utc).isoformat(),
            adaptiveMemory=dict(schema="cat-adaptive-start/1",session="1"*32))
        self.write(self.token,self.start)

    @staticmethod
    def write(path,value): path.write_text(json.dumps(value),encoding="utf8")

    def gate(self): return subject.PressureGate.from_start(self.token,allowed_root=self.allowed)

    def request(self,**values):
        value=dict(schema="cat-memory-pressure-request/1",session="1"*32,sequence=1,reason="available RAM reduced")
        value.update(values);self.write(self.runroot/"MEMORY_PRESSURE.json",value)
        return value

    def latched(self):
        gate=self.gate();self.request()
        with self.assertRaises(subject.CooperativeMemoryYield):gate.poll("between_chunks")
        return gate

    @staticmethod
    def proof():return dict(complete=True,remaining_owned_resources=0,errors=[])

    def test_absent_request_continues_and_stop_is_a_separate_protocol(self):
        gate=self.gate();(self.runroot/"STOP").write_text("stop",encoding="utf8")
        self.assertIsNone(gate.poll("before_chunk"));self.assertIsNone(gate.request)
        self.assertFalse((self.runroot/"MEMORY_QUIESCED.json").exists())

    def test_request_latches_typed_yield_with_original_boundary_and_sequence(self):
        gate=self.gate();request=self.request(sequence=7)
        with self.assertRaises(subject.CooperativeMemoryYield) as caught:gate.poll("after_native_return")
        self.assertEqual(caught.exception.request,request)
        self.request(sequence=8)
        with self.assertRaises(subject.CooperativeMemoryYield) as repeated:gate.poll("later")
        self.assertEqual(repeated.exception.request["sequence"],7)
        self.assertEqual(repeated.exception.boundary,"after_native_return")

    def test_cleanup_context_suppresses_only_poll_and_restores_after_exception(self):
        gate=self.latched()
        with self.assertRaisesRegex(RuntimeError,"ordinary source guard"):
            with gate.cleanup():
                with gate.cleanup():self.assertIsNone(gate.poll("during_cleanup"))
                raise RuntimeError("ordinary source guard")
        with self.assertRaises(subject.CooperativeMemoryYield):gate.poll("after_cleanup")

    def test_cleanup_ack_without_checkpoint_means_only_owned_cleanup(self):
        gate=self.latched();proof=self.proof()
        row=gate.acknowledge_cleanup(proof)
        self.assertEqual(row["status"],"CLEANED_UP");self.assertIsNone(row["checkpoint"])
        self.assertTrue(row["parent_must_verify_exit"])
        self.assertEqual(row["cleanup_report"],proof)
        self.assertEqual(json.loads((self.runroot/"MEMORY_QUIESCED.json").read_text()),row)
        self.assertFalse((self.runroot/".MEMORY_QUIESCED.tmp").exists())
        with self.assertRaises(subject.PressureGateError):gate.poll("cannot_restart_in_process")
        with self.assertRaises(subject.PressureGateError):gate.acknowledge_cleanup(proof)

    def test_optional_checkpoint_can_be_provisional_without_phase_completion(self):
        gate=self.latched();checkpoint=dict(phase_begin=2,phase_end=2,complete=False)
        row=gate.acknowledge_cleanup(self.proof(),checkpoint)
        self.assertEqual(row["checkpoint"],checkpoint)
        self.assertNotIn("process_exited",row)

    def test_ack_requires_yield_completed_unwind_and_zero_owner_proof(self):
        gate=self.gate()
        with self.assertRaises(subject.PressureGateError):gate.acknowledge_cleanup(self.proof())
        self.request()
        with self.assertRaises(subject.CooperativeMemoryYield):gate.poll("boundary")
        with gate.cleanup():
            with self.assertRaises(subject.PressureGateError):gate.acknowledge_cleanup(self.proof())
        for proof in ({},dict(complete=False,remaining_owned_resources=0,errors=[]),
                      dict(complete=True,remaining_owned_resources=True,errors=[]),
                      dict(complete=True,remaining_owned_resources=1,errors=[]),
                      dict(complete=True,remaining_owned_resources=0,errors=["failed close"])):
            with self.subTest(proof=proof),self.assertRaises(subject.PressureGateError):gate.acknowledge_cleanup(proof)
        self.assertFalse((self.runroot/"MEMORY_QUIESCED.json").exists())

    def test_existing_ack_and_unowned_temporary_are_never_overwritten_or_deleted(self):
        gate=self.latched();temporary=self.runroot/".MEMORY_QUIESCED.tmp"
        temporary.write_bytes(b"foreign retained file")
        with self.assertRaises(FileExistsError):gate.acknowledge_cleanup(self.proof())
        self.assertEqual(temporary.read_bytes(),b"foreign retained file")
        temporary.unlink();target=self.runroot/"MEMORY_QUIESCED.json";target.write_bytes(b"existing ack")
        with self.assertRaises(subject.PressureGateError):gate.acknowledge_cleanup(self.proof())
        self.assertEqual(target.read_bytes(),b"existing ack")

    def test_atomic_publish_failure_removes_only_our_temporary(self):
        gate=self.latched()
        operation="rename" if os.name == "nt" else "link"
        with patch.object(subject.os,operation,side_effect=OSError("injected publication failure")):
            with self.assertRaises(OSError):gate.acknowledge_cleanup(self.proof())
        self.assertFalse((self.runroot/".MEMORY_QUIESCED.tmp").exists())
        self.assertFalse((self.runroot/"MEMORY_QUIESCED.json").exists())

    def test_invalid_or_foreign_request_refuses_without_ack(self):
        cases=(dict(session="2"*32),dict(sequence=True),dict(sequence=0),dict(sequence=2**53),
               dict(reason=""),dict(reason="x"*513),dict(reason="line\nbreak"),dict(extra=1),dict(schema="STOP"))
        for change in cases:
            with self.subTest(change=change):
                gate=self.gate();self.request(**change)
                with self.assertRaises(subject.PressureGateError):gate.poll("boundary")
                self.assertIsNone(gate.request)

    def test_duplicate_oversized_nonfinite_and_nonobject_json_refuse(self):
        for raw in (b'{"schema":1,"schema":2}',b'[]',b'{"a":NaN}',b' '*16385,b'{'):
            with self.subTest(raw=raw[:30]):
                gate=self.gate();(self.runroot/"MEMORY_PRESSURE.json").write_bytes(raw)
                with self.assertRaises(subject.PressureGateError):gate.poll("boundary")

    def test_start_requires_fresh_explicit_session_and_current_process_identity(self):
        for change in (dict(pid=True),dict(pid=os.getpid()+1),dict(supervisorPid=0),
                       dict(issuedUtc="2000-01-01T00:00:00+00:00"),dict(issuedUtc="2999-01-01T00:00:00+00:00"),
                       dict(issuedUtc="2026-01-01T00:00:00"),dict(adaptiveMemory=None),
                       dict(adaptiveMemory=dict(schema="cat-adaptive-start/1",session="A"*32)),
                       dict(adaptiveMemory=dict(schema="cat-adaptive-start/1",session="1"*32,extra=True))):
            with self.subTest(change=change):
                value=deepcopy(self.start);value.update(change);self.write(self.token,value)
                with self.assertRaises(subject.PressureGateError):self.gate()

    def test_start_file_change_and_owned_directory_replacement_refuse(self):
        gate=self.gate();self.write(self.token,{**self.start,"changed":True})
        with self.assertRaises(subject.PressureGateError):gate.poll("boundary")
        self.write(self.token,self.start);gate=self.gate()
        old=self.allowed/"retained";self.runroot.rename(old);self.runroot.mkdir()
        self.write(self.token,self.start)
        with self.assertRaises(subject.PressureGateError):gate.poll("boundary")

    def test_outside_owned_root_and_unbounded_boundary_refuse(self):
        with self.assertRaises(subject.PressureGateError):
            subject.PressureGate.from_start(self.token,allowed_root=self.runroot)
        gate=self.gate()
        for boundary in ("", "x"*121, "a\nb", 1):
            with self.assertRaises(subject.PressureGateError):gate.poll(boundary)

    def test_cleanup_proof_bound_is_checked_before_publication(self):
        gate=self.latched()
        with self.assertRaises(subject.PressureGateError):
            gate.acknowledge_cleanup(self.proof(),dict(data="x"*4097))
        self.assertFalse((self.runroot/"MEMORY_QUIESCED.json").exists())


if __name__ == "__main__":unittest.main()
