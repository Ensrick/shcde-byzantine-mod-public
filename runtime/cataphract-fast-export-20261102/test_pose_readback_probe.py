"""Controlled ownership/wrapper tests; native persistent-DG behavior unproved."""
import importlib.util
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import pose_readback_probe as subject


def fixture():
    events=[];meshes={};counter=[10]
    class Mesh:
        def __init__(self):
            counter[0]+=1;self.p=counter[0];self.users=0;self.use_fake_user=False;self.library=None
            self.vertices=[NS(co=(0,0,0)) for _ in range(4)];self.polygons=[object()];self.uv_layers=[object()]
            self.materials=[None];meshes[self.p]=self;self.live=True
        def as_pointer(self):
            if not self.live:raise RuntimeError("Removed RNA accessed")
            return self.p
        def copy(self):events.append("copy");return Mesh()
        def update(self):events.append("update")
    class Object:
        type="MESH";material_slots=[NS(link="DATA")]
        def __init__(self,mesh):self._data=mesh;mesh.users=1
        def as_pointer(self):return 99
        @property
        def data(self):return self._data
        @data.setter
        def data(self,value):events.append("assign");self._data.users-=1;value.users+=1;self._data=value
    owner=object.__new__(subject.ReplacedPoseFixture)
    primary=NS(inputs={"Base Color":NS(default_value=(.8,.12,.04,1))})
    owner.material=NS(as_pointer=lambda:51,node_tree=NS(nodes=NS(get=lambda name:primary)))
    owner.material_b=NS(as_pointer=lambda:52)
    old=Mesh();ob=Object(old);owner.pose_object=ob
    owner.camera=NS();owner.lights=[NS(data=NS(energy=100))]
    owner.owned={"meshes":[old]};owner.before={"meshes":{}};owner.result={"pose_transitions":[]}
    owner.manager=NS(stats=lambda:dict(closed=False,live_outer_session_handles=[7001]))
    def remove(mesh,*,do_unlink):
        assert do_unlink is False and mesh.users==0;events.append("remove");del meshes[mesh.p];mesh.live=False
    owner.bpy=NS(data=NS(meshes=NS(remove=remove),user_map=lambda **kwargs:{m:{ob} for m in kwargs['subset'] if m.users}))
    return owner,old,events,meshes


class PoseTests(unittest.TestCase):
    def test_mesh_ids_material_bindings_and_visible_shape_change_then_A_returns(self):
        owner,old,events,meshes=fixture();shapes=[];bindings=[]
        for state in ("A","B","A"):
            owner.apply(state);shapes.append([v.co for v in owner.pose_object.data.vertices]);bindings.append(owner.pose_object.data.materials[0])
        self.assertEqual(shapes[0],shapes[2]);self.assertNotEqual(shapes[0],shapes[1])
        self.assertIs(bindings[0],owner.material);self.assertIs(bindings[2],owner.material);self.assertIs(bindings[1],owner.material_b)
        self.assertEqual(events.count("copy"),3);self.assertEqual(events.count("remove"),3)
        self.assertEqual(events.count("assign"),3);self.assertEqual(len(meshes),1)
        self.assertEqual(owner.owned["meshes"],[owner.pose_object.data]);self.assertFalse(old.live)
        self.assertEqual([x['state'] for x in owner.result['pose_transitions']],["A","B","A"])

    def test_foreign_mesh_owner_refuses_before_copy_assignment_or_delete(self):
        owner,old,events,meshes=fixture()
        # Use a hashable foreign owner just as native ID proxies are hashable.
        class Foreign:
            def as_pointer(self):return 88
        owner.bpy.data.user_map=lambda **kwargs:{old:{owner.pose_object,Foreign()}}
        with self.assertRaisesRegex(RuntimeError,"foreign owners"):owner.apply("B")
        self.assertEqual(events,[]);self.assertTrue(old.live);self.assertIs(owner.pose_object.data,old)

    def test_nonunique_fake_or_linked_mesh_refuses_without_allocating(self):
        for fault in ("users","fake","library"):
            owner,old,events,meshes=fixture()
            if fault=="users":old.users=2
            elif fault=="fake":old.use_fake_user=True
            else:old.library=object()
            with self.subTest(fault=fault),self.assertRaisesRegex(RuntimeError,"uniquely owned"):owner.apply("A")
            self.assertEqual(events,[]);self.assertTrue(old.live)

    def test_stock_reference_shape_changes_do_not_replace_mesh_before_manager_scope(self):
        owner,old,events,meshes=fixture();owner.manager=None
        owner.apply("B")
        self.assertEqual(events,["update"]);self.assertIs(owner.pose_object.data,old)
        self.assertEqual(owner.result['pose_transitions'],[])

    def test_wrapper_and_default_factory_seam_delegate_without_cloning_loops(self):
        calls=[]
        with patch.object(subject,"shared_main",side_effect=lambda **kw:calls.append(kw)):
            subject.main()
        self.assertEqual(len(calls),1);self.assertIs(calls[0]['fixture_factory'],subject.ReplacedPoseFixture)
        self.assertEqual(calls[0]['extra_sources'],(HERE/'pose_readback_probe.py',))

    def test_cold_import_needs_no_bpy_or_numpy(self):
        code="import runpy,sys;runpy.run_path(sys.argv[1],run_name='cold');assert 'bpy' not in sys.modules and 'numpy' not in sys.modules"
        p=subprocess.run([sys.executable,'-I','-c',code,str(HERE/'pose_readback_probe.py')],cwd=HERE.parents[1],capture_output=True,text=True,timeout=15)
        self.assertEqual(p.returncode,0,p.stderr)


if __name__=="__main__":unittest.main()
