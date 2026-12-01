"""Actual pool/keeper/codec paths; explicit fake RNA, GPU and witness boundaries.

No Blender, actor assets, GPU, native Job or HOLD is opened. The existing pool
fixture supplies real staging, original planning, transform, normalization and
encoding methods. The fake render produces deterministic four-pass arrays. Its
RNA model cannot establish Cycles BVH reuse, float equivalence or memory fit.
"""
import argparse
import ast
from contextlib import contextmanager, redirect_stderr
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import time
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

parser = argparse.ArgumentParser(add_help=False)
parser.add_argument('--runtime', type=Path, required=True)
parser.add_argument('--subject', type=Path, required=True)
parser.add_argument('--work-root', type=Path, required=True)
parser.add_argument('--stage-source', type=Path, required=True)
parser.add_argument('--entry-source', type=Path)
options, remaining = parser.parse_known_args()
sys.argv = [sys.argv[0], *remaining]
FAST = options.runtime.resolve()
sys.path[:0] = [str(options.subject.resolve().parent), str(FAST)]
import numpy as np
from buffers import NativeFields
from catalogue_repeat_probe import StagedInputWitness
from original_facing_group import OriginalFacingGroupPlanner
import test_original_visibility as existing
spec = importlib.util.spec_from_file_location('keeper14_candidate', options.subject)
subject = importlib.util.module_from_spec(spec); spec.loader.exec_module(subject)


class Controls(unittest.TestCase):
    def setUp(self):
        self.existing = existing.Visibility('test_repeat_active_geometry_set_has_zero_avoidable_hide_writes')
        self.existing.setUp(); self.addCleanup(self.existing.doCleanups)
        self.f = self.existing.fixture
        class Capture(subject.KeeperIsolation, self.f.pool.FullHybridFaceBatchCapture):
            pass
        self.f.pool.FullHybridFaceBatchCapture = Capture
        self.cap = self.existing.capture()
        self.cap.tile_width = 1536
        self.cap.s.cycles.seed = 17; self.cap.s.cycles.use_animated_seed = False
        self.cap.s.cycles.sampling_pattern = 'SOBOL_BURLEY'
        self.cap.cam.cam.type = 'CAMERA'; self.cap.cam.cam.as_pointer = lambda: 999999
        self.cap.cam.cam.data.type = 'ORTHO'; self.cap.cam.cam.data.clip_start = .1
        self.cap.cam.cam.matrix_world = np.eye(4)
        self.cap.s.camera = self.cap.cam.cam
        self.cap._boxes = lambda entries: {entry:(10,10,6,6+2*self.cap.entry_views[entry][1]) for entry in entries}
        self.cap.s.objects = [self.cap.cam.cam, *self.cap.sources.values(), *self.cap.clones.values()]
        self.events = []; self.snapshots = []; self.render_calls = 0
        self.fail_render = None; self.bad_seed = False; self.bad_encoded = False
        self.bad_keeper_close = False; self.fail_keeper_new = None; self.new_count = 0
        self.recycle_borrowed = False; self.last_native_fields = None
        self.temp = tempfile.TemporaryDirectory(prefix='keeper14-', dir=options.work_root)
        self.addCleanup(self.temp.cleanup); self.out = Path(self.temp.name)
        for mesh in self.f.meshes:
            self.mesh_fields(mesh)
        self.f.objects.new = self.new_object
        self.f.objects.remove = self.remove_object
        original_link = self.cap.s.collection.objects.link
        def link(ob):
            original_link(ob); self.cap.s.objects.append(ob)
        self.cap.s.collection.objects.link = link
        self.fake_modules = patch.dict(sys.modules, {'mathutils': NS(Matrix=self.f.FakeMatrix),
            'view_batch': self.f.view, 'hybrid_batch': self.f.pool,
            # Existing fixture's patch.dict removes its transient catalog
            # module after import. Preserve that explicit boundary's exact
            # production class identity, as a real import retains it.
            'render_catalog': NS(SourceRenderCatalog=self.f.pool.SourceRenderCatalog)})
        self.fake_modules.start(); self.addCleanup(self.fake_modules.stop)
        real_stage = self.cap._stage_pool
        def staging(entries):
            result = real_stage(entries)
            for mesh in self.f.meshes:
                self.mesh_fields(mesh)
            for slot in self.cap._slots:
                for ob in (*slot['objects'], *slot['lights']):
                    if ob not in self.cap.s.objects:
                        self.cap.s.objects.append(ob)
            return result
        self.cap._stage_pool = staging
        for index, key in enumerate(self.cap.render_keys):
            self.cap.base_cases[key]['slots']['body'] = [self.f.Material(1000+index)]
        real_arm = self.cap._render_arm
        def arm(plan, *args, **kwargs):
            self.cap._test_plan = plan
            if self.bad_seed and self.render_calls == 3:
                self.cap.s.cycles.seed += 1
            result=real_arm(plan, *args, **kwargs)
            if self.recycle_borrowed and self.last_native_fields is not None:
                for value in self.last_native_fields:
                    value.fill(0)
            return result
        self.cap._render_arm = arm
        self.cap.render_backend.render = self.render

    def mesh_fields(self, mesh):
        mesh.library = None; mesh.use_extra_user = False
        mesh.vertices = [NS(co=(-1.,-1.,0.)), NS(co=(1.,-1.,0.)), NS(co=(1.,1.,0.))]
        # Explicit typed-coordinate marker: the keeper must not alter this data.
        if not hasattr(mesh, 'coordinate_bytes'):
            mesh.coordinate_bytes = b'ORIGINAL_OBJECT_COORDINATES'

    def new_object(self, name, mesh):
        self.new_count += 1
        if self.fail_keeper_new == self.new_count:
            raise RuntimeError('controlled keeper creation failure')
        ob = self.f.Object(mesh); ob.name = name; ob.library = None
        ob.use_fake_user = ob.use_extra_user = False; ob.modifiers = []
        for slot in ob.material_slots:
            slot.link = 'DATA'
        return ob

    def remove_object(self, ob, *, do_unlink):
        if self.bad_keeper_close:
            raise RuntimeError('controlled keeper close failure')
        assert do_unlink
        self.f.batch_remove(ids=(ob,))
        if ob in self.cap.s.objects:
            self.cap.s.objects.remove(ob)

    def witness(self, cap, plan, boxes, np):
        owner = getattr(cap, '_keeper14_owner', None)
        allowed = set() if owner is None else owner.allowed()
        cap._preflight_meshes([row[0] for row in cap.tile_geometry.values()], allow_slots=True)
        value = dict(seed=cap.s.cycles.seed, samples=cap.s.cycles.samples,
            animated=cap.s.cycles.use_animated_seed, pattern=cap.s.cycles.sampling_pattern,
            camera=cap.cam.cam.matrix_world.tolist(), ortho=cap.cam.cam.data.ortho_scale,
            film=[plan.width,plan.height], placements=plan.placements,
            bindings=[(ob.as_pointer(),ob.data.as_pointer(),ob.pass_index,ob.visible_camera,
                       tuple(m.as_pointer() for m in ob.data.materials), tuple(ob.data.uvs),
                       tuple(ob.data.normals),ob.data.coordinate_bytes.hex(),ob.matrix_world.tolist())
                      for slot in cap._slots for ob in slot['objects']])
        return StagedInputWitness(value, {}), dict(fake_native_witness_boundary=True,
            excluded_verified_keeper_ids=sorted(allowed))

    def render(self, arm, extent):
        self.render_calls += 1; self.events.append('render'+str(self.render_calls))
        if self.fail_render == self.render_calls:
            raise RuntimeError('controlled native render failure')
        plan = self.cap._test_plan; width, height = extent
        rgba = np.zeros((height,width,4), np.float32)
        for entry, x, y in plan.placements:
            _, _, w, h = self.cap._boxes([entry])[entry]
            rgba[y+1:y+h-1,x+1:x+w-1] = [.2,.3,.4,1.]
        if self.bad_encoded and self.render_calls == 4:
            _,x,y=plan.placements[0]
            rgba[y+1,x+1,0] = .8
        weight = rgba[:,:,3].copy()
        self.snapshots.append(dict(plan=(width,height,plan.placements), seed=self.cap.s.cycles.seed,
            samples=self.cap.s.cycles.samples, slots=[(ob.as_pointer(),ob.data.as_pointer(),ob.pass_index,
                tuple(m.as_pointer() for m in ob.data.materials),ob.data.coordinate_bytes)
                for slot in self.cap._slots for ob in slot['objects']],
            keepers=0 if getattr(self.cap,'_keeper14_owner',None) is None else len(self.cap._keeper14_owner.allowed())))
        self.last_native_fields=NativeFields(rgba,weight*5,weight,weight*.4)
        return self.last_native_fields, dict(fake_render_boundary=True)

    def manager(self, cap, mode, guard):
        test = self
        class Backend:
            record = {}
            def __enter__(self):
                test.events.append('backend-enter'); return self
            def __exit__(self, kind, error, tb):
                test.events.append('backend-close')
                # Real production Mesh-owner check must succeed only AFTER
                # exact keeper retirement; backend errors cannot be suppressed.
                try:
                    cap._preflight_meshes([row[0] for row in cap.tile_geometry.values()], allow_slots=True)
                    guard(); self.record = dict(complete=True, fake_native_backend_boundary=True)
                except BaseException as cleanup:
                    if error is not None:
                        raise BaseExceptionGroup('Pool operation and backend cleanup failed',[error,cleanup])
                    raise
                return False
        return Backend()

    def run_control(self):
        report = dict(keeper14_reference=dict(path=str(FAST.parents[1]/subject.REFERENCE_RELATIVE),
            bytes=subject.REFERENCE_BYTES,sha256=subject.REFERENCE_SHA256))
        self.last_report=report
        with patch.object(subject, 'input_witness', self.witness), \
             patch('pool_readback.DirectPoolReadback', self.manager), \
             patch('actor_same_film_probe.wait_gpu_entry', lambda *a: {'fake_gpu_boundary':True}), \
             redirect_stderr(io.StringIO()):
            result = subject.run_film(self.cap,np,self.f.fake_bpy,None,self.out,
                check=lambda name:self.events.append(name), guard=lambda:self.events.append('guard'),
                stage=lambda *a,**kw:None, gpu_check=lambda:None, report=report)
        return result, report

    def test_default_capture_has_no_keeper_owner_or_extra_object(self):
        self.assertIsNone(getattr(self.cap, '_keeper14_owner', None))
        self.assertFalse(any(ob.name.startswith('CAT_Geometry_Keeper') for ob in self.f.objects))

    def test_exact_original_fourteen_plans_offsets_and_two_facing_repeats(self):
        films, boxes = subject.original_plans(self.cap)
        self.assertEqual([row.facing for row in films], [2,3,2])
        for film in films:
            self.assertEqual(film.cases, tuple(self.cap.render_keys[:14]))
            self.assertEqual(tuple(v for _,v in film.offsets), tuple(float(i*100) for i in range(14)))
            self.assertEqual(len(film.plan.placements),14)
        self.assertEqual(films[0].plan,films[2].plan)

    def test_six_production_arms_keep_plan_seed_depth_material_coords_and_close(self):
        result, report = self.run_control()
        self.assertTrue(result['complete']); self.assertEqual(self.render_calls,6)
        self.assertEqual([row['label'] for row in result['jobs']], subject.SAME_FILM_SCOPE['labels'])
        self.assertTrue(all(row['encoded_inputs_equal'] for row in result['comparisons']))
        for first, last in ((0,2),(0,3),(1,4),(0,5)):
            self.assertEqual(self.snapshots[first]['plan'],self.snapshots[last]['plan'])
            self.assertEqual(self.snapshots[first]['slots'],self.snapshots[last]['slots'])
        self.assertTrue(all(row['seed']==17 and row['samples']==64 for row in self.snapshots))
        self.assertEqual([row['keepers'] for row in self.snapshots[:3]],[0,0,0])
        meshes = len(self.cap.tile_geometry)
        self.assertEqual([row['keepers'] for row in self.snapshots[3:]],[2*meshes]*3)
        self.assertTrue(result['keeper_cleanup']['mesh_users_restored'])
        self.assertIsNone(self.cap._keeper14_owner)
        self.assertEqual(len(list(self.out.glob('TARGET_*.cly'))),6)
        self.assertFalse(list(self.out.glob('*.npz')))
        self.assertFalse(result['shipping_compositor_tested'])
        self.assertFalse(result['quality_equivalence_verified'])

    def test_borrowed_array_reuse_after_callback_cannot_mutate_owned_references(self):
        self.recycle_borrowed=True
        result,_=self.run_control()
        for row in result['films'][2:]:
            self.assertTrue(all(field['bit_changes']==0 for field in row['raw_vs_control'].values()))

    def staged_owner(self):
        films, _ = subject.original_plans(self.cap)
        self.cap._stage_pool([row[0] for row in films[0].plan.placements])
        owner = subject.KeeperOwner(self.cap,self.f.fake_bpy)
        owner.build(); return owner

    def test_two_keepers_are_behind_camera_and_all_secondary_flags_false(self):
        owner = self.staged_owner()
        try:
            self.assertEqual(len(owner.allowed()),2*len(owner.meshes))
            for ob, record in zip(owner.owner.objects,owner.owner.records):
                self.assertLess(record['maximum_camera_depth'],0)
                self.assertTrue(ob.visible_camera)
                self.assertTrue(all(not getattr(ob,key) for key in
                    ('visible_shadow','visible_diffuse','visible_glossy','visible_transmission','visible_volume_scatter')))
        finally:
            owner.close()

    def test_unknown_visible_object_and_foreign_mesh_owner_are_refused(self):
        owner = self.staged_owner()
        rogue = self.new_object('FOREIGN',owner.meshes[0]); rogue.hide_render=False
        self.cap.s.collection.objects.link(rogue)
        try:
            with self.assertRaises(RuntimeError):self.cap.assert_render_isolation()
            with self.assertRaises(RuntimeError):owner.mesh_preflight(owner.meshes,allow_slots=True)
        finally:
            self.remove_object(rogue,do_unlink=True); owner.close()

    def test_live_lease_refuses_restaging_mesh_release_and_removal(self):
        owner = self.staged_owner()
        try:
            with self.assertRaisesRegex(RuntimeError,'restaging'):self.cap._stage_pool([])
            with self.assertRaisesRegex(RuntimeError,'Mesh release'):self.cap._release_meshes()
            with self.assertRaisesRegex(RuntimeError,'cannot remove'):owner.mesh_preflight(owner.meshes,allow_slots=False)
        finally:
            owner.close()

    def test_changed_seed_stops_before_first_keeper_native_call_and_closes(self):
        self.bad_seed=True
        with self.assertRaisesRegex(RuntimeError,'film inputs changed'):self.run_control()
        self.assertEqual(self.render_calls,3);self.assertIsNone(self.cap._keeper14_owner)
        self.assertIn('backend-close',self.events)

    def test_material_binding_change_refuses_before_staging_or_native(self):
        self.cap.tile_material=lambda entry,material:(self.f.Material(999999) if entry.endswith('__face_3') else material,None)
        with self.assertRaisesRegex(RuntimeError,'piece bindings'):self.run_control()
        self.assertEqual(self.render_calls,0);self.assertNotIn('backend-enter',self.events)
        self.assertIsNone(getattr(self.cap,'_keeper14_owner',None))

    def test_target_output_forecast_refuses_before_backend_or_keeper(self):
        original=self.cap._boxes;first=subject.TARGET_CASE
        self.cap._boxes=lambda entries:{entry:((10,10,600,500) if self.cap.entry_views[entry][0]==first
            else box) for entry,box in original(entries).items()}
        with self.assertRaisesRegex(RuntimeError,'Target packet output forecast'):self.run_control()
        self.assertEqual(self.render_calls,0);self.assertNotIn('backend-enter',self.events)
        self.assertIsNone(getattr(self.cap,'_keeper14_owner',None))

    def test_encoded_pixel_change_fails_without_waiver_and_preserves_failed_row(self):
        self.bad_encoded=True
        with self.assertRaisesRegex(RuntimeError,'encoded-input comparison failed'):self.run_control()
        self.assertEqual(self.render_calls,4);self.assertIsNone(self.cap._keeper14_owner)
        state=self.last_report['control']
        self.assertEqual(len(state['films']),4)
        self.assertIn('packet_sha256',state['films'][-1])
        self.assertFalse(state['comparisons'][-1]['encoded_inputs_equal'])
        self.assertFalse(state['complete'])

    def test_partial_keeper_creation_failure_retires_actual_created_owner(self):
        self.fail_keeper_new=2
        with self.assertRaisesRegex(RuntimeError,'creation failure'):self.run_control()
        self.assertEqual(self.render_calls,3);self.assertIsNone(self.cap._keeper14_owner)
        self.assertFalse(any(ob.name.startswith('CAT_Geometry_Keeper') for ob in self.f.objects))

    def test_native_failure_retires_keepers_before_unchanged_backend_preflight(self):
        self.fail_render=5
        with self.assertRaisesRegex(RuntimeError,'native render failure'):self.run_control()
        self.assertEqual(self.render_calls,5);self.assertIsNone(self.cap._keeper14_owner)
        self.assertIn('backend-close',self.events)

    def test_cleanup_failure_preserves_registration_and_original_failure(self):
        self.fail_render=5;self.bad_keeper_close=True
        with self.assertRaises(BaseException) as caught:self.run_control()
        text=repr(caught.exception)
        self.assertIn('native render failure',text);self.assertIn('keeper close failure',text)
        self.assertIsNotNone(self.cap._keeper14_owner)
        self.bad_keeper_close=False;self.cap._keeper14_owner.close()


class EntrySelection(unittest.TestCase):
    def setUp(self):
        path=options.entry_source or options.subject.with_name('actor_same_film_probe.py')
        spec=importlib.util.spec_from_file_location('keeper14_entry_postimage',path)
        self.entry=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.entry)
        # Exact installed-path binding is a later native readiness gate. This
        # explicit path double confines this control to selection/renewal policy.
        self.entry.WORKER=path.resolve().relative_to(self.entry.ROOT).as_posix()
        self.hold=dict(workEnvelope=dict(stage=self.entry.STAGE,schema=self.entry.SCHEMA),
            qualificationScope=copy.deepcopy(subject.QUALIFICATION_SCOPE),
            sameFilmScope=copy.deepcopy(subject.SAME_FILM_SCOPE),keeper14=True,
            gpuEntryWait=copy.deepcopy(self.entry.GPU_ENTRY_WAIT_POLICY),cyclesConcurrentStatesFactor='0.25')
        self.hold['keeper14Reference']=dict(path=str(self.entry.ROOT/subject.REFERENCE_RELATIVE),
            bytes=subject.REFERENCE_BYTES,sha256=subject.REFERENCE_SHA256)
        self.calls=[]
        envelope=NS(workers={self.entry.WORKER:'pinned-by-double'},
            validate_pilot=lambda **kw:self.calls.append(kw))
        self.patches=patch.dict(sys.modules,{'resource_safety':NS(require_released_hold=lambda:self.hold,
            load_work_envelope=lambda hold:envelope),
            'action_export':NS(authorize_metadata_reference=lambda *a:None)})
        self.patches.start();self.addCleanup(self.patches.stop)
        self.env=patch.dict('os.environ',{'CYCLES_CONCURRENT_STATES_FACTOR':'0.25'})
        self.env.start();self.addCleanup(self.env.stop)

    def test_flag_defaults_off_and_explicit_ordinary_scope_renews_existing_envelope(self):
        argv=['--source-ref','a'*40,'--out','out','--scratch','scratch','--start-token','START']
        self.assertFalse(self.entry.parse(argv).keeper14)
        self.assertTrue(self.entry.parse(argv+['--keeper14']).keeper14)
        self.assertEqual(self.entry.authorize(keeper14=True),self.hold)
        self.assertEqual(len(self.calls),1)
        self.assertEqual(self.calls[0]['budget'],6*2**30)
        self.assertEqual(self.calls[0]['blender_threads'],2)

    def test_original_three_job_mode_cannot_inherit_six_film_scope(self):
        with self.assertRaises(RuntimeError):self.entry.authorize()
        self.assertEqual(self.calls,[])

    def test_unsupported_scope_and_raw_or_resident_authorities_refuse_before_job_validation(self):
        for key,value in (('rawFloatWitness',{}),('rawFloatOwner',{}),
                          ('residentWindow',{'action':'lance_walk','maxPhases':2}),('ordinaryResidentOwner',{})):
            with self.subTest(key=key):
                self.hold[key]=value
                with self.assertRaises(RuntimeError):self.entry.authorize(keeper14=True)
                del self.hold[key]
        self.hold['sameFilmScope']['renderJobs']=7
        with self.assertRaises(RuntimeError):self.entry.authorize(keeper14=True)
        self.assertEqual(self.calls,[])


class ActualBoundaries(unittest.TestCase):
    def test_actual_staged_witness_bytes_and_only_exact_keeper_id_normalization(self):
        value=dict(objects=[dict(identity=[1,0]),dict(identity=[2,0]),dict(identity=[3,0])],
            film_light_linking=dict(objects=[dict(object=[x,0]) for x in (1,2,3)],
                collections=[dict(objects=[[1,0],[2,0],[3,0]])]),
            film_target_images=[dict(has_data=True,identity=[20,0])],cycles=dict(seed=17))
        actual=StagedInputWitness(value,{})
        self.assertIsInstance(actual.raw,bytes)
        cap=NS(_keeper14_owner=NS(allowed=lambda:{2}))
        with patch('actor_film_witness.film_witness',return_value=actual):
            normalized,receipt=subject.input_witness(cap,None,None,np)
        self.assertEqual(receipt['witness_sha256'],hashlib.sha256(actual.raw).hexdigest())
        observed=json.loads(normalized.raw)
        self.assertEqual(observed['objects'],[dict(identity=[1,0]),dict(identity=[3,0])])
        self.assertEqual(observed['film_light_linking']['collections'][0]['objects'],[[1,0],[3,0]])
        self.assertEqual(observed['cycles'],dict(seed=17))
        self.assertEqual(receipt['image_cache_has_data'],[True])

    def test_actual_stage_log_default_one_mi_and_explicit_original_two_mi_bound(self):
        tree=ast.parse(options.stage_source.read_bytes())
        stage=next(node for node in tree.body if isinstance(node,ast.ClassDef) and node.name=='StageLog')
        scope=dict(Path=Path,time=time,json=json,MAX_PIXELS=2**20)
        exec(compile(ast.Module([stage],type_ignores=[]),str(options.stage_source),'exec'),scope)
        sample=lambda:dict(private_bytes=1,working_set_bytes=2,job_peak_commit_bytes=3)
        with tempfile.TemporaryDirectory(prefix='stage2mi-',dir=options.work_root) as temporary:
            root=Path(temporary)
            default=scope['StageLog'](root/'default.jsonl',sample,max_rows=4)
            try:
                with self.assertRaisesRegex(RuntimeError,'one-megapixel'):
                    default('pre_render',width=1536,height=765)
                self.assertEqual(default.rows,0)
            finally:default.close()
            original=scope['StageLog'](root/'original.jsonl',sample,max_rows=4,max_pixels=2**21)
            try:
                original('pre_render',width=1536,height=765)
                self.assertEqual(original.rows,1)
                with self.assertRaisesRegex(RuntimeError,'two-megapixel'):
                    original('pre_render',width=1536,height=1366)
                self.assertEqual(original.rows,1)
            finally:original.close()
            for invalid in (True,0,2**21+1):
                with self.assertRaises(ValueError):
                    scope['StageLog'](root/'invalid.jsonl',sample,max_pixels=invalid)
            self.assertFalse((root/'invalid.jsonl').exists())


if __name__=='__main__':
    unittest.main()
