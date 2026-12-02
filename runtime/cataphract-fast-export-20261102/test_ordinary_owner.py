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
import errno
import os
import stat
import threading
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
LEASE=load('ordinary_resident_lease',(POST if (POST/'ordinary_resident_lease.py').is_file() else FAST)/'ordinary_resident_lease.py')
OWNER=load('ordinary_resident_owner',POST/'ordinary_resident_owner.py')
GIB=2**30

def branch(marker):
    tree=ast.parse((POST/'ordinary_resident_owner.py').read_bytes())
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='OrdinaryResidentOwner')
    # The same production branch can move into a shared arm helper without
    # changing this actual-source fixture's semantic entry. Unique match only.
    nodes=[n for method in cls.body if isinstance(method,ast.FunctionDef) for n in ast.walk(method)
           if isinstance(n,ast.If) and marker in ast.unparse(n.test)]
    if len(nodes)!=1:raise AssertionError('One actual production admission branch required')
    node=nodes[0]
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
    def conflict_observation_sequence(self,observation):
        """Actual refusal block + run_once; OS, arm and lifetime APIs are doubles.

        The supplied report is an explicit classifier-output boundary. This
        regression verifies durable evidence, propagation and close ordering;
        it does not qualify classification or native ownership anew.
        """
        tree=ast.parse((POST/'ordinary_resident_owner.py').read_bytes())
        cls=next(n for n in tree.body if isinstance(n,ast.ClassDef)and n.name=='OrdinaryResidentOwner')
        method=next(n for n in cls.body if isinstance(n,ast.FunctionDef)and n.name=='_run_arm')
        loop=next(n for n in method.body if isinstance(n,ast.While))
        start=next(i for i,n in enumerate(loop.body)if isinstance(n,ast.Assign)
            and any(isinstance(t,ast.Name)and t.id=='observed'for t in n.targets))
        end=next(i for i in range(start,len(loop.body))if isinstance(loop.body[i],ast.Expr)
            and isinstance(loop.body[i].value,ast.Call)and isinstance(loop.body[i].value.func,ast.Name)
            and loop.body[i].value.func.id=='need'and any(isinstance(a,ast.Constant)
                and a.value=='Game or unrelated renderer appeared'for a in loop.body[i].value.args))
        code=compile(ast.fix_missing_locations(ast.Module(body=copy.deepcopy(loop.body[start:end+1]),type_ignores=[])),
            str(POST/'ordinary_resident_owner.py'),'exec')
        with tempfile.TemporaryDirectory(prefix='ordinary-conflict-evidence-')as temporary:
            owner=object.__new__(OWNER.OrdinaryResidentOwner);owner.run=Path(temporary).resolve()/'run'
            owner.profile=OWNER.profile_for_cli('--ordinary-original-depth14')
            owner.scope_pin={'fixture':'scope'};owner.scope=dict(sourceRef='f'*40,executables=[]);owner.paths={}
            for name,stamp in (('original','20261201T010101Z'),('current','20261201T010102Z')):
                pilot=owner.profile.arm_root(owner.run,name)/('actor_same_film_'+stamp)
                owner.paths[name+'Out']=pilot/'numeric';owner.paths[name+'Scratch']=pilot/'scratch'
            owner.paths['python']=Path(sys.executable)
            events=[];owner.source_check=lambda:events.append('source');owner.allocation=lambda:0
            limits=owner.profile.limits
            job=NS(record={'closeAttempted':False},usage=lambda:dict(capBytes=limits['outerJobBytes'],
                processCapBytes=limits['outerProcessBytes'],flags=0x2330,affinity=0x5000,priority=0x4000))
            def close():events.append('job-close');job.record['closeAttempted']=True
            job.close=close
            def mask(process,actual,system):actual._obj.value=0x5000;system._obj.value=0xffff;return True
            api=NS(api=NS(GetCurrentProcess=lambda:1,GetProcessAffinityMask=mask))
            class Cancellation:
                def __init__(self,callback):self.callback=callback;self.completed=False;self.error=None
                def close(self):
                    if not self.completed:self.callback();self.completed=True
            class Watchdog:
                def __init__(self,*a,**kw):pass
                def start(self):events.append('watchdog-start')
                def stop(self):events.append('watchdog-stop');return True
            class Members:
                def __init__(self,*a):events.append('members-create')
                def close(self):events.append('members-close')
                def wait_after_original_close(self):events.append('held-wait');return {'complete':True}
            observations=[]
            def arm(api,actual_job,watchdog,members,began,result,name,worker_deadline):
                self.assertIs(actual_job,job);events.append(('arm',name))
                def observe(windows,classifier,retained,observed):
                    self.assertIs(retained,members);events.append(('observe',name))
                    observed.update(copy.deepcopy(observation));observations.append(observed)
                scope=dict(OWNER.__dict__,windows=object(),classifier=object(),members=members,
                    result=result,observe_host_conflicts=observe)
                exec(code,scope)
                target=owner.profile.arm_paths(owner.paths,name)['out'].parent
                target.mkdir(parents=True);(target/'SUPERVISION.json').write_text('{}')
                return {'explicit_terminal_arm_boundary':True}
            owner._run_arm=arm;caught=None
            with patch.object(OWNER.time,'perf_counter',return_value=100.),patch.object(OWNER.native,'Native',return_value=api),\
                 patch.object(OWNER.native,'OwnedRunJob',return_value=job),patch.object(OWNER,'host',return_value={}),\
                 patch.object(OWNER,'fresh_gpu',return_value={'freeMiB':8192}),\
                 patch.object(OWNER.shutil,'disk_usage',return_value=NS(free=1000*GIB)),\
                 patch.object(OWNER.safety,'OwnedJobCancellation',Cancellation),patch.object(OWNER.safety,'ProgressWatchdog',Watchdog),\
                 patch.object(OWNER,'RetainedOuterMembers',Members):
                try:owner.run_once()
                except (RuntimeError,ValueError)as error:caught=error
            # Read the actual finally-published RESULT, not its live dictionary.
            result=OWNER.parsed((owner.run/'RESULT.json').read_bytes())
            return events,result,caught,observations

    def test_20_conflict_refusal_evidence_survives_result_and_close_first_cancellation(self):
        refused=dict(schema='cat-raw-host-conflict-observation/1',processSnapshotStartedAt=90.,
            processSnapshotFinishedAt=90.1,membershipFinishedAt=90.2,candidateCount=1,reportedCount=1,
            truncatedCount=0,refusedCount=1,retainedIdentities=[],candidates=[dict(pid=400,name='foreign-renderer.exe',
                identity=None,identityExact=False,live=None,exactOuterMember=None,exempted=False,classification='outside-retained-set')])
        events,result,error,observations=self.conflict_observation_sequence(refused)
        self.assertIsNotNone(error);self.assertEqual(str(error),'Game or unrelated renderer appeared')
        self.assertEqual(result['failure'],repr(error));self.assertFalse(result['passed'])
        self.assertIn('hostConflictRefusal',result)
        self.assertEqual(result['hostConflictRefusal'],refused);self.assertEqual(observations,[refused])
        self.assertEqual([e for e in events if isinstance(e,tuple)and e[0]=='arm'],[('arm','original')])
        self.assertEqual([e for e in events if isinstance(e,tuple)and e[0]=='observe'],[('observe','original')])
        self.assertEqual(events.count('job-close'),1);self.assertLess(events.index('job-close'),events.index('held-wait'))
        self.assertTrue(result['outerJobCloseCompleted']);self.assertTrue(result['cancelledRetainedRoster']['complete'])
        for observation in ({},dict(refused,refusedCount=0,candidates=[dict(refused['candidates'][0],
                identity={'pid':400,'creation':123},identityExact=True,live=True,exactOuterMember=True,
                exempted=True,classification='exact-live-owned')])):
            with self.subTest(clear=not observation):
                events,result,error,observations=self.conflict_observation_sequence(observation)
                self.assertIsNone(error);self.assertTrue(result['passed']);self.assertNotIn('hostConflictRefusal',result)
                self.assertEqual([e for e in events if isinstance(e,tuple)and e[0]=='observe'],
                    [('observe','original'),('observe','current')])
                self.assertEqual(observations,[observation,observation])
                self.assertNotIn('held-wait',events);self.assertEqual(events.count('job-close'),1)

    def test_ready_uses_new_complete_membership_and_startup_gpu(self):
        events=[];identity=dict(pid=3,creation=300);controller=dict(pid=2,creation=200);descriptor=dict(nonce='a'*32)
        ready=dict(schema='cat-ordinary-resident-ready/1',nonce=descriptor['nonce'],descriptor={'pinned':True},sourceRef='f'*40,selection=LEASE.SELECTION,
                   controller=controller,renderer=identity,preSTART=True,innerJob={},rendererImage={'image':True})
        proof=NS(identity=identity,handle=33)
        members=NS(capture=lambda:events.append('fresh-complete-census') or [proof],contains=lambda value:value==identity)
        scope=dict(OWNER.__dict__,arm_root=Path('C:/fixture'),self=NS(profile=OWNER.RESIDENT2,run=Path('C:/fixture'),scope=dict(sourceRef='f'*40,executables=[{},dict(path='renderer.exe')]),_gpu_proof=lambda *a:None),
            descriptor=descriptor,child=NS(identity=controller),current=[],members=members,api=NS(member=lambda h,j:True),job=NS(handle=99,usage=lambda:{}),parent={},
            read_regular=lambda *a:json.dumps(ready).encode(),pin=lambda *a:{'pinned':True},inner_limits=lambda row,limits=LEASE.LIMITS:None,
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
        scope=dict(OWNER.__dict__,arm_root=Path('C:/fixture'),self=NS(profile=OWNER.RESIDENT2,run=Path('C:/fixture'),scope={},source_check=lambda:events.append('source')),
                   request=None,descriptor=dict(nonce='a'*32),child=NS(identity=controller),ready=dict(renderer=identity),parent={},api=object(),job=NS(usage=lambda:{}),pulse=pulse,
                   read_regular=lambda *a:json.dumps(request).encode(),fresh_gpu=gpu,host=host,publish=lambda *a:events.append('admitted'),pin=lambda *a:{'pin':True})
        with patch.object(OWNER.time,'perf_counter',return_value=10):exec(compile(branch('not start_admitted'),str(POST/'ordinary_resident_owner.py'),'exec'),scope)
        self.assertTrue(scope['start_admitted']);self.assertEqual(events,['fresh-pulse','source',('gpu-startup',True),('host-startup',True),'admitted'])
    def test_final_request_refusal_propagates_without_ack(self):
        request=dict(schema='cat-ordinary-resident-start-request/1',nonce='a'*32,controller={},renderer={},sequence=1,measuredAt=10)
        events=[]
        scope=dict(OWNER.__dict__,arm_root=Path('C:/fixture'),self=NS(profile=OWNER.RESIDENT2,run=Path('C:/fixture'),scope={},source_check=lambda:None),descriptor=dict(nonce='a'*32),child=NS(identity={}),ready=dict(renderer={}),pulse=NS(sequence=1,observe=lambda:None),
                   read_regular=lambda *a:json.dumps(request).encode(),fresh_gpu=lambda **kw:(_ for _ in ()).throw(ValueError('GPU8192 refused')),publish=lambda *a:events.append('ack'))
        with patch.object(OWNER.time,'perf_counter',return_value=10),self.assertRaisesRegex(ValueError,'GPU8192'):exec(compile(branch('not start_admitted'),str(POST/'ordinary_resident_owner.py'),'exec'),scope)
        self.assertEqual(events,[])


class IdleReadback(unittest.TestCase):
    """Actual outer query method; OS calls are an explicit retained-handle double."""
    def owner(self):
        import ordinary_profiles as profile
        selected=dict(schema='cat-owned-gpu-scheduling/1',priorityClass=0,helperSha256='a'*64)
        hold=dict(gpuScheduling=selected,gpuEntryWait=profile.IDLE_GPU_ENTRY_WAIT_POLICY,originalDepth14=True,
            ordinaryDiagnosticOwner=dict(schema=profile.ORIGINAL_DEPTH14.owner_schema),
            qualificationScope=profile.ORIGINAL_DEPTH14.qualification,sameFilmScope=profile.ORIGINAL_DEPTH14.films,
            cyclesConcurrentStatesFactor='0.25')
        owner=object.__new__(OWNER.OrdinaryResidentOwner);owner.scope_pin=dict(path='C:/scope',bytes=1,sha256='f'*64)
        owner.scope=dict(schema=profile.ORIGINAL_DEPTH14.scope_schema,selection=profile.ORIGINAL_DEPTH14.selection,
            gpuScheduling=selected,gpuEntryWait=profile.IDLE_GPU_ENTRY_WAIT_POLICY,
            sourcePins=[dict(path='C:/exact/gpu_process_priority.py',bytes=1,sha256='a'*64)])
        return owner,hold

    def test_outer_query_uses_only_retained_renderer_and_current_job_then_binds_scope(self):
        owner,hold=self.owner();calls=[];renderer=dict(pid=40,creationFileTime=80)
        class Boundary:
            def __init__(self,handle,pid,job):calls.append((handle,pid,job))
            def query(self):return dict(schema='cat-owned-process-gpu-priority/1',pid=40,
                identity=dict(pid=40,creation_filetime=80,live=True),priority_class=0)
        owner._gpu_priority_module={'GpuProcessPriority':Boundary}
        with patch.object(OWNER,'checked_scope',return_value=hold),patch.object(OWNER,'pinned',return_value=b'# pinned helper'),\
             patch.object(OWNER.time,'perf_counter',return_value=10):
            proof=owner._gpu_proof(44,renderer,NS(handle=55))
        self.assertEqual(calls,[(44,40,55)]);self.assertEqual(proof['proof']['scope'],owner.scope_pin)
        self.assertEqual(proof['proof']['measuredAt'],10)

    def test_outer_wrong_or_unqueryable_priority_refuses_and_default_has_no_module_work(self):
        owner,hold=self.owner();renderer=dict(pid=40,creationFileTime=80)
        for value in (1,'error'):
            class Boundary:
                def __init__(self,*args):pass
                def query(self):
                    if value=='error':raise OSError('controlled getter failure')
                    return dict(schema='cat-owned-process-gpu-priority/1',pid=40,
                        identity=dict(pid=40,creation_filetime=80,live=True),priority_class=value)
            owner._gpu_priority_module={'GpuProcessPriority':Boundary}
            with patch.object(OWNER,'checked_scope',return_value=hold),patch.object(OWNER,'pinned',return_value=b'# pinned helper'),\
                 patch.object(OWNER.time,'perf_counter',return_value=10),self.assertRaises((RuntimeError,OSError)):
                owner._gpu_proof(44,renderer,NS(handle=55))
        owner.scope={}
        with patch.object(OWNER,'checked_scope',side_effect=AssertionError('Default must not select or query')):
            self.assertIsNone(owner._gpu_proof(44,renderer,NS(handle=55)))


class Allocations(unittest.TestCase):
    """Real publication interleaving; explicit errors/stat sizes for rare caps."""
    def owner(self,root):
        owner=object.__new__(OWNER.OrdinaryResidentOwner)
        owner.run=Path(root)/'run';owner.paths={k:Path(root)/k for k in ('bank','scratch')}
        for directory in (owner.run,*owner.paths.values()):directory.mkdir()
        return owner

    def publication(self,pending_name,target_name,replace_old=False):
        with tempfile.TemporaryDirectory() as root:
            owner=self.owner(root);pending=owner.run/pending_name;target=owner.run/target_name
            if replace_old:target.write_bytes(b'old')
            ready=threading.Event();release=threading.Event();published=threading.Event();errors=[]
            def writer():
                try:
                    OWNER.publish(pending,{'payload':'x'*9000})
                    ready.set()
                    if not release.wait(2):raise RuntimeError('Bounded publication trigger expired')
                    pending.replace(target)  # Actual native filesystem rename, not a fake ENOENT.
                except BaseException as error:errors.append(error)
                finally:published.set()
            thread=threading.Thread(target=writer);thread.start()
            original=Path.lstat;triggered=False
            def after_enumeration(path,*a,**kw):
                nonlocal triggered
                if path==pending and not triggered:
                    triggered=True;release.set()
                    if not published.wait(2):raise RuntimeError('Bounded publisher completion expired')
                    if errors:raise errors[0]
                return original(path,*a,**kw)
            try:
                self.assertTrue(ready.wait(2))
                with patch.object(Path,'lstat',after_enumeration):allocated=owner.allocation()
            finally:
                release.set();thread.join(2)
                self.assertFalse(thread.is_alive())
            if errors:raise errors[0]
            self.assertTrue(triggered)
            self.assertEqual(allocated,2*2**20+((target.stat().st_size+4095)//4096)*4096+4096)
            self.assertFalse(pending.exists())
            # Stable final accounting uses the same path after publisher closure.
            self.assertEqual(owner.allocation(),allocated)

    def test_atomic_publish_between_enumeration_and_lstat_counts_destination(self):
        self.publication('INNER_PULSE.json.pending','INNER_PULSE.json')

    def test_arbitrary_rename_recounts_entire_roster_without_name_exemption(self):
        self.publication('unrelated.data','moved.data',replace_old=True)

    def test_persistent_missing_entry_stops_after_three_whole_censuses(self):
        with tempfile.TemporaryDirectory() as root:
            owner=self.owner(root);missing=owner.run/'gone';calls=[]
            def enumerate_entries(path,*a,**kw):calls.append(path);return iter([missing])
            with patch.object(Path,'rglob',enumerate_entries),self.assertRaises(FileNotFoundError) as error:owner.allocation()
            self.assertEqual(error.exception.errno,errno.ENOENT)
            self.assertEqual(calls,[owner.run]*3)

    def test_non_enoent_access_and_io_errors_propagate_without_retry(self):
        for error in (PermissionError(errno.EACCES,'denied'),OSError(errno.EIO,'I/O'),FileNotFoundError(errno.EACCES,'wrong subclass errno')):
            with self.subTest(error=repr(error)),tempfile.TemporaryDirectory() as root:
                owner=self.owner(root);leaf=owner.run/'file';leaf.write_bytes(b'x');original=Path.lstat;calls=[]
                def fail(path,*a,**kw):
                    if path==leaf:calls.append(path);raise error
                    return original(path,*a,**kw)
                with patch.object(Path,'lstat',fail),self.assertRaises(type(error)) as caught:owner.allocation()
                self.assertIs(caught.exception,error);self.assertEqual(calls,[leaf])

    def test_reparse_and_byte_caps_remain_fatal(self):
        for attributes,size in ((0x400,1),(0,2**30)):
            with self.subTest(attributes=attributes,size=size),tempfile.TemporaryDirectory() as root:
                owner=self.owner(root);leaf=owner.run/'file';leaf.write_bytes(b'x');original=Path.lstat
                def reported(path,*a,**kw):
                    if path==leaf:return NS(st_file_attributes=attributes,st_mode=stat.S_IFREG,st_size=size)
                    return original(path,*a,**kw)
                with patch.object(Path,'lstat',reported),self.assertRaises((RuntimeError,ValueError)):owner.allocation()

    def test_entry_cap_remains_fatal(self):
        with tempfile.TemporaryDirectory() as root:
            owner=self.owner(root);leaf=owner.run/'file';leaf.write_bytes(b'x')
            with patch.object(Path,'rglob',return_value=iter([leaf]*4097)),self.assertRaises((RuntimeError,ValueError)):owner.allocation()

    def test_classification_uses_same_lstat_snapshot(self):
        with tempfile.TemporaryDirectory() as root:
            owner=self.owner(root);leaf=owner.run/'file';leaf.write_bytes(b'x'*8193)
            # Classification must not silently become a tiny directory charge if
            # a second path stat sees a moved name. The first lstat remains valid.
            with patch.object(Path,'is_file',side_effect=AssertionError('second path lookup')):
                self.assertEqual(owner.allocation(),2*2**20+16384)


if __name__=='__main__':unittest.main(argv=[sys.argv[0]]+REST)
