"""Actual old/new snapshot methods with an explicit fake Blender data boundary.

The fake records dependency-graph invalidations and owned allocations. These
controls do not establish Blender performance, rendered pixels or qualification.
"""
import ast
import importlib.util
from pathlib import Path
import types
import unittest
from unittest.mock import patch

import numpy as np


HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path/'.git').exists())
FAST = ROOT/'runtime/cataphract-fast-export-20261102'
FROZEN = ROOT / 'art/cataphract/production/full_variants_20261028'
spec = importlib.util.spec_from_file_location('snapshot_native_float_test', FAST/'native_geometry.py')
native_float = importlib.util.module_from_spec(spec); spec.loader.exec_module(native_float)


class Buffer:
    def __init__(self, values, name):
        self.values = np.array(values)
        self.name = name

    def __len__(self):
        return len(self.values)

    def foreach_get(self, name, output):
        assert name == self.name
        output[:] = self.values.ravel()


class Mesh:
    def __init__(self, points, triangles, uv=None, materials=None):
        self.vertices = Buffer(np.array(points, np.float32), 'co')
        self.loop_triangles = Buffer(np.array(triangles, np.int32), 'vertices')
        self.uv = np.array(uv if uv is not None else [[.1, .2], [.3, .4]])
        self.materials = list(materials or [object()])
        self.material_indices = np.array([0] * len(triangles), np.int32)
        self.users = 0

    def as_pointer(self):
        return id(self)

    def calc_loop_triangles(self):
        pass

    def copy(self):
        result = Mesh(self.vertices.values, self.loop_triangles.values, self.uv.copy(), self.materials)
        result.material_indices = self.material_indices.copy()
        return result


class Object:
    type = 'MESH'

    def __init__(self, api, name, data, matrix=None):
        self.api, self.name, self.data = api, name, data
        self.matrix_world = np.eye(4) if matrix is None else matrix.copy()
        self.hide_viewport = False
        self.hide_render = False
        self.evaluation_cleared = 0
        data.users += 1

    @property
    def matrix_world(self):
        return self._matrix

    @matrix_world.setter
    def matrix_world(self, value):
        # Controlled RNA boundary: real Blender decomposes/recomposes assigned
        # object matrices. Only the derived snapshot setter may change here.
        value = value.copy()
        mutation = getattr(self.api, 'matrix_mutation', None)
        if mutation is not None and self.name == 'CAT_Posed_Snapshot':
            mutation(value)
        self._matrix = value

    def hide_set(self, value):
        self.hidden = value

    def evaluated_get(self, graph):
        assert graph is self.api.graph
        self.api.events.append(('read', self.name))
        return self

    def to_mesh(self):
        return self.data

    def to_mesh_clear(self):
        self.evaluation_cleared += 1


class Meshes:
    def __init__(self, api):
        self.api, self.values = api, []

    def __iter__(self):
        return iter(self.values)

    def new_from_object(self, evaluated, *, preserve_all_data_layers, depsgraph):
        assert preserve_all_data_layers is True and depsgraph is self.api.graph
        if self.api.return_protected:
            return evaluated.data
        result = evaluated.data.copy()
        self.values.append(result)
        if self.api.copy_mutation:
            self.api.copy_mutation(result)
        return result

    def remove(self, mesh):
        assert mesh.users == 0
        self.values.remove(mesh)


class Objects:
    def __init__(self, api):
        self.api, self.values = api, []

    def new(self, name, mesh):
        ob = Object(self.api, name, mesh)
        self.values.append(ob)
        return ob

    def remove(self, ob, *, do_unlink):
        assert do_unlink is True
        self.values.remove(ob)
        ob.data.users -= 1
        self.api.dirty = True


class Api:
    def __init__(self):
        self.graph = object()
        self.dirty = True
        self.queries = self.flushes = self.links = 0
        self.events = []
        self.copy_mutation = None
        self.return_protected = False
        self.link_fail_at = None
        self.matrix_mutation = None
        self.on_update = None
        self.data = types.SimpleNamespace(meshes=Meshes(self), objects=Objects(self))
        self.context = types.SimpleNamespace(view_layer=types.SimpleNamespace(update=self.update),
                                             evaluated_depsgraph_get=self.depsgraph)

    def update(self):
        if self.dirty:
            self.flushes += 1
        if self.on_update is not None:self.on_update(self)
        self.dirty = False

    def depsgraph(self):
        self.queries += 1
        self.update()
        return self.graph

    def link(self, ob):
        self.links += 1
        if self.links == self.link_fail_at:
            raise RuntimeError('injected link failure')
        self.events.append(('link', ob.name))
        self.dirty = True


def actual_method(path, class_name, method_name):
    module = ast.parse(path.read_text(encoding='utf-8-sig'))
    owner = next(node for node in module.body if isinstance(node, ast.ClassDef) and node.name == class_name)
    return next(node for node in owner.body if isinstance(node, ast.FunctionDef) and node.name == method_name)


def classes(api):
    namespace = {'bpy': api, 'np': np}
    gear = ast.parse((ROOT / 'art/tools/gear_kit.py').read_text(encoding='utf-8-sig'))
    world = next(node for node in gear.body if isinstance(node, ast.FunctionDef) and node.name == 'world_mesh')
    exec(compile(ast.Module(body=[world], type_ignores=[]), 'actual_gear_kit.world_mesh', 'exec'), namespace)
    namespace['n'] = types.SimpleNamespace(gk=types.SimpleNamespace(world_mesh=namespace['world_mesh']))
    snapshot = actual_method(FROZEN / 'capture.py', 'Capture', 'snapshot')
    owner = ast.ClassDef(name='Native', bases=[], keywords=[], body=[snapshot], decorator_list=[])
    exec(compile(ast.fix_missing_locations(ast.Module(body=[owner], type_ignores=[])),
                 'actual_frozen_native_snapshot', 'exec'), namespace)
    native = namespace['Native']

    class TiledBoundary(native):
        # Explicit boundary: only dispatch/cleanup modeled; original tile math
        # is inherited in production, not executed or claimed by these tests.
        def clear_tiles(self):
            for ob in self.clones.values():
                mesh = ob.data
                api.data.objects.remove(ob, do_unlink=True)
                api.data.meshes.remove(mesh)
            self.clones = {}; self.tiles = {}; self.tile_geometry = {}

        def snapshot(self, frame):
            self.clear_tiles()
            super().snapshot(frame)
            self.tiled_tail_calls += 1

    namespace['native'] = native
    namespace['efficient'] = types.SimpleNamespace(LowMemoryCapture=TiledBoundary)
    parsed = ast.parse((HERE / 'snapshot.py').read_text(encoding='utf-8'))
    selected = [node for node in parsed.body if isinstance(node, (ast.FunctionDef, ast.ClassDef))]
    exec(compile(ast.Module(body=selected, type_ignores=[]), str(HERE / 'snapshot.py'), 'exec'), namespace)
    return TiledBoundary, namespace['LowMemoryCapture'], namespace['StagedNativeCapture']


def actor(api, cls, count=4):
    actor = cls.__new__(cls)
    actor.sources = {}
    for i in range(count):
        mesh = Mesh([[0, 0, 0], [1, 0, .5], [1, 1, 0], [0, 1, .25]], [[0, 1, 2], [2, 3, 0]])
        api.data.meshes.values.append(mesh)
        matrix = np.array([[0, -2, 0, i + .1], [1, 0, 0, -.25], [0, 0, .9, 2.3], [0, 0, 0, 1]])
        ob = Object(api, 'source_' + str(i), mesh, matrix)
        api.data.objects.values.append(ob)
        actor.sources[ob.name] = ob
    actor.clones = {}; actor.tiles = {}; actor.tile_geometry = {}
    actor.matrices = {}; actor.points = {}; actor.triangles = {}
    actor.maximum = 0.
    actor.phase = actor.face = None
    actor.tiled_tail_calls = 0
    actor.session = types.SimpleNamespace(update=lambda frame: setattr(api, 'dirty', True))
    actor.cases = {'test': {'advance': lambda frame: api.events.append(('advance', frame))}}
    actor.coordinates = {123: (types.SimpleNamespace(matrix_world=np.eye(4) * 2), object())}
    actor.s = types.SimpleNamespace(collection=types.SimpleNamespace(objects=types.SimpleNamespace(link=api.link)),
                                    view_layers=[api.context.view_layer])
    return actor


class SnapshotTests(unittest.TestCase):
    def test_post_link_refresh_matches_frozen_post_dg_publication(self):
        old_api,new_api=Api(),Api()
        old_cls,_,_=classes(old_api);_,new_cls,_=classes(new_api)
        old,new=actor(old_api,old_cls),actor(new_api,new_cls)
        observations=[]
        for label,api in (('old',old_api),('new',new_api)):
            refreshed=set()
            def refresh(current,*,label=label,refreshed=refreshed):
                clones=[ob for ob in current.data.objects.values if ob.name=='CAT_Posed_Snapshot']
                pending=[ob for ob in clones if id(ob)not in refreshed]
                if pending:observations.append((label,len(clones)))
                for ob in pending:
                    # Explicit fake DG boundary: setter/getter initially keeps
                    # the supplied matrix; refresh publishes a tiny recomposition.
                    ob._matrix[0,3]+=2e-7;refreshed.add(id(ob))
            api.on_update=refresh
        old.snapshot(0);new.snapshot(0)
        self.assertEqual([n for label,n in observations if label=='old'],[1,2,3,4])
        self.assertEqual([n for label,n in observations if label=='new'],[4])
        for name in old.sources:
            for field in ('points','triangles','matrices'):
                np.testing.assert_array_equal(getattr(old,field)[name],getattr(new,field)[name])
            np.testing.assert_array_equal(new.matrices[name],new.clones[name].matrix_world)
        self.assertEqual(new_api.queries,1)
        self.assertEqual(new_api.flushes,2)
        last_source_read=max(i for i,event in enumerate(new_api.events)if event[0]=='read')
        first_link=min(i for i,event in enumerate(new_api.events)if event[0]=='link')
        self.assertLess(last_source_read,first_link)

    def test_owned_post_link_update_failure_rolls_back_before_publication(self):
        api=Api();_,cls,_=classes(api);ob=actor(api,cls)
        before_meshes,before_objects=tuple(api.data.meshes.values),tuple(api.data.objects.values)
        owned=ob.s.view_layers[0];original_link=ob.s.collection.objects.link
        def link(clone):
            original_link(clone)
            # The common prefix update has already finished. Only the owned
            # post-link update fails, after all allocations must be owned.
            owned.update=lambda:(_ for _ in ()).throw(RuntimeError('owned post-link update failed'))
        ob.s.collection.objects.link=link
        with self.assertRaisesRegex(RuntimeError,'owned post-link update failed'):ob.snapshot(0)
        self.assertEqual(tuple(api.data.meshes.values),before_meshes)
        self.assertEqual(tuple(api.data.objects.values),before_objects)
        self.assertEqual((ob.clones,ob.points,ob.matrices,ob.triangles),({},{},{},{}))
        self.assertEqual((ob.phase,ob.face,ob.maximum),(None,None,0.))

    def test_default_instance_hook_calls_original_helper_at_all_three_sites(self):
        api=Api();_,cls,_=classes(api);ob=actor(api,cls)
        namespace=cls.world_geometry.__globals__;original=namespace['_world_geometry'];calls=[]
        def observed(mesh,matrix):calls.append(mesh);return original(mesh,matrix)
        with patch.dict(namespace,{'_world_geometry':observed}):ob.snapshot(96)
        self.assertEqual(len(calls),3*len(ob.sources))
        self.assertIs(namespace['_world_geometry'],original)

    def test_explicit_native_float_mixin_keeps_snapshot_fields_and_global_helper_exact(self):
        default_api,candidate_api=Api(),Api()
        _,default_cls,_=classes(default_api);_,base_cls,_=classes(candidate_api)
        class Candidate(native_float.NativeFloatGeometrySnapshot,base_cls):pass
        default,candidate=actor(default_api,default_cls),actor(candidate_api,Candidate)
        namespace=base_cls.world_geometry.__globals__;original=namespace['_world_geometry']
        def refuse(*args):raise AssertionError('Candidate bypassed explicit instance hook')
        default.snapshot(96)
        with patch.dict(namespace,{'_world_geometry':refuse}):candidate.snapshot(96)
        self.assertIs(namespace['_world_geometry'],original)
        self.assertIs(candidate.world_geometry,native_float.world_geometry)
        for name in default.sources:
            for field in ('points','triangles','matrices'):
                self.assertEqual(np.array(getattr(default,field)[name]).tobytes(),
                                 np.array(getattr(candidate,field)[name]).tobytes())
            np.testing.assert_array_equal(default.clones[name].data.uv,candidate.clones[name].data.uv)
            np.testing.assert_array_equal(default.clones[name].data.material_indices,candidate.clones[name].data.material_indices)
        self.assertEqual((candidate_api.queries,candidate_api.flushes),(1,2))

    def test_native_float_optin_keeps_total_error_refusal_and_owned_rollback(self):
        for mutation in ('copy','RNA'):
            api=Api();_,base_cls,_=classes(api)
            class Candidate(native_float.NativeFloatGeometrySnapshot,base_cls):pass
            ob=actor(api,Candidate)
            protected_meshes,protected_objects=tuple(api.data.meshes.values),tuple(api.data.objects.values)
            if mutation=='copy':api.copy_mutation=lambda mesh:mesh.vertices.values.__setitem__((0,0),.01)
            else:api.matrix_mutation=lambda matrix:matrix.__setitem__((0,3),matrix[0,3]+1e-4)
            with self.subTest(mutation=mutation),self.assertRaisesRegex(RuntimeError,'mismatch'):ob.snapshot(96)
            self.assertEqual(tuple(api.data.meshes.values),protected_meshes)
            self.assertEqual(tuple(api.data.objects.values),protected_objects)
            self.assertEqual((ob.clones,ob.points,ob.phase),({},{},None))

    def test_original_clone_rna_readback_is_published_and_guarded(self):
        old_api, new_api = Api(), Api()
        old_cls, _, _ = classes(old_api)
        _, new_cls, _ = classes(new_api)
        old, new = actor(old_api, old_cls), actor(new_api, new_cls)
        # This models a small native object-matrix roundtrip difference, rather
        # than claiming a fake NumPy setter reproduces Blender's Euler math.
        for api in (old_api, new_api):
            api.matrix_mutation = lambda matrix: matrix.__setitem__((0, 3), matrix[0, 3] + 2e-7)
        old.snapshot(96); new.snapshot(96)
        for name in old.sources:
            np.testing.assert_array_equal(new.matrices[name], old.matrices[name])
            np.testing.assert_array_equal(new.points[name], old.points[name])
            np.testing.assert_array_equal(new.matrices[name], new.clones[name].matrix_world)
        self.assertEqual(new.maximum, old.maximum)
        self.assertGreater(new.maximum, 0.)
        self.assertLess(new.maximum, 4e-6)
        self.assertEqual(new_api.queries, 1)
        self.assertEqual(new_api.flushes, 2)

    def test_excessive_clone_rna_error_refuses_and_releases_owned_ids(self):
        api = Api(); _, cls, _ = classes(api); ob = actor(api, cls)
        protected_meshes, protected_objects = tuple(api.data.meshes.values), tuple(api.data.objects.values)
        api.matrix_mutation = lambda matrix: matrix.__setitem__((0, 3), matrix[0, 3] + 1e-4)
        with self.assertRaisesRegex(RuntimeError, 'mismatch'):
            ob.snapshot(96)
        self.assertEqual(tuple(api.data.meshes.values), protected_meshes)
        self.assertEqual(tuple(api.data.objects.values), protected_objects)
        self.assertEqual((ob.clones, ob.points, ob.matrices), ({}, {}, {}))
        self.assertEqual((ob.maximum, ob.phase), (0., None))

    def test_copy_and_rna_errors_cannot_individually_hide_excess_total_error(self):
        api = Api(); _, cls, _ = classes(api); ob = actor(api, cls, count=1)
        # Neither individual error crosses4e-6; their sum does. The final
        # guard must compare real clone RNA geometry to the original source.
        api.copy_mutation = lambda mesh: mesh.vertices.values.__setitem__((0, 1), -1.5e-6)
        api.matrix_mutation = lambda matrix: matrix.__setitem__((0, 3), matrix[0, 3] + 3e-6)
        protected_meshes, protected_objects = tuple(api.data.meshes.values), tuple(api.data.objects.values)
        with self.assertRaisesRegex(RuntimeError, 'mismatch'):
            ob.snapshot(96)
        self.assertEqual(tuple(api.data.meshes.values), protected_meshes)
        self.assertEqual(tuple(api.data.objects.values), protected_objects)

    def test_actual_old_method_flushes_per_clone_new_stages_before_links(self):
        old_api, new_api = Api(), Api()
        old_cls, _, _ = classes(old_api)
        _, new_cls, inserted = classes(new_api)
        old, new = actor(old_api, old_cls), actor(new_api, new_cls)
        old.snapshot(97); new.snapshot(97)
        self.assertEqual(old_api.queries, 9)
        self.assertEqual(new_api.queries, 1)
        self.assertEqual(old_api.flushes, 5)
        self.assertEqual(new_api.flushes, 2)
        self.assertLess(new_cls.__mro__.index(new_cls.__bases__[0]), new_cls.__mro__.index(inserted))
        last_read = max(i for i, event in enumerate(new_api.events) if event[0] == 'read')
        first_link = min(i for i, event in enumerate(new_api.events) if event[0] == 'link')
        self.assertLess(last_read, first_link)
        self.assertEqual(new.tiled_tail_calls, 1)
        for name in old.sources:
            np.testing.assert_array_equal(old.points[name], new.points[name])
            np.testing.assert_array_equal(old.triangles[name], new.triangles[name])
            np.testing.assert_array_equal(old.matrices[name], new.matrices[name])
        self.assertEqual((new.phase, new.face, new.maximum), (97, None, 0.))

    def test_copied_uvs_slots_and_coordinates_are_untouched(self):
        api = Api(); _, cls, _ = classes(api); ob = actor(api, cls)
        ob.snapshot(98)
        for name, source in ob.sources.items():
            clone = ob.clones[name]
            self.assertIsNot(clone.data, source.data)
            self.assertEqual(clone.data.materials, source.data.materials)
            np.testing.assert_array_equal(clone.data.material_indices, source.data.material_indices)
            np.testing.assert_array_equal(clone.data.uv, source.data.uv)
            self.assertEqual(source.evaluation_cleared, 1)
        np.testing.assert_array_equal(ob.coordinate_matrices[123], np.eye(4) * 2)

    def test_next_phase_releases_only_previous_derived_ids(self):
        api = Api(); _, cls, _ = classes(api); ob = actor(api, cls)
        protected = tuple(api.data.meshes.values)
        ob.snapshot(98); first = tuple(v.data for v in ob.clones.values())
        ob.snapshot(99)
        self.assertTrue(all(v in api.data.meshes.values for v in protected))
        self.assertTrue(all(v not in api.data.meshes.values for v in first))
        self.assertEqual(len(api.data.meshes.values), 8)
        self.assertEqual(ob.tiled_tail_calls, 2)

    def test_changed_geometry_and_topology_refuse_and_release_staging(self):
        mutations = [lambda mesh: mesh.vertices.values.__setitem__((0, 0), .01),
                     lambda mesh: mesh.loop_triangles.values.__setitem__((0, 0), 3)]
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                api = Api(); _, cls, _ = classes(api); ob = actor(api, cls)
                protected = tuple(api.data.meshes.values); api.copy_mutation = mutation
                with self.assertRaisesRegex(RuntimeError, 'mismatch'):
                    ob.snapshot(98)
                self.assertEqual(tuple(api.data.meshes.values), protected)
                self.assertEqual(ob.clones, {})
                self.assertEqual(ob.phase, None)

    def test_link_failure_rolls_back_all_owned_objects_and_unlinked_meshes(self):
        api = Api(); _, cls, _ = classes(api); ob = actor(api, cls)
        protected_meshes, protected_objects = tuple(api.data.meshes.values), tuple(api.data.objects.values)
        api.link_fail_at = 2
        with self.assertRaisesRegex(RuntimeError, 'injected link failure'):
            ob.snapshot(98)
        self.assertEqual(tuple(api.data.meshes.values), protected_meshes)
        self.assertEqual(tuple(api.data.objects.values), protected_objects)
        self.assertEqual((ob.clones, ob.points, ob.triangles), ({}, {}, {}))

    def test_source_alias_refuses_without_removing_original(self):
        api = Api(); _, cls, _ = classes(api); ob = actor(api, cls)
        protected = tuple(api.data.meshes.values); api.return_protected = True
        with self.assertRaisesRegex(RuntimeError, 'new, unused'):
            ob.snapshot(98)
        self.assertEqual(tuple(api.data.meshes.values), protected)

    def test_empty_source_mesh_keeps_original_empty_geometry_behavior(self):
        api = Api(); _, cls, _ = classes(api); ob = actor(api, cls, count=0)
        ob.snapshot(98)
        self.assertEqual((ob.maximum, ob.phase, ob.clones), (0., 98, {}))


if __name__ == '__main__':
    unittest.main()
