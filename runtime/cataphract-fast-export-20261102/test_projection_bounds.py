"""Compare the actual old/new rectangle method, with only camera/RNA boundaries fake."""
import ast
import math
from pathlib import Path
import subprocess
from types import SimpleNamespace
import unittest
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BASE='32036dbb9d228ad31928bbf5f8f7a95f5f5b204f'

class Matrix:
    @staticmethod
    def Rotation(angle,size,axis):
        c,s=math.cos(angle),math.sin(angle)
        return np.array(((c,-s,0,0),(s,c,0,0),(0,0,1,0),(0,0,0,1)),np.float32)

def method(source):
    tree=ast.parse(source)
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='_Pool')
    function=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='_boxes')
    module=ast.fix_missing_locations(ast.Module(body=[function],type_ignores=[]))
    namespace=dict(np=np,math=math,Matrix=Matrix)
    exec(compile(module,'actual_projection_method','exec'),namespace)
    return namespace['_boxes']

def fixture():
    calls=[]
    camera=SimpleNamespace(W=768,H=768)
    def project(points):
        calls.append(len(points))
        return points[:,:2]*100+np.array((384.,384.))
    camera.to_px=project
    cases={
        'paint_a':dict(objects=('body','cap','hidden'),groups=dict(body='core',cap='core',hidden='horse'),role='core'),
        'paint_b':dict(objects=('hidden','cap','body'),groups=dict(body='core',cap='core',hidden='horse'),role='core'),
        'other_role':dict(objects=('body','cap','hidden'),groups=dict(body='core',cap='core',hidden='horse'),role='horse'),
        'different_source':dict(objects=('same_points',),groups=dict(same_points='core'),role='core')}
    entries={key+'_'+str(face):(key,face) for key in cases for face in range(8)}
    points=dict(body=np.array(((-.7,-.3,0),(.4,.2,1.5)),np.float64),cap=np.array(((.1,-.4,2),(.4,.3,2)),np.float64),hidden=np.array(((-.1,-.7,0),(.5,.4,.2)),np.float64))
    points['same_points']=points['body'].copy()
    return SimpleNamespace(cam=camera,base_cases=cases,entry_views=entries,points=points),calls

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        old=subprocess.check_output(['git','-C',str(ROOT),'show',BASE+':runtime/cataphract-fast-export-20261102/hybrid_batch.py'])
        cls.old=staticmethod(method(old));cls.new=staticmethod(method((HERE/'hybrid_batch.py').read_bytes()))

    def test_all_eight_facings_and_roles_keep_old_integer_rectangles(self):
        left,old_calls=fixture();right,new_calls=fixture()
        self.assertEqual(self.old(left,tuple(left.entry_views)),self.new(right,tuple(right.entry_views)))
        self.assertEqual(len(old_calls),48)
        self.assertEqual(len(new_calls),32)  # Only the identical body+cap set aliases.

    def test_alias_rectangles_are_computed_once_within_call(self):
        cap,calls=fixture();entries=('paint_a_0','paint_b_0')
        self.assertEqual(self.new(cap,entries),self.old(cap,entries))
        calls.clear();self.new(cap,entries)
        self.assertEqual(len(calls),2)

    def test_next_call_observes_geometry_and_camera_changes(self):
        cap,_=fixture();entries=('paint_a_0','paint_b_0')
        first=self.new(cap,entries)
        cap.points['body']+=np.array((.3,.1,0))
        changed=self.new(cap,entries)
        self.assertNotEqual(first,changed)
        self.assertEqual(changed,self.old(cap,entries))
        cap.cam.to_px=lambda p:p[:,:2]*80+np.array((300.,300.))
        self.assertEqual(self.new(cap,entries),self.old(cap,entries))

    def test_canvas_rejection_remains_the_actual_old_error(self):
        for operation in (self.old,self.new):
            cap,_=fixture();cap.points['body'][:]=(-10,-10,0)
            with self.assertRaises(RuntimeError) as error:operation(cap,('paint_a_3','paint_b_3'))
            self.assertEqual(error.exception.args[0][0],'paint_a_3')

if __name__=='__main__':unittest.main()
