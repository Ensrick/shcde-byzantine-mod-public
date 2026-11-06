"""Pure injected boundaries; no bpy, actor inputs, native arrays or renders."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest
import weakref
from unittest.mock import patch

ROOT = next(path for path in Path(__file__).resolve().parents if (path / ".git").exists())
sys.path.insert(0, str(ROOT / "runtime/cataphract-fast-export-20261102"))
import numpy as np
import catalogue_repeat_probe as repeat
_spec=importlib.util.spec_from_file_location("_actor_film_witness_under_test",Path(__file__).with_name("actor_film_witness.py"))
_subject=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(_subject)
coordinate_receipt,film_witness=_subject.coordinate_receipt,_subject.film_witness


class Layers(list):
    active_index = 0


def fixture():
    def item(pointer, **values): return NS(as_pointer=lambda: pointer, session_uid=pointer+100, **values)
    matrix = lambda: np.eye(4, dtype=np.float64)
    uv = NS(name="UVMap", active_render=True, active_clone=False, data=[None]*2)
    attr = NS(name="CAT_Native_Coord_Test", domain="POINT", data_type="FLOAT_VECTOR", data=[None]*2)
    mesh = item(1, vertices=[None]*2, edges=[], loops=[None]*2, polygons=[],
        uv_layers=Layers([uv]), attributes=[attr], normals_domain="POINT", has_custom_normals=False)
    image_events = []
    class Image:
        name = "Original_Hoplite_Chi_Rho"
        session_uid = 105
        as_pointer = lambda self: 5
        @property
        def has_data(self): image_events.append("has_data"); return False
        @property
        def colorspace_settings(self): image_events.append("colorspace"); return NS(name="sRGB")
        alpha_mode, use_half_precision = "STRAIGHT", False
        @property
        def size(self): raise AssertionError("Image size getter forbidden")
        @property
        def channels(self): raise AssertionError("Image channels getter forbidden")
        @property
        def pixels(self): raise AssertionError("Image pixel getter forbidden")
    image = Image()
    node = NS(name="Image", type="TEX_IMAGE", image=image)
    tree = item(4, nodes=[node])
    material = item(3, node_tree=tree)
    ob = item(2, data=mesh, hide_render=False, material_slots=[NS(link="DATA", material=material)])
    source, clone = item(6, matrix_world=matrix()), item(7, matrix_world=matrix(),data=mesh)
    for obj in (ob,source,clone):
        obj.users_collection=()
        obj.light_linking=NS(receiver_collection=None,blocker_collection=None)
    render = NS(engine="CYCLES", use_compositing=True, use_sequencer=False, use_persistent_data=False,
        pixel_aspect_x=1., pixel_aspect_y=1.)
    cap = NS(phase=12,s=NS(objects=[ob],camera=NS(matrix_world=matrix()), render=render, cycles=NS(sampling_pattern="TABULATED_SOBOL")),
        cam=NS(W=800, H=600, ppm=57.37, px=400., py=300., right=[1.,0.,0.], up=[0.,1.,0.], d=[0.,0.,1.]),
        _slots=[dict(objects=[ob])], tile_geometry={"one": (mesh,None,None)},
        sources={"body":source}, clones={"body":clone}, matrices={"body":matrix()},
        coordinates={"coord":(source,clone)}, coordinate_matrices={"coord":matrix()},
        images=NS(keys={5:("a"*64,(8,8),4,False,"sRGB","STRAIGHT",False)}))
    preflights, reads = [], []
    cap._preflight_meshes = lambda meshes, *, allow_slots: preflights.append(([m.as_pointer() for m in meshes], allow_slots))
    arrays = {"uv:UVMap":("CORNER","FLOAT2",np.zeros((2,2),dtype="f4")),
        "attr:CAT_Native_Coord_Test":("POINT","FLOAT_VECTOR",np.ones((2,3),dtype="f4"))}
    def reader(mesh): reads.append(mesh.as_pointer()); return arrays
    def base(cap):
        return repeat.StagedInputWitness(dict(render={name:getattr(cap.s.render,name) for name in
            ("engine","use_compositing","use_sequencer","use_persistent_data")}, cycles={"samples":64,"seed":0}),dict(objects=1))
    return NS(cap=cap, plan=NS(width=32,height=24,placements=(("body",4,4),)), boxes={"body":(1,2,8,9)},
        reader=reader, arrays=arrays, base=base, reads=reads, preflights=preflights,
        mesh=mesh, ob=ob, image=image, image_events=image_events, source=source, clone=clone)


class Tests(unittest.TestCase):
    def witness(self, value, reader=None, shader=None):
        with patch.object(repeat, "staged_input_witness", value.base):
            return film_witness(value.cap,value.plan,value.boxes,np=np,fields_fn=reader or value.reader,
                shader_fn=shader or (lambda material: "b"*64))

    def test_four_intentional_flags_only_are_excluded(self):
        v=fixture(); before=self.witness(v)
        for name,val in (("engine","CUSTOM"),("use_compositing",False),("use_sequencer",True),("use_persistent_data",True)):
            setattr(v.cap.s.render,name,val)
        self.assertEqual(before.raw,self.witness(v).raw)
        self.assertEqual(v.preflights,[([1],True)]*4)
        self.assertFalse(before.record()["full_geometry_or_evaluated_inputs_proven"])
        for change in (lambda: setattr(v.cap.cam,"ppm",60.), lambda: setattr(v.cap.s.render,"pixel_aspect_x",2.),
                       lambda: v.cap.s.camera.matrix_world.__setitem__((0,3),1.),
                       lambda: setattr(v.cap.s.cycles,"sampling_pattern","OTHER")):
            change(); after=self.witness(v);self.assertNotEqual(before.raw,after.raw);before=after

    def test_uv_coordinate_bytes_schema_and_plan_are_witnessed(self):
        v=fixture(); before=self.witness(v); row=json.loads(before.raw)["film_meshes"][0]["fields"]["attr:CAT_Native_Coord_Test"]
        self.assertEqual(row["sha256"],hashlib.sha256(v.arrays["attr:CAT_Native_Coord_Test"][2]).hexdigest())
        v.arrays["attr:CAT_Native_Coord_Test"][2][0,0]=2
        self.assertNotEqual(before.raw,self.witness(v).raw)
        before=self.witness(v);v.boxes["body"]=(2,2,8,9);self.assertNotEqual(before.raw,self.witness(v).raw)
        before=self.witness(v);v.mesh.uv_layers[0].active_clone=True;self.assertNotEqual(before.raw,self.witness(v).raw)

    def test_all_mesh_budgets_precede_any_numeric_read(self):
        v=fixture(); huge=copy.copy(v.mesh);huge.as_pointer=lambda:8
        huge.vertices=range(3*2**20);huge.attributes=[NS(name="oversized",domain="POINT",data_type="FLOAT_VECTOR",data=range(3*2**20))]
        v.cap.tile_geometry["huge"]=(huge,None,None)
        ob=copy.copy(v.ob);ob.as_pointer=lambda:9;ob.data=huge;v.cap._slots[0]["objects"].append(ob)
        with self.assertRaisesRegex(RuntimeError,"budget"):self.witness(v)
        self.assertEqual(v.reads,[])

    def test_cumulative_work_is_not_simultaneous_stream_memory(self):
        import persistent_join
        v=fixture();v.mesh.vertices=range(50000);v.mesh.loops=range(50000)
        v.mesh.uv_layers[0].data=range(50000);v.mesh.attributes[0].data=range(50000)
        v.cap._slots[0]["objects"]=[];v.cap.tile_geometry={}
        v.plan.placements=tuple(("body",4+i,4) for i in range(8))
        for i in range(40):
            mesh=copy.copy(v.mesh);mesh.as_pointer=lambda i=i:1000+i
            ob=copy.copy(v.ob);ob.as_pointer=lambda i=i:2000+i;ob.data=mesh
            v.cap._slots[0]["objects"].append(ob);v.cap.tile_geometry[str(i)]=(mesh,None,None)
        # Five source recipes * eight contexts justify40 copies; no arrays are retained by the reader.
        v.cap.clones={str(i):copy.copy(v.clone) for i in range(5)}
        v.cap.sources={str(i):v.source for i in range(5)};v.cap.matrices={str(i):np.eye(4) for i in range(5)}
        refs=[];reads=[]
        def allocate(count,width):
            self.assertTrue(all(ref() is None for ref in refs),"Previous streamed field still resident")
            array=np.zeros((count,width),dtype="f4");refs.append(weakref.ref(array));reads.append(array.nbytes);return array
        with patch.object(persistent_join,"fetch",lambda data,field,dtype,width:allocate(len(data),width)), \
             patch.object(persistent_join,"attribute",lambda attr:allocate(len(attr.data),3)):
            result=self.witness(v,reader=persistent_join.fields)
        report=result.record()
        self.assertTrue(report["field_streaming"])
        self.assertGreater(report["field_read_estimate_bytes"],32*2**20)
        self.assertLessEqual(report["field_peak_estimate_bytes"],8*2**20)
        self.assertEqual(len(reads),80)
        self.assertTrue(all(ref() is None for ref in refs))

    def test_finite_source_derived_work_ceiling_has_refusal_details(self):
        v=fixture();v.cap.coordinate_matrices={};v.cap.coordinates={}
        mesh=copy.copy(v.mesh);mesh.as_pointer=lambda:8;ob=copy.copy(v.ob);ob.data=mesh;ob.as_pointer=lambda:9
        v.cap.tile_geometry["extra"]=(mesh,None,None);v.cap._slots[0]["objects"].append(ob)
        with self.assertRaisesRegex(RuntimeError,"cumulative_work_estimate_bytes.*domain_counts|domain_counts.*cumulative_work_estimate_bytes"):
            self.witness(v)
        self.assertEqual(v.reads,[])

    def test_streamed_existing_field_semantics_equal_whole_reader(self):
        import persistent_join
        v=fixture();whole=self.witness(v)
        with patch.object(persistent_join,"fetch",lambda *args:v.arrays["uv:UVMap"][2].copy()), \
             patch.object(persistent_join,"attribute",lambda attr:v.arrays["attr:CAT_Native_Coord_Test"][2].copy()):
            streamed=self.witness(v,reader=persistent_join.fields)
        self.assertEqual(whole.raw,streamed.raw)

    def test_unowned_and_unknown_schema_refuse_before_read(self):
        for change in (lambda v:v.cap.tile_geometry.clear(),lambda v:setattr(v.mesh.attributes[0],"data_type","UNKNOWN")):
            v=fixture();change(v)
            with self.assertRaises(RuntimeError):self.witness(v)
            self.assertEqual(v.reads,[])

    def test_layout_nonfinite_and_missing_fields_refuse(self):
        for array in (np.ones((2,3),dtype="f8"),np.ones((3,2),dtype="f4"),np.ones((3,2),dtype="f4").T,
                      np.full((2,3),np.nan,dtype="f4")):
            v=fixture();v.arrays["attr:CAT_Native_Coord_Test"]=("POINT","FLOAT_VECTOR",array)
            with self.assertRaises(RuntimeError):self.witness(v)
        v=fixture();del v.arrays["uv:UVMap"]
        with self.assertRaises(RuntimeError):self.witness(v)

    def test_source_coordinate_and_clone_matrices_are_observed_not_assigned(self):
        v=fixture();v.clone.matrix_world[0,3]=.25;v.cap.matrices["body"][1,1]=.5
        result=json.loads(self.witness(v).raw)
        self.assertEqual(result["film_source_matrices"]["body"]["stored_clone_max_abs"],.5)
        self.assertEqual(result["film_source_matrices"]["body"]["stored_min_scale"],.5)
        self.assertEqual(result["film_coordinate_matrices"]["coord"]["stored_clone_max_abs"],.25)
        self.assertEqual(v.clone.matrix_world[0,3],.25)
        v.source.matrix_world[0,0]=np.inf
        with self.assertRaisesRegex(RuntimeError,"Finite existing matrix"):self.witness(v)

    def test_pre_facing_coordinate_receipt_needs_no_film_or_numeric_reader(self):
        v=fixture();del v.cap.s,v.cap.cam,v.cap._slots,v.cap.tile_geometry
        first=coordinate_receipt(v.cap)
        self.assertEqual(first["phase"],12)
        self.assertIn("Actual existing RNA",first["observation"])
        self.assertIn("not counterfactual",first["observation"])
        self.assertFalse(first["full_native_input_identity_proven"])
        self.assertEqual(first["source_matrices"]["body"]["stored_clone_max_abs"],0.)
        v.clone.matrix_world[0,3]=.125
        second=coordinate_receipt(v.cap)
        self.assertEqual(first["source_matrices"]["body"]["clone"][0][3],0.)
        self.assertEqual(second["source_matrices"]["body"]["stored_clone_max_abs"],.125)
        self.assertEqual(v.reads,[])

    def test_actual_receiver_blocker_memberships_and_users_collections(self):
        def collection(pointer,objects=(),children=()):
            return NS(as_pointer=lambda:pointer,session_uid=pointer+100,objects=list(objects),children=list(children))
        v=fixture();child=collection(21,[v.ob]);root=collection(20,children=[child]);block=collection(22,[v.source])
        v.ob.light_linking.receiver_collection=root;v.ob.light_linking.blocker_collection=block
        v.ob.users_collection=(child,);v.source.users_collection=(block,)
        before=self.witness(v);rows=json.loads(before.raw)["film_light_linking"]
        self.assertEqual(len(rows["collections"]),3)
        active=next(row for row in rows["objects"] if row["object"][0]==2)
        self.assertEqual(active["receiver"],[20,120]);self.assertEqual(active["blocker"],[22,122])
        self.assertEqual(active["users_collection"],[[21,121]])
        child.objects.append(v.clone);after=self.witness(v);self.assertNotEqual(before.raw,after.raw)
        v.ob.light_linking.blocker_collection=None;self.assertNotEqual(after.raw,self.witness(v).raw)
        before=self.witness(v);v.source.users_collection=();self.assertNotEqual(before.raw,self.witness(v).raw)
        child.children=[root]  # Public collection cycles, if presented by a fake, cannot make traversal unbounded.
        self.assertEqual(len(json.loads(self.witness(v).raw)["film_light_linking"]["collections"]),2)

    def test_link_membership_budget_refuses_before_numeric_fields(self):
        v=fixture();v.ob.users_collection=range(4097)
        with self.assertRaisesRegex(RuntimeError,"collection memberships"):self.witness(v)
        self.assertEqual(v.reads,[])

    def test_active_material_bindings_and_safe_target_metadata(self):
        v=fixture();before=self.witness(v)
        self.assertEqual(v.image_events,["has_data","colorspace"])
        target=json.loads(before.raw)["film_target_images"][0]
        self.assertFalse(target["has_data"]);self.assertEqual(target["cache_key"][0],"a"*64)
        self.assertNotEqual(before.raw,self.witness(v,shader=lambda m:"c"*64).raw)
        v.image.alpha_mode="PREMUL";self.assertNotEqual(before.raw,self.witness(v).raw)
        with self.assertRaisesRegex(RuntimeError,"shader signature"):self.witness(v,shader=lambda m:"bad")

    def test_schema_change_and_final_two_mib_limit_refuse(self):
        v=fixture()
        def changed(mesh):v.mesh.uv_layers.active_index=1;return v.arrays
        with self.assertRaisesRegex(RuntimeError,"schema changed"):self.witness(v,reader=changed)
        v=fixture();old=v.base
        v.base=lambda cap:repeat.StagedInputWitness(dict(json.loads(old(cap).raw),padding="x"*(2*2**20-120)),dict(objects=1))
        with self.assertRaisesRegex(RuntimeError,"2MiB"):self.witness(v)


if __name__=="__main__":unittest.main()
