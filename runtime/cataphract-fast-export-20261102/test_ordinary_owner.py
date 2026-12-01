"""Ordinary owner production helpers with explicit OS/GPU and clock doubles.

No Native instance, subprocess, renderer or GPU query is constructed. The READY
and final-START tests execute the actual production branch AST, with retained
membership and telemetry operations explicit fixture boundaries. Root's separate
tiny native recipe must qualify real nested Job behavior; these tests prove the
source's role, race, freshness and refusal decisions only.
"""
import argparse
import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

PARSER=argparse.ArgumentParser()
PARSER.add_argument('--postimages',type=Path,required=True)
PARSER.add_argument('--canonical-fast',type=Path,required=True)
ARGS,REST=PARSER.parse_known_args()
POST=ARGS.postimages.resolve();FAST=ARGS.canonical_fast.resolve()
sys.path[:0]=[str(POST),str(FAST)]
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module
LEASE=load('ordinary_resident_lease',POST/'ordinary_resident_lease.py')
OWNER=load('ordinary_resident_owner',POST/'ordinary_resident_owner.py')
GIB=2**30

def branch(marker):
    tree=ast.parse((POST/'ordinary_resident_owner.py').read_bytes())
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='OrdinaryResidentOwner')
    method=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='run_once')
    node=next(n for n in ast.walk(method) if isinstance(n,ast.If) and marker in ast.unparse(n.test))
    return ast.fix_missing_locations(ast.Module(body=copy.deepcopy(node.body),type_ignores=[]))

def sample(now=10,**overrides):
    row=dict(measuredAt=now,querySeconds=.1,osProcessCount=120,availablePhysical=9*GIB,
             processAvailableCommit=47*GIB//4,systemAvailableCommit=47*GIB//4)
    row.update(overrides);return row

class Helpers(unittest.TestCase):
    def test_host_exact_startup_and_live_floors(self):
        with patch.object(OWNER.time,'perf_counter',return_value=10):
            for admission in (False,True):
                floor=LEASE.LIMITS['startupPhysicalBytes'] if admission else 4*GIB
                commit=LEASE.LIMITS['startupCommitBytes'] if admission else 4*GIB
                valid=sample(availablePhysical=floor,processAvailableCommit=commit,systemAvailableCommit=commit)
                self.assertIs(OWNER.host(NS(sample=lambda own:valid),admission),valid)
                for key in ('availablePhysical','processAvailableCommit','systemAvailableCommit'):
                    with self.subTest(admission=admission,key=key),self.assertRaises((RuntimeError,ValueError)):
                        OWNER.host(NS(sample=lambda own:{**valid,key:valid[key]-1}),admission)
    def test_host_refuses_stale_future_slow_incomplete(self):
        with patch.object(OWNER.time,'perf_counter',return_value=10):
            for change in (dict(measuredAt=8.99),dict(measuredAt=10.01),dict(querySeconds=.501),dict(querySeconds=-1),dict(osProcessCount=99)):
                with self.subTest(change=change),self.assertRaises((RuntimeError,ValueError)):OWNER.host(NS(sample=lambda own:sample(**change)))
    def test_gpu_real_wrapper_begin_time_and_thresholds(self):
        for startup,floor in ((True,8192),(False,2048)):
            with patch.object(OWNER,'gpu_sample',return_value=dict(freeMiB=floor)) as gpu,patch.object(OWNER.time,'perf_counter',side_effect=[10,10.2]):
                row=OWNER.fresh_gpu(startup);self.assertEqual(row['measuredAt'],10);self.assertAlmostEqual(row['querySeconds'],.2);gpu.assert_called_once_with(timeout=1.)
            with patch.object(OWNER,'gpu_sample',return_value=dict(freeMiB=floor-1)),patch.object(OWNER.time,'perf_counter',side_effect=[10,10.2]),self.assertRaises((RuntimeError,ValueError)):OWNER.fresh_gpu(startup)
    def test_gpu_refuses_slow_or_regressed_query_and_propagates_failure(self):
        for times in ([10,11.001],[10,9]):
            with patch.object(OWNER,'gpu_sample',return_value=dict(freeMiB=8192)),patch.object(OWNER.time,'perf_counter',side_effect=times),self.assertRaises((RuntimeError,ValueError)):OWNER.fresh_gpu(True)
        with patch.object(OWNER,'gpu_sample',side_effect=TimeoutError('explicit GPU timeout')),self.assertRaises(TimeoutError):OWNER.fresh_gpu()
    def test_executable_stream_pin_rejects_changed_bytes(self):
        with tempfile.TemporaryDirectory() as root:
            target=Path(root)/'fake-python.exe';target.write_bytes(b'executable-boundary')
            row=dict(path=str(target.resolve()),bytes=target.stat().st_size,sha256=hashlib.sha256(target.read_bytes()).hexdigest())
            OWNER.file_pin_matches(row);target.write_bytes(b'changed-same-length')
            with self.assertRaises((RuntimeError,ValueError)):OWNER.file_pin_matches(row)

class Pulses(unittest.TestCase):
    def setUp(self):
        self.row=dict(schema='cat-ordinary-resident-pulse/1',nonce='a'*32,controller=dict(pid=1,creation=100),renderer=dict(pid=2,creation=200),sequence=1,measuredAt=10,stage='preSTART')
        self.api=NS(read_owned_atomic_snapshot=lambda *a:json.dumps(self.row).encode())
        self.pulse=OWNER.OrdinaryPulse(self.api,Path('C:/fixture'),'a'*32,self.row['controller'],self.row['renderer'],10)
    def observe(self,now):
        with patch.object(OWNER.time,'perf_counter',return_value=now):return self.pulse.observe()
    def test_initial_missing_then_valid_has_no_fake_progress(self):
        self.api.read_owned_atomic_snapshot=lambda *a:(_ for _ in ()).throw(FileNotFoundError())
        self.assertIsNone(self.observe(11));self.assertEqual((self.pulse.sequence,self.pulse.progress,self.pulse.last),(0,10,10))
        self.api.read_owned_atomic_snapshot=lambda *a:json.dumps(self.row).encode()
        self.observe(11.5);self.assertEqual((self.pulse.sequence,self.pulse.progress),(1,11.5))
    def test_initial_missing_overdue_and_missing_after_valid_refuse(self):
        self.api.read_owned_atomic_snapshot=lambda *a:(_ for _ in ()).throw(FileNotFoundError())
        with self.assertRaises((RuntimeError,ValueError)):self.observe(12.001)
        self.api.read_owned_atomic_snapshot=lambda *a:json.dumps(self.row).encode();self.observe(10)
        self.api.read_owned_atomic_snapshot=lambda *a:(_ for _ in ()).throw(FileNotFoundError())
        with self.assertRaises((RuntimeError,ValueError)):self.observe(10.1)
    def test_bad_identity_sequence_stage_and_clock_refuse(self):
        for key,value in (('schema','other'),('nonce','b'*32),('controller',dict(pid=1,creation=101)),('renderer',dict(pid=3,creation=200)),('sequence',0),('sequence',True),('stage','raw'),('measuredAt',float('nan')),('measuredAt',10.1),('measuredAt',7.99)):
            with self.subTest(key=key,value=value):
                changed={**self.row,key:value};self.api.read_owned_atomic_snapshot=lambda *a:json.dumps(changed).encode()
                with self.assertRaises((RuntimeError,ValueError)):self.observe(10)
    def test_sequence_progress_and_repeated_snapshot_timeout(self):
        self.observe(10);self.row.update(sequence=2,measuredAt=11);self.observe(11)
        self.row.update(measuredAt=12.5);self.observe(12.5);self.assertEqual(self.pulse.progress,11)
        self.row.update(measuredAt=13.01)
        with self.assertRaises((RuntimeError,ValueError)):self.observe(13.01)
        self.row.update(sequence=1,measuredAt=13.1)
        with self.assertRaises((RuntimeError,ValueError)):self.observe(13.1)

class HandshakeBranches(unittest.TestCase):
    def test_ready_uses_new_complete_membership_and_startup_gpu(self):
        events=[];identity=dict(pid=3,creation=300);controller=dict(pid=2,creation=200);descriptor=dict(nonce='a'*32)
        ready=dict(schema='cat-ordinary-resident-ready/1',nonce=descriptor['nonce'],descriptor={'pinned':True},sourceRef='f'*40,selection=LEASE.SELECTION,
                   controller=controller,renderer=identity,preSTART=True,innerJob={},rendererImage={'image':True})
        proof=NS(identity=identity,handle=33)
        members=NS(capture=lambda:events.append('fresh-complete-census') or [proof],contains=lambda value:value==identity)
        scope=dict(OWNER.__dict__,self=NS(run=Path('C:/fixture'),scope=dict(sourceRef='f'*40,executables=[{},dict(path='renderer.exe')])),
            descriptor=descriptor,child=NS(identity=controller),current=[],members=members,api=NS(member=lambda h,j:True),job=NS(handle=99,usage=lambda:{}),parent={},
            read_regular=lambda *a:json.dumps(ready).encode(),pin=lambda *a:{'pinned':True},inner_limits=lambda row:None,
            process_image=lambda *a:{'image':True},fresh_gpu=lambda startup=False:events.append(('gpu-startup',startup)),host=lambda *a,**k:events.append(('host-startup',k['admission'])),
            publish=lambda *a:events.append('admitted'),OrdinaryPulse=lambda *a:'pulse')
        exec(compile(branch('ready is None and'),str(POST/'ordinary_resident_owner.py'),'exec'),scope)
        self.assertEqual(scope['current'],[proof]);self.assertEqual(events,['fresh-complete-census',('gpu-startup',True),('host-startup',True),'admitted'])
    def test_final_request_refreshes_pulse_and_fresh_admission(self):
        events=[];identity=dict(pid=3,creation=300);controller=dict(pid=2,creation=200)
        request=dict(schema='cat-ordinary-resident-start-request/1',nonce='a'*32,controller=controller,renderer=identity,sequence=2,measuredAt=10)
        pulse=NS(sequence=1)
        def observe():pulse.sequence=2;events.append('fresh-pulse')
        pulse.observe=observe
        def gpu(startup=False):events.append(('gpu-startup',startup));return dict(measuredAt=10,freeMiB=8192)
        def host(*a,**kw):events.append(('host-startup',kw['admission']));return sample()
        scope=dict(OWNER.__dict__,self=NS(run=Path('C:/fixture'),source_check=lambda:events.append('source')),
                   request=None,descriptor=dict(nonce='a'*32),child=NS(identity=controller),ready=dict(renderer=identity),parent={},api=object(),job=NS(usage=lambda:{}),pulse=pulse,
                   read_regular=lambda *a:json.dumps(request).encode(),fresh_gpu=gpu,host=host,publish=lambda *a:events.append('admitted'),pin=lambda *a:{'pin':True})
        with patch.object(OWNER.time,'perf_counter',return_value=10):exec(compile(branch('not start_admitted'),str(POST/'ordinary_resident_owner.py'),'exec'),scope)
        self.assertTrue(scope['start_admitted']);self.assertEqual(events,['fresh-pulse','source',('gpu-startup',True),('host-startup',True),'admitted'])
    def test_final_request_refusal_propagates_without_ack(self):
        request=dict(schema='cat-ordinary-resident-start-request/1',nonce='a'*32,controller={},renderer={},sequence=1,measuredAt=10)
        events=[]
        scope=dict(OWNER.__dict__,self=NS(run=Path('C:/fixture'),source_check=lambda:None),descriptor=dict(nonce='a'*32),child=NS(identity={}),ready=dict(renderer={}),pulse=NS(sequence=1,observe=lambda:None),
                   read_regular=lambda *a:json.dumps(request).encode(),fresh_gpu=lambda **kw:(_ for _ in ()).throw(ValueError('GPU8192 refused')),publish=lambda *a:events.append('ack'))
        with patch.object(OWNER.time,'perf_counter',return_value=10),self.assertRaisesRegex(ValueError,'GPU8192'):exec(compile(branch('not start_admitted'),str(POST/'ordinary_resident_owner.py'),'exec'),scope)
        self.assertEqual(events,[])

if __name__=='__main__':unittest.main(argv=[sys.argv[0]]+REST)
