"""Finite geometry/strict-gate/owned-frame control flow; no Blender simulation claim."""
import ast
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import join_frame_probe as subject


def complete_cases():
    result={}
    for shape in subject.SHAPES:
        for normal in ('auto','custom'):
            for mode in subject.MODES:
                result[shape+'/'+normal+'/'+mode]=dict(lifecycle_ok=True,proof=dict(passed=True,
                    maximum_abs_error=dict(position=0.,normal=0.),local_position_bits_exact=True,
                    packed_custom_normal_bits_exact=True,local_decoded_normal_bits_exact=True))
    return result


class Mesh:
    def copy(self):return Mesh()


class Obj:
    def __init__(self,matrix):self.matrix_world=np.array(matrix);self.data=Mesh()
    def copy(self):return Obj(self.matrix_world)


class Tests(unittest.TestCase):
    def test_cold_runpy_entry_from_repository_cwd_finds_only_its_local_helper(self):
        code=r'''
import json,runpy,sys
from pathlib import Path
script=Path(sys.argv[1]).resolve();root=Path(sys.argv[2]).resolve()
assert Path.cwd()==root
sys.path=[entry for entry in sys.path if Path(entry or '.').resolve() not in (root,script.parent)]
assert 'join_probe' not in sys.modules and 'join_frame_probe' not in sys.modules
assert all(Path(entry or '.').resolve()!=script.parent for entry in sys.path)
namespace=runpy.run_path(str(script),run_name='cold_join_frame_entry')
assert Path(namespace['base'].__file__).resolve()==script.parent/'join_probe.py'
assert 'bpy' not in sys.modules
print(json.dumps(dict(cold=True,helper_local=True,native_imported=False)))
'''
        env=dict(os.environ);env.pop('PYTHONPATH',None);env.pop('PYTHONHOME',None)
        root=HERE.parents[1]
        result=subprocess.run([sys.executable,'-I','-c',code,str(HERE/'join_frame_probe.py'),str(root)],
            cwd=root,env=env,capture_output=True,text=True,timeout=15)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout),dict(cold=True,helper_local=True,native_imported=False))

    def test_finite_fixture_preserves_real_nonidentity_frame_and_thin_triangle(self):
        self.assertEqual(subject.points('skinny'),[(0.,0.,0.),(.01,.005,.003),(.011,.00551,.0033)])
        np.testing.assert_allclose(np.array(subject.points('offset_skinny'))-subject.points('skinny'),
                                   np.tile([.71,-.19,.28],(3,1)),atol=1e-16)
        matrix=np.array(subject.GRIP);self.assertEqual(matrix.shape,(4,4))
        self.assertGreater(np.linalg.det(matrix[:3,:3]),0)
        self.assertFalse(np.array_equal(matrix,np.eye(4)))
        singular=np.linalg.svd(matrix[:3,:3],compute_uv=False)
        np.testing.assert_allclose(singular,singular[0],rtol=1e-6)
        with self.assertRaises(ValueError):subject.points('unknown')

    def test_summary_requires_causal_negative_and_never_claims_all_native_normals_preserved(self):
        cases=complete_cases()
        self.assertFalse(subject.summary(cases,True)['candidate_ready_for_actor_trial'])
        direct=cases['skinny/custom/native_frame']['proof']
        direct.update(passed=False,maximum_abs_error=dict(position=1.86e-9,normal=3.93030217258894e-5),
                      local_position_bits_exact=False)
        result=subject.summary(cases,True)
        self.assertTrue(result['candidate_ready_for_actor_trial'])
        self.assertEqual(result['causal_reproductions'],['skinny/custom'])
        self.assertFalse(result['native_frame_all_normals_preserved'])
        self.assertEqual(result['normal_atol'],2e-5)
        self.assertFalse(subject.summary(cases,False)['candidate_ready_for_actor_trial'])
        for key in ('passed','local_position_bits_exact','packed_custom_normal_bits_exact','local_decoded_normal_bits_exact'):
            changed=copy.deepcopy(cases);changed['skinny/custom/common_identity_then_restore']['proof'][key]=False
            self.assertFalse(subject.summary(changed,True)['candidate_ready_for_actor_trial'],key)
        cases.pop('coarse/auto/native_frame')
        self.assertFalse(subject.summary(cases,True)['candidate_ready_for_actor_trial'])

    def test_strict_actual_comparator_keeps_packed_code_and_normal_failures_separate(self):
        geometry=dict(corners={str(i):dict(position=[float(i),0.,0.],normal=[0.,0.,1.],packed_custom_normal=[42,-12])
                               for i in range(3)},triangles=[['0','1','2']])
        raw={str(i):dict(local_co_f32_hex='0'*24,local_normal_f32_hex='0'*24,packed=[42,-12]) for i in range(3)}
        before=dict(geometry=geometry,raw=raw);after=copy.deepcopy(before)
        after['geometry']['corners']['0']['normal'][0]=3.93030217258894e-5
        proof=subject.compare(before,after)
        self.assertFalse(proof['passed']);self.assertTrue(proof['packed_custom_normal_bits_exact'])
        self.assertEqual(proof['normal_atol'],2e-5)
        after=copy.deepcopy(before);after['raw']['0']['packed']=[43,-12]
        after['geometry']['corners']['0']['packed_custom_normal']=[43,-12]
        proof=subject.compare(before,after)
        self.assertFalse(proof['passed']);self.assertFalse(proof['packed_custom_normal_bits_exact'])
        self.assertEqual(proof['maximum_abs_error']['normal'],0.)

    def test_common_frame_is_owned_only_exact_and_restored_while_failures_close(self):
        for fail in (None,'operator','different_matrix'):
            events=[];sources=[Obj(subject.GRIP),Obj(subject.GRIP)]
            if fail=='different_matrix':sources[1].matrix_world[0,3]+=.01
            original=[obj.matrix_world.copy() for obj in sources];copies=[]
            class Owner:
                def __init__(self,*args,**kwargs):pass
                def add(self,kind,value):
                    if kind=='objects':copies.append(value)
                    return value
                def close(self):events.append('close');return dict(complete=True)
            class Join:
                def poll(self):return True
                def __call__(self,*args):
                    events.append('join')
                    for obj in copies:np.testing.assert_array_equal(obj.matrix_world,np.eye(4))
                    if fail=='operator':raise RuntimeError('injected operator')
                    return {'FINISHED'}
            class Override:
                def __enter__(self):pass
                def __exit__(self,*args):pass
            context=NS(view_layer=NS(update=lambda:events.append('update')),temp_override=lambda **kw:Override())
            bpy=NS(context=context,ops=NS(object=NS(join=Join())))
            collection=NS(as_pointer=lambda:123,objects=NS(link=lambda obj:None))
            numeric=dict(geometry={},raw={});before=dict(native='protected',readback=numeric)
            with patch.dict(sys.modules,{'mathutils':NS(Matrix=NS(Identity=lambda n:np.eye(n)))}),\
                 patch.object(subject.base,'OwnedIDs',Owner),patch.object(subject,'source_state',return_value=before),\
                 patch.object(subject,'readback',return_value=numeric),patch.object(subject.base,'join_rejections',return_value=[]),\
                 patch.object(subject,'compare',return_value={'passed':True}):
                result=subject.run_case(bpy,sources,collection,before,'common_identity_then_restore')
            self.assertIn('close',events)
            for obj,matrix in zip(sources,original):np.testing.assert_array_equal(obj.matrix_world,matrix)
            self.assertEqual(result['lifecycle_ok'],fail is None)
            if fail is None:np.testing.assert_array_equal(copies[0].matrix_world,original[0])
            if fail=='different_matrix':self.assertNotIn('join',events)

    def test_start_gate_precedes_native_import_and_reuses_strict_two_gib_limit(self):
        tree=ast.parse((HERE/'join_frame_probe.py').read_bytes())
        main=next(node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name=='main')
        budget=next(node.lineno for node in ast.walk(main) if isinstance(node,ast.Call)
            and isinstance(node.func,ast.Attribute) and node.func.attr=='validate_budget')
        native=next(node.lineno for node in ast.walk(main) if isinstance(node,ast.Import)
            and any(alias.name=='bpy' for alias in node.names))
        self.assertLess(budget,native)
        for value in (True,0,-1,2*2**30+1):
            with self.assertRaises(RuntimeError):subject.base.validate_budget(value)


if __name__=='__main__':unittest.main(verbosity=2)
