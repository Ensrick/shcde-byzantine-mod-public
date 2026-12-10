"""Actual control/lifecycle with explicit fake native job/scene boundaries."""
import ast
from datetime import datetime,timezone
import hashlib
from contextlib import redirect_stderr
from contextlib import nullcontext
import importlib.util
import io
import json
import os
import subprocess
from pathlib import Path
import sys
import tempfile
import time
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'.git').exists())
sys.path.insert(0,str(ROOT/'runtime/cataphract-fast-export-20261102'))
spec=importlib.util.spec_from_file_location('samefilm_candidate',HERE/'actor_same_film_probe.py')
probe=importlib.util.module_from_spec(spec);spec.loader.exec_module(probe)
from buffers import NativeFields
from catalogue_repeat_probe import StagedInputWitness
from native_packet import encode,quantize_depth_mm


class Control(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='samefilm-pure-',dir=HERE);self.addCleanup(self.temp.cleanup)
        self.out=Path(self.temp.name);self.events=[];self.cache=False;self.matrix=1.;self.bad_b=False;self.bad_guard=False
        self.render=NS(engine='CYCLES',use_compositing=True,use_sequencer=False,use_persistent_data=True)
        self.cap=NS(s=NS(render=self.render))
        self.plan=NS(width=16,height=16,placements=((probe.ENTRY,4,4),))
        self.boxes={probe.ENTRY:(10,20,6,6)}
        self.a=self.fields(.25);self.b=self.fields(.375);self.a2=self.fields(.25)

    def fields(self,team):
        rgba=np.zeros((16,16,4),np.float32);rgba[5:9,5:9,:3]=.5;rgba[5:9,5:9,3]=1
        return NativeFields(rgba,np.full((16,16),30,np.float32),np.ones((16,16),np.float32),np.full((16,16),team,np.float32))

    def witness(self):
        return StagedInputWitness(dict(camera=dict(matrix=self.matrix),cycles=dict(samples=64),
            film_target_images=[dict(name='ChiRho',has_data=self.cache,colorspace='sRGB')]),{})

    def manager(self):
        owner=self
        class Manager:
            def __enter__(self):
                owner.events.append('direct-enter');owner.render.engine='CAT_CYCLES_READBACK';owner.render.use_compositing=False
                self.record=dict(complete=False)
                return self
            def render(self,arm,extent):
                assert arm=='pbr2x' and extent==(owner.plan.width,owner.plan.height)
                owner.events.append('B')
                if owner.bad_b:raise RuntimeError('NativeBfailed')
                return owner.b,dict(sequence=1,render_calls=1,finish_calls=1,errors=[],diagnostic_compositor=False)
            def __exit__(self,*args):
                owner.events.append('guard');owner.render.engine='CYCLES';owner.render.use_compositing=True
                self.record['complete']=True
                if owner.bad_guard:owner.matrix=2.
        return Manager()

    def stock(self):self.events.append('A2');return self.a2

    def make(self,**changes):
        options=dict(witness=self.witness,stock=self.stock,manager=self.manager,
            guard=lambda:self.events.append('guard'),check=lambda name:self.events.append(name),encode=encode,quantize=quantize_depth_mm)
        options.update(changes)
        return probe.SameFilm(self.cap,np,self.out,self.plan,self.boxes,**options)

    def dispatch(self,value):
        with redirect_stderr(io.StringIO()):
            value.stage('pre_render');self.events.append('A');value.stage('after_field_read');self.cache=True;value(self.a)

    def test_three_jobs_one_stage_raw_pass_and_encoded_comparisons(self):
        value=self.make();self.dispatch(value);r=value.result
        self.assertTrue(r['complete']);self.assertEqual(r['actual_bpy_jobs'],3)
        self.assertEqual([row['label']for row in r['jobs']],['A','B','A2'])
        self.assertEqual(self.events.count('A'),1);self.assertEqual(self.events.count('B'),1);self.assertEqual(self.events.count('A2'),1)
        self.assertEqual(r['comparisons']['A_B_raw']['team']['maximum_absolute_difference'],.125)
        self.assertEqual(r['comparisons']['A_A2_raw']['team']['bit_changes'],0)
        self.assertEqual(r['comparisons']['B_A2_raw']['team']['maximum_absolute_difference'],.125)
        self.assertEqual(r['target']['A']['raw']['weight']['opaque_mean'],1.)
        self.assertEqual(r['target']['B']['raw']['team']['opaque_mean'],.375)
        self.assertTrue(r['direct_scope']['complete'])
        self.assertFalse(r['input_comparisons'][0]['cache_state_equal'])
        self.assertTrue(r['input_comparisons'][-1]['cache_state_equal'])
        self.assertEqual(len(list(self.out.glob('INPUT_*.json'))),6)
        self.assertEqual(len(list(self.out.glob('TARGET_*.cly'))),3)
        self.assertEqual(len(list(self.out.glob('*.npz'))),1)
        with np.load(self.out/'FILM_A_B.npz',allow_pickle=False)as archive:
            self.assertEqual(set(archive.files),{side+'_'+name for side in('A','B')for name in value.NAMES})
            self.assertTrue(np.array_equal(archive['B_team'],self.b.team))

    def test_camera_mutation_aborts_before_next_native_job(self):
        value=self.make()
        with redirect_stderr(io.StringIO()):
            value.stage('pre_render');value.stage('after_field_read');self.matrix=2.
            with self.assertRaisesRegex(RuntimeError,'inputs changed'):value(self.a)
        self.assertNotIn('B',self.events);self.assertFalse(value.completed)

    def test_guard_input_mutation_after_B_prevents_stock_A2(self):
        self.bad_guard=True;value=self.make()
        with self.assertRaisesRegex(RuntimeError,'inputs changed'):self.dispatch(value)
        self.assertIn('B',self.events);self.assertNotIn('A2',self.events)
        self.assertEqual(self.render.engine,'CYCLES')
        self.assertFalse(value.completed)

    def test_failed_B_still_retires_manager_and_keeps_partial_receipt(self):
        self.bad_b=True;value=self.make()
        with self.assertRaisesRegex(RuntimeError,'NativeBfailed'):self.dispatch(value)
        self.assertIn('guard',self.events);self.assertEqual(self.render.engine,'CYCLES')
        self.assertEqual(value.result['actual_bpy_jobs'],1)
        self.assertEqual(len(value.result['jobs']),2)
        self.assertFalse(value.result['complete'])

    def test_duplicate_pre_render_and_oversized_output_refuse(self):
        value=self.make()
        with redirect_stderr(io.StringIO()):
            value.stage('pre_render')
            with self.assertRaisesRegex(RuntimeError,'Only one'):value.stage('pre_render')
        self.plan.width=self.plan.height=1024
        with self.assertRaisesRegex(RuntimeError,'output forecast'):self.make()

    def test_cache_transition_does_not_hide_colorspace_or_sampler_changes(self):
        a=self.witness();self.cache=True;b=self.witness()
        self.assertTrue(probe.witness_comparison(a,b)['required_inputs_equal'])
        value=json.loads(b.raw);value['film_target_images'][0]['colorspace']='Non-Color'
        with self.assertRaisesRegex(RuntimeError,'inputs changed'):probe.witness_comparison(a,StagedInputWitness(value,{}))
        value=json.loads(b.raw);value['cycles']['samples']=32
        with self.assertRaisesRegex(RuntimeError,'inputs changed'):probe.witness_comparison(a,StagedInputWitness(value,{}))

    def test_no_restaging_calls_between_jobs_in_actual_observer(self):
        tree=ast.parse((HERE/'actor_same_film_probe.py').read_bytes())
        cls=next(n for n in tree.body if isinstance(n,ast.ClassDef)and n.name=='SameFilm')
        callback=next(n for n in cls.body if isinstance(n,ast.FunctionDef)and n.name=='__call__')
        names=[n.func.attr for n in ast.walk(callback)if isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)]
        self.assertFalse(set(names)&{'snapshot','_stage_pool','_render_arm','facing','_assign'})
        function=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='run_film')
        names=[n.func.attr for n in ast.walk(function)if isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)]
        self.assertEqual(names.count('_stage_pool'),1);self.assertEqual(names.count('_render_arm'),1)

    def test_maintained_backend_keeps_compositor_parking_and_all_owned_mesh_guards(self):
        """Use the real maintained wrapper; only Cycles/RNA objects are fake."""
        import pool_readback as maintained
        from test_pool_readback import PoolReadbackTests,compositor_fixture,ID
        fixture=PoolReadbackTests();fixture.setUp()
        for mode in ('valid','compositor','parking','inactive_mesh','phase'):
            cap,source=compositor_fixture();cap.tile_geometry['inactive']=(ID(17),None,None)
            checked=[]
            def meshes(values,*,allow_slots):
                self.assertTrue(allow_slots)
                self.assertEqual([v.as_pointer()for v in values],[16,17])
                checked.append('all_meshes')
                if mode=='inactive_mesh':raise RuntimeError('foreign inactive mesh')
            cap._preflight_meshes=meshes
            def parking():
                checked.append('parking')
                if mode=='parking':raise RuntimeError('foreign parking')
            cap._preflight_parking=parking
            backend,_=fixture.backend(cap,guard=lambda:checked.append('source_image_guard'))
            self.assertIsInstance(backend,maintained.DirectPoolReadback)
            if mode=='compositor':cap.fields.inputs[-1].links.clear()
            if mode=='phase':cap.phase+=1
            if mode=='valid':
                backend._pre_close()
                self.assertEqual(checked,['parking','all_meshes','source_image_guard'])
            else:
                with self.assertRaises(RuntimeError):backend._pre_close()
                self.assertNotIn('source_image_guard',checked)

    def test_cli_has_only_four_fixed_arguments_and_hold_precedes_imports(self):
        base=['--source-ref','1'*40,'--out',str(self.out/'numeric'),'--scratch',str(self.out/'scratch'),'--start-token',str(self.out/'START')]
        args=probe.parse(base);self.assertEqual(args.source_ref,'1'*40)
        for extra in('--samples','--action','--cache','--max-contexts','--engine','--outp'):
            with redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):probe.parse(base+[extra,'32'])
        events=[]
        with patch.object(probe,'authorize',side_effect=RuntimeError('HOLD')):
            with self.assertRaisesRegex(RuntimeError,'HOLD'):probe.main(base)
        self.assertFalse((self.out/'numeric').exists())

    def test_cold_isolated_entry_bootstraps_maintained_modules_before_authorization(self):
        script="import runpy,sys,importlib.util;runpy.run_path(sys.argv[1],run_name='cold_source');print(importlib.util.find_spec('resource_safety').origin)"
        child=subprocess.run([sys.executable,'-I','-B','-c',script,str(HERE/'actor_same_film_probe.py')],
            cwd=self.out,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=10)
        self.assertEqual(child.returncode,0,child.stderr)
        self.assertEqual(Path(child.stdout.strip()).resolve(),ROOT/'runtime/cataphract-fast-export-20261102/resource_safety.py')

    def test_cold_exact_lazy_graph_preloads_before_unchanged_constructor_seal(self):
        script="""import ast,hashlib,json,runpy,sys
from pathlib import Path
path=Path(sys.argv[1]);ns=runpy.run_path(str(path),run_name='cold_lifecycle')
from action_export import ExecutedHelperWitness
tree=ast.parse(path.read_bytes());main=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main')
calls=[n for n in ast.walk(main)if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='preload_film_helpers']
if calls:
 assert len(calls)==1
 after=next(n for n in ast.walk(main)if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='verify_sources'and n.args and isinstance(n.args[0],ast.Constant)and n.args[0].value=='after-construction')
 assert calls[0].lineno<after.lineno
 eval(compile(ast.Expression(calls[0]),'actual preload call','eval'),ns)
def pins():
 result={}
 for module in tuple(sys.modules.values()):
  name=getattr(module,'__file__',None)
  if isinstance(name,str):
   source=Path(name).resolve()
   if source.is_relative_to(ns['ROOT'])and source.suffix=='.py':
    raw=source.read_bytes();result[str(source)]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
 return result
seal=ExecutedHelperWitness(pins());seal.verify('after-construction',pins())
import catalogue_repeat_probe,pool_readback
seal.verify('before-close',pins())
try:seal.verify('before-close',{**pins(),'unexpected-late-helper.py':dict(bytes=1,sha256='a'*64)})
except RuntimeError:print('preloaded-and-unknown-growth-refused')
else:raise AssertionError('Source seal was weakened')
"""
        child=subprocess.run([sys.executable,'-I','-B','-c',script,str(HERE/'actor_same_film_probe.py')],
            cwd=self.out,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=10)
        self.assertEqual(child.returncode,0,child.stderr)
        self.assertEqual(child.stdout.strip(),'preloaded-and-unknown-growth-refused')

    def test_real_gate_and_supervisor_natural_requested_and_yielded_retirement(self):
        import pressure_gate
        import supervise
        for label,requested,yielded in (('natural',False,False),('requested',True,False),('yielded',True,True)):
            run=self.out/label;run.mkdir();token=run/'START'
            token.write_text(json.dumps(dict(schema='cat-fast-pilot-start/1',pid=os.getpid(),supervisorPid=os.getppid(),
                issuedUtc=datetime.now(timezone.utc).isoformat(),adaptiveMemory=dict(schema='cat-adaptive-start/1',session='1'*32))))
            gate=pressure_gate.PressureGate.from_start(token,allowed_root=self.out)
            if requested:
                (run/'MEMORY_PRESSURE.json').write_text(json.dumps(dict(schema='cat-memory-pressure-request/1',session='1'*32,sequence=1,reason='fixture request')))
                with self.assertRaises(pressure_gate.CooperativeMemoryYield):gate.poll('after_native_return')
            proof=dict(complete=True,remaining_owned_resources=0,errors=[])
            result=dict(complete=not yielded,yielded_for_memory=yielded,cleanup=proof,cleanup_errors=[])
            failed=dict(result,cleanup=dict(complete=False,remaining_owned_resources=1,errors=['owner']),cleanup_errors=['owner'])
            self.assertFalse(probe.acknowledge_result(gate,failed));self.assertFalse((run/'MEMORY_QUIESCED.json').exists())
            self.assertEqual(probe.acknowledge_result(gate,result),requested)
            self.assertEqual((run/'MEMORY_QUIESCED.json').exists(),requested)
            # Actual finalize logic; only OS retirement and authority boundaries are fake.
            pilot=supervise.PilotSupervisor.__new__(supervise.PilotSupervisor)
            pilot.run=run;pilot.budget=probe.JOB;pilot._adaptive_session=gate.session;pilot._adaptive_request=gate.request
            pilot._adaptive_request_cause='fixture';pilot._adaptive_cleanup_grace=60.;pilot._adaptive_decision=None
            for name in ('_adaptive_last_observation','_adaptive_last_job_usage','_adaptive_last_current_private','_adaptive_postexit_counter_error'):
                setattr(pilot,name,None)
            pilot._adaptive_max_current_private=0;pilot._adaptive_export=False;pilot._adaptive_same_film=True
            pilot._raw_admission_request=None
            pilot._pressure_protocol=pressure_gate;pilot._adaptive_start_hash=gate.signature;pilot._adaptive_child=NS(poll=lambda:0)
            pilot.clock=lambda:10.;pilot.deadline=100.;pilot.watchdog=NS(reason=None);validated=[]
            pilot.validate_work_envelope=lambda:validated.append('authority')
            record=dict(error=None,reason=None,cleanupErrors=[],exitCode=0,pid=os.getpid(),state='COMPLETE',adaptiveYielded=False,
                ownedJobCloseCompleted=True,finalJob=dict(limitBytes=probe.JOB,flags=supervise.JOB_FLAGS,affinity=supervise.AFFINITY,
                    priorityClass=supervise.subprocess.BELOW_NORMAL_PRIORITY_CLASS))
            pilot._adaptive_finish(record)
            self.assertEqual(validated,['authority']);self.assertEqual(record['adaptiveYielded'],requested)
            self.assertEqual(record['state'],'YIELDED_FOR_MEMORY'if requested else 'COMPLETE')
            if requested:self.assertIsNone(record['adaptiveMemory']['acknowledgment']['checkpoint'])
            else:self.assertNotIn('acknowledgment',record['adaptiveMemory'])
            # A purported yield without a real latched request still fails the original gate.
            if not requested:
                result.update(complete=False,yielded_for_memory=True)
                with self.assertRaises(pressure_gate.PressureGateError):probe.acknowledge_result(gate,result)
                self.assertFalse((run/'MEMORY_QUIESCED.json').exists())
                (run/'MEMORY_QUIESCED.json').write_text('{}')
                with self.assertRaisesRegex(RuntimeError,'Unrequested'):pilot._adaptive_finish(record)

    def test_both_actual_main_calls_forward_six_gib_through_real_readonly_factory(self):
        """Actual candidate factory/START validator; fake only Windows counters."""
        folder=HERE if HERE==ROOT/'runtime/cataphract-fast-export-20261102' else HERE.parent/'same_film_sampler_source'
        def load(name):
            spec=importlib.util.spec_from_file_location('samefilm_scoped_'+name,folder/(name+'.py'))
            value=importlib.util.module_from_spec(spec);sys.modules[spec.name]=value;spec.loader.exec_module(value)
            return value
        sampler,role=load('hybrid_batch_probe'),load('catalogue_thread_role')
        tree=ast.parse((HERE/'actor_same_film_probe.py').read_bytes())
        main=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main')
        role_call=next(n for n in ast.walk(main)if isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)and n.func.attr=='from_start_token')
        direct_call=next(n for n in ast.walk(main)if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='current_memory_sampler')
        constructed=[];job=dict(jobMemoryLimitEnabled=True,jobMemoryLimit=probe.JOB,peakJobMemory=64*2**20)
        class ReadonlyProbe:
            def __init__(self):
                constructed.append('probe');self.startup=dict(currentJob=job)
                self._api=NS(kernel=NS(GetCurrentProcess=lambda:1),current_job=lambda:job)
            def snapshot(self):return dict(availablePhysical=8*2**30,processAvailableCommit=16*2**30,systemAvailableCommit=16*2**30)
        class ReadonlyWindows:
            def counters(self,own):return dict(private=123,ws=100,peak_ws=100,peak_commit=123)
        def fake_spec(name,path):
            def populate(module):
                if str(path).endswith('system_probe.py'):module.MemoryProbe=ReadonlyProbe
                else:module.Windows=ReadonlyWindows
            return NS(loader=NS(exec_module=populate))
        token=dict(schema='cat-fast-pilot-start/1',pid=10,supervisorPid=9,jobCommitLimitBytes=probe.JOB,
            blenderThreads=2,issuedUtc=datetime.now(timezone.utc).isoformat())
        path=self.out/'START';path.write_text(json.dumps(token))
        identity=dict(pid=10,parent_pid=9,native_arguments=['blender','-t','2'])
        scope=dict(args=NS(start_token=path),job_budget=probe.JOB,Cpu1ToGpu2Role=role.Cpu1ToGpu2Role,
            current_memory_sampler=sampler.current_memory_sampler)
        with patch.object(sampler.importlib.util,'spec_from_file_location',side_effect=fake_spec), \
                patch.object(sampler.importlib.util,'module_from_spec',side_effect=lambda spec:NS()), \
                patch.dict(sys.modules,{'hybrid_batch_probe':sampler}),patch.object(role,'runtime_identity',return_value=identity):
            admitted=eval(compile(ast.Expression(role_call),'actual role call','eval'),scope)
            self.assertEqual(admitted.check_runtime()['job_limit_bytes'],probe.JOB)
            sample,startup=eval(compile(ast.Expression(direct_call),'actual sampler call','eval'),scope)
            self.assertEqual(sample()['job_limit_bytes'],probe.JOB)
            self.assertEqual(startup['currentJob']['jobMemoryLimit'],probe.JOB)
            with self.assertRaises(RuntimeError):sampler.current_memory_sampler() # Legacy5.5 rejects actual6.
            before=len(constructed)
            with self.assertRaises((ValueError,RuntimeError)):sampler.current_memory_sampler(max_job_bytes=probe.JOB+1)
            self.assertEqual(len(constructed),before) # Invalid extension cannot query even fake counters.

    def test_actual_frozen_constructor_boundary_and_compatibility_census(self):
        import action_export as driver
        from output_census import FreshOutputCensus,OutputLimits
        source=ROOT/'art/cataphract/production/full_variants_20261028/capture.py'
        frozen=ast.parse(source.read_bytes())
        cls=next(n for n in frozen.body if isinstance(n,ast.ClassDef)and n.name=='Capture')
        prefix=next(n for n in cls.body if isinstance(n,ast.FunctionDef)and n.name=='__init__')
        boundary=next(i for i,n in enumerate(prefix.body)if isinstance(n,ast.Assert)
            and any(isinstance(c,ast.Call)and isinstance(c.func,ast.Attribute)and c.func.attr=='is_relative_to'for c in ast.walk(n)))
        prefix.name='native_prefix';prefix.body=prefix.body[:boundary+1]
        fake_root=self.out/'source';native_root=fake_root/'_work/cataphract-full-variants-20261028'
        out=fake_root/'_work/cataphract-fast-export-20261102/actor_same_film_20261106T093603Z/numeric'
        requested=out.parent/'scratch';out.mkdir(parents=True);requested.mkdir()
        scope=dict(Path=Path,R=fake_root)
        exec(compile(ast.Module([prefix],type_ignores=[]),str(source),'exec'),scope)
        with patch.object(driver,'NATIVE',native_root),patch.object(driver,'PROTECTED_BANK',native_root/'bank_measured_pilot_1'):
            native=probe.owned_capture_scratch(out)
            self.assertFalse(native.exists())
            def constructor(item,path,**options):
                self.assertEqual(options['max_contexts'],30);self.assertIs(options['full_inventory'],True)
                obj=NS();scope['native_prefix'](obj,item,path);return obj
            current=ast.parse((HERE/'actor_same_film_probe.py').read_bytes())
            main=next(n for n in current.body if isinstance(n,ast.FunctionDef)and n.name=='main')
            call=next(n for n in ast.walk(main)if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='create_capture')
            values=dict(create_capture=constructor,item={},scratch=requested,native_scratch=native,prepared={},
                encode=lambda:None,check=lambda *a:None,stage=lambda *a,**kw:None)
            # The old9df call supplied requested; the unchanged frozen prefix refuses it.
            with self.assertRaises(AssertionError):constructor({},requested,max_contexts=30,full_inventory=True)
            actual=eval(compile(ast.Expression(call),'actual capture constructor','eval'),values)
            self.assertEqual(actual.scratch,native)
            with self.assertRaisesRegex(RuntimeError,'fresh run'):probe.owned_capture_scratch(out)
            for path in (out/'result.json',requested/'control.log',native/'current_field.exr',native.parent/'FAILED_NATIVE_FIELDS.npz'):
                path.write_bytes(b'x')
            census=FreshOutputCensus(out,requested,4096,OutputLimits(768,probe.OUTPUT_BUDGET,probe.LOG_BUDGET,True))
            extension=next(n for n in ast.walk(main)if isinstance(n,ast.AugAssign)and isinstance(n.target,ast.Attribute)
                and isinstance(n.target.value,ast.Name)and n.target.value.id=='census'and n.target.attr=='roots')
            exec(compile(ast.Module([extension],type_ignores=[]),'actual census extension','exec'),dict(census=census,native_scratch=native))
            receipt=census.check(reserve=0)
            self.assertEqual(receipt.files,4);self.assertEqual(receipt.allocated_bytes,4*4096)

    def test_actual_new_work_envelope_authorization_api_with_named_external_boundaries(self):
        """Real pure parser; HOLD/worker publication/metadata IO explicitly fake."""
        path=ROOT/'runtime/cataphract-fast-export-20261102/work_envelope.py'
        spec=importlib.util.spec_from_file_location('samefilm_reviewed_policy',path)
        policy=importlib.util.module_from_spec(spec);sys.modules[spec.name]=policy;spec.loader.exec_module(policy)
        raw=(HERE/'actor_same_film_probe.py').read_bytes();digest=hashlib.sha256(raw).hexdigest()
        record=dict(stage=probe.STAGE,schema=probe.SCHEMA,maxJobBytes=probe.JOB,maxResidentBytes=probe.RESIDENT,
            maxTimeoutSeconds=probe.SECONDS,blenderThreads=2,cyclesAllocationLog=True,
            allowedWorkers=[dict(path=probe.WORKER,sha256=digest)])
        hold=dict(schema='cat-export-resource-safety-hold/1',active=False,workEnvelope=record,cyclesConcurrentStatesFactor='0.25')
        hold.update(qualificationScope=dict(probe.QUALIFICATION_SCOPE),sameFilmScope=dict(probe.SAME_FILM_SCOPE))
        hold['gpuEntryWait']=dict(probe.GPU_ENTRY_WAIT_POLICY)
        safety=NS(require_released_hold=lambda:hold,load_work_envelope=policy.WorkEnvelope.from_hold)
        import action_export
        original=Path.read_bytes;published=ROOT/probe.WORKER
        def worker_bytes(path):return raw if path==published else original(path)
        with patch.dict(sys.modules,{'resource_safety':safety}),patch.object(probe,'__file__',str(published)), \
                patch.object(Path,'read_bytes',worker_bytes),patch.object(action_export,'authorize_metadata_reference')as metadata, \
                patch.dict(os.environ,{'CYCLES_CONCURRENT_STATES_FACTOR':'0.25'}):
            self.assertIs(probe.authorize(),hold)
            metadata.assert_called_once_with(hold,probe.ORACLE)
            hold['residentWindow']={'action':'lance_walk','maxPhases':2}
            with self.assertRaisesRegex(RuntimeError,'export window'):probe.authorize()
            hold.pop('residentWindow');hold['cyclesConcurrentStatesFactor']='0.5'
            with self.assertRaisesRegex(RuntimeError,'quarter-state'):probe.authorize()
            hold['cyclesConcurrentStatesFactor']='0.25'
            with patch.dict(os.environ,{'CYCLES_CONCURRENT_STATES_FACTOR':'1.0'}),self.assertRaisesRegex(RuntimeError,'quarter-state'):
                probe.authorize()

    def test_actual_failure_persistence_api_retains_false_and_fingerprint_exception(self):
        from action_export import CleanupProgress
        tree=ast.parse((HERE/'actor_same_film_probe.py').read_bytes())
        main=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main')
        function=next(n for n in ast.walk(main)if isinstance(n,ast.FunctionDef)and n.name=='image_guard')
        for index,throws in enumerate((False,True)):
            report=dict(preserved=False,fingerprint_complete=not throws,diagnostics=dict(complete=True,changes=[]))
            failure=RuntimeError('actual fingerprint failed')
            def finish():
                if throws:raise failure
                return report
            folder=self.out/('failure_'+str(index));folder.mkdir()
            progress=CleanupProgress(folder/'cleanup.jsonl')
            scope=dict(images=NS(finish_bookend=finish,last_report=report),result={},progress=progress,need=probe.need)
            exec(compile(ast.Module([function],type_ignores=[]),str(HERE/'actor_same_film_probe.py'),'exec'),scope)
            with self.assertRaises(RuntimeError)as caught:scope['image_guard']()
            if throws:self.assertIs(caught.exception,failure)
            self.assertEqual(scope['result']['image_after'],report)
            self.assertEqual(progress.errors,[])
            self.assertEqual(len(progress.image_bookends),1)
            self.assertEqual(json.loads(Path(progress.image_bookends[0]['path']).read_bytes())['report'],report)
            progress.close()

    def test_real_execution_input_lifecycle_keeps_fresh_checks_within_original_eight(self):
        import execution_inputs as inputs
        from action_export import ExecutedHelperWitness
        marker=self.out/'execution.json';marker.write_bytes(b'{}')
        helper=self.out/'tiny.py';helper.write_bytes(b'pass\n')
        pin=dict(bytes=helper.stat().st_size,sha256=hashlib.sha256(helper.read_bytes()).hexdigest())
        pins={'tiny.py':pin};checks=[]
        def fresh_source_pins(source_ref,*,paths):
            self.assertEqual(source_ref,'1'*40)
            return {str(p.relative_to(self.out)).replace('\\','/'):dict(bytes=p.stat().st_size,
                sha256=hashlib.sha256(p.read_bytes()).hexdigest())for p in paths}
        with patch.object(inputs,'INPUTS',(inputs.Input('execution.json'),)):
            execution=inputs.ExecutionInputs(self.out,'1'*40,'lance_walk',blob_reader=lambda root,ref,path:marker.read_bytes())
            tree=ast.parse((HERE/'actor_same_film_probe.py').read_bytes())
            main=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main')
            functions=[next(n for n in ast.walk(main)if isinstance(n,ast.FunctionDef)and n.name==name)
                for name in ('verify_sources','guard')]
            scope=dict(execution=execution,Path=Path,ROOT=self.out,sys=sys,pins=pins,args=NS(source_ref='1'*40),
                pin_sources=fresh_source_pins,executed=ExecutedHelperWitness(pins),gate=NS(cleanup=nullcontext),
                check=lambda where:checks.append(where),cap=NS(verify=lambda:dict(unchanged=True)),
                reference=NS(frozen_sources=lambda recipe:checks.append('frozen_source')),recipe={},
                image_guard=lambda:dict(preserved=True))
            exec(compile(ast.Module(functions,type_ignores=[]),'actual worker source guards','exec'),scope)
            scope['verify_sources']('before-construction');scope['verify_sources']('after-construction')
            for unused in range(3):scope['guard']() # Snapshot, B close, stock-session release.
            execution.verify('before_probe_close');scope['verify_sources']('final-close')
            bookends=execution.receipt()['bookends']
            self.assertEqual([r['stage']for r in bookends],['before-construction','after-construction',
                'before-close','before-close','before-close','before_probe_close','final-close'])
            self.assertEqual(len(bookends),7);self.assertEqual(checks.count('frozen_source'),3)
            marker.write_bytes(b'{"changed":true}')
            with self.assertRaisesRegex(inputs.ExecutionInputError,'changed since'):scope['guard']()
            self.assertEqual(execution.receipt()['last_failure']['path'],'execution.json')


if __name__=='__main__':unittest.main()
