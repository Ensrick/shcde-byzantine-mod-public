"""Protocol/lifecycle controls with owned fake pipes; no native child or build."""
import ast
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import threading
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch
import zlib

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
spec = importlib.util.spec_from_file_location("shadow_client_under_test", HERE / "shadow_client.py")
client = importlib.util.module_from_spec(spec)
spec.loader.exec_module(client)


class Protocol:
    VERSION, ABI = 1, 0x10001
    REQUEST = RESPONSE = struct.Struct("<4sHHIIIIQ")
    READY = struct.Struct("<4sHHIQQ32s32s")
    DESCRIPTOR, LENGTHS = struct.Struct("<IIII"), struct.Struct("<6I")
    MAX_GROUPS, MAX_VERTICES, MAX_TRIANGLES, MAX_REQUEST_BYTES = 1024, 2_000_000, 4_000_000, 128*1024*1024
    def __init__(self): self.limit = 4*1024**3
    def runtime_spec(self): return dict(manifest_sha256='f'*64,package_root='fake-owned-prefix')
    def job_limit_bytes(self): return self.limit
    def validate_shape(self, w, h, maximum=512):
        if any(type(v) is not int or not 1 <= v <= maximum for v in (w,h)):
            raise ValueError("shape")
    def validate_descriptors(self, rows, w, h, size, maximum=512):
        self.validate_shape(w,h,maximum)
        cover=total=0
        if not 1 <= len(rows) <= self.MAX_GROUPS: raise ValueError("groups")
        for mask,nv,nt,reserved in rows:
            if not 1 <= mask <64 or nv<1 or nt<1 or reserved: raise ValueError("descriptor")
            cover |= mask; total += nv*8+nt*12
        if cover !=63 or total !=size or total>self.MAX_REQUEST_BYTES: raise ValueError("coverage/size")
    def required_job_bytes(self,w,h,geometry): return 2*geometry+81*w*h+256*1024**2+6*self.max_packet_bytes(w,h)
    def max_packet_bytes(self,w,h): return w*h+256
    def read_exact(self,stream,size,allow_eof=False):
        data=bytearray()
        while len(data)<size:
            piece=stream.read(size-len(data))
            if not piece:
                if not data and allow_eof:return None
                raise EOFError("truncated protocol")
            data.extend(piece)
        return data
    def validate_packets(self,packets,w,h):
        if len(packets)!=6: raise ValueError("six packets")
        for packet in packets:
            if packet[:8]!=struct.pack("<4sHH",b"CSH1",w,h):raise ValueError("CSH header")
            decoder=zlib.decompressobj(-15);raw=decoder.decompress(packet[8:],w*h+1)
            if len(raw)!=w*h or not decoder.eof or decoder.unused_data or max(raw,default=0)>149:
                raise ValueError("CSH payload")


def packet(w=4,h=3):
    encoder=zlib.compressobj(wbits=-15)
    return struct.pack("<4sHH",b"CSH1",w,h)+encoder.compress(bytes(w*h))+encoder.flush()


class Input(io.BytesIO):
    def close(self):
        if not self.closed:self.saved=self.getvalue()
        super().close()


class FakeProcess:
    pid = 731
    def __init__(self,data,*,hang=False,graceful=True):
        self.stdin,self.stdout=Input(),io.BytesIO(data)
        self.returncode=None;self.kills=0;self.waits=[];self.graceful=graceful
        self.release=threading.Event()
        if hang:
            def read(n):self.release.wait(2);return b""
            self.stdout=NS(read=read,close=lambda:None)
    def poll(self):return self.returncode
    def kill(self):self.kills+=1;self.returncode=-9;self.release.set()
    def wait(self,timeout):
        self.waits.append(timeout)
        if self.returncode is None and not self.graceful:raise subprocess.TimeoutExpired("owned",timeout)
        self.returncode=0 if self.returncode is None else self.returncode
        return self.returncode


class ClientTests(unittest.TestCase):
    def setUp(self):
        work=ROOT/"_work";work.mkdir(exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(prefix="shadow-client-pure-",dir=work)
        self.root=Path(self.temp.name).resolve()
        self.assertTrue(self.root.is_relative_to(work.resolve()))
        self.dll=self.root/"shadow_batch.dll";self.dll.write_bytes(b"FAKE DLL NEVER LOADED")
        self.manifest=self.root/"BUILD.json"
        self.manifest.write_text(json.dumps(dict(success=True,environment_unchanged=True,
            binary_sha256=hashlib.sha256(self.dll.read_bytes()).hexdigest(),
            owner="runtime/cataphract-fast-export-20261102/native_shadow")))
        self.protocol=Protocol();self.calls=[];self.process=None
    def tearDown(self):self.temp.cleanup()
    def ready(self,**overrides):
        values=dict(magic=b"SHY1",version=1,status=0,abi=0x10001,job=self.protocol.job_limit_bytes(),pid=731,
            dll=hashlib.sha256(self.dll.read_bytes()).digest(),receipt=hashlib.sha256(self.manifest.read_bytes()).digest())
        values.update(overrides)
        return self.protocol.READY.pack(*values.values())
    def response(self,*,seq=1,total=None,lengths=None,packets=None):
        packets=[packet()]*6 if packets is None else packets
        lengths=[len(p) for p in packets] if lengths is None else lengths
        total=sum(lengths) if total is None else total
        return (self.protocol.RESPONSE.pack(b"SHO1",1,0,seq,4,3,6,total)
            +self.protocol.LENGTHS.pack(*lengths)+b"".join(packets))
    def construct(self,data=None,**options):
        data=self.ready()+self.response() if data is None else data
        def popen(args,**kwargs):
            self.calls.append((args,kwargs));self.process=FakeProcess(data);return self.process
        with patch.object(client,"_protocol",return_value=self.protocol),patch.object(client.subprocess,"Popen",side_effect=popen):
            return client.ShadowClient(sys.executable,self.dll,self.manifest,self.root/"logs",**options)
    def geometry(self,mask=63):
        return (mask,np.array([[0,0],[32,0],[0,32]],dtype="<i4"),np.array([[0,1,2]],dtype="<i4"))
    def test_ready_hidden_inherited_job_child_env_and_roundtrip_duplicate_groups(self):
        env=dict(os.environ)
        with self.construct() as service:
            result=service.render([self.geometry(),self.geometry()],4,3)
            self.assertEqual(result,(packet(),)*6)
            sent=self.process.stdin.getvalue()
            header=self.protocol.REQUEST.unpack(sent[:self.protocol.REQUEST.size])
            self.assertEqual(header,(b"SHQ1",1,0,1,4,3,2,72))
            start=self.protocol.REQUEST.size
            self.assertEqual([self.protocol.DESCRIPTOR.unpack_from(sent,start+i*16) for i in range(2)],[(63,3,1,0)]*2)
        args,kwargs=self.calls[0]
        self.assertIn("--serve",args);self.assertIn("-B",args);self.assertEqual(kwargs["creationflags"],
            subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        self.assertFalse(kwargs["creationflags"] & subprocess.CREATE_BREAKAWAY_FROM_JOB)
        self.assertIsNot(kwargs["env"],os.environ)
        expected=dict(env,TEMP=str(self.root/"logs"),TMP=str(self.root/"logs"),PYTHONDONTWRITEBYTECODE="1",PYTHONNOUSERSITE="1")
        expected.pop("PYTHONPATH",None);expected.pop("PYTHONHOME",None)
        self.assertEqual(kwargs["env"],expected);self.assertIn('-I',args)
        self.assertEqual(dict(os.environ),env)
        self.assertEqual(self.process.kills,0);self.assertTrue(self.process.stdin.closed)

    def test_preflight_reuses_real_ready_path_and_reaps_child_before_return(self):
        process=FakeProcess(self.ready())
        with patch.object(client,"_protocol",return_value=self.protocol),patch.object(client.subprocess,"Popen",return_value=process):
            proof=client.ShadowClient.preflight_runtime(sys.executable,self.dll,self.manifest,self.root/'preflight')
        self.assertTrue(proof['complete']);self.assertTrue(proof['child_exited_zero']);self.assertTrue(proof['closed'])
        self.assertEqual(proof['ready']['runtime'],self.protocol.runtime_spec())
        self.assertEqual(process.returncode,0);self.assertTrue(process.stdin.closed)
    def test_job_guard_and_manifest_refuse_before_spawn(self):
        for limit in (0,client.MAX_JOB_BYTES+1):
            self.protocol.limit=limit
            with self.assertRaises(RuntimeError):self.construct()
            self.assertFalse(self.calls)
        self.protocol.limit=4*1024**3
        self.dll.write_bytes(b"changed")
        with self.assertRaises(ValueError):self.construct()
        self.assertFalse(self.calls)
    def test_every_ready_identity_failure_kills_only_owned_process(self):
        for field,value in (("magic",b"BAD1"),("abi",2),("pid",99),("job",1),
                            ("dll",bytes(32)),("receipt",bytes(32))):
            with self.subTest(field=field),self.assertRaises(RuntimeError):self.construct(self.ready(**{field:value}))
            self.assertEqual(self.process.kills,1)
    def test_geometry_refuses_before_any_request_and_does_not_poison_child(self):
        with self.construct() as service:
            malformed=[(63,np.zeros((3,2),np.float32),np.array([[0,1,2]],np.int32)),
                (63,np.zeros((3,2),np.int32),np.array([[0,1,3]],np.int32)),
                (63,np.zeros((3,4),np.int32)[:,::2],np.array([[0,1,2]],np.int32)),self.geometry(1)]
            for group in malformed:
                with self.subTest(group=group[0]),self.assertRaises(ValueError):service.render([group],4,3)
                self.assertEqual(self.process.stdin.getvalue(),b"")
            self.assertEqual(service.render([self.geometry()],4,3),(packet(),)*6)
    def test_response_lengths_sequence_and_packet_validation_abort_child(self):
        for response in (self.response(seq=2),self.response(total=10**9),
                         self.response(total=6,lengths=[1]*6),self.response(packets=[b"bad"]*6)):
            with self.subTest(response=response[:16]):
                service=self.construct(self.ready()+response)
                with self.assertRaises((RuntimeError,ValueError,EOFError)):service.render([self.geometry()],4,3)
                self.assertEqual(self.process.kills,1)
                with self.assertRaises(RuntimeError):service.render([self.geometry()],4,3)
    def test_deadline_stops_owned_pid_and_closes_handles(self):
        def popen(*args,**kwargs):self.process=FakeProcess(b"",hang=True);return self.process
        with patch.object(client,"_protocol",return_value=self.protocol),patch.object(client.subprocess,"Popen",side_effect=popen):
            with self.assertRaises(TimeoutError):
                client.ShadowClient(sys.executable,self.dll,self.manifest,self.root/"logs",timeout=.02)
        self.assertEqual(self.process.kills,1);self.assertTrue(self.process.stdin.closed)
    def test_eof_close_has_bounded_grace_then_owned_kill_and_is_idempotent(self):
        service=self.construct();self.process.graceful=False
        with self.assertRaisesRegex(RuntimeError,"did not exit cleanly"):service.close()
        service.close()
        self.assertEqual(self.process.kills,1);self.assertEqual(self.process.waits,[2,2])
    def test_imports_are_stdlib_only_numpy_is_lazy_and_no_unbounded_subprocess(self):
        tree=ast.parse((HERE/"shadow_client.py").read_text())
        imports=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom))]
        self.assertFalse(any((isinstance(n,ast.Import) and any(a.name in ("numpy","PIL","bpy") for a in n.names)) for n in imports))
        text=ast.unparse(tree)
        self.assertNotIn("CREATE_BREAKAWAY_FROM_JOB |",text)
        self.assertNotIn("os.environ[",text)
    def test_partial_writes_are_completed_and_zero_progress_refuses(self):
        class Writer:
            def __init__(self):self.data=bytearray()
            def write(self,data):self.data.extend(data[:2]);return min(2,len(data))
        writer=Writer();client._write_all(writer,b"abcdefg")
        self.assertEqual(writer.data,b"abcdefg")
        with self.assertRaises(OSError):client._write_all(NS(write=lambda data:0),b"a")
    def test_concurrency_budget_and_changed_job_refuse_before_payload(self):
        with self.construct() as service:
            service._lock.acquire()
            try:
                with self.assertRaisesRegex(RuntimeError,"Concurrent"):service.render([self.geometry()],4,3)
                with self.assertRaisesRegex(RuntimeError,"active"):service.close()
            finally:service._lock.release()
            self.protocol.limit=1
            with self.assertRaisesRegex(RuntimeError,"changed"):service.render([self.geometry()],4,3)
            self.assertEqual(self.process.stdin.getvalue(),b"")
        self.protocol.limit=1024**2
        with self.construct() as service:
            with self.assertRaisesRegex(RuntimeError,"working set"):service.render([self.geometry()],4,3)
            self.assertEqual(self.process.stdin.getvalue(),b"")
    def test_primary_protocol_error_survives_cleanup_failure(self):
        service=self.construct(self.ready()+self.response(seq=2))
        original=RuntimeError("kill deliberately failed")
        def kill():self.process.release.set();raise original
        self.process.kill=kill
        with self.assertRaisesRegex(RuntimeError,"response header") as caught:
            service.render([self.geometry()],4,3)
        self.assertTrue(any("cleanup failed" in note for note in caught.exception.__notes__))
        self.assertTrue(self.process.stdin.closed)
    def test_explicit_six_gib_cap_supported_and_nonzero_close_is_reported(self):
        self.protocol.limit=6*1024**3
        service=self.construct(max_job_bytes=6*1024**3)
        self.assertEqual(service.ready["job_limit_bytes"],6*1024**3)
        self.process.returncode=17
        with self.assertRaisesRegex(RuntimeError,"nonzero.*17"):service.close()
        self.assertTrue(self.process.stdin.closed)
    def test_close_keyboard_interrupt_preserves_identity_and_reaps_owned_child(self):
        service=self.construct();error=KeyboardInterrupt("interrupted owned wait")
        original_wait=self.process.wait
        calls=[]
        def wait(timeout):
            calls.append(timeout)
            if len(calls)==1:raise error
            return original_wait(timeout)
        self.process.wait=wait
        with self.assertRaises(KeyboardInterrupt) as caught:service.close()
        self.assertIs(caught.exception,error)
        self.assertEqual(self.process.kills,1)
        self.assertEqual(calls,[2,2])
        self.assertTrue(self.process.stdin.closed);self.assertTrue(self.process.stdout.closed)
    def test_actual_service_protocol_descriptor_merge_and_response_wire(self):
        actual=client._protocol()
        actual.job_limit_bytes=lambda:4*1024**3
        self.protocol=actual
        original=self.geometry()
        with self.construct() as service:
            self.assertEqual(service.render([original,original],4,3),(packet(),)*6)
            sent=self.process.stdin.getvalue()
        request=actual.read_request(io.BytesIO(sent),job_bytes=4*1024**3)
        merged=actual.grouped_geometry(request)
        self.assertEqual(len(merged),1);self.assertEqual(merged[0][0],63)
        np.testing.assert_array_equal(merged[0][1],np.tile(original[1],(2,1)))
        np.testing.assert_array_equal(merged[0][2],[[0,1,2],[3,4,5]])
        output=io.BytesIO()
        actual.serve(io.BytesIO(sent),output,NS(render=lambda request:(packet(),)*6),job_bytes=4*1024**3)
        self.assertEqual(output.getvalue(),self.response())


if __name__=="__main__":unittest.main()
