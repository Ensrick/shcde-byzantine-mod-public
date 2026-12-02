"""CPU return-boundary controls: actual adapter + frozen/current packer/decoder.

F32 arrays,14 member containers and film metadata are explicit synthetic return
stand-ins. No TiledCapture, HybridCapture, Blender, native session, scene, Job or
parent-retirement implementation is executed or qualified by these controls.
"""
from functools import partial
import argparse
import ast
import builtins
from contextlib import nullcontext, redirect_stderr
from copy import deepcopy
import importlib.util
import json
import hashlib
import io
import os
import subprocess
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np

HERE = Path(__file__).resolve().parent
R = (Path(os.environ['CAT_DEPTH14_SOURCE_ROOT']) if 'CAT_DEPTH14_SOURCE_ROOT' in os.environ else
     next(p for p in HERE.parents if (p/'art/cataphract/production/full_variants_20261028/layer_packet.py').is_file()))
# Explicit private fixture source link. Production places this SAME pure module
# beside the worker; no neighboring repository path enters production code.
sys.path.insert(0, os.environ.get('ORDINARY_PROFILES_ROOT', str(HERE)))

# Explicit private fixture dependency; do not rely on sys.path precedence after
# importing a worker, because its production startup prepends canonical FAST.
PROFILE_SOURCE_PIN=None
if 'ORDINARY_PROFILES_ROOT' in os.environ:
    _profile_path=(Path(os.environ['ORDINARY_PROFILES_ROOT'])/'ordinary_profiles.py').resolve()
    _profile_size=24157
    _profile_sha='876faad9b05c40f84592588c2f9523af889daac39a65905254e71b04eade749d'
    with _profile_path.open('rb') as _stream:_profile_raw=_stream.read(_profile_size+1)
    if len(_profile_raw)!=_profile_size or hashlib.sha256(_profile_raw).hexdigest()!=_profile_sha:
        raise RuntimeError('Exact private ordinary profile fixture bytes required')
    _profile_spec=importlib.util.spec_from_file_location('ordinary_profiles',_profile_path)
    _profile_module=importlib.util.module_from_spec(_profile_spec)
    sys.modules['ordinary_profiles']=_profile_module
    exec(compile(_profile_raw,str(_profile_path),'exec'),_profile_module.__dict__)
    PROFILE_SOURCE_PIN=dict(path=str(_profile_path),bytes=_profile_size,sha256=_profile_sha)



def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


control = load('actual_original_depth14_control', Path(os.environ.get('CAT_DEPTH14_CONTROL_PATH',str(HERE / 'original_depth14_control.py'))))
if PROFILE_SOURCE_PIN is not None:
    assert sys.modules.get('ordinary_profiles') is _profile_module
    assert Path(_profile_module.__file__).resolve()==_profile_path
original = load('actual_frozen_packer', R / 'art/cataphract/production/full_variants_20261028/layer_packet.py')
current = load('actual_current_packer', R / 'runtime/cataphract-fast-export-20261102/native_packet.py')
decode = load('actual_qualified_decoder', R / 'runtime/cataphract-fast-export-20261102/native_packet_read.py').decode
selected = partial(current.encode, original_facing_groups=True, compression_level=1)


class ReturnControls(unittest.TestCase):
    def test_current_decoder_is_loaded_before_constructor_source_seal(self):
        """Cold managed dependency boundary, not a simulated render.

        Other Current constructor dependencies are explicit already-loaded
        module doubles. The actual role module, decoder, current import prefix
        and ExecutedHelperWitness are executed; no bpy/native backend exists.
        """
        script="""import ast,ctypes,hashlib,importlib.util,json,sys,types
from pathlib import Path
fast=Path(sys.argv[1]);subject=Path(sys.argv[2]);sys.path.insert(0,str(fast))
def forbidden(*a,**kw):raise AssertionError('Native construction forbidden')
ctypes.WinDLL=forbidden
from action_export import ExecutedHelperWitness
spec=importlib.util.spec_from_file_location('cold_depth_role',subject)
control=importlib.util.module_from_spec(spec);sys.modules[spec.name]=control
spec.loader.exec_module(control)
# Actual HybridCapture imports these before sealing; doubles avoid Blender.
for name,fields in {
 'actor_same_film_probe':['wait_gpu_entry'],
 'original_facing_group':['OriginalFacingGroupPlanner'],
 'render_catalog':['SourceRenderCatalog'],'view_batch':['plan_batches'],
 'native_scale_probe':['PixelScale'],'pool_readback':['DirectPoolReadback']}.items():
 module=types.ModuleType(name)
 for field in fields:setattr(module,field,object())
 sys.modules[name]=module

def pins():
 result={}
 for module in tuple(sys.modules.values()):
  file=getattr(module,'__file__',None)
  if isinstance(file,str):
   path=Path(file).resolve()
   if path.suffix=='.py'and(path.is_relative_to(fast)or path==subject):
    raw=path.read_bytes();result[str(path)]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
 return result
before=pins();seal=ExecutedHelperWitness(dict(before));seal.verify('after-construction',before)
tree=ast.parse(subject.read_bytes());run=next(x for x in tree.body if isinstance(x,ast.FunctionDef)and x.name=='run_current')
imports=[]
for statement in run.body:
 if isinstance(statement,ast.Expr)and isinstance(statement.value,ast.Constant)and isinstance(statement.value.value,str):continue
 if not isinstance(statement,(ast.Import,ast.ImportFrom)):break
 imports.append(statement)
exec(compile(ast.fix_missing_locations(ast.Module(body=imports,type_ignores=[])),str(subject),'exec'),{})
after=pins();added=sorted(after.keys()-before.keys())
try:seal.verify('before-close',after)
except RuntimeError as error:
 print(json.dumps(dict(before=list(before),after=list(after),added=added,error=str(error))))
 raise AssertionError('DEPTH-DECODER-01: Current adds a decoder after construction: '+repr(added))from error
assert added==[]
changed=dict(after);key=str(fast/'native_packet_read.py');assert key in changed
changed[key]=dict(changed[key],sha256='0'*64)
for rejected in (changed,{**after,'unexpected-late-helper.py':dict(bytes=1,sha256='a'*64)}):
 try:seal.verify('before-close',rejected)
 except RuntimeError:pass
 else:raise AssertionError('Existing source seal weakened')
assert 'bpy'not in sys.modules
print('decoder-before-seal-and-unknown-or-changed-source-refused')
"""
        path=Path(os.environ.get('CAT_DEPTH14_CONTROL_PATH',str(HERE/'original_depth14_control.py'))).resolve()
        child=subprocess.run([sys.executable,'-I','-S','-B','-c',script,
            str(R/'runtime/cataphract-fast-export-20261102'),str(path)],
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=10,
            cwd=os.environ['TEMP'])
        self.assertEqual(child.returncode,0,child.stdout+'\n'+child.stderr)
        self.assertEqual(child.stdout.strip(),'decoder-before-seal-and-unknown-or-changed-source-refused')

    def gpu_contract(self):
        path=R/'runtime/cataphract-fast-export-20261102/catalogue_slice_probe.py'
        tree=ast.parse(path.read_bytes())
        nodes=[next(n for n in tree.body if isinstance(n,kind) and n.name==name)
               for kind,name in ((ast.FunctionDef,'need'),(ast.ClassDef,'GpuEntryDeferred'))]
        scope=dict(json=json)
        exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),str(path),'exec'),scope)
        return NS(GpuEntryDeferred=scope['GpuEntryDeferred'])

    def gpu_sample(self, *, free=9000, util=0):
        return dict(name='NVIDIA GeForce RTX 3080 Ti',totalMiB=12288,freeMiB=free,
            utilizationPercent=util,seconds=.001,executable=dict(path='explicit-fake-query.exe',
            bytes=11,sha256='a'*64))

    def gpu_query_fixture(self, events, module, *, resident_repeat=False, mutate=None):
        calls=[]
        def query(*,timeout):
            calls.append(timeout);events.append(('gpu-query',timeout))
            sample=self.gpu_sample(free=7246 if resident_repeat and len(calls)>1 else 9000,
                                   util=19 if resident_repeat and len(calls)>1 else 0)
            if len(calls)>1 and mutate is not None:mutate()
            if sample['freeMiB']<8192 or sample['utilizationPercent']>15:
                raise module.GpuEntryDeferred('busy-and-low-headroom',sample,recoverable=True)
            return sample
        def wait(check,query,report):
            # Explicit strict-wait boundary: invoke the query, propagate its
            # rejection and credit only this successful initial observation.
            events.append('strict-wait');check('fixture_strict_entry')
            sample=query(timeout=1.);report.update(state='admitted',sample=deepcopy(sample))
            return sample
        return query,wait,calls

    def source_lifecycle(self, *, late=None, resident_repeat=False, scene_change=None):
        """Real adapter/callback/witness/input bookends; explicit native boundaries.

        Source discovery returns declared pin observations, constructor/Scene,
        image/reference/GPU/metadata operations are controlled stand-ins. Batch
        returns the existing synthetic fields through REAL packer/return decode.
        Nothing here constructs Blender, a native engine, Job or Git process.
        """
        source=R/'runtime/cataphract-fast-export-20261102'
        action_path=source/'action_export.py';tree=ast.parse(action_path.read_bytes())
        nodes=[next(n for n in tree.body if isinstance(n,kind) and n.name==name)
               for kind,name in ((ast.FunctionDef,'need'),(ast.ClassDef,'ExecutedHelperWitness'))]
        scope={};exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),str(action_path),'exec'),scope)
        def row(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
        initial={'action_export.py':row(action_path.read_bytes())}
        witness=scope['ExecutedHelperWitness'](deepcopy(initial));actual=deepcopy(initial)
        actor_path=Path(os.environ.get('CAT_DEPTH14_ACTOR_PATH',str(HERE/'actor_same_film_probe.py')))
        actor=ast.parse(actor_path.read_bytes());main=next(n for n in actor.body if isinstance(n,ast.FunctionDef) and n.name=='main')
        callback=next(n for n in main.body if isinstance(n,ast.FunctionDef) and n.name=='verify_sources')
        def before_call(node):
            return any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='verify_sources'
                and n.args and isinstance(n.args[0],ast.Constant) and n.args[0].value=='before-construction'
                for n in ast.walk(node))
        body=next(n for n in main.body if isinstance(n,ast.Try)).body
        outer=[n for n in body if before_call(n)]
        self.assertEqual(len(outer),1,'One real outer construction-bookend statement')
        E=load('source_witness_actual_execution_inputs',source/'execution_inputs.py')
        events=[];report={'cleanup_errors':[]};observed={};token=object();gpu=self.gpu_contract()
        with tempfile.TemporaryDirectory(prefix='original-source-witness-',dir=os.environ['TEMP']) as temporary:
            root=Path(temporary).resolve();payload=b'{"owned":"execution-bookend"}\n'
            (root/'input.json').write_bytes(payload)
            with patch.object(E,'INPUTS',(E.Input('input.json'),)):
                execution=E.ExecutionInputs(root,'f'*40,'lance_walk',blob_reader=lambda *a:payload)
            callback_scope=dict(execution=execution,ROOT=root,args=NS(source_ref='f'*40),pins=witness.pins,
                pin_sources=lambda *a,**kw:deepcopy(actual),executed=witness,Path=Path,sys=sys)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[callback],type_ignores=[])),str(actor_path),'exec'),callback_scope)
            verified=callback_scope['verify_sources']
            def verify(where):
                events.append(('source',where));return verified(where)
            # Execute the actual actor statement, including its original-only
            # conditional. This accounts for its real bookend population.
            outer_scope=dict(args=NS(depth_arm='original'),verify_sources=verify)
            exec(compile(ast.fix_missing_locations(ast.Module(body=outer,type_ignores=[])),str(actor_path),'exec'),outer_scope)
            events.append('outer-complete')
            controls=self
            class Capture:
                def __init__(self,*a,**kw):
                    events.append('constructor');actual['constructor_helper.py']=row(b'controlled constructor helper')
                    self.phase=None;self.images=NS(keys={})
                    self.pointer=12345
                    self.s=NS(cycles=NS(samples=64,seed=0,use_animated_seed=False,use_adaptive_sampling=False,use_denoising=False),view_layers=[token],as_pointer=lambda:self.pointer)
                    observed['capture']=self
                    self.cam=NS(cam=NS(matrix_world=np.eye(4)),right=(1,0,0),up=(0,1,0),d=(0,0,-1),W=512,H=512,ppm=1.)
                    self.cases=dict.fromkeys((*control.GROUP,*('other_'+str(i) for i in range(60))))
                def snapshot(self,phase):
                    controls.assertTrue(witness.constructed,'Actual source witness must seal BEFORE snapshot')
                    events.append('snapshot');self.phase=phase
                def batch(self,group,face):
                    controls.assertTrue(witness.constructed);events.append('batch')
                    returned,_=controls.original_return();return returned
                def verify(self):events.append('capture-verify');return {'preserved':True}
            class Images:
                def __init__(self,*a,**kw):pass
                def begin_bookend(self):return dict(unknown_graphs=[],graph_inventory={'inventory_complete':True})
                def finish_bookend(self):return {'preserved':True}
            cache=NS(LowMemoryCapture=Capture,frozen=NS(TiledCapture=Capture))
            staged=NS(efficient=NS(speed_capture=NS(cache=cache)))
            bpy=NS(data=NS(filepath='owned-scene',scenes=[],images=[],materials=[]),
                   context=NS(scene=token,temp_override=lambda **kw:nullcontext()))
            def check(where):
                events.append(('check',where))
                if where=='before_O':
                    if late=='helper':actual['late_helper.py']=row(b'forbidden late helper')
                    elif late=='bytes':actual['action_export.py']=row(b'changed existing source bytes')
            imported=builtins.__import__
            def importing(name,*a,**kw):
                if name=='native_packet_read':
                    controls.assertIn('outer-complete',events)
                    actual['native_packet_read.py']=row((source/'native_packet_read.py').read_bytes())
                    events.append('decoder-import')
                return imported(name,*a,**kw)
            def close_getter(**kw):events.append('getter-close');return {'closed':True,'method_restored':True}
            def mutate():
                cap=observed['capture']
                if scene_change=='pointer':cap.pointer+=1
                elif scene_change=='object':cap.s=NS(**vars(cap.s))
            query,wait,calls=self.gpu_query_fixture(events,gpu,resident_repeat=resident_repeat,
                mutate=mutate if scene_change else None)
            modules={'actor_same_film_probe':NS(wait_gpu_entry=wait),'catalogue_slice_probe':gpu,'hybrid_batch':NS(staged=staged),
                'image_residency':NS(ImageResidency=Images),'assembly_probe':NS(shadow_catalog=lambda:({},None)),
                'native_packet_read':NS(decode=decode)}
            try:
                with patch.dict(sys.modules,modules),patch.object(builtins,'__import__',importing),\
                     patch.object(control,'_reference',return_value={'explicit_reference_boundary':True}),redirect_stderr(io.StringIO()):
                    observed['state']=control.run_original({}, {}, root, np, bpy, None, root,check=check,
                        verify_sources=verify,reference=NS(frozen_sources=lambda recipe:None),recipe={},
                        metadata=None,progress=None,stage=lambda *a,**kw:None,gpu_check=query,
                        report=report,target_getters=NS(close=close_getter))
            except BaseException as error:observed['error']=error
            # Match the real actor's final callback after original's own final
            # source guard. Preserve any earlier error while auditing this call.
            try:verify('final-close')
            except BaseException as error:observed['finalError']=error
            # Capture only the bounded immutable artifacts while their owned
            # temporary root still exists; never retain a returned field array.
            observed['artifacts']={p.name:p.read_bytes()for p in root.glob('TARGET_*.cly')}
            observed.update(events=events,report=report,witness=witness,execution=execution,gpu_calls=calls)
            return observed

    def test_23_constructor_source_growth_is_authenticated_then_sealed(self):
        observed=self.source_lifecycle()
        if 'error' in observed:raise observed['error']
        if 'finalError' in observed:raise observed['finalError']
        state=observed['state'];events=observed['events']
        self.assertTrue(observed['witness'].constructed)
        self.assertEqual([e[1] for e in events if isinstance(e,tuple) and e[0]=='source'],
            ['before-construction','after-construction','before_O','after_O','before_O2','after_O2','original_final_source','final-close'])
        self.assertEqual(len(observed['execution']._bookends),8)
        with self.assertRaisesRegex(RuntimeError,'bookend population exceeded'):
            observed['execution'].verify('ninth-bookend-must-refuse')
        self.assertLess(events.index(('source','after-construction')),events.index('snapshot'))
        self.assertEqual(events.count('batch'),2);self.assertEqual(state['actual_bpy_jobs'],2)
        self.assertEqual([r['label'] for r in state['rows']],['O','O2'])
        self.assertTrue(state['numeric_observation_complete']);self.assertFalse(state['qualityCredit'])
        self.assertTrue(state['worker_retirement_required']);self.assertFalse(state['cleanup']['complete'])

    def test_24_late_helper_or_existing_source_change_refuses_before_films_and_preserves_retirement(self):
        for late,message in (('helper','set changed after construction'),('bytes','bytes changed or disappeared')):
            with self.subTest(late=late):
                observed=self.source_lifecycle(late=late)
                self.assertIn('error',observed);self.assertRegex(str(observed['error']),message)
                self.assertTrue(observed['witness'].constructed)
                self.assertNotIn('batch',observed['events']);self.assertIn('getter-close',observed['events'])
                state=observed['report']['original_depth14']
                self.assertFalse(state['numeric_observation_complete']);self.assertEqual(state['actual_bpy_jobs'],0)
                self.assertTrue(state['worker_retirement_required']);self.assertTrue(state['cleanup']['pendingProcessExit'])
                self.assertFalse(state['cleanup']['complete']);self.assertIsNone(state['cleanup']['remaining_owned_resources'])

    def current_lifecycle(self, *, scene_change=None):
        """Real current entry/decoder; planner, Scene and direct reader are doubles."""
        events=[];report={'cleanup_errors':[]};gpu=self.gpu_contract();controls=self
        class Catalog:pass
        entries=tuple(key+'__face_2' for key in control.GROUP)
        class Planner:
            def __init__(self,*a,**kw):
                events.append('planner')
                self.films=[NS(group=0,facing=control.FACE,cases=control.GROUP,
                    plan=NS(placements=tuple((entry,0,0)for entry in entries),width=1536,height=765))]
        class Camera:
            def __init__(self,cap):pass
            def set(self,scale):events.append(('camera-set',scale))
            def restore(self):events.append('camera-restore')
        class Reader:
            def __init__(self,*a):self.record={'explicit_reader_boundary':True}
            def __enter__(self):events.append('reader-enter');return self
            def __exit__(self,*a):events.append('reader-exit')
        class Capture:
            full_source=True;phase=0;plan_policy=Planner
            def __init__(self):
                self.pointer=54321;self.render_catalog=Catalog();self.render_keys=control.GROUP
                self.entry_views=dict.fromkeys(entries)
                self.s=NS(cycles=NS(samples=64,seed=0,use_animated_seed=False,use_adaptive_sampling=False,use_denoising=False),
                    view_layers=[object()],as_pointer=lambda:self.pointer)
                self.cam=NS(cam=NS(matrix_world=np.eye(4)),right=(1,0,0),up=(0,1,0),d=(0,0,-1),W=512,H=512,ppm=1.)
                self.encode=selected
            def restore_single(self):events.append('visibility-restore')
            def _boxes(self,entries):return {}
            def _stage_pool(self,entries):events.append('pool-stage')
            def _field_layout(self,*args):events.append('layout-restore'if args else'layout-save');return 'saved'
            def _render_arm(self,*a):events.append('render');return controls.current_return()
        cap=Capture()
        def mutate():
            if scene_change=='pointer':cap.pointer+=1
            elif scene_change=='object':cap.s=NS(**vars(cap.s))
        query,wait,calls=self.gpu_query_fixture(events,gpu,resident_repeat=True,
            mutate=mutate if scene_change else None)
        modules={'actor_same_film_probe':NS(wait_gpu_entry=wait),'catalogue_slice_probe':gpu,
            'original_facing_group':NS(OriginalFacingGroupPlanner=Planner),'render_catalog':NS(SourceRenderCatalog=Catalog),
            'view_batch':NS(plan_batches=lambda *a:None),'native_scale_probe':NS(PixelScale=Camera),
            'pool_readback':NS(DirectPoolReadback=Reader),'native_packet_read':NS(decode=decode)}
        observed={}
        def check(where):events.append(('check',where))
        def guard():events.append('guard')
        bpy=NS(context=NS(temp_override=lambda **kw:nullcontext()))
        # Each invocation models a separate arm lifetime and must receive a
        # fresh output root: fixed C/C2 artifact names cannot be overwritten.
        with tempfile.TemporaryDirectory(prefix='current-source-witness-',dir=os.environ['TEMP'])as temporary:
            root=Path(temporary).resolve()
            try:
                with patch.dict(sys.modules,modules),patch.object(control,'_reference',return_value={'explicit_reference_boundary':True}),redirect_stderr(io.StringIO()):
                    observed['state']=control.run_current(cap,np,bpy,None,root,check=check,
                        guard=guard,stage=lambda *a,**kw:None,gpu_check=query,report=report)
            except BaseException as error:observed['error']=error
            observed['artifacts']={p.name:p.read_bytes()for p in root.glob('TARGET_*.cly')}
        observed.update(events=events,report=report,gpu_calls=calls)
        return observed

    def test_25_original_repeat_uses_live_floor_after_guarded_first_film(self):
        observed=self.source_lifecycle(resident_repeat=True)
        if 'error'in observed:raise observed['error']
        if 'finalError'in observed:raise observed['finalError']
        state=observed['state'];events=observed['events']
        self.assertEqual(events.count('strict-wait'),1);self.assertEqual(observed['gpu_calls'],[1.,1.])
        self.assertEqual(state['entry']['O']['sample']['freeMiB'],9000)
        repeat=state['entry']['O2'];self.assertEqual(repeat['state'],'resident-continuation')
        self.assertFalse(repeat['startup_admission']);self.assertTrue(repeat['same_scene_verified'])
        self.assertEqual((repeat['sample']['freeMiB'],repeat['sample']['utilizationPercent']),(7246,19))
        self.assertEqual(repeat['startup_predicate_rejection'],'busy-and-low-headroom')
        self.assertEqual(len(observed['execution']._bookends),8)
        self.assertEqual(state['actual_bpy_jobs'],2);self.assertTrue(state['numeric_observation_complete'])
        self.assertTrue(state['worker_retirement_required']);self.assertFalse(state['qualityCredit'])
        self.assertLess(events.index(('source','after_O')),events.index(('check','before_O2')))
        self.assertEqual(set(observed['artifacts']),{'TARGET_O.cly','TARGET_O2.cly'})
        for row in state['rows']:
            packet=observed['artifacts']['TARGET_'+row['label']+'.cly'];pin=row['targetPacketArtifact']
            self.assertEqual((pin['bytes'],pin['sha256']),(len(packet),hashlib.sha256(packet).hexdigest()))
            self.assertEqual(pin['sha256'],row['packet']['sha256'])

    def test_26_current_repeat_has_local_strict_first_admission(self):
        # Separate calls model separate C arm lifetimes: neither inherits O's
        # admission nor a prior invocation's resident-repeat eligibility.
        for unused in range(2):
            observed=self.current_lifecycle()
            if 'error'in observed:raise observed['error']
            state=observed['state'];events=observed['events']
            self.assertEqual(events.count('strict-wait'),1);self.assertEqual(observed['gpu_calls'],[1.,1.])
            self.assertEqual(state['entry']['C']['state'],'admitted')
            self.assertEqual(state['entry']['C']['sample']['freeMiB'],9000)
            self.assertEqual(state['entry']['C2']['state'],'resident-continuation')
            self.assertTrue(state['entry']['C2']['same_scene_verified'])
            self.assertEqual(state['actual_bpy_jobs'],2);self.assertTrue(state['numeric_observation_complete'])
            self.assertEqual([r['label']for r in state['rows']],['C','C2'])
            self.assertEqual(events.count('guard'),2);self.assertIn('reader-exit',events)
            self.assertEqual(events[-3:],['layout-restore','visibility-restore','camera-restore'])
            self.assertFalse(state['qualityCredit'])
            self.assertEqual(set(observed['artifacts']),{'TARGET_C.cly','TARGET_C2.cly'})
            for row in state['rows']:
                packet=observed['artifacts']['TARGET_'+row['label']+'.cly'];pin=row['targetPacketArtifact']
                self.assertEqual((pin['bytes'],pin['sha256']),(len(packet),hashlib.sha256(packet).hexdigest()))
                self.assertEqual(pin['sha256'],row['packet']['sha256'])

    def test_27_repeat_gpu_helper_rejects_fatal_unknown_stale_or_changed_observations(self):
        gpu=self.gpu_contract();first=self.gpu_sample();repeat=self.gpu_sample(free=7246,util=19)
        for reason in ('busy-and-low-headroom','GPU-busy','insufficient-VRAM-headroom'):
            report={};calls=[]
            def query(*,timeout):
                calls.append(timeout);raise gpu.GpuEntryDeferred(reason,repeat,recoverable=True)
            with patch.dict(sys.modules,{'catalogue_slice_probe':gpu}):
                result=control._repeat_gpu_entry(lambda where:None,query,report,first)
            self.assertEqual(calls,[1.]);self.assertEqual(result,repeat)
            self.assertEqual(report['state'],'resident-continuation');self.assertNotIn('same_scene_verified',report)
        boundary=dict(repeat,freeMiB=2048,utilizationPercent=100)
        def at_floor(*,timeout):raise gpu.GpuEntryDeferred('busy-and-low-headroom',boundary,recoverable=True)
        with patch.dict(sys.modules,{'catalogue_slice_probe':gpu}):
            self.assertEqual(control._repeat_gpu_entry(lambda where:None,at_floor,{},first)['freeMiB'],2048)
        # Inner query seconds alone cannot certify freshness after a delayed
        # query wrapper or postcheck. Execute actual outer wall-clock guards.
        for moments in ((10.,11.01),(10.,10.1,11.01)):
            with self.subTest(wall_clock=moments),patch.dict(sys.modules,{'catalogue_slice_probe':gpu}),\
                 patch.object(control.time,'perf_counter',side_effect=moments),self.assertRaises(ValueError):
                control._repeat_gpu_entry(lambda where:None,lambda **kw:repeat,{},first)
        changes=[('wrong-exe',dict(executable=dict(first['executable'],sha256='b'*64))),
            ('wrong-GPU',dict(name='another GPU')),('wrong-total',dict(totalMiB=16384)),
            ('stale',dict(seconds=1.01)),('below-floor',dict(freeMiB=2047)),
            ('malformed-counter',dict(utilizationPercent=True))]
        for label,change in changes:
            with self.subTest(change=label):
                report={};sample=dict(repeat,**change)
                def query(*,timeout):raise gpu.GpuEntryDeferred('busy-and-low-headroom',sample,recoverable=True)
                with patch.dict(sys.modules,{'catalogue_slice_probe':gpu}),self.assertRaises(ValueError):
                    control._repeat_gpu_entry(lambda where:None,query,report,first)
                self.assertNotEqual(report.get('state'),'resident-continuation')
        for reason,recoverable,exhausted in (('new-unknown-reason',True,False),('GPU-busy',False,False),('GPU-busy',True,True)):
            with self.subTest(reason=reason,recoverable=recoverable,exhausted=exhausted):
                error=gpu.GpuEntryDeferred(reason,repeat,recoverable=recoverable,wait_exhausted=exhausted)
                def query(*,timeout):raise error
                with patch.dict(sys.modules,{'catalogue_slice_probe':gpu}),self.assertRaises(gpu.GpuEntryDeferred)as caught:
                    control._repeat_gpu_entry(lambda where:None,query,{},first)
                self.assertIs(caught.exception,error)

    def test_31_idle_repeat_requires_local_first_proof_and_fresh_same_renderer_zero(self):
        gpu=self.gpu_contract();first=self.gpu_sample(util=100);repeat=self.gpu_sample(free=2048,util=100)
        first['ownedIdleGpu']=dict(identity=dict(pid=123,creation_filetime=456,live=True),priority_class=0)
        events=[]
        class Proof:
            def validate_first(inner,value):
                events.append(('proof',deepcopy(value)))
                if value!=first:raise ValueError('wrong first Idle proof')
                return dict(identity=first['ownedIdleGpu']['identity'],priority_class=0,read_only=True)
        def query(*,timeout):raise gpu.GpuEntryDeferred('busy-and-low-headroom',repeat,recoverable=True)
        with patch.dict(sys.modules,{'catalogue_slice_probe':gpu}):
            with self.assertRaises(ValueError):control._repeat_gpu_entry(lambda where:None,query,{},first)
            report={};result=control._repeat_gpu_entry(lambda where:None,query,report,first,idle_proof=Proof())
            self.assertEqual(result,repeat);self.assertEqual(events,[('proof',first)])
            self.assertEqual(report['gpu_scheduling']['priority_class'],0)
            self.assertEqual(report['minimum_free_MiB'],2048);self.assertFalse(report['startup_admission'])
            for changed in (dict(first,freeMiB=8191),dict(first,ownedIdleGpu=dict(priority_class=1))):
                with self.subTest(changed=changed),self.assertRaises(ValueError):
                    control._repeat_gpu_entry(lambda where:None,query,{},changed,idle_proof=Proof())
            class LostPriority:
                def validate_first(inner,value):raise OSError('explicit own priority changed after contexts')
            with self.assertRaises(OSError):control._repeat_gpu_entry(lambda where:None,query,{},first,idle_proof=LostPriority())
            below=dict(repeat,freeMiB=2047)
            def low(*,timeout):raise gpu.GpuEntryDeferred('busy-and-low-headroom',below,recoverable=True)
            with self.assertRaises(ValueError):control._repeat_gpu_entry(lambda where:None,low,{},first,idle_proof=Proof())

    def test_28_scene_change_during_repeat_query_refuses_before_second_render(self):
        for arm in ('original','current'):
            for changed in ('object','pointer'):
                with self.subTest(arm=arm,changed=changed):
                    observed=(self.source_lifecycle(resident_repeat=True,scene_change=changed)if arm=='original'
                        else self.current_lifecycle(scene_change=changed))
                    self.assertIn('error',observed);self.assertRegex(str(observed['error']),'Scene changed during GPU admission')
                    state=observed['report']['original_depth14'];label='O2'if arm=='original'else'C2'
                    self.assertEqual(state['actual_bpy_jobs'],1);self.assertEqual(len(state['jobs']),1)
                    self.assertEqual(len(state['rows']),1);self.assertFalse(state['numeric_observation_complete'])
                    self.assertNotIn('same_scene_verified',state['entry'][label]);self.assertFalse(state['qualityCredit'])
                    self.assertIn('getter-close'if arm=='original'else'reader-exit',observed['events'])
                    if arm=='original':self.assertTrue(state['cleanup']['pendingProcessExit'])

    def fields(self, depth_bits=1105778700):
        rgba = np.zeros((5, 6, 4), np.float32)
        rgba[1:4, 1:5] = (.125, .25, .5, 1)
        depth = np.full((5, 6), np.inf, np.float32)
        depth[1:4, 1:5] = np.float32(30)
        team = np.zeros((5, 6), np.float32)
        values = np.asarray([1018839738, 1014849398, 1012547099, 1065353216, depth_bits, 0], np.uint32).view(np.float32)
        rgba[2, 3] = values[:4]; depth[2, 3] = values[4]; team[2, 3] = values[5]
        return (rgba, depth, team), (434, 314)

    def original_return(self, fields=None):
        fields, origin = self.fields() if fields is None else fields
        packet, ignored = original.encode(*fields, origin)
        result = {key: (packet, dict(case=key, phase=0, facing=2, batch_count=14,
            tile_wh=[1536, 765]), fields) for key in control.GROUP}
        return result, fields

    def current_return(self, fields=None):
        arrays, origin = self.fields() if fields is None else fields
        rows = {key+'__face_2': dict(rgba=arrays[0], depth=arrays[1], team=arrays[2], origin=origin)
            for key in control.GROUP}
        timing = dict(arm='pbr2x', entries=14, width=1536, height=765, transport='direct')
        return rows, timing

    def observed(self, label):
        result, ignored = self.original_return()
        row = control.original_return(np, result, decode)
        row['label'] = label
        return row

    def pair(self):
        return [self.observed('O'), self.observed('O2')], [self.observed('C'), self.observed('C2')]

    def test_01_original_padding_maps_array_not_packet_index(self):
        result, fields = self.original_return()
        row = control.original_return(np, result, decode)
        self.assertEqual(row['arrayOrigin'], [434, 314])
        self.assertEqual(row['arrayXY'], [3, 2])
        self.assertEqual(row['packet']['origin'], [435, 315])
        self.assertEqual(row['packet']['cropXY'], [2, 1])
        self.assertEqual(row['actualStoredWords'], [9682, 9195, 8914, 15360, 0, 29105])

    def test_02_current_explicit_origin_matches_production_packet(self):
        records, timing = self.current_return()
        row = control.current_return(np, records, timing, selected, decode)
        self.assertEqual(row['arrayXY'], [3, 2])
        self.assertEqual(row['normalizedF32Bits'][4], 1105778700)

    def test_03_detached_scalars_do_not_retain_returned_arrays(self):
        result, fields = self.original_return()
        before = [a.copy() for a in fields]
        row = control.original_return(np, result, decode)
        for a, b in zip(fields, before): np.testing.assert_array_equal(a, b)
        snapshot = json.dumps(row, sort_keys=True)
        fields[1][2, 3] = 31
        self.assertEqual(json.dumps(row, sort_keys=True), snapshot)

    def test_04_missing_original_context_refused(self):
        result, ignored = self.original_return(); result.pop(control.GROUP[-1])
        with self.assertRaises(ValueError): control.original_return(np, result, decode)

    def test_05_reordered_original_group_refused(self):
        result, ignored = self.original_return(); result = dict(reversed(tuple(result.items())))
        with self.assertRaises(ValueError): control.original_return(np, result, decode)

    def test_06_wrong_original_phase_refused(self):
        result, ignored = self.original_return(); result[control.TARGET][1]['phase'] = 1
        with self.assertRaises(ValueError): control.original_return(np, result, decode)

    def test_07_wrong_fullfilm_extent_refused(self):
        result, ignored = self.original_return(); result[control.TARGET][1]['tile_wh'] = [1024, 765]
        with self.assertRaises(ValueError): control.original_return(np, result, decode)

    def test_08_float64_normalized_fields_refused(self):
        result, fields = self.original_return()
        value = result[control.TARGET]
        result[control.TARGET] = (value[0], value[1], (fields[0], fields[1].astype(np.float64), fields[2]))
        with self.assertRaises(ValueError): control.original_return(np, result, decode)

    def test_09_shape_mismatch_refused(self):
        result, fields = self.original_return(); value = result[control.TARGET]
        result[control.TARGET] = (value[0], value[1], (fields[0], fields[1][:-1], fields[2]))
        with self.assertRaises(ValueError): control.original_return(np, result, decode)

    def test_10_changed_depth_after_real_encoding_refused(self):
        result, fields = self.original_return(); fields[1][2, 3] = np.float32(31)
        with self.assertRaises(ValueError): control.original_return(np, result, decode)

    def test_11_changed_team_after_real_encoding_refused(self):
        result, fields = self.original_return(); fields[2][2, 3] = np.float32(.5)
        with self.assertRaises(ValueError): control.original_return(np, result, decode)

    def test_12_current_wrong_array_origin_refused(self):
        records, timing = self.current_return(); records[control.TARGET+'__face_2']['origin'] = (433, 314)
        # Encode into the wrong metadata origin while preserving intended target
        # packet geometry: an explicit fake encoder is ONLY this negative guard.
        def wrong_origin_encoder(rgba, depth, team, ignored):
            return selected(rgba, depth, team, (434, 314))
        with self.assertRaises(ValueError): control.current_return(np, records, timing, wrong_origin_encoder, decode)

    def test_13_current_repacked_extent_refused(self):
        records, timing = self.current_return(); timing['width'] = 1024
        with self.assertRaises(ValueError): control.current_return(np, records, timing, selected, decode)

    def test_14_wrong_f64_encoder_selection_refused_on_real_boundary(self):
        bits = int(np.asarray([29.6825008392334], np.float32).view(np.uint32)[0])
        records, timing = self.current_return(self.fields(bits))
        with self.assertRaises(ValueError):
            control.current_return(np, records, timing, partial(current.encode, compression_level=1), decode)

    def test_15_same_target_join_is_diagnostic_not_quality_credit(self):
        original_rows, current_rows = self.pair()
        joined = control.compare_rows(original_rows, current_rows)
        self.assertTrue(joined['originalRepeatExact'] and joined['currentRepeatExact'])
        self.assertEqual(joined['comparisons'][0]['firstObservedDifference'], 'none-at-target')
        self.assertFalse(joined['qualityCredit'])

    def test_16_f32_difference_is_visible_even_when_codes_equal(self):
        original_rows, current_rows = self.pair()
        current_rows[0]['normalizedF32Bits'][4] += 1
        joined = control.compare_rows(original_rows, current_rows)
        self.assertEqual(joined['comparisons'][0]['firstObservedDifference'], 'normalized-depth-F32')
        self.assertEqual(joined['comparisons'][0]['originalCode'], joined['comparisons'][0]['currentCode'])

    def test_17_unstable_repeat_is_reported(self):
        original_rows, current_rows = self.pair(); original_rows[1]['normalizedF32Bits'][4] += 1
        self.assertFalse(control.compare_rows(original_rows, current_rows)['originalRepeatExact'])

    def test_18_missing_or_wrong_arm_labels_refused(self):
        original_rows, current_rows = self.pair(); current_rows[0]['label'] = 'O'
        with self.assertRaises(ValueError): control.compare_rows(original_rows, current_rows)

    def test_19_actual_known_reference_association(self):
        pin = dict(path=str(R/control.REFERENCE_RELATIVE), bytes=control.REFERENCE_BYTES,
            sha256=control.REFERENCE_SHA256)
        row = control._reference({'original_depth14_reference': pin}, decode)
        self.assertEqual(row['storedWords'], [9682, 9195, 8914, 15360, 0, 29106])
        self.assertTrue(row['releaseQualityBlocked'])

    def test_20_oversize_reference_refused_with_bounded_read(self):
        # One owned CPU-temp file; never alter the real reference. Delete only
        # this exact fresh name after extent/content proof, without recursion.
        parent = Path(os.environ['TEMP']).resolve()
        path = parent/'depth14-reference-overrun.bin'
        self.assertFalse(path.exists())
        payload = (R/control.REFERENCE_RELATIVE).read_bytes()+b'!'
        self.assertEqual(len(payload), control.REFERENCE_BYTES+1)
        try:
            with path.open('xb') as stream: stream.write(payload)
            pin = dict(path=str(path), bytes=control.REFERENCE_BYTES, sha256=control.REFERENCE_SHA256)
            with self.assertRaises(ValueError): control._reference({'original_depth14_reference': pin}, decode)
        finally:
            self.assertEqual(path.resolve().parent, parent)
            self.assertFalse(path.is_symlink())
            self.assertEqual(path.stat().st_size, len(payload))
            self.assertEqual(hashlib.sha256(path.read_bytes()).digest(), hashlib.sha256(payload).digest())
            path.unlink()

    def test_21_restore_failure_still_attempts_visibility_and_camera(self):
        events, report = [], {'cleanup_errors': []}
        class Cap:
            def _field_layout(self, value): events.append('layout'); raise RuntimeError('layout failure')
            def restore_single(self): events.append('visibility')
        class Camera:
            def restore(self): events.append('camera')
        with self.assertRaises(RuntimeError): control._restore_current(Cap(), 'saved', Camera(), report)
        self.assertEqual(events, ['layout', 'visibility', 'camera'])
        self.assertEqual(len(report['cleanup_errors']), 1)

    def test_22_all_restore_errors_recorded_without_replacing_primary(self):
        events, report = [], {'cleanup_errors': []}
        class Cap:
            def _field_layout(self, value): events.append('layout'); raise RuntimeError('layout failure')
            def restore_single(self): events.append('visibility'); raise RuntimeError('visibility failure')
        class Camera:
            def restore(self): events.append('camera'); raise RuntimeError('camera failure')
        try:
            raise ValueError('original operation failure')
        except ValueError:
            control._restore_current(Cap(), 'saved', Camera(), report)
            self.assertIsInstance(sys.exc_info()[1], ValueError)
        self.assertEqual(events, ['layout', 'visibility', 'camera'])
        self.assertEqual(len(report['cleanup_errors']), 3)

    def test_29_packet_sink_receives_same_validated_bytes_without_extra_encoding(self):
        returned,fields=self.original_return();packet=returned[control.TARGET][0]
        default_original=control.original_return(np,returned,decode)
        records,timing=self.current_return()
        default_current=control.current_return(np,records,timing,selected,decode)
        self.assertNotIn('targetPacketArtifact',default_original)
        self.assertNotIn('targetPacketArtifact',default_current)
        with tempfile.TemporaryDirectory(prefix='target-packet-return-',dir=os.environ['TEMP'])as temporary:
            root=Path(temporary).resolve();seen=[];encoded=[]
            def sink(label):
                def retain(value,expected_sha):
                    seen.append(value)
                    return control._retain_target_packet(root,label,value,expected_sha)
                return retain
            row=control.original_return(np,returned,decode,packet_sink=sink('O'))
            self.assertIs(seen[-1],packet)
            self.assertEqual({k:v for k,v in row.items()if k!='targetPacketArtifact'},default_original)
            def encode_once(*args):
                value=selected(*args);encoded.append(value[0]);return value
            current_row=control.current_return(np,records,timing,encode_once,decode,packet_sink=sink('C'))
            self.assertEqual(len(encoded),1);self.assertIs(seen[-1],encoded[0])
            self.assertEqual({k:v for k,v in current_row.items()if k!='targetPacketArtifact'},default_current)
            for label,value,observed in (('O',packet,row),('C',encoded[0],current_row)):
                pin=observed['targetPacketArtifact'];path=root/('TARGET_'+label+'.cly')
                self.assertEqual(set(pin),{'path','bytes','sha256'})
                self.assertEqual(Path(pin['path']),path);self.assertEqual(path.read_bytes(),value)
                self.assertEqual((pin['bytes'],pin['sha256']),(len(value),hashlib.sha256(value).hexdigest()))
            # Validation must precede the observer. Changed F32 fields cannot
            # publish an artifact or invoke any external sink.
            before=len(seen);fields[1][2,3]=np.float32(31)
            with self.assertRaises(ValueError):control.original_return(np,returned,decode,packet_sink=sink('O2'))
            self.assertEqual(len(seen),before);self.assertFalse((root/'TARGET_O2.cly').exists())

    def test_30_target_packet_path_identity_bounds_and_optional_join_contract(self):
        returned,unused=self.original_return();packet=returned[control.TARGET][0]
        digest=hashlib.sha256(packet).hexdigest()
        with tempfile.TemporaryDirectory(prefix='target-packet-bounds-',dir=os.environ['TEMP'])as temporary:
            root=Path(temporary).resolve()
            pin=control._retain_target_packet(root,'O',packet,digest)
            self.assertEqual(Path(pin['path']),root/'TARGET_O.cly')
            with self.assertRaises((ValueError,FileExistsError)):
                control._retain_target_packet(root,'O',packet,digest)
            self.assertEqual((root/'TARGET_O.cly').read_bytes(),packet)
            for label in ('../O','O/other','o','A',True):
                with self.subTest(label=label),self.assertRaises(ValueError):
                    control._retain_target_packet(root,label,packet,digest)
            for value,expected in ((packet,'0'*64),(b'x'*15,hashlib.sha256(b'x'*15).hexdigest()),
                    (b'x'*(2**20),hashlib.sha256(b'x'*(2**20)).hexdigest())):
                with self.subTest(bytes=len(value),sha=expected),self.assertRaises(ValueError):
                    control._retain_target_packet(root,'O2',value,expected)
            self.assertEqual({p.name for p in root.iterdir()},{'TARGET_O.cly'})
            original_rows,current_rows=self.pair();all_rows=original_rows+current_rows
            for row in all_rows:
                label=row['label']
                row['targetPacketArtifact']=(pin if label=='O'else
                    control._retain_target_packet(root,label,packet,digest))
            joined=control.compare_rows(original_rows,current_rows)
            self.assertFalse(joined['qualityCredit'])
            self.assertLess(sum(r['targetPacketArtifact']['bytes']for r in all_rows),4*2**20)
            changes=(lambda rows:rows[0].pop('targetPacketArtifact'),
                lambda rows:rows[0]['targetPacketArtifact'].update(bytes=2**20),
                lambda rows:rows[0]['targetPacketArtifact'].update(sha256='0'*64),
                lambda rows:rows[0]['targetPacketArtifact'].update(path=str(root/'TARGET_C.cly')))
            for ordinal,change in enumerate(changes):
                rows=deepcopy(all_rows);change(rows)
                with self.subTest(change=ordinal),self.assertRaises(ValueError):
                    control.compare_rows(rows[:2],rows[2:])



    def closed_evidence(self,arm='original',*,alter=None):
        # Detached actual-schema stand-ins, not OS/Blender/parent proof. The
        # maintained log parser and TARGET decoder execute on their real bytes.
        import ordinary_profiles as profiles
        import struct,zlib
        from catalogue_slice_probe import parse_native_log
        profile=profiles.ORIGINAL_DEPTH14_ORIGINAL_ONLY if arm=='original' else profiles.ORIGINAL_DEPTH14_CURRENT_ONLY
        base=R/'_work'/('closed_arm_'+arm);numeric=base/'actor_same_film_20261202T000000Z/numeric'
        control_root=R/'_work'/('closed_control_'+arm)
        def record(path,value,raw=False):
            body=value if raw else (json.dumps(value,sort_keys=True,allow_nan=False)+'\n').encode()
            return dict(pin=dict(path=str(path),bytes=len(body),sha256=hashlib.sha256(body).hexdigest()),raw=body)
        empty=dict(querySucceeded=True,win32Error=0,assigned=0,count=0,decodedTruncated=False,decodedPids=[])
        def retired(pid):
            return dict(proofHandlesClosed=True,processHandleSignalled=True,jobMembersAbsent=True,
                exactMemberExits=[dict(identity=dict(pid=pid,creationFileTime=100+pid),identityExact=True,signaled=True,exitCode=0)],
                emptyJobSnapshot=empty)
        renderer=dict(pid=1234,creationFileTime=1334)
        labels=['O','O2'] if arm=='original' else ['C','C2']
        jobs=[dict(label=label,nonce='1234-'+str(index+1)) for index,label in enumerate(labels)]
        device='NVIDIA GeForce RTX 3080 Ti (OptiX) [test-device]'
        log=('CAT_CATALOGUE_FILM_BEGIN 1234-1\nAll OptiX knobs on default.\nBuffer allocate: __sbt, 100\n'
            'Path tracing on: '+device+'\nRendered 64 samples in 0.1 seconds\nCAT_CATALOGUE_FILM_END 1234-1\n'
            'CAT_CATALOGUE_FILM_BEGIN 1234-2\nPath tracing on: '+device+'\nRendered 64 samples in 0.1 seconds\n'
            'CAT_CATALOGUE_FILM_END 1234-2\n').encode()
        sampling=[parse_native_log(log,'test-device',job['nonce'],**({} if i==0 else dict(prior_nonce='1234-1')))
            for i,job in enumerate(jobs)]
        payload=struct.pack('<6H',0x3c00,0,0,0x3c00,0,29106)
        compressor=zlib.compressobj(level=1,wbits=-15)
        packet=struct.pack('<4s6H',b'CLY1',1,1,437,316,2,0)+compressor.compress(payload)+compressor.flush()
        packets={label:record(numeric/('TARGET_'+label+'.cly'),packet,True) for label in labels}
        settings=dict(samples=64,seed=0,sourceFrame=0,cameraMatrix=[[1.,0.]],canvas=[1536,765],pixelsPerMetre=200.)
        rows=[dict(label=label,nativeXY=[437,316],normalizedF32Bits=[0]*6,actualStoredWords=[0x3c00,0,0,0x3c00,0,29106],
            packet=control.packet_sample(packet,decode),targetPacketArtifact=packets[label]['pin'],settings=settings) for label in labels]
        source_files={'runtime/example.py':dict(bytes=1,sha256='a'*64)}
        # Preserve the real Standard4 actor's final witness shape and flags.
        # Only source identities are tiny stand-ins for this no-native fixture.
        historical_path=Path(os.environ['CAT_DEPTH14_REAL_ORIGINAL_REPORT_PATH'])
        historical_raw=historical_path.read_bytes()
        self.assertEqual(hashlib.sha256(historical_raw).hexdigest(),os.environ['CAT_DEPTH14_REAL_ORIGINAL_REPORT_SHA'])
        actual_witness=deepcopy(json.loads(historical_raw)['final_source'])
        actual_witness['source_files']=source_files
        source_pins=[dict(path=str(R/key),**value) for key,value in source_files.items()]
        cache=dict(path=str(R/'_work/prepared.cpr'),bytes=100,sha256='b'*64,namespace=str(R),
            dependency_sha256='c'*64,dependency_manifest_sha256='c'*64,dependency_manifest=dict(environment={'runtime':'fixture'}),hit=True)
        state=dict(arm=arm,numeric_observation_complete=True,actual_bpy_jobs=2,rows=rows,jobs=jobs,
            **{key:dict(preserved=True)for key in ('imageAfterO','imageAfterO2','finalImageGuard')})
        actor=dict(depth_arm=arm,source_ref='f'*40,experiment_complete=True,numeric_observation_complete=True,
            errors=[],cleanup_errors=[],yielded_for_memory=False,gpu_deferred=False,phase_credit=False,
            quality_equivalence_verified=False,original_depth14=state,complete=arm=='current',worker_retirement_required=arm=='original',
            cleanup=dict(complete=arm=='current',remaining_owned_resources=0 if arm=='current' else None,pendingProcessExit=arm=='original'),
            image_after=dict(preserved=True),closed_arm_inputs=dict(schema='cat-depth14-closed-arm-inputs/1',arm=arm,
                recipe=dict(action=dict(action='lance_walk'),input_catalog_sha256='d'*64),qualification=profile.qualification,films=profile.films),
            prepared_cache=dict(schema='cat-prepared-production-hit/1',validated_gets=1,cache=cache,
                discovery_blocked=True,scene_identity_unchanged=True,get_seconds=arm=='current'),native_sampling=sampling,
            source_files=source_files,final_source=actual_witness,
            official_signature=dict(build_hash='fixture'),gpu_selection=dict(devices=[dict(use=True,type='OPTIX',name='NVIDIA GeForce RTX 3080 Ti',id='test-device')]),
            original_depth14_reference=dict(path=str(R/profiles.REFERENCE_RELATIVE),bytes=profiles.REFERENCE_BYTES,sha256=profiles.REFERENCE_SHA))
        if alter is not None:alter(actor)
        actor_record=record(numeric/'ACTOR_SAME_FILM.json',actor)
        supervision=record(numeric.parent/'SUPERVISION.json',dict(pid=1234,ownedJobCloseCompleted=True,cleanupErrors=[],exitCode=0))
        paths=dict(out=str(numeric),scratch=str(numeric.parent/'scratch'),python=str(R/'python.exe'))
        entry=dict(path=str(R/'runtime/cataphract-fast-export-20261102/ordinary_resident_owner.py'),bytes=1,sha256='e'*64)
        owner_identity=dict(schema=profile.owner_schema,entry=entry)
        scope=dict(schema=profile.scope_schema,selection=profile.selection,limits=profile.limits,sourceRef='f'*40,
            paths=paths,owner=owner_identity,sourcePins=source_pins,executables=[dict(path=str(R/'python.exe')),dict(path=str(R/'blender.exe'))])
        scope_record=record(control_root/'SCOPE.json',scope)
        closure=dict(retired(1234),rendererIdentity=renderer)
        owner=dict(schema=profile.protocol('owner-result'),scope=scope_record['pin'],sourceRef='f'*40,
            selection=profile.selection,limits=profile.limits,passed=True,outerJobCloseCompleted=True,outerJobCloseError=None,
            watchdogStopped=True,workloadSequence=[arm],arms=[dict(arm=arm,closure=closure,supervision=supervision['pin'],actor=actor_record['pin'])])
        owner_record=record(base/'RESULT.json',owner)
        hold=dict(originalDepth14=True,originalDepth14Arm=arm,ordinaryDiagnosticOwner=owner_identity,
            qualificationScope=profile.qualification,sameFilmScope=profile.films,cyclesConcurrentStatesFactor='0.25',
            originalDepth14Reference=actor['original_depth14_reference'],authoritySource='f'*40,runtimeSourceRef='f'*40,actorSourceRef='f'*40)
        metadata_pins=dict(metadataOracle=dict(path=str(R/'_work/oracle/ORACLE.json'),bytes=1,sha256='1'*64),
            metadataResult=dict(path=str(R/'_work/oracle/RESULT.json'),bytes=1,sha256='2'*64))
        hold.update(metadata_pins)
        actor['metadata']=dict(enabled=True,scope=dict(helpers_restored=True),
            reference_files={row['path']:dict(bytes=row['bytes'],sha256=row['sha256']) for row in metadata_pins.values()},
            reference_bookends=[dict(stage=stage,unchanged=True) for stage in ('before_constructor','after_source_and_image_bookends')])
        # Rebind the now-complete producer actor pin before owner publication.
        actor_record=record(numeric/'ACTOR_SAME_FILM.json',actor)
        owner['arms'][0]['actor']=actor_record['pin'];owner_record=record(base/'RESULT.json',owner)
        command_record=record(control_root/'COMMAND.json',dict(command=[str(R/'python.exe'),'-I','-B',entry['path'],profile.cli,
            '--scope',scope_record['pin']['path'],'--scope-sha',scope_record['pin']['sha256'],'--run-root',str(base)],cwd=str(R),startToken='0'*64))
        predecessor=None
        if arm=='current':
            predecessor=record(R/'_work/closed_control_original/CLOSED_ARM.json',control.closed_arm_checkpoint(self.closed_evidence()))
        mat_record=record(control_root/'MATERIALIZATION.json',dict(schema='ordinary-materialization/1',sourceRef='f'*40,
            releasedHold=hold,scopePin=scope_record['pin'],commandPin=command_record['pin'],launcherResultPath=str(control_root/'ROOT_RESULT.json'),
            launcherPin=dict(path=str(R/'launcher.py'),bytes=1,sha256='0'*64),sourcePins=source_pins,
            artifactPins={} if predecessor is None else dict(closedOriginalArm=predecessor['pin'])))
        root_record=record(control_root/'ROOT_RESULT.json',dict(schema='ordinary-root-launch-result/1',sourceRef='f'*40,
            materializationPin=mat_record['pin'],launcherPin=json.loads(mat_record['raw'])['launcherPin'],passed=True,
            ownedClosureComplete=True,withinWholeDeadline=True,tokenReleased=True,closure=dict(
                originalJobClose=dict(closeSucceeded=True,originalHandleInvalidated=True,duplicateJobHandleCreated=False),
                retainedMembersComplete=True,heldProofHandlesClosed=True,watchdogStopped=True,
                workerTerminal=dict(identityExact=True,signaled=True,handleClosed=True,exitCode=0,identity=dict(pid=10,creationFileTime=110)),
                normalEmpty=dict(complete=True,empty=True,pids=[],snapshot=empty,retained=retired(10)))))
        evidence=dict(documents=dict(root=root_record,materialization=mat_record,command=command_record,scope=scope_record,
            owner=owner_record,supervision=supervision,actor=actor_record),stderr=record(numeric.parent/'stderr.log',log,True),packets=packets)
        if predecessor is not None:evidence['predecessor']=predecessor
        return evidence

    def replace_closed_document(self,evidence,name,mutate):
        row=evidence['documents'][name];value=json.loads(row['raw']);mutate(value)
        raw=(json.dumps(value,sort_keys=True,allow_nan=False)+'\n').encode()
        row.update(raw=raw,pin=dict(row['pin'],bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))

    def test_closed_arm_real_parser_decoder_join_and_no_quality_or_launch_credit(self):
        original=self.closed_evidence();current=self.closed_evidence('current')
        checkpoint=control.closed_arm_checkpoint(original)
        self.assertTrue(checkpoint['closed']);self.assertFalse(checkpoint['qualityCredit']);self.assertFalse(checkpoint['launchAuthority'])
        joined=control.compare_closed_arms(original,current)
        self.assertTrue(joined['comparison']['originalRepeatExact']);self.assertFalse(joined['qualityCredit'])
        self.assertFalse(joined['completeBank']);self.assertFalse(joined['full45MinuteQualified'])

    def test_closed_arm_refuses_failed_partial_reconciled_and_cancelled_roots(self):
        changes=(lambda r:r.update(passed=False),lambda r:r.update(ownedClosureComplete=False),
            lambda r:r.update(failure='original refusal'),lambda r:r.update(reconciled=True),
            lambda r:r['closure']['workerTerminal'].update(exitCode=1),
            lambda r:r['closure'].update(normalEmpty={}),lambda r:r['closure']['normalEmpty']['retained']['emptyJobSnapshot'].update(assigned=1))
        for change in changes:
            evidence=self.closed_evidence();self.replace_closed_document(evidence,'root',change)
            with self.subTest(change=change),self.assertRaises((ValueError,RuntimeError,KeyError)):
                control.closed_arm_checkpoint(evidence)

    def test_closed_arm_requires_producer_actor_pin_and_final_constructed_source(self):
        evidence=self.closed_evidence();self.replace_closed_document(evidence,'owner',lambda r:r['arms'][0].pop('actor'))
        with self.assertRaises(ValueError):control.closed_arm_checkpoint(evidence)
        for change in (lambda a:a['final_source'].update(construction_verified=False),
                lambda a:a['final_source'].update(stage='before-construction'),
                lambda a:a['final_source'].update(newly_authenticated_helpers=['late.py']),
                lambda a:a.update(numeric_observation_complete=False),lambda a:a['cleanup_errors'].append('failed'),
                lambda a:a['source_files'].update({'runtime/foreign.py':dict(bytes=1,sha256='0'*64)})):
            with self.subTest(change=change),self.assertRaises((ValueError,RuntimeError)):
                control.closed_arm_checkpoint(self.closed_evidence(alter=change))

    def test_closed_arm_requires_all_target_bytes_and_exact_native_log(self):
        for change in (lambda e:e['packets']['O'].update(raw=b'bad'),lambda e:e['stderr'].update(raw=b'bad'),
                lambda e:e['documents']['actor'].update(raw=e['documents']['actor']['raw']+b' ')):
            evidence=self.closed_evidence();change(evidence)
            with self.subTest(change=change),self.assertRaises(ValueError):control.closed_arm_checkpoint(evidence)

    def test_closed_arm_authenticates_recorded_prefix_without_granting_cleanup_suffix_film_credit(self):
        evidence=self.closed_evidence();row=evidence['stderr'];prefix=len(row['raw'])
        raw=row['raw']+b'Blender quit\n'
        row.update(raw=raw,pin=dict(row['pin'],bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
        checkpoint=control.closed_arm_checkpoint(evidence)
        self.assertEqual(checkpoint['nativeLogPrefix']['bytes'],prefix)
        self.assertTrue(checkpoint['nativeLogPrefix']['laterBytesReceiveNoFilmCredit'])
        damaged=b'X'+raw[1:]
        row.update(raw=damaged,pin=dict(row['pin'],sha256=hashlib.sha256(damaged).hexdigest()))
        with self.assertRaisesRegex(ValueError,'prefix changed'):control.closed_arm_checkpoint(evidence)

    def test_closed_arm_join_rejects_different_settings_runtime_cache_or_recipe(self):
        changes=(lambda a:a['closed_arm_inputs']['recipe'].update(input_catalog_sha256='0'*64),
            lambda a:a['prepared_cache']['cache'].update(sha256='0'*64),
            lambda a:a['official_signature'].update(build_hash='different'),
            lambda a:[row['settings'].update(cameraMatrix=[[2.,0.]]) for row in a['original_depth14']['rows']])
        for change in changes:
            with self.subTest(change=change),self.assertRaises(ValueError):
                control.compare_closed_arms(self.closed_evidence(),self.closed_evidence('current',alter=change))

    def test_closed_arm_original_pending_cleanup_is_not_rewritten_or_self_credited(self):
        evidence=self.closed_evidence();before=evidence['documents']['actor']['raw']
        control.closed_arm_checkpoint(evidence)
        self.assertEqual(evidence['documents']['actor']['raw'],before)
        self.assertFalse(json.loads(before)['cleanup']['complete'])
        with self.assertRaises(ValueError):control.compare_closed_arms(evidence,evidence)

    def test_closed_arm_mutated_document_and_duplicate_json_refuse_before_credit(self):
        evidence=self.closed_evidence();row=evidence['documents']['root']
        raw=b'{"passed":true,"passed":false}'
        row.update(raw=raw,pin=dict(row['pin'],bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
        with self.assertRaisesRegex(ValueError,'Duplicate'):control.closed_arm_checkpoint(evidence)

    def test_closed_arm_actual_actor_authorization_accepts_only_its_exact_named_scope(self):
        import ordinary_profiles as profiles
        worker='runtime/cataphract-fast-export-20261102/actor_same_film_probe.py'
        actor_path=Path(os.environ['ORDINARY_PROFILES_ROOT'])/'actor_same_film_probe.py'
        tree=ast.parse(actor_path.read_bytes())
        functions=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name in ('authorize','memory_budget')]
        observed=[];current_hold={}
        safety=NS(require_released_hold=lambda:current_hold,load_work_envelope=lambda _:NS(
            workers={worker:object()},validate_pilot=lambda **kw:observed.append(kw)))
        namespace=dict(need=control.need,Path=Path,ROOT=R,WORKER=worker,STAGE='adaptive-same-film-control',
            SCHEMA='cat-adaptive-same-film-control-work-envelope/1',JOB=6*2**30,RESIDENT=4*2**30,SECONDS=300.,
            QUALIFICATION_SCOPE={},SAME_FILM_SCOPE={},ORACLE=R/'_work/oracle/ORACLE.json',
            __file__=str(R/worker),hashlib=hashlib,os=NS(environ={'CYCLES_CONCURRENT_STATES_FACTOR':'0.25'}),
            validate_gpu_entry_wait_policy=lambda hold,**kwargs:None)
        cases=[(profile,self.closed_evidence(profile.split_arm)) for profile in
            (profiles.ORIGINAL_DEPTH14_ORIGINAL_ONLY,profiles.ORIGINAL_DEPTH14_CURRENT_ONLY)]
        # Scope metadata and native envelope are explicit boundaries here. The
        # actual authority and memory selector functions execute without bpy.
        with patch.dict(sys.modules,{'resource_safety':safety,'action_export':NS(authorize_metadata_reference=lambda *a:None),
                'original_depth14_control':control}):
            exec(compile(ast.Module(body=functions,type_ignores=[]),str(actor_path),'exec'),namespace)
            # Published actor SHA is a file read; pin only that unrelated boundary.
            with patch.object(Path,'read_bytes',return_value=b'actor-fixture'):
                for profile,evidence in cases:
                    current_hold.clear();current_hold.update(json.loads(evidence['documents']['materialization']['raw'])['releasedHold'])
                    current_hold['workEnvelope']=dict(stage=namespace['STAGE'],schema=namespace['SCHEMA'])
                    accepted=namespace['authorize'](depth_arm=profile.split_arm)
                    self.assertIs(accepted,current_hold)
                    self.assertEqual((observed[-1]['budget'],observed[-1]['resident'],observed[-1]['timeout']),
                        (6*2**30,4*2**30,300.))
                    current_hold['originalDepth14Arm']='current' if profile.split_arm=='original' else 'original'
                    with self.assertRaises((ValueError,RuntimeError)):namespace['authorize'](depth_arm=profile.split_arm)

    def test_closed_arm_actual_owner_cli_has_fixed_mutually_exclusive_selectors(self):
        import ordinary_profiles as profiles
        path=Path(os.environ['ORDINARY_PROFILES_ROOT'])/'ordinary_resident_owner.py'
        tree=ast.parse(path.read_bytes());main=next(node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name=='main')
        end=next(i for i,node in enumerate(main.body) if isinstance(node,ast.Assign)
            and any(isinstance(target,ast.Name) and target.id=='args' for target in node.targets))
        body=ast.Module(body=main.body[:end+1],type_ignores=[])
        for profile in (profiles.ORIGINAL_DEPTH14_ORIGINAL_ONLY,profiles.ORIGINAL_DEPTH14_CURRENT_ONLY):
            scope=dict(argparse=argparse,Path=Path,__doc__='Actual owner CLI fixture',argv=[profile.cli,'--scope',str(R/'scope.json'),
                '--scope-sha','0'*64,'--run-root',str(R/'_work/run')])
            exec(compile(body,str(path),'exec'),scope)
            self.assertEqual(scope['args'].selector,profile.cli)
            scope['argv'].append('--ordinary-resident2')
            with redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):exec(compile(body,str(path),'exec'),scope)



    def test_closed_arm_requires_current_materialization_lineage_without_wall_clock_inference(self):
        current=self.closed_evidence('current')
        missing=deepcopy(current);missing.pop('predecessor')
        with self.assertRaisesRegex(ValueError,'Only current consumes'):control.closed_arm_checkpoint(missing)
        replaced=deepcopy(current)
        self.replace_closed_document(replaced,'materialization',lambda m:m['artifactPins']['closedOriginalArm'].update(sha256='0'*64))
        self.replace_closed_document(replaced,'root',lambda r:r.update(materializationPin=replaced['documents']['materialization']['pin']))
        with self.assertRaisesRegex(ValueError,'must bind the already closed original artifact'):
            control.closed_arm_checkpoint(replaced)
        different=self.closed_evidence(alter=lambda a:a['closed_arm_inputs']['recipe'].update(input_catalog_sha256='0'*64))
        with self.assertRaisesRegex(ValueError,'not this exact closed original checkpoint'):
            control.compare_closed_arms(different,current)

if __name__ == '__main__':
    parser=argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--case',choices=('test_current_decoder_is_loaded_before_constructor_source_seal',
        'test_23_constructor_source_growth_is_authenticated_then_sealed',
        'test_25_original_repeat_uses_live_floor_after_guarded_first_film',
        'test_closed_arm_actual_actor_authorization_accepts_only_its_exact_named_scope',
        'test_closed_arm_requires_current_materialization_lineage_without_wall_clock_inference'))
    parser.add_argument('--closed-arm-only',action='store_true')
    args=parser.parse_args()
    suite=(unittest.TestSuite(ReturnControls(name) for name in unittest.defaultTestLoader.getTestCaseNames(ReturnControls) if name.startswith('test_closed_arm_')) if args.closed_arm_only else
           unittest.TestSuite([ReturnControls(args.case)]) if args.case else
           unittest.defaultTestLoader.loadTestsFromTestCase(ReturnControls))
    expected=11 if args.closed_arm_only else 1 if args.case else 43
    # Fixed registered cases protect this finite diagnostic recipe from
    # a vacuous zero-test success. This is fixture admission, not a public API count.
    if suite.countTestCases() != expected: raise SystemExit('Unexpected finite return-control population')
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    print(json.dumps(dict(testsRun=result.testsRun, failed=len(result.failures)+len(result.errors),
        actualProductionPackersAndDecoder=True, nativeFilmMethodsExecuted=False,shared_profile=PROFILE_SOURCE_PIN,
        retirementOrEngineQualified=False)))
    raise SystemExit(0 if result.wasSuccessful() and result.testsRun == expected else 1)
