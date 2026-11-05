"""Actual reduced control/shared lifecycle; native and staged witness are fakes."""
import contextlib
import builtins
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch
import weakref

import numpy as np
from buffers import NativeFields
import catalogue_repeat_probe as subject
from test_catalogue_transport_control import fixture as transport_fixture


def fixture(*, second_failure=False, changed=False, changed_witness=False, changed_witness_after_first=False, bad_sequence=False,
            bad_native_count=False, backend_close_failure=False, final_telemetry_failure=False, **options):
    value=transport_fixture(**options);value.jobs=[];value.encoded=[];value.refs=[];value.witness_calls=0
    original_pool=value.modules['catalogue_pool'].capture_class(resident=False)
    class Pool(original_pool):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs);encode=self.encode;self.generation=0
            self.reader=NS(read_native=lambda *a,**k:(_ for _ in ()).throw(AssertionError('stock reader forbidden')))
            def observed_encode(*args,**kwargs):
                value.events.append('encode_A')
                assert self.render_backend.calls==2,'No encoding or sink may precede job2'
                value.encoded.append(True);return encode(*args,**kwargs)
            self.encode=observed_encode
        def stream_views(self,consume,**settings):
            assert settings['plan_indices']==(8,) and 'requested' not in settings
            value.streams.append(settings['plan_indices']);plan=value.plans[8]
            boxes=self._boxes(list(self.entry_views));settings['plan_validator'](8,plan,boxes)
            self.generation+=1;value.events.append('one_staging')
            self.stage('before_pool');self.stage('after_pool');self.stage('pre_render')
            first,receipt=self.render_backend.render('pbr2x',(plan.width,plan.height))
            self._render_calls+=1;self.stage('post_render');self.stage('after_field_read')
            value.events.append('observer_enter')
            settings['field_observer'](8,plan,boxes,first)
            value.events.append('observer_exit')
            for entry,x,y in plan.placements:
                case,face=self.entry_views[entry];rgba=first.rgba[y:y+4,x:x+4]
                weight=first.weight[y:y+4,x:x+4]
                depth=np.divide(first.aid[y:y+4,x:x+4],weight,
                    out=np.full((4,4),np.inf,np.float32),where=weight>0)
                team=first.team[y:y+4,x:x+4];packet,info=self.encode(rgba,depth,team,(2,2))
                info.update(origin=[2,2],case=case,facing=face)
                consume(case,face,packet,info,(rgba,depth,team),dict(representation='pbr2x'))
            value.events.append('one_release');self.stage('after_pool_release')
            return dict(views=32,batches=[dict(render_seconds=.01)])

    class Backend:
        def __init__(self,cap,mode,guard,**kwargs):
            assert kwargs=={},'Reduced control must use default compositorFalse backend'
            value.events.append('backend_constructor');self.cap,self.guard=cap,guard
            self.calls=self.attempts=self.stat_calls=0;self.closed=False;self.record=dict(complete=False)
            self.manager=NS(stats=self.stats,render=lambda:(_ for _ in ()).throw(AssertionError('manager bypass forbidden')))
        def stats(self):
            self.stat_calls+=1
            if final_telemetry_failure and self.stat_calls==3:raise RuntimeError('final telemetry failed')
            return dict(native_renders=1 if bad_native_count else self.calls,official_finishes=self.calls,
                recent_jobs=list(value.jobs),diagnostic_compositor=False,closed=self.closed,
                cleanup_errors=[],inner_session_reuse_directly_observed=False)
        def __enter__(self):
            value.events.append('backend_enter');self.cap.render_backend=self;return self
        def render(self,arm,extent):
            assert arm=='pbr2x' and extent==(value.plans[8].width,value.plans[8].height)
            assert not self.closed and self.cap.render_backend is self
            self.attempts+=1;value.events.append('job'+str(self.attempts))
            if second_failure and self.attempts==2:raise RuntimeError('second native job failed')
            plan=value.plans[8];rgba=np.zeros((plan.height,plan.width,4),np.float32)
            for _,x,y in plan.placements:rgba[y+1:y+3,x+1:x+3]=[2.,.5,.125,1.]
            alpha=rgba[:,:,3].copy();aid=alpha*np.float32(3.5)
            if changed and self.attempts==2:aid[3,3]=np.nextafter(aid[3,3],np.float32(100.))
            fields=NativeFields(rgba,aid,alpha,alpha*np.float32(.3))
            for array in fields:array.flags.writeable=False;value.refs.append(weakref.ref(array))
            self.calls+=1
            receipt=dict(sequence=1 if bad_sequence else self.attempts,render_calls=1,finish_calls=1,
                errors=[],diagnostic_compositor=False,extent=list(extent))
            self.record['last_job']=receipt;value.jobs.append(receipt)
            return fields,receipt
        def close(self):
            value.events.append('backend_close')
            if backend_close_failure:raise RuntimeError('native backend still live')
            self.guard();self.cap.render_backend=None;self.closed=True
            self.record.update(complete=True,calls=self.calls,manager_stats=self.stats(),manager_cleanup=dict(complete=True))
            return self.record

    def witness(cap):
        value.witness_calls+=1
        generation=cap.generation+int((changed_witness and cap.render_backend.calls==2)
            or (changed_witness_after_first and cap.render_backend.calls>=1))
        return subject.StagedInputWitness(dict(generation=generation),
            dict(objects=32,meshes=1,materials=1,lights=2))
    value.modules.update(catalogue_pool=NS(capture_class=lambda **_:Pool),
        pool_readback=NS(DirectPoolReadback=Backend))
    value.witness=witness
    return value


class RepeatTests(unittest.TestCase):
    def run_case(self,value):
        with tempfile.TemporaryDirectory() as directory:
            out,scratch=Path(directory)/'out',Path(directory)/'scratch';out.mkdir();scratch.mkdir()
            plan_sha=subject.shared.digest([subject.shared.plan_receipt(plan) for plan in value.plans])
            with contextlib.ExitStack() as stack:
                stack.enter_context(patch.dict(sys.modules,value.modules))
                stack.enter_context(patch.object(subject.shared,'gpu_entry_check',value.gpu_entry))
                stack.enter_context(patch.object(subject,'PLAN_SHA',plan_sha))
                stack.enter_context(patch.object(subject,'POINTS',value.points))
                stack.enter_context(patch.object(subject,'staged_input_witness',value.witness))
                stack.enter_context(patch.object(np,'savez',side_effect=AssertionError('NPZ before/between jobs forbidden')))
                stack.enter_context(contextlib.redirect_stderr(io.StringIO()))
                result=subject.run_control(None,np,out,scratch,lambda *a,**k:None,object(),value.sample)
            files=[path.name for path in out.rglob('*') if path.is_file()]
            return result,files,list(scratch.glob('*.exr'))

    def test_one_staging_two_official_jobs_then_only32_A_packets(self):
        value=fixture();result,files,leftovers=self.run_case(value)
        self.assertTrue(result['complete'],result)
        self.assertEqual(value.streams,[(8,)])
        self.assertEqual([job['sequence'] for job in value.jobs],[1,2])
        self.assertEqual(value.created[0]._render_calls,1)
        self.assertEqual(result['render_policy']['samples'],64)
        self.assertEqual(value.events.count('one_staging'),1);self.assertEqual(value.events.count('one_release'),1)
        self.assertLess(value.events.index('job1'),value.events.index('observer_enter'))
        self.assertLess(value.events.index('observer_enter'),value.events.index('job2'))
        self.assertLess(value.events.index('job2'),value.events.index('observer_exit'))
        self.assertLess(value.events.index('observer_exit'),value.events.index('encode_A'))
        self.assertEqual((len(value.encoded),len(result['packets']),len(files)),(32,32,32))
        self.assertEqual((value.reader_calls,leftovers),(0,[]))
        self.assertFalse(result['complete_phase'] or result['complete_bank'] or result['quality_equivalence_verified'])
        self.assertTrue(all(ref() is None for ref in value.refs))
        self.assertEqual(value.events.count('canonical_verify'),6)

    def test_second_job_failure_preserves_one_arm_and_closes_all_owners(self):
        value=fixture(second_failure=True);result,files,leftovers=self.run_case(value)
        self.assertFalse(result['complete']);self.assertEqual(value.encoded,[])
        self.assertEqual(value.created[0]._render_calls,1)
        self.assertEqual([event for event in value.events if event in ('job1','job2')],['job1','job2'])
        self.assertIn('backend_close',value.events);self.assertIn('pool_close',value.events);self.assertIn('snapshot_close',value.events)
        self.assertEqual((files,leftovers),([],[]))

    def test_sequence_and_native_count_drift_cannot_ack(self):
        for options in (dict(bad_sequence=True),dict(bad_native_count=True)):
            value=fixture(**options);result,_,_=self.run_case(value)
            with self.subTest(options=options):self.assertFalse(result['complete'])

    def test_passive_metadata_drift_is_retained_without_false_identity_or_quality_claim(self):
        for options, key in ((dict(changed_witness_after_first=True),'staged_changes_after_job1'),
                             (dict(changed_witness=True),'staged_changes_during_job2')):
            with self.subTest(options=options):
                result,files,_=self.run_case(fixture(**options))
                self.assertTrue(result['complete'],result)
                self.assertEqual((result['actual_bpy_jobs'],len(files)),(2,32))
                observed=result['films'][0][key]
                self.assertFalse(observed['observed_equal'])
                self.assertEqual(observed['changed_fields'],1)
                self.assertEqual(observed['changes'][0]['path']['value'],'/generation')
                self.assertFalse(result['quality_equivalence_verified'])

    def test_backend_close_failure_defers_pool_and_source_deletion(self):
        value=fixture(backend_close_failure=True);result,_,_=self.run_case(value)
        self.assertFalse(result['complete'])
        self.assertNotIn('pool_close',value.events);self.assertNotIn('snapshot_close',value.events)

    def test_raw_difference_completes_diagnostic_without_quality_acceptance(self):
        value=fixture(changed=True);result,_,_=self.run_case(value)
        self.assertTrue(result['complete'],result)
        self.assertFalse(result['full_fields_bit_identical'])
        self.assertEqual(result['films'][0]['full_field_differences']['aid']['bit_changes'],1)
        self.assertFalse(result['quality_equivalence_verified'])
        self.assertEqual((result['scheduled_arm_dispatches'],result['backend_render_calls'],result['actual_bpy_jobs']),(1,2,2))

    def test_final_telemetry_failure_keeps_partial_packets_and_closed_owners(self):
        value=fixture(final_telemetry_failure=True);result,files,_=self.run_case(value)
        self.assertFalse(result['complete'])
        self.assertEqual((len(result['packets']),len(files)),(32,32))
        self.assertTrue(any('final native telemetry' in error for error in result['errors']))
        self.assertIn('pool_close',value.events);self.assertIn('snapshot_close',value.events)


class PureControls(unittest.TestCase):
    def test_actual_main_waits_for_START_before_git_output_or_native_imports(self):
        class AwaitSentinel(Exception):pass
        events=[]
        def budget(token):events.append(('await_budget',token));raise AwaitSentinel('START withheld')
        def forbidden(*args,**kwargs):raise AssertionError('Work reached before START')
        original_import=builtins.__import__
        def imports(name,*args,**kwargs):
            if name in ('bpy','numpy','cycles'):raise AssertionError('Native import reached before START')
            return original_import(name,*args,**kwargs)
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);token=root/'START'
            argv=['worker','--background','--factory-startup','-t','2','--python-exit-code','1',
                '--debug-cycles','--verbose','3','--python',str(Path(subject.__file__).resolve()),'--',
                '--source-ref','a'*40,'--out',str(root/'out'),'--scratch',str(root/'scratch'),'--start-token',str(token)]
            modules={'assembly_probe':NS(await_budget=budget),'hybrid_batch_probe':NS(pin_sources=forbidden,
                source_paths=forbidden,current_memory_sampler=forbidden,StageLog=forbidden)}
            with patch.object(subject,'authorize'),patch.object(sys,'argv',argv),patch.dict(sys.modules,modules), \
                    patch.object(Path,'mkdir',side_effect=forbidden),patch.object(builtins,'__import__',imports), \
                    self.assertRaisesRegex(AwaitSentinel,'START withheld'):
                subject.main()
            self.assertEqual(list(root.iterdir()),[])
        self.assertEqual(events,[('await_budget',token)])

    def test_passive_witness_reads_native_shaped_scalar_bindings_without_geometry_evaluation(self):
        def native(pointer,**fields):return NS(as_pointer=lambda:pointer,**fields)
        tree=native(10,nodes=[],links=[]);material=native(11,node_tree=tree,use_nodes=True)
        mesh=native(12,vertices=range(3),edges=range(3),loops=range(3),polygons=range(1),materials=[material],
            calc_loop_triangles=lambda:(_ for _ in ()).throw(AssertionError('geometry evaluation forbidden')))
        camera=native(13,type='ORTHO',ortho_scale=2.,clip_start=.1,clip_end=100.,lens=50.,sensor_fit='AUTO',
            sensor_width=36.,sensor_height=24.,shift_x=0.,shift_y=0.,dof=NS(use_dof=False,focus_distance=10.,
                aperture_fstop=2.8,aperture_blades=0,aperture_rotation=0.,aperture_ratio=1.,focus_object=None))
        light=native(14,type='AREA',energy=1.,color=(1.,1.,1.),size=1.,size_y=1.,shape='SQUARE',use_nodes=False,node_tree=None)
        def object_row(pointer,kind,data,slots=()):
            return native(pointer,name=kind,type=kind,data=data,material_slots=slots,parent=None,constraints=[],modifiers=[],
                matrix_world=[[1.,0.,0.,0.],[0.,1.,0.,0.],[0.,0.,1.,0.],[0.,0.,0.,1.]],
                hide_render=False,hide_viewport=False,visible_camera=True,visible_shadow=True,visible_diffuse=True,
                visible_glossy=True,visible_transmission=True,visible_volume_scatter=True,pass_index=0,
                is_holdout=False,is_shadow_catcher=False,color=(1.,1.,1.,1.))
        objects=[object_row(21,'MESH',mesh,[NS(material=material,link='DATA')]),
            object_row(22,'CAMERA',camera),object_row(23,'LIGHT',light)]
        scene=native(30,objects=objects,camera=objects[1],frame_current=96,frame_subframe=0.,view_layers=[native(31)],
            world=native(32,node_tree=None,use_nodes=False,color=(0.,0.,0.)),
            render=NS(engine='CAT_NATIVE_READBACK',resolution_x=1024,resolution_y=1000,resolution_percentage=100,
                use_border=False,use_crop_to_border=False,threads_mode='FIXED',threads=2,use_compositing=False,
                use_sequencer=False,use_persistent_data=True,film_transparent=True,use_motion_blur=False),
            cycles=NS(device='GPU',samples=64,seed=0,use_animated_seed=False,use_adaptive_sampling=False,
                use_denoising=False,shading_system=False,filter_width=.75,pixel_filter_type='BLACKMAN_HARRIS'))
        cap=NS(s=scene);first=subject.staged_input_witness(cap)
        record=first.record()
        self.assertEqual((record['objects'],record['meshes'],record['materials'],record['lights']),(3,1,1,1))
        self.assertFalse(record['full_geometry_or_evaluated_inputs_proven'])
        self.assertEqual(subject.staged_input_witness(cap),first)
        objects[0].matrix_world[0][3]=.25
        second=subject.staged_input_witness(cap)
        self.assertNotEqual(second.record()['sha256'],record['sha256'])
        observed=first.compare(second)
        self.assertEqual(observed['changed_fields'],1)
        self.assertEqual(observed['changes'][0]['path']['value'],'/objects/0/matrix/0/3')
        self.assertEqual(observed['changes'][0]['before']['value'],0.)
        self.assertEqual(observed['changes'][0]['after']['value'],.25)

    def test_witness_retains_immutable_bytes_and_exact_typed_changes(self):
        original={'value':[0.0,1,False], 'removed':None}
        first=subject.StagedInputWitness(original,{})
        original['value'][0]=-0.0
        original['value'][1]=1.0
        original['value'][2]=0
        del original['removed'];original['added']=None
        result=first.compare(subject.StagedInputWitness(original,{}))
        self.assertFalse(result['observed_equal'])
        self.assertEqual(result['changed_fields'],5)
        self.assertEqual(len(result['changes']),5)
        self.assertFalse(result['changes_truncated'])
        with self.assertRaises(AttributeError):first.raw=b'changed'

    def test_witness_bounded_diff_counts_all_changes_and_summarizes_long_values(self):
        first=subject.StagedInputWitness({'items':[0]*100, 'long':'x'*1000},{})
        second=subject.StagedInputWitness({'items':[1]*100, 'long':'y'*1000},{})
        result=first.compare(second)
        self.assertEqual(result['changed_fields'],101)
        self.assertEqual(len(result['changes']),64)
        self.assertTrue(result['changes_truncated'])
        self.assertLessEqual(len(json.dumps(result).encode()),subject.StagedInputWitness.MAX_DIFF_BYTES)
        long=subject.StagedInputWitness({'long':'x'*1000},{}).compare(
            subject.StagedInputWitness({'long':'y'*1000},{}))['changes'][0]
        self.assertEqual(long['before']['json_bytes'],1002)
        self.assertLessEqual(len(long['before']['utf8_prefix'].encode()),256)
        with self.assertRaisesRegex(RuntimeError,'exceeds2MiB'):
            subject.StagedInputWitness({'too_large':'x'*(2*2**20)},{})

    def test_repeat_scope_is_fixed_and_preserves_original_presets(self):
        scope=subject.FilmScope.repeat_control()
        self.assertEqual((scope.indices,scope.render_count,scope.retains_first_hdr),((8,),1,False))
        self.assertEqual((scope.output_budget,scope.file_budget),(96*2**20,768))
        self.assertEqual((subject.FilmScope.first().indices,subject.FilmScope.first().render_count),((0,),1))
        self.assertEqual((subject.FilmScope.phase().render_count,subject.FilmScope.phase().retains_first_hdr),(24,True))
        self.assertEqual((subject.FilmScope.transport().indices,subject.FilmScope.transport().render_count),((8,20),4))

    def test_adapter_keeps_shared_default_backend_and_forwards_check_sample(self):
        seen={};backend,sample,check=object(),object(),object()
        def run_slice(*args,experiment_factory,**kwargs):
            seen['outer']=kwargs
            return experiment_factory(backend_factory=backend)
        def experiment(*args,**kwargs):
            seen['inner']=kwargs
            return dict(complete=False)
        with patch.object(subject.shared,'run_slice',run_slice),patch.object(subject,'RepeatFilm',experiment):
            result=subject.run_control(None,None,None,None,None,None,sample,check=check)
        self.assertIs(seen['outer']['check'],check)
        self.assertEqual(set(seen['inner']),{'backend_factory','sample'})
        self.assertIs(seen['inner']['backend_factory'],backend);self.assertIs(seen['inner']['sample'],sample)
        self.assertFalse(result['experiment_complete'])

    def test_native_log_parser_requires_two_separate64_sample_scopes(self):
        jobs=[dict(nonce='123-1'),dict(nonce='123-2')];device='fixture-device'
        raw=('All OptiX knobs on default.\nBuffer allocate: __sbt,\n'+''.join(
            'CAT_CATALOGUE_FILM_BEGIN '+job['nonce']+'\nPath tracing on: '+subject.shared.GPU_NAME+
            ' (OptiX) ['+device+']\nRendered 64 samples in 0.125 seconds\nCAT_CATALOGUE_FILM_END '+job['nonce']+'\n'
            for job in jobs)).encode()
        result=subject.parse_logs(raw,device,jobs)
        self.assertEqual((result['render_calls'],result['samples_per_job']),(2,64))
        for invalid in (raw.replace(b'Rendered 64',b'Rendered 32',1),raw+raw):
            with self.assertRaises(RuntimeError):subject.parse_logs(invalid,device,jobs)


if __name__=='__main__':unittest.main()
