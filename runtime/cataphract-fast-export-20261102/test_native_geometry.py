"""Exact old helper comparison on typed fake RNA; no Blender qualification."""
import ast
import hashlib
import importlib.util
from pathlib import Path
from types import SimpleNamespace as NS
import unittest

import numpy as np

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('native_geometry_subject',HERE/'native_geometry.py')
subject=importlib.util.module_from_spec(spec);spec.loader.exec_module(subject)
path=HERE/'snapshot.py'
raw=path.read_bytes()
tree=ast.parse(raw)
old=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='_world_geometry')
scope={'np':np};exec(compile(ast.Module(body=[old],type_ignores=[]),str(path),'exec'),scope)
original=scope['_world_geometry']


class Values:
    def __init__(self,values,field,events):self.values,self.field,self.events=values,field,events
    def __len__(self):return len(self.values)
    def foreach_get(self,field,target):
        if field!=self.field:raise AssertionError('Unexpected RNA field')
        self.events.append((field,target.dtype.str,target.shape))
        target[:]=self.values.ravel()


def mesh(points,triangles):
    events=[]
    return NS(vertices=Values(np.array(points,dtype=np.float32).reshape(-1,3),'co',events),
        loop_triangles=Values(np.array(triangles,dtype=np.int32).reshape(-1,3),'vertices',events),
        calc_loop_triangles=lambda:events.append(('tessellate',)),events=events)


class Tests(unittest.TestCase):
    def assert_same(self,points,triangles,matrix):
        control,candidate=mesh(points,triangles),mesh(points,triangles)
        expected=original(control,matrix);actual=subject.world_geometry(candidate,matrix)
        for a,b in zip(actual,expected):
            self.assertEqual(a.shape,b.shape);self.assertEqual(a.dtype,b.dtype)
            self.assertEqual(a.tobytes(),b.tobytes())
        self.assertEqual(actual[0].dtype,np.float64)
        self.assertEqual(actual[1].dtype,np.int32)
        self.assertEqual(candidate.events[0][1],np.dtype(np.float32).str)
        self.assertEqual(control.events[0][1],np.dtype(np.float64).str)
        self.assertEqual(candidate.events[1],('tessellate',))
        self.assertEqual(candidate.events[2][1],np.dtype(np.int32).str)
        return actual

    def test_native_float_coordinates_are_promoted_before_original_affine_math(self):
        points=[[.1,-.2,.3],[1.25,2.75,-3.125],[-.0,0.,.000001]]
        matrix=np.array([[.321,-1.75,.13,123.25],[.64,.125,-.625,-.32],[-.86,.94,1.5625,.001],[0.,0.,0.,1.]])
        self.assert_same(points,[[0,1,2]],matrix)

    def test_seeded_full_size_float32_geometry_is_bit_exact(self):
        rng=np.random.default_rng(4821)
        points=rng.normal(size=(36670,3)).astype(np.float32)
        triangles=rng.integers(0,len(points),size=(72728,3),dtype=np.int32)
        matrix=np.eye(4);matrix[:3,:3]=rng.normal(size=(3,3));matrix[:3,3]=rng.normal(size=3)
        self.assert_same(points,triangles,matrix)

    def test_tiny_large_negative_zero_and_empty_geometry_keep_old_behavior(self):
        for points,triangles in (([],[]),([[-0.,0.,-0.]],[]),
                ([[np.nextafter(np.float32(0),np.float32(1)),1e20,-1e20]],[])):
            with self.subTest(points=points):self.assert_same(points,triangles,np.eye(4))

    def test_tessellated_topology_indices_and_source_arrays_are_preserved(self):
        points=np.array([[0.,0.,0.],[1.,0.,0.],[1.,1.,0.],[0.,1.,0.]],np.float32)
        triangles=np.array([[2,0,1],[3,0,2]],np.int32)
        before=points.tobytes(),triangles.tobytes()
        self.assert_same(points,triangles,np.eye(4))
        self.assertEqual((points.tobytes(),triangles.tobytes()),before)

    def test_mixin_is_inert_until_explicit_instance_hook_and_composition(self):
        calls=[]
        class Default:
            def world_geometry(self,m,matrix):calls.append('original');return original(m,matrix)
            def snapshot_read(self,m,matrix):return self.world_geometry(m,matrix)
        class Candidate(subject.NativeFloatGeometrySnapshot,Default):pass
        m=mesh([[0.,0.,0.]],[])
        Default().snapshot_read(m,np.eye(4));self.assertEqual(calls,['original'])
        Candidate().snapshot_read(m,np.eye(4));self.assertEqual(calls,['original'])
        self.assertNotIn('__init__',subject.NativeFloatGeometrySnapshot.__dict__)

    def test_original_source_file_stayed_unchanged_during_controls(self):
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),hashlib.sha256(raw).hexdigest())


if __name__=='__main__':unittest.main()
