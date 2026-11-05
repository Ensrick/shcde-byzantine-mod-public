"""Tiny fixture controls with128-byte buffers; no child/Job/native launch."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import adaptive_control_probe as subject
from pressure_gate import PressureGate, PressureGateError

SOURCE, WORKER = "b"*40,"a"*64


class ControlTests(unittest.TestCase):
    def setUp(self):
        folder=subject.WORK/"cataphract-fast-export-20261102/worker_pressure_source";folder.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=folder)
        self.addCleanup(self.temp.cleanup);self.parent=Path(self.temp.name).resolve()
        self.small=patch.multiple(subject,BUFFER_BYTES=128,HASH_ROUNDS=2)
        self.small.start();self.addCleanup(self.small.stop)

    def gate(self,name,session):
        out=self.parent/name;out.mkdir()
        token=out/"START.json";token.write_text(json.dumps(dict(schema="cat-fast-pilot-start/1",pid=os.getpid(),
            supervisorPid=os.getppid(),issuedUtc=datetime.now(timezone.utc).isoformat(),
            jobCommitLimitBytes=subject.JOB_BYTES,
            adaptiveMemory=dict(schema="cat-adaptive-start/1",session=session))),encoding="utf8")
        return PressureGate.from_start(token)

    @staticmethod
    def yield_at(gate,boundary):
        original=gate.poll
        def poll(name):
            if name==boundary:
                (gate.runroot/"MEMORY_PRESSURE.json").write_text(json.dumps(dict(
                    schema="cat-memory-pressure-request/1",session=gate.session,sequence=1,reason="controlled logical signal")),encoding="utf8")
            return original(name)
        gate.poll=poll

    def proof(self,gate,checkpoint,**changes):
        value=dict(schema="cat-adaptive-closed-checkpoint/1",session=gate.session,pid=os.getpid(),
                   process_exited=True,job_closed=True,source_ref=SOURCE,worker_sha256=WORKER,checkpoint=checkpoint)
        value.update(changes);path=self.parent/"PARENT_PROOF.json";path.write_text(json.dumps(value),encoding="utf8")
        return path

    def test_three_chunks_are_provisional_and_each_pin_matches_a_bounded_prefix(self):
        gate=self.gate("natural","1"*32);result=subject.run(gate,gate.runroot,SOURCE,WORKER)
        self.assertTrue(result["complete"]);self.assertTrue(result["cleanup_complete"])
        self.assertFalse(result["yielded"]);self.assertTrue(result["provisional"])
        self.assertFalse((gate.runroot/"MEMORY_QUIESCED.json").exists())
        for number in range(1,4):
            raw=(gate.runroot/f"CHUNK_{number}.json").read_bytes();checkpoint=json.loads(raw)
            self.assertEqual(len(checkpoint["chunks"]),number)
            self.assertEqual(checkpoint["session"],gate.session)
            self.assertEqual(checkpoint["chunks"][-1]["sha256"],hashlib.sha256(bytes(128)).hexdigest())
        last=gate.runroot/"CHUNK_3.json"
        self.assertEqual(result["checkpoint"],dict(path=str(last),bytes=last.stat().st_size,sha256=hashlib.sha256(last.read_bytes()).hexdigest()))

    def test_yield_after_checkpoint_closes_buffer_but_does_not_complete_the_run(self):
        gate=self.gate("yielded","1"*32);self.yield_at(gate,"after_chunk_1")
        result=subject.run(gate,gate.runroot,SOURCE,WORKER)
        self.assertTrue(result["yielded"]);self.assertTrue(result["cleanup_complete"]);self.assertFalse(result["complete"])
        self.assertEqual(result["chunks_completed"],1)
        ack=json.loads((gate.runroot/"MEMORY_QUIESCED.json").read_text())
        self.assertEqual(ack["checkpoint"],result["checkpoint"]);self.assertTrue(ack["parent_must_verify_exit"])
        self.assertFalse((gate.runroot/"CHUNK_2.json").exists())

    def test_mid_chunk_yield_has_no_new_checkpoint_or_partial_chunk_credit(self):
        gate=self.gate("mid_chunk","1"*32);self.yield_at(gate,"after_hash_1_0")
        result=subject.run(gate,gate.runroot,SOURCE,WORKER)
        self.assertTrue(result["yielded"]);self.assertEqual(result["chunks_completed"],0)
        self.assertIsNone(result["checkpoint"])
        self.assertEqual(list(gate.runroot.glob("CHUNK_*.json")),[])
        self.assertIsNone(json.loads((gate.runroot/"MEMORY_QUIESCED.json").read_text())["checkpoint"])

    def test_resume_uses_only_parent_verified_closed_prefix_and_new_session(self):
        first=self.gate("first","1"*32);self.yield_at(first,"after_chunk_1")
        result=subject.run(first,first.runroot,SOURCE,WORKER);proof=self.proof(first,result["checkpoint"])
        second=self.gate("second","2"*32)
        resumed=subject.run(second,second.runroot,SOURCE,WORKER,resume_proof=proof)
        self.assertTrue(resumed["complete"]);self.assertEqual(resumed["chunks_inherited"],1)
        self.assertFalse((second.runroot/"CHUNK_1.json").exists())
        checkpoint=json.loads((second.runroot/"CHUNK_3.json").read_text())
        self.assertEqual(checkpoint["session"],second.session);self.assertEqual(len(checkpoint["chunks"]),3)

    def test_unclosed_or_foreign_parent_proof_refuses_before_allocation(self):
        first=self.gate("first","1"*32);self.yield_at(first,"after_chunk_1")
        result=subject.run(first,first.runroot,SOURCE,WORKER)
        for change in (dict(job_closed=False),dict(process_exited=1),dict(session="2"*32),
                       dict(source_ref="c"*40),dict(worker_sha256="c"*64),dict(extra=True)):
            with self.subTest(change=change):
                proof=self.proof(first,result["checkpoint"],**change)
                with patch.object(subject,"bytearray",create=True,side_effect=AssertionError("allocation must not start")):
                    with self.assertRaises(PressureGateError):subject.resume_prefix(proof,SOURCE,WORKER)

    def test_changed_checkpoint_pin_or_noncontiguous_prefix_refuses(self):
        first=self.gate("first","1"*32);self.yield_at(first,"after_chunk_1")
        result=subject.run(first,first.runroot,SOURCE,WORKER);record=result["checkpoint"]
        proof=self.proof(first,record);path=Path(record["path"]);value=json.loads(path.read_text())
        value["chunks"][0]["index"]=2;path.write_text(json.dumps(value),encoding="utf8")
        with self.assertRaises(PressureGateError):subject.resume_prefix(proof,SOURCE,WORKER)
        unused,new_record=subject.pin(path);proof=self.proof(first,new_record)
        with self.assertRaises(PressureGateError):subject.resume_prefix(proof,SOURCE,WORKER)

    def test_hash_failure_cleans_buffer_and_never_acknowledges_yield(self):
        gate=self.gate("failed","1"*32)
        with patch.object(subject.hashlib,"sha256",side_effect=RuntimeError("injected hashing failure")):
            # Result publication also hashes; suppress publication to inspect lifecycle only.
            with patch.object(subject,"write_new",return_value=None):result=subject.run(gate,gate.runroot,SOURCE,WORKER)
        self.assertTrue(result["cleanup_complete"]);self.assertFalse(result["complete"])
        self.assertIn("injected hashing failure",result["errors"][0])
        self.assertFalse((gate.runroot/"MEMORY_QUIESCED.json").exists())

    def test_foreign_temporary_replacement_is_retained_after_publish_failure(self):
        path=self.parent/"output.json";temporary=path.with_suffix(".json.tmp")
        retained=self.parent/"retained_original.tmp"
        def replace_then_fail(*args):
            temporary.rename(retained);temporary.write_bytes(b"foreign replacement")
            raise OSError("injected publication failure")
        operation="rename" if os.name=="nt" else "link"
        original=subject.os.rename
        def mutation(*args):
            with patch.object(subject.os,"rename",original):return replace_then_fail(*args)
        with patch.object(subject.os,operation,side_effect=mutation):
            with self.assertRaisesRegex(PressureGateError,"temporary identity changed"):
                subject.write_new(path,dict(value=1))
        self.assertEqual(temporary.read_bytes(),b"foreign replacement")

    def test_same_session_resume_is_refused(self):
        first=self.gate("first","1"*32);self.yield_at(first,"after_chunk_1")
        result=subject.run(first,first.runroot,SOURCE,WORKER);proof=self.proof(first,result["checkpoint"])
        with self.assertRaisesRegex(PressureGateError,"fresh worker session"):
            subject.run(first,first.runroot,SOURCE,WORKER,resume_proof=proof)

    def test_authority_refusal_precedes_start_and_native_budget_query(self):
        with patch.object(subject,"authorize",side_effect=PressureGateError("authority refused")):
            with patch.dict("sys.modules",material_probe=NS(await_start=lambda path:self.fail("START must not be polled"))):
                with self.assertRaisesRegex(PressureGateError,"authority refused"):
                    subject.main(["--start-token",str(self.parent/"START"),"--out",str(self.parent),"--source-ref",SOURCE])

    def test_main_renews_authority_after_start_and_bookends_exact_sources(self):
        gate=self.gate("main","1"*32);events=[]
        def pins(ref,paths):
            events.append("pin")
            self.assertEqual(ref,SOURCE)
            self.assertTrue({"pressure_gate.py","adaptive_memory.py","resource_safety.py","work_envelope.py"}
                            <= {p.name for p in paths})
            return {"source":"exact"}
        modules=dict(material_probe=NS(await_start=lambda path:events.append("START")),hybrid_batch_probe=NS(pin_sources=pins))
        with patch.dict("sys.modules",modules),patch.object(subject,"authorize",side_effect=lambda:events.append("authority")):
            with patch.object(subject,"run",side_effect=lambda *a,**k:events.append("run") or dict(errors=[],complete=True)):
                subject.main(["--start-token",str(gate.token),"--out",str(gate.runroot),"--source-ref",SOURCE])
        self.assertEqual(events,["authority","START","authority","pin","run","pin"])


if __name__=="__main__":unittest.main()
