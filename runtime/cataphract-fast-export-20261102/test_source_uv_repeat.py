"""Named fake native boundaries; actual diagnostic control flow, no bpy proof."""
from contextlib import contextmanager
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np

import head_lod_probe as head
import source_uv_repeat as probe


class ID:
    serial = 100
    def __init__(self, name):
        ID.serial += 1
        self.pointer = self.session_uid = ID.serial
        self.name = name; self.use_fake_user = False; self.users = 0
    def as_pointer(self):return self.pointer


class UVData:
    def __init__(self, values):self.values = values
    def __len__(self):return len(self.values)
    def foreach_get(self, name, destination):
        if name != "uv":raise AssertionError(name)
        destination[:] = self.values.ravel()


class Mesh(ID):
    def __init__(self, name, values=None):
        super().__init__(name)
        self.materials = []; self.marker = "source"
        self.uv_layers = {probe.UV_NAME:NS(data=UVData(values))} if values is not None else {}


class Object(ID):
    def __init__(self, name, mesh=None):
        super().__init__(name)
        self.type = "MESH" if mesh is not None else "ARMATURE"
        self.data = mesh; self.users_collection = []; self.material_slots = []
        self.hide_render = self.hide_viewport = False
        self.matrix_world = np.eye(4); self.location = [0., 0., 0.]
        self.rotation_mode = "QUATERNION"; self.rotation_euler = [0., 0., 0.]
        self.rotation_quaternion = [1., 0., 0., 0.]; self.scale = [1., 1., 1.]
        if mesh is not None:mesh.users += 1


class Collection(ID):
    def __init__(self, name):super().__init__(name); self.linked = []; self.objects = self
    def link(self, value):
        self.linked.append(value); value.users_collection.append(self); value.users += 1


class Scene(ID):
    def __init__(self, name, native):
        super().__init__(name); self.native = native; self.collection = Collection(name+"Collection")
        self.view_layers = [NS(name="Owned Layer")]; self.frames = []; self.frame_current = 1
    def frame_set(self, frame):
        if self.native.context.scene is not self:raise AssertionError("Wrong active Scene")
        self.frames.append(frame); self.frame_current = frame


class FakeNative:
    """Explicit Main/user_map/Scene/snapshot RNA fake, never a renderer."""
    def __init__(self, *, mutation=False, external=False, failure=None, recycle=False):
        self.ids = []; self.calls = []; self.deletions = []; self.stages = []
        self.mutation, self.external, self.failure = mutation, external, failure
        self.recycle = recycle; self.recycled_pointers = None
        self.context = NS(scene=NS(name="Factory", frame_current=55), view_layer=NS(name="Factory Layer"))
        self.factory_scene = self.context.scene; self.context.temp_override = self.override
        self.source_mesh = self.add(Mesh("Saved Source"))
        self.target = self.add(Object(probe.TARGET, self.source_mesh)); self.rig = self.add(Object("Saved Rig"))
        self.types = NS(Object=Object)
        self.data = NS(user_map=self.user_map,
            scenes=NS(new=self.new_scene), objects=NS(remove=self.remove_object), meshes=NS(remove=self.remove_mesh))
        self.snapshot_module = NS(StagedNativeCapture=NS(snapshot=self.snapshot), _world_geometry=object())
        self.receipt_module = NS(mesh_receipt=self.mesh_receipt)
        self.last_clone = None; self.originals = tuple(self.ids)
    def add(self, value):self.ids.append(value); return value
    def new_scene(self, name):
        value = self.add(Scene(name, self)); self.add(value.collection); return value
    @contextmanager
    def override(self, *, scene, view_layer):
        old = self.context.scene, self.context.view_layer
        self.context.scene, self.context.view_layer = scene, view_layer
        try:yield
        finally:self.context.scene, self.context.view_layer = old
    def user_map(self):
        result = {value:set() for value in self.ids}
        for value in self.ids:
            if isinstance(value, Object):
                if value.data is not None:result[value.data].add(value)
                for collection in value.users_collection:result[value].add(collection)
        if self.external and self.last_clone is not None and self.last_clone in result:
            result[self.last_clone].add(self.rig)
        return result
    def remove_object(self, value, *, do_unlink):
        self.deletions.append(("object", value.as_pointer()))
        self.ids.remove(value); value.data.users -= 1
        for collection in value.users_collection:collection.linked.remove(value)
        value.users_collection.clear()
    def remove_mesh(self, value):
        self.deletions.append(("mesh", value.as_pointer())); self.ids.remove(value)
        self.recycled_pointers = (self.deletions[-2][1], value.as_pointer())
    def mesh_receipt(self, mesh, np):
        return dict(marker=mesh.marker, topology="same", normals="same", material_indices="same",
            uv_layers=[probe.UV_NAME], settings=dict(custom_normals=True))
    def modifier_reader(self, value, *, identities):
        return [dict(name="Armature", pointer=self.rig.as_pointer(), settings=dict(rig=self.rig.as_pointer()))]
    def snapshot(self, cap, frame):
        if cap.clones or cap.tiles or cap.tile_geometry:raise AssertionError("Snapshot not empty")
        if self.context.scene is not cap.s or self.context.view_layer is not cap.s.view_layers[0]:
            raise AssertionError("Native snapshot escaped owned override")
        cap.session.update(frame); self.calls.append(frame)
        if self.failure and len(self.calls) == 2:raise RuntimeError(self.failure)
        self.target.location[0] = frame
        self.target.matrix_world[0, 3] = frame
        values = np.full(probe.UV_SHAPE, .5, dtype="<f4")
        if len(self.calls) == 3:values.view("<u4")[0, 0] += 2
        mesh = self.add(Mesh("Snapshot Mesh", values)); mesh.marker = str(frame)
        clone = self.add(Object("Snapshot", mesh)); cap.s.collection.objects.link(clone)
        if self.recycle and self.recycled_pointers is not None:
            clone.pointer, mesh.pointer = self.recycled_pointers
        clone.matrix_world = self.target.matrix_world.copy(); clone.location = list(self.target.location)
        cap.clones[probe.TARGET] = clone
        cap.matrices = {probe.TARGET:clone.matrix_world.copy()}; cap.points = {}; cap.triangles = {}
        cap.maximum = 0.; self.last_clone = clone
        if self.mutation and len(self.calls) == 2:self.source_mesh.marker = "changed"
    def run(self, out, *, pair_stats=head.array_pair_stats):
        with patch.dict(sys.modules, snapshot=self.snapshot_module, variant_field_probe=self.receipt_module):
            return probe.run_fixture(self.target, self, np, out,
                lambda name, **values:self.stages.append((name, values)), appended_ids=self.originals,
                modifier_reader=self.modifier_reader, pair_stats=pair_stats)


class SourceRepeatTests(unittest.TestCase):
    def test_actual_fixture_three_calls_owned_scene_raw_bits_and_expected_diagnostic_failure(self):
        native = FakeNative(recycle=True)
        with tempfile.TemporaryDirectory() as folder:
            result = native.run(folder)
            self.assertTrue(result["complete"], result)
            self.assertFalse(result["repeat_uv_bit_exact"])
            self.assertEqual(native.calls, [96, 97, 96])
            self.assertIs(native.context.scene, native.factory_scene)
            self.assertEqual(native.factory_scene.frame_current, 55)
            self.assertEqual([row["source_world"]["location"][0] for row in result["poses"]], [96., 97., 96.])
            self.assertEqual(result["comparisons"]["first96_to_last96"]["maximum_finite_ulp"], 2)
            self.assertEqual(len(native.deletions), 4)
            self.assertEqual(len(result["removed_previous"]), 2)
            self.assertTrue(all(row["native_absence_verified"] for row in result["removed_previous"]))
            self.assertEqual(len(result["created_ids"]), 8)
            self.assertEqual(len(result["remaining_known_ids"]), 4)
            self.assertEqual(len({row["pointer"] for row in result["created_ids"]}), 4)
            self.assertEqual(len({row["session_uid"] for row in result["created_ids"]}), 8)
            self.assertEqual(result["render_attempts"], 0)
            self.assertFalse(result["quality_equivalence_verified"])
            path = Path(folder)/result["raw_uv"]["file"]
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), result["raw_uv"]["sha256"])
            with np.load(path, allow_pickle=False) as archive:
                self.assertEqual(set(archive.files), {"first96", "middle97", "last96"})
                self.assertEqual(archive["first96"].dtype.str, "<f4")
                self.assertEqual(archive["last96"].shape, probe.UV_SHAPE)
                self.assertEqual(int(archive["last96"].view("<u4")[0, 0]-archive["first96"].view("<u4")[0, 0]), 2)
            json.dumps(result, allow_nan=False)
    def test_retained_budget_refuses_before_numpy_allocation_or_uv_copy(self):
        native = FakeNative()
        with tempfile.TemporaryDirectory() as folder, patch.object(probe, "MAX_RETAINED_BYTES", 1), patch.object(np, "empty", wraps=np.empty) as empty:
            result = native.run(folder)
        self.assertFalse(result["complete"]); self.assertEqual(empty.call_count, 0)
        self.assertIn("before copy", result["errors"][0]); self.assertEqual(native.deletions, [])
    def test_saved_source_mutation_is_retained_and_refused_without_restoring_or_hiding_it(self):
        native = FakeNative(mutation=True)
        with tempfile.TemporaryDirectory() as folder:
            result = native.run(folder)
            self.assertTrue(result["raw_uv"]["partial"])
            self.assertEqual(result["raw_uv"]["fields"], ["first96", "middle97"])
            path = Path(folder)/result["raw_uv"]["file"]
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), result["raw_uv"]["sha256"])
            with np.load(path, allow_pickle=False) as archive:
                self.assertEqual(set(archive.files), {"first96", "middle97"})
                self.assertEqual(hashlib.sha256(archive["middle97"].tobytes()).hexdigest(), result["poses"][1]["uv"]["sha256"])
        self.assertFalse(result["complete"]); self.assertEqual(native.calls, [96, 97])
        self.assertEqual(result["source_before"]["raw_mesh"]["marker"], "source")
        self.assertEqual(result["source_after"]["raw_mesh"]["marker"], "changed")
        self.assertFalse(result["poses"][-1]["source_unchanged"])
        self.assertIn("Original saved source", result["errors"][0])
        self.assertIn("bookend", result["cleanup_errors"][0])
        native = FakeNative(mutation=True)
        with tempfile.TemporaryDirectory() as folder, patch.object(np, "savez", side_effect=OSError("archive broken")):
            result = native.run(folder)
        self.assertIn("Original saved source", result["errors"][0])
        self.assertIn("bookend", result["cleanup_errors"][0])
        self.assertIn("raw_uv_archive", result["cleanup_errors"][1])
        self.assertIn("archive broken", result["cleanup_errors"][1])
    def test_external_snapshot_object_reference_refuses_before_either_delete(self):
        native = FakeNative(external=True)
        with tempfile.TemporaryDirectory() as folder:result = native.run(folder)
        self.assertFalse(result["complete"]); self.assertEqual(native.calls, [96])
        self.assertEqual(native.deletions, []); self.assertIn("native incoming", result["errors"][0])
        self.assertTrue(all(value in native.ids for value in native.originals))
    def test_comparison_arrays_are_bytes_backed_immutable_and_returned_metadata_detached(self):
        native = FakeNative(); calls = []
        def compare(a, b, np):
            for array in (a, b):
                with self.assertRaises(ValueError):array[0, 0] = 4
                with self.assertRaises(ValueError):array.setflags(write=True)
            calls.append(True); return head.array_pair_stats(a, b, np)
        with tempfile.TemporaryDirectory() as folder:result = native.run(folder, pair_stats=compare)
        self.assertTrue(result["complete"]); self.assertEqual(len(calls), 2)
        native.target.location[0] = -1; native.source_mesh.marker = "later"
        self.assertEqual(result["poses"][0]["source_world"]["location"][0], 96.)
        self.assertEqual(result["source_before"]["raw_mesh"]["marker"], "source")


class NumericData:
    def __init__(self, **fields):self.fields = fields
    def __len__(self):return len(next(iter(self.fields.values())))
    def foreach_get(self, field, destination):destination[:] = self.fields[field]


class RaceNative(FakeNative):
    """Direct evaluated/data-copy boundary; snapshot helper is a trap."""
    def __init__(self, *, corrupt_source=False, external_mesh=False, failure=False):
        super().__init__()
        self.corrupt_source, self.external_mesh, self.failure = corrupt_source, external_mesh, failure
        self.raw = np.array([[0,0],[1,0],[1,1],[0,1]], dtype='<f4')
        self.source_mesh.uv_layers = {probe.UV_NAME:NS(data=UVData(self.raw))}
        self.source_mesh.vertices = [0]*4
        self.source_mesh.loops = NumericData(vertex_index=np.arange(4,dtype='<i4'))
        self.source_mesh.polygons = NumericData(loop_start=np.array([0],dtype='<i4'),loop_total=np.array([4],dtype='<i4'))
        self.evaluated_mesh = Mesh('Evaluated Mesh',np.full((4,2),.5,dtype='<f4'))
        self.evaluated = NS(data=self.evaluated_mesh)
        self.target.evaluated_get = self.evaluated_get
        self.data.meshes.new_from_object = self.new_from_object
        self.copy_calls = []; self.graph = object()
        self.context.evaluated_depsgraph_get = lambda:self.graph
        self.snapshot_module.StagedNativeCapture.snapshot = lambda *args:(_ for _ in ()).throw(AssertionError('Snapshot helper called'))
    def new_scene(self,name):
        value=super().new_scene(name);value.view_layers[0].update=lambda:None;return value
    def evaluated_get(self,graph):
        if graph is not self.graph:raise AssertionError('Wrong evaluated graph')
        self.calls.append(self.context.scene.frame_current)
        return self.evaluated
    def new_from_object(self,evaluated,*,preserve_all_data_layers,depsgraph):
        if evaluated is not self.evaluated or preserve_all_data_layers is not True or depsgraph is not self.graph:
            raise AssertionError('Changed native extraction arguments')
        self.copy_calls.append(self.context.scene.frame_current)
        if self.failure and len(self.copy_calls)==2:raise RuntimeError('Native extraction failed')
        values=np.full((4,2),.5,dtype='<f4');values.view('<u4')[0,0] += len(self.copy_calls)%2
        mesh=self.add(Mesh('Direct Copy',values))
        if self.corrupt_source:self.source_mesh.marker='changed'
        if self.external_mesh:mesh.users=1
        return mesh
    def remove_mesh(self,value):
        self.deletions.append(('mesh',value.as_pointer()));self.ids.remove(value)
    def run_race(self,out):
        with patch.dict(sys.modules,snapshot=self.snapshot_module,variant_field_probe=self.receipt_module), \
             patch.object(probe,'UV_SHAPE',(4,2)),patch.object(probe,'RAW_COUNTS',(4,4,1)):
            return probe.run_race_fixture(self.target,self,np,out,
                lambda name,**values:self.stages.append((name,values)),appended_ids=self.originals,
                modifier_reader=self.modifier_reader,pair_stats=head.array_pair_stats)


class UVRaceTests(unittest.TestCase):
    def test_exact_native_background_version_build_contract_and_refusals(self):
        native=NS(app=NS(background=True,version=(4,4,0),build_hash=b'05377985c527'))
        self.assertEqual(probe.race_native_contract(native),dict(background=True,version=[4,4,0],build_hash='05377985c527'))
        for name,value in (('background',False),('background',1),('version',(4,4,1)),('version',(4,3,0)),
                ('build_hash',b'other-build'),('build_hash','05377985c527')):
            kwargs=dict(background=True,version=(4,4,0),build_hash=b'05377985c527');kwargs[name]=value
            with self.subTest(name=name,value=value),self.assertRaisesRegex(RuntimeError,'requires background'):
                probe.race_native_contract(NS(app=NS(**kwargs)))
    def test_wrong_native_contract_refuses_in_actual_entry_before_append_or_main_reads(self):
        import test_head_lod_probe as head_tests
        with tempfile.TemporaryDirectory() as directory:
            options,events,main,modules,expected=head_tests.StackFixtureTests().fixture(directory)
            original=set(main);modules['bpy'].app=NS(background=True,version=(4,4,1),build_hash=b'05377985c527')
            modules['source_uv_repeat']=probe
            with patch.dict(sys.modules,modules),patch.object(head,'file_sha',return_value=expected),patch.object(sys,'stdout',io.StringIO()):
                with self.assertRaisesRegex(RuntimeError,'fixture incomplete'):head.source_stack_probe(options,uv_race=True)
            self.assertNotIn('libraries_load',events);self.assertNotIn('append_enter',events)
            self.assertNotIn('user_map',events);self.assertEqual(set(main),original)
            receipt=json.loads((options.out/'SOURCE_UV_RACE.json').read_text())
            self.assertFalse(receipt['complete']);self.assertIn('build05377985c527',receipt['errors'][0])
    def test_new_explicit_cli_route_and_existing_repeat_recipe_are_separate(self):
        base=['worker','--','--start-token','start','--out','out','--scratch','scratch','--cache','cache','--source-ref','ref']
        for flag,kwargs in (('--uv-race-diagnostic',dict(uv_race=True)),('--source-uv-repeat-only',dict(uv_repeat=True))):
            with patch.object(sys,'argv',base+[flag]),patch.object(head,'source_stack_probe',return_value='called') as call:
                self.assertEqual(head.main(),'called');self.assertEqual(call.call_args.kwargs,kwargs)
        with patch.object(sys,'argv',base+['--uv-race-diagnostic','--source-uv-repeat-only']), \
             patch.object(sys,'stderr',io.StringIO()),patch.object(head,'source_stack_probe') as call,self.assertRaises(SystemExit):
            head.main()
        call.assert_not_called()
    def test_official_grouping_merges_near_bits_but_keeps_winding_and_vertex_boundaries(self):
        a=np.array([[0,0],[1,0],[0,1],[0,0],[1,0],[0,1],[0,0],[0,1],[1,0]],dtype='<f4')
        a.view('<u4')[3,0]=1  # Positive smallest subnormal is inside strict threshold.
        corners=np.array([0,1,2,0,1,2,0,2,1],dtype='<i4')
        fields,result=probe.uv_groups(a,corners,np.array([0,3,6,9],dtype='<i4'),3,np)
        self.assertEqual(result['ambiguous_groups'],1)
        self.assertEqual(fields['group_indices'][0],fields['group_indices'][3])
        self.assertNotEqual(fields['group_indices'][0],fields['group_indices'][6])
        self.assertEqual(result['examples'][0]['vertex'],0)
        self.assertFalse(result['examples_truncated'])
    def test_representative_comparison_is_not_transitive_union(self):
        a=np.array([[0,0],[1,0],[0,1],[.00009,0],[1,0],[0,1],[.00018,0],[1,0],[0,1]],dtype='<f4')
        corners=np.array([0,1,2]*3,dtype='<i4')
        fields,result=probe.uv_groups(a,corners,np.array([0,3,6,9],dtype='<i4'),3,np)
        self.assertNotEqual(fields['group_indices'][0],fields['group_indices'][3])
        self.assertEqual(fields['group_indices'][3],fields['group_indices'][6])
        self.assertEqual(result['ambiguous_groups'],1)
    def test_actual_direct_recipe_no_snapshot_and_all_four_read_artifacts_per_pose(self):
        native=RaceNative()
        with tempfile.TemporaryDirectory() as folder:
            result=native.run_race(folder)
            self.assertTrue(result['complete'],result)
            self.assertEqual(native.calls,[96,97,96]);self.assertEqual(native.copy_calls,[96,96,97,97,96,96])
            self.assertEqual(len(result['artifacts']),18)  # Six raw fields plus twelve evaluated arrays.
            self.assertEqual(len(result['removed_meshes']),6);self.assertEqual(result['pending_owned_meshes'],[])
            self.assertEqual(len(result['remaining_known_ids']),2)
            self.assertEqual([len(row['reads']) for row in result['poses']],[4,4,4])
            self.assertEqual(result['poses'][0]['comparisons']['eval_before_to_copy1']['maximum_finite_ulp'],1)
            self.assertEqual(result['poses'][0]['comparisons']['eval_before_to_copy2']['value_changes'],0)
            for row in result['artifacts']:
                path=Path(folder)/row['file'];self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),row['sha256'])
                with path.open('rb') as stream:values=np.load(stream,allow_pickle=False)
                self.assertEqual(hashlib.sha256(values.tobytes()).hexdigest(),row['payload_sha256'])
            self.assertLess(sum(row['bytes'] for row in result['artifacts']),probe.MAX_RACE_OUTPUT_BYTES)
        self.assertIs(native.context.scene,native.factory_scene)
        self.assertEqual(result['render_attempts'],0);self.assertFalse(result['scheduling_cause_verified'])
    def test_source_mutation_and_native_copy_failure_remain_failed_with_partial_evidence(self):
        for kwargs,message in ((dict(corrupt_source=True),'Saved source changed'),(dict(failure=True),'Native extraction failed')):
            native=RaceNative(**kwargs)
            with tempfile.TemporaryDirectory() as folder:result=native.run_race(folder)
            self.assertFalse(result['complete']);self.assertIn(message,result['errors'][0])
            self.assertTrue(result['artifacts']);self.assertFalse(result['quality_equivalence_verified'])
    def test_foreign_user_is_not_deleted_and_budget_refuses_before_native_evaluation(self):
        native=RaceNative(external_mesh=True)
        with tempfile.TemporaryDirectory() as folder:result=native.run_race(folder)
        self.assertFalse(result['complete']);self.assertEqual(native.deletions,[])
        native=RaceNative()
        with tempfile.TemporaryDirectory() as folder,patch.object(probe,'MAX_RACE_OUTPUT_BYTES',1):result=native.run_race(folder)
        self.assertFalse(result['complete']);self.assertEqual(native.calls,[]);self.assertEqual(result['artifacts'],[])
    def test_group_input_invalid_layout_and_nonfinite_refuse(self):
        arrays=(np.array([[0,0],[1,0],[0,1]],dtype='<f4'),np.array([0,1,2],dtype='<i4'),np.array([0,3],dtype='<i4'))
        for which,replacement in ((0,np.zeros((3,2),dtype=np.float64)),(1,np.array([0,1,9],dtype='<i4')),
                (2,np.array([1,3],dtype='<i4')),(0,np.full((3,2),np.nan,dtype='<f4'))):
            changed=list(arrays);changed[which]=replacement
            with self.assertRaises(RuntimeError):probe.uv_groups(*changed,3,np)


if __name__ == "__main__":unittest.main()
