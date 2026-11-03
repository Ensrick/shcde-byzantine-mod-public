"""Planner/typed record/worker lifecycle boundaries; no Blender/native render."""
import ast
import copy
from dataclasses import FrozenInstanceError, replace
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import occluder_join as subject


class Material:
    def __init__(self,pointer): self.pointer = pointer
    def as_pointer(self): return self.pointer


def cases():
    objects = {"body","helmet","brooch","horse","shield","trim"}
    result = {}
    for key,role,variant in (("core","core",0),("horse","horse",0),("shield_a","shield",0),("shield_b","shield",1)):
        groups = {name:("horse" if name == "horse" else "shield" if name == "shield" else "core") for name in objects}
        slots = {name:[Material(100+index+(variant*1000 if name == "trim" else 0))] for index,name in enumerate(sorted(objects))}
        result[key] = dict(objects=objects,groups=groups,role=role,slots=slots)
    return result


class Data:
    def __init__(self,values,field): self.values,self.field = np.array(values),field
    def __len__(self): return len(self.values)
    def foreach_get(self,field,output):
        if field != self.field: raise AssertionError((field,self.field))
        output[:] = self.values.ravel()


class Rows:
    def __init__(self,**columns): self.columns = {key:np.array(value) for key,value in columns.items()}
    def __len__(self): return len(next(iter(self.columns.values())))
    def foreach_get(self,name,target): target[:] = self.columns[name].ravel()


class Attributes(dict):
    def __iter__(self): return iter(self.values())


class UVs(list): active_index = 0


def mesh_object(material=101,tagged=False):
    attrs = Attributes()
    for name,kind,domain,field,values in (
        ("custom_normal","INT16_2D","CORNER","value",[[12,-24]]*3),
        ("sprite_team","FLOAT","FACE","value",[[.5]]),
        ("CAT_Native_Coord_0","FLOAT_VECTOR","POINT","vector",[[1,2,3],[4,5,6],[7,8,9]])):
        attrs[name] = NS(name=name,data_type=kind,domain=domain,data=Data(values,field))
    if tagged:
        for name,domain,values in ((subject.TAGS[0],"FACE",[[7]]),(subject.TAGS[1],"CORNER",[[0],[1],[2]])):
            attrs[name] = NS(name=name,data_type="INT",domain=domain,data=Data(values,"value"))
    uv = NS(name="UVMap",active_render=True,active_clone=True,data=Rows(uv=[[0.,0.],[1.,0.],[0.,1.]]))
    mesh = NS(vertices=Rows(co=[[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]]),edges=Rows(vertices=[[0,1],[1,2],[2,0]]),
        loops=Rows(vertex_index=[0,1,2],edge_index=[0,1,2]),
        polygons=Rows(material_index=[0],loop_start=[0],loop_total=[3]),
        loop_triangles=Rows(loops=[[0,1,2]],polygon_index=[0]),corner_normals=Rows(vector=[[0.,0.,1.]]*3),
        uv_layers=UVs([uv]),attributes=attrs,materials=[Material(material)],calc_loop_triangles=lambda:None)
    return NS(data=mesh,matrix_world=np.diag([1.75,1.75,1.75,1.]))


def record():
    result = NS()
    result.keys = np.array([[1,10],[1,11],[1,12],[2,0],[2,1],[2,2]],np.int32)
    result.position = np.arange(18,dtype=np.float64).reshape(6,3)/10
    result.normal = np.tile([0.,0.,1.],(6,1))
    result.materials = np.array([101]*3+[102]*3,np.uint64)
    result.fields = {"uv:UVMap":np.arange(12,dtype=np.float32).reshape(6,2)/16,
        "attr:custom_normal":np.tile(np.array([42,-12],np.int16),(6,1))}
    result.present = {name:np.ones(6,np.bool_) for name in result.fields}
    result.schema = {"uv:UVMap":("CORNER","FLOAT2"),"attr:custom_normal":("CORNER","INT16_2D")}
    result.bytes = sum(value.nbytes for value in (result.keys,result.position,result.normal,result.materials,*result.fields.values()))
    result.order = subject.canonical_order(result.keys)
    return result


def reorder(result,indices):
    result = copy.deepcopy(result)
    for name in ("keys","position","normal","materials"): setattr(result,name,getattr(result,name)[indices])
    result.fields = {name:values[indices] for name,values in result.fields.items()}
    result.present = {name:values[indices] for name,values in result.present.items()}
    result.order = subject.canonical_order(result.keys)
    return result


worker_spec = importlib.util.spec_from_file_location("occluder_join_probe_subject",HERE/"occluder_join_probe.py")
worker = importlib.util.module_from_spec(worker_spec); worker_spec.loader.exec_module(worker)


class Tests(unittest.TestCase):
    def test_exact_matrix_partition_never_rounds_nearby_or_signed_zero_frames(self):
        matrix=np.eye(4);near=matrix.copy();near[0,3]=1e-12
        self.assertNotEqual(subject.matrix_key(matrix),subject.matrix_key(near))
        negative=matrix.copy();negative[0,1]=-0.
        self.assertNotEqual(subject.matrix_key(matrix),subject.matrix_key(negative))
        for value in (np.eye(3),np.full((4,4),np.nan)):
            with self.assertRaises(ValueError):subject.matrix_key(value)

    def test_common_local_join_publishes_before_operator_restores_live_owned_frames_and_refuses_others(self):
        from contextlib import nullcontext
        for failure in (None,"operator","different_frame","foreign"):
            class Obj:
                def __init__(self,pointer):self.pointer=pointer;self.matrix_world=np.diag([.64,.64,.64,1.])
                def as_pointer(self):return self.pointer
            objects=[Obj(11),Obj(12)];original=[obj.matrix_world.copy() for obj in objects]
            if failure=="different_frame":objects[1].matrix_world[0,3]=1e-12
            live=list(objects);events=[]
            with tempfile.TemporaryDirectory() as directory:
                reporter=worker.GroupDiagnostics(Path(directory))
                class Join:
                    def poll(self):return True
                    def __call__(self,*args):
                        events.append("join")
                        data=json.loads((Path(directory)/"GROUP_DIAGNOSTICS.json").read_text())
                        self_test.assertEqual(data["events"][-1]["stage"],"before_join")
                        for obj in objects:np.testing.assert_array_equal(obj.matrix_world,np.eye(4))
                        if failure=="operator":raise RuntimeError("injected operator")
                        live.remove(objects[1]);return {"FINISHED"}
                self_test=self
                owner=subject.OccluderJoin.__new__(subject.OccluderJoin)
                owner.frame=96;owner.diagnostic=reporter
                owner.owner=NS(owned={"objects":{11} if failure=="foreign" else {11,12}})
                owner.bpy=NS(data=NS(objects=live),ops=NS(object=NS(join=Join())),
                    context=NS(view_layer=NS(update=lambda:None),temp_override=lambda **kw:nullcontext()))
                with patch.dict(sys.modules,{"mathutils":NS(Matrix=NS(Identity=lambda n:np.eye(n)))}):
                    if failure:
                        with self.assertRaises(RuntimeError):owner._join_common(objects,{"group":"test","members":["a","b"]})
                    else:
                        self.assertIs(owner._join_common(objects,{"group":"test","members":["a","b"]}),objects[0])
                        self.assertEqual(owner.owner.owned["objects"],{11})
                if failure in ("different_frame","foreign"):self.assertNotIn("join",events)
                if failure in (None,"operator"):
                    for obj in live:np.testing.assert_array_equal(obj.matrix_world,original[objects.index(obj)])

    def test_consumed_pointer_reuse_does_not_reclassify_new_client_as_join_owned(self):
        from contextlib import nullcontext
        from join_probe import OwnedIDs
        class Obj:
            def __init__(self,pointer):
                self.pointer=pointer;self.matrix_world=np.diag([.64,.64,.64,1.]);self.use_fake_user=False
            def as_pointer(self):return self.pointer
        objects=[Obj(11),Obj(12)];live=list(objects);events=[]
        class Join:
            def poll(self):return True
            def __call__(self,*args):live.remove(objects[1]);return {"FINISHED"}
        owner=subject.OccluderJoin.__new__(subject.OccluderJoin)
        owner.frame=96;owner.diagnostic=events.append
        ids=OwnedIDs.__new__(OwnedIDs);ids.owned={"objects":{11,12}}
        ids._client_original={};ids._initial_clients={}
        owner.owner=ids;owner.bpy=NS(data=NS(objects=live),ops=NS(object=NS(join=Join())),
            context=NS(view_layer=NS(update=lambda:None),temp_override=lambda **kw:nullcontext()))
        ids.bpy=owner.bpy
        with patch.dict(sys.modules,{"mathutils":NS(Matrix=NS(Identity=lambda n:np.eye(n)))}):
            owner._join_common(objects,{"group":"reuse"})
        client=Obj(12);live.append(client)
        # Exercise the UNCHANGED production client-admission predicate. The
        # old producer retained12 and incorrectly rejected this fresh client.
        self.assertEqual(ids._clients({"objects":(client,)}),{"objects":{12:client}})
        self.assertEqual(events[-1]["retired_consumed_object_pointers"],[12])
        self.assertEqual(events[-1]["remaining_input_object_pointers"],[11])

    def test_native_join_requires_same_active_survivor_and_never_restores_recycled_wrapper(self):
        from contextlib import nullcontext
        for kind in ("extra_survivor","recycled_consumed","recycled_active"):
            with self.subTest(kind=kind):
                class Obj:
                    def __init__(self,pointer):self.pointer=pointer;self.matrix_world=np.diag([.64,.64,.64,1.])
                    def as_pointer(self):return self.pointer
                objects=[Obj(11),Obj(12)];live=list(objects);foreign=[]
                class Join:
                    def poll(self):return True
                    def __call__(self,*args):
                        if kind=="extra_survivor":return {"FINISHED"}
                        live.remove(objects[1])
                        pointer=12
                        if kind=="recycled_active":live.remove(objects[0]);pointer=11
                        other=Obj(pointer);other.matrix_world=np.diag([.91,.91,.91,1.])
                        live.append(other);foreign.append(other)
                        return {"FINISHED"}
                owner=subject.OccluderJoin.__new__(subject.OccluderJoin)
                owner.frame=96;owner.diagnostic=None;owner.owner=NS(owned={"objects":{11,12}})
                owner.bpy=NS(data=NS(objects=live),ops=NS(object=NS(join=Join())),
                    context=NS(view_layer=NS(update=lambda:None),temp_override=lambda **kw:nullcontext()))
                with patch.dict(sys.modules,{"mathutils":NS(Matrix=NS(Identity=lambda n:np.eye(n)))}):
                    with self.assertRaisesRegex(RuntimeError,"identity|survivor"):
                        owner._join_common(objects,{"group":"refuse"})
                self.assertEqual(owner.owner.owned["objects"],{11,12})
                for obj in foreign:np.testing.assert_array_equal(obj.matrix_world,np.diag([.91,.91,.91,1.]))

    def test_optional_recipe_sink_is_readonly_and_default_has_no_cost(self):
        owner=subject.OccluderJoin.__new__(subject.OccluderJoin)
        owner.recipe_sink=None;owner.semantic={}
        with patch.object(subject,"signature") as read:
            owner._compile_recipe({},{});read.assert_not_called()
        mesh=NS(attributes={tag:tag for tag in subject.TAGS},as_pointer=lambda:22)
        obj=NS(data=mesh,as_pointer=lambda:11)
        records={"piece":NS(prototype=obj)};ordinals={"source":0};seen=[]
        def sink(entries,ids):
            seen.append((tuple(entries),dict(ids)));entries.clear();ids.clear()
        owner.recipe_sink=sink
        with patch.object(subject,"signature",return_value={"normal":"exact"}), \
                patch.object(subject,"ray_key",return_value="exact"), \
                patch.object(subject,"attribute",return_value=np.array([[1]],np.int32)):
            owner._compile_recipe(records,ordinals)
        self.assertEqual(seen,[(('piece',),{'source':0})])
        self.assertEqual(tuple(records),('piece',));self.assertEqual(ordinals,{'source':0})
        owner.recipe_sink=lambda *args:None
        with patch.object(subject,"signature",side_effect=[{"normal":"old"},{"normal":"changed"}]), \
                patch.object(subject,"ray_key",return_value="exact"), \
                patch.object(subject,"attribute",return_value=np.array([[1]],np.int32)):
            with self.assertRaisesRegex(RuntimeError,"Readonly join recipe sink changed"):
                owner._compile_recipe(records,ordinals)
        with patch.object(subject,"signature",return_value={"normal":"exact"}), \
                patch.object(subject,"ray_key",side_effect=["old","changed"]), \
                patch.object(subject,"attribute",return_value=np.array([[1]],np.int32)):
            with self.assertRaisesRegex(RuntimeError,"Readonly join recipe sink changed"):
                owner._compile_recipe(records,ordinals)

    def test_bounded_group_diagnostics_and_normal_failure_keep_primary_and_worst_corner(self):
        original=record();candidate=copy.deepcopy(original);candidate.normal[0,0]=3.93e-5
        with self.assertRaises(RuntimeError) as caught:subject.compare_records(original,candidate)
        error=caught.exception
        self.assertEqual(error.diagnostic["normal_atol"],2e-5)
        self.assertEqual(error.diagnostic["worst_corners"]["normal"]["source_loop_key"],[1,10])
        with tempfile.TemporaryDirectory() as directory:
            reporter=worker.GroupDiagnostics(Path(directory));owner=subject.OccluderJoin.__new__(subject.OccluderJoin)
            owner.frame=96;owner.diagnostic=reporter
            owner._failed({"group":"cohort_0","members":["body"]},error)
            path=Path(directory)/"GROUP_DIAGNOSTICS.json";before=path.read_bytes()
            self.assertEqual(json.loads(before)["events"][0]["proof"]["worst_corners"]["normal"]["source_loop_key"],[1,10])
            with patch.object(reporter,"MAX_EVENTS",1):
                with self.assertRaises(RuntimeError):reporter({"stage":"before_join"})
            self.assertEqual(path.read_bytes(),before)
            with patch.object(reporter,"MAX_BYTES",1):
                with self.assertRaises(RuntimeError):reporter({"stage":"before_join"})
            self.assertEqual(path.read_bytes(),before)
            with patch.object(worker,"publish",side_effect=OSError("injected storage")):
                owner._failed({"group":"cohort_0"},error)
            self.assertIn("injected storage",str(error.__notes__))
            self.assertEqual(path.read_bytes(),before)

    def test_each_live_owned_restore_and_final_update_are_attempted_after_a_setter_failure(self):
        from contextlib import nullcontext
        for operator_failure in (False,True):
            events=[];frame=np.diag([.64,.64,.64,1.])
            class Obj:
                def __init__(self,pointer):self.pointer=pointer;self._matrix=frame.copy()
                def as_pointer(self):return self.pointer
                @property
                def matrix_world(self):return self._matrix
                @matrix_world.setter
                def matrix_world(self,value):
                    identity=np.array_equal(value,np.eye(4));events.append(("identity" if identity else "restore",self.pointer))
                    if not identity and self.pointer==11:raise OSError("injected restore11")
                    self._matrix=np.array(value)
            objects=[Obj(11),Obj(12)]
            class Join:
                def poll(self):return True
                def __call__(self,*args):
                    if operator_failure:raise ValueError("injected primary operator")
                    return {"FINISHED"}
            owner=subject.OccluderJoin.__new__(subject.OccluderJoin)
            owner.frame=96;owner.diagnostic=None;owner.owner=NS(owned={"objects":{11,12}})
            owner.bpy=NS(data=NS(objects=objects),ops=NS(object=NS(join=Join())),
                context=NS(view_layer=NS(update=lambda:events.append(("update",0))),temp_override=lambda **kw:nullcontext()))
            with patch.dict(sys.modules,{"mathutils":NS(Matrix=NS(Identity=lambda n:np.eye(n)))}):
                with self.assertRaises(ValueError if operator_failure else OSError) as caught:
                    owner._join_common(objects,{"group":"test"})
            self.assertIn(("restore",12),events);self.assertEqual(events[-1],("update",0))
            np.testing.assert_array_equal(objects[1].matrix_world,frame)
            if operator_failure:
                self.assertEqual(str(caught.exception),"injected primary operator")
                self.assertIn("injected restore11",str(caught.exception.__notes__))

    def test_render_control_readback_is_scalar_readonly_and_never_guesses_absent_defaults(self):
        scene=NS(name="Original",frame_current_final=96.25,
            cycles=NS(max_bounces=7,diffuse_bounces=2,seed=313,use_denoising=False,sampling_pattern="SOBOL_BURLEY"),
            render=NS(engine="CYCLES",use_persistent_data=False,film_transparent=True,threads=2))
        before=copy.deepcopy(scene);result=worker.native_render_settings(scene)
        self.assertEqual(scene,before)
        self.assertEqual(result["cycles"],vars(scene.cycles));self.assertEqual(result["render"],vars(scene.render))
        self.assertEqual(result["frame_current_final"],96.25)
        self.assertIn("cycles.min_bounces",result["missing"])
        self.assertIn("cycles.integrator",result["missing"])
        self.assertNotIn("max_bounces",result["missing"])
        for value in (float("nan"),[1,2],"x"*129):
            scene.cycles.seed=value
            with self.assertRaises(RuntimeError):worker.native_render_settings(scene)
        tree=ast.parse((HERE/"occluder_join_probe.py").read_bytes())
        main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="main")
        calls={name:[n.lineno for n in ast.walk(main) if isinstance(n,ast.Call)
                and isinstance(n.func,ast.Name) and n.func.id==name] for name in ("native_render_settings","run_no_render")}
        self.assertLess(calls["native_render_settings"][0],calls["run_no_render"][0])

    def test_actual_zero_join_inventory_partitions_existing_copies_without_replication(self):
        # Lossless membership projection of actual9faa receipt: 40 source names,
        # two native material tuples each, five assignments covering74 cases.
        # Tuple identity is sanitized bijectively per source; no asset required.
        names = """Byzantine_Mail_Front_Slit_Liner CC0_Eyebrows CC0_Eyes Cataphract_Lance
Cataphract_R10_Eye_Blinder_L Cataphract_R10_Eye_Blinder_R Cataphract_R10_Leather_Reins
Cataphract_R10_Team_Leather_Bridle Cataphract_R12_Leather_Tail_Parting_Edges
Cataphract_R13_Arched_Tail_Opening_Leather Cataphract_R13_Upper_Tail_Lamellar_Closure
Cataphract_R6_Curved_Cantle Cataphract_R6_Curved_Leather_Flap_L Cataphract_R6_Curved_Leather_Flap_R
Cataphract_R6_Curved_Pommel Cataphract_R6_Curved_Saddle_Seat
Cataphract_R6_Front_Quarter_Armor_Simulated_Leather_Edges Cataphract_R6_Original_Straps_Stirrups
Cataphract_R6_Team_Saddle_Blanket Cataphract_R7_Hind_Quarter_Armor_Simulated_Leather_Edges
Cataphract_R8_Fitted_Throat_Neck_Armor Cataphract_R9_Joined_Poll_Face_Armor
Cataphract_Varangian_Gloved_Hands_R2 Kenchoo_Body_CC0_Gaits_PROOF Kenchoo_Sphere Kenchoo_Sphere.001
R114_Round_Actual_Palm_Grip R114_Round_Forearm_Support R114_Round_Support_Board_Link_0
R114_Round_Support_Board_Link_1 R50_Physics_Cataphract_Plume R50_Physics_Cataphract_R6_Front_Quarter_Armor
R50_Physics_Cataphract_R7_Hind_Quarter_Armor R92_Cataphract_Cloak_Brooch R92_Cataphract_Helmet
R92_Cataphract_Native_Cloth_Cloak_R1 R92_Cataphract_R83_Full_Original_Torso
R92_Cataphract_R83_Full_Original_boots R97_R72_10_00 R97_R72_10_01""".split()
        patterns = ((4,"0000000000000000000000011122220000000022"),
            (4,"0000000000000000000000022211110000000011"),
            (6,"1112111111111111111111100022221112222222"),
            (37,"1112111111111111111111111100001112222200"),
            (23,"2221222222222222222222222200002221111100"))
        data = {}
        for copies,pattern in patterns:
            self.assertEqual(len(pattern),len(names))
            for _ in range(copies):
                slots = {name:[Material(index*10+int(value))] for index,(name,value) in enumerate(zip(names,pattern)) if value!="0"}
                data["case_"+str(len(data))] = dict(objects=tuple(slots),slots=slots,
                    role="visible",groups={name:"hidden" for name in slots})
        self.assertEqual(len(data),74)
        plan = subject.plan_hidden(data,tuple(data))
        cohorts = plan.get("part_cohorts",())
        self.assertEqual(sorted(map(len,cohorts)),[3,3,6,6,31,31])
        parts = [part for cohort in cohorts for part in cohort]
        self.assertEqual(len(parts),80); self.assertEqual(len(set(parts)),80)
        # Native per-object policy after HUE-only admission. Other unsupported
        # pieces, including the brooch, stay individual; pair checks stay native.
        allowed = {names[index] for index in (0,1,2,3,4,5,6,7,8,9,10,16,17,19,24,25,26,27,28,29,30,35,36,37,38,39)}
        eligible = [tuple(part for part in cohort if part[0] in allowed) for cohort in cohorts]
        self.assertEqual(sorted(map(len,eligible)),[2,2,6,6,18,18])
        self.assertEqual(80-sum(len(group)-1 for group in eligible),34)
        assigned = {part:index for index,cohort in enumerate(cohorts) for part in cohort}
        for case in data.values():
            original = {(name,subject.material_key(case,name)) for name in case["objects"]}
            selected = {assigned[part] for part in original}
            expanded = {part for index in selected for part in cohorts[index]}
            self.assertEqual(expanded,original)  # Never add another appearance's part.

    def test_only_explicit_standard_hue_option_relaxes_original_native_policy(self):
        node = NS(type="HUE_SAT",bl_idname="ShaderNodeHueSaturation",mute=False,
            inputs=[NS(name=name,type="VALUE",is_linked=False,default_value=value) for name,value in
                    (("Hue",.61),("Saturation",.73),("Value",.82),("Fac",.67))]+
                   [NS(name="Color",type="RGBA",is_linked=False,default_value=(.2,.3,.4,1.))],
            outputs=[NS(name="Color",type="RGBA",is_linked=False)])
        obj = mesh_object(); obj.type="MESH"; obj.parent=None; obj.constraints=[]; obj.modifiers=[]
        obj.material_slots=[NS(link="DATA")]
        for name in subject.FLAGS: setattr(obj,name,False)
        material=obj.data.materials[0]; material.use_nodes=True; material.node_tree=NS(nodes=[node])
        before=copy.deepcopy(node)
        self.assertTrue(subject.cohort_rejections([obj]))
        self.assertFalse(subject.cohort_rejections([obj],allow_hue=True))
        self.assertEqual(vars(node),vars(before))
        for field,value in (("bl_idname","UnknownHue"),("mute",True)):
            old=getattr(node,field);setattr(node,field,value)
            self.assertTrue(subject.cohort_rejections([obj],allow_hue=True));setattr(node,field,old)
        node.inputs[0].type="VECTOR"
        self.assertTrue(subject.cohort_rejections([obj],allow_hue=True));node.inputs[0].type="VALUE"
        for kind in ("BUMP","TEX_NOISE","VERTEX_COLOR","GAMMA","VALTORGB"):
            material.node_tree.nodes=[NS(type=kind,inputs=[],outputs=[])]
            self.assertTrue(subject.cohort_rejections([obj],allow_hue=True),kind)

    def test_worker_refuses_native_success_without_any_actual_mesh_reduction(self):
        receipt=dict(complete=True,native_geometry_verified=True,geometry_not_duplicated=True,
            source_hidden_sets=3,source_material_assignments=5,render_calls=0,pool_integrated=False,
            joined_cohort_count=0,geometry_before=dict(meshes=80),geometry_after=dict(meshes=80))
        with self.assertRaises(RuntimeError): worker.require_build(receipt)

    def test_ray_state_reads_scalar_string_enum_and_numeric_array_rna_subclasses(self):
        # Native StringProperty/EnumProperty do not expose numeric is_array.
        props = [NS(identifier="rna_type",type="POINTER"),
            NS(identifier="name",type="STRING"),NS(identifier="mode",type="ENUM")]
        values = dict(name="CyclesVisibilitySettings",mode="AUTO")
        for name,kind,value,is_array in (("enabled","BOOLEAN",True,False),("samples","INT",7,False),
                ("weight","FLOAT",.25,False),("channels","BOOLEAN",(True,False),True),
                ("indices","INT",(2,3),True),("weights","FLOAT",(.25,.75),True)):
            props.append(NS(identifier=name,type=kind,is_array=is_array)); values[name] = value
        cycles = NS(bl_rna=NS(properties=props),**values)
        obj = NS(**{name:False for name in subject.FLAGS},color=(1.,.5,.25,1.),lightgroup="",
            cycles=cycles,light_linking=NS(receiver_collection=Material(811),blocker_collection=None))
        before = subject.ray_key(obj)
        result = json.loads(before)
        self.assertEqual(result["cycles"],values|dict(channels=[True,False],indices=[2,3],weights=[.25,.75]))
        self.assertEqual(result["light_linking"],dict(receiver_collection=811,blocker_collection=None))
        for name,value in (("name","Other"),("mode","MANUAL"),("enabled",False),("samples",8),
                           ("weight",.5),("channels",(False,False)),("indices",(2,4)),("weights",(.5,.5))):
            old = getattr(cycles,name); setattr(cycles,name,value)
            self.assertNotEqual(subject.ray_key(obj),before,name)
            setattr(cycles,name,old)

    def test_ray_state_does_not_guess_missing_numeric_metadata_or_nonfinite_values(self):
        prop = NS(identifier="weight",type="FLOAT")
        obj = NS(**{name:False for name in subject.FLAGS},color=(1.,1.,1.,1.),
            cycles=NS(bl_rna=NS(properties=[prop]),weight=.25))
        with self.assertRaises(AttributeError): subject.ray_key(obj)
        prop.is_array = False; obj.cycles.weight = float("nan")
        with self.assertRaises(ValueError): subject.ray_key(obj)

    def test_empty_complete_mesh_arrays_have_stable_hashes(self):
        import hashlib
        self.assertEqual(subject.digest(np.empty((0,3),np.float32)),hashlib.sha256(b"").hexdigest())

    def test_usage_cohorts_do_not_duplicate_body_or_mix_differently_selected_materials(self):
        data = cases(); plan = subject.plan_hidden(data,tuple(data))
        self.assertEqual(len(plan["families"]),3)
        self.assertEqual(plan["varying_names"],("trim",))
        grouped = [part for cohort in plan["part_cohorts"] for part in cohort]
        self.assertEqual(len(grouped),len(set(grouped)))
        self.assertEqual({name for name,_ in grouped},{"body","helmet","brooch","horse","shield","trim"})
        self.assertTrue(any({"body","helmet","brooch"} <= {name for name,_ in group} for group in plan["part_cohorts"]))
        self.assertEqual(sum(name=="trim" for name,_ in grouped),2)
        self.assertTrue(all(len(group)==1 for group in plan["part_cohorts"] if any(name=="trim" for name,_ in group)))
        self.assertGreater(plan["source_material_assignments"],len(plan["families"]))

    def test_plan_scope_refuses_unknown_fourth_hidden_set_and_duplicate_catalog(self):
        data = cases()
        with self.assertRaises(ValueError): subject.plan_hidden(data,("core","core"))
        data["other"] = copy.deepcopy(data["core"]); data["other"]["groups"]["body"] = "other"
        with self.assertRaises(ValueError): subject.plan_hidden(data,tuple(data))

    def test_transform_classification_retains_nonuniform_mirror_and_singular_per_pose(self):
        self.assertFalse(subject.transform_reasons(np.eye(4)))
        uniform = np.diag([1.75,1.75,1.75,1.]); self.assertFalse(subject.transform_reasons(uniform))
        for matrix in (np.diag([2,1,1,1]),np.diag([-1,1,1,1]),np.diag([0,1,1,1]),np.full((4,4),np.nan)):
            self.assertTrue(subject.transform_reasons(matrix))

    def test_public_attribute_layouts_preserve_signed_short_bool_float_and_byte_colors(self):
        examples = {"FLOAT":("value",[[.1],[.2]]),"FLOAT_VECTOR":("vector",[[1,2,3],[4,5,6]]),
            "FLOAT2":("vector",[[.1,.2],[.3,.4]]),"INT":("value",[[-99],[2**30]]),
            "INT8":("value",[[-128],[127]]),"BOOLEAN":("value",[[True],[False]]),
            "INT16_2D":("value",[[-32768,32767],[4,-5]]),"INT32_2D":("value",[[-2**30,2**30],[4,-5]]),
            "FLOAT_COLOR":("color",[[.1,.2,.3,.4],[.5,.6,.7,.8]])}
        for kind,(field,values) in examples.items():
            attr = NS(name="field",data_type=kind,domain="CORNER",data=Data(values,field))
            result = subject.attribute(attr)
            self.assertEqual(result.dtype,np.dtype(subject.LAYOUT[kind][1]))
            np.testing.assert_array_equal(result,np.array(values,dtype=result.dtype))
        original = np.array([[0,1,127,255],[3,19,128,254]],np.uint8)
        color = NS(name="color",data_type="BYTE_COLOR",domain="POINT",data=Data(original.astype(np.float32)/255,"color_srgb"))
        np.testing.assert_array_equal(subject.attribute(color),original)
        with self.assertRaises(ValueError): subject.attribute(NS(name="unknown",data_type="STRING",domain="POINT"))

    def test_record_sort_preserves_triangle_winding_under_permutation_and_cyclic_order(self):
        original = record(); candidate = reorder(original,[4,5,3,2,0,1])
        result = subject.compare_records(original,candidate)
        self.assertEqual(result["triangles"],2); self.assertTrue(result["winding_and_material_identity_exact"])
        with self.assertRaisesRegex(RuntimeError,"winding"):
            subject.compare_records(original,reorder(original,[2,1,0,3,4,5]))

    def test_world_normal_uv_signed_zero_and_material_changes_fail_instead_of_repairs(self):
        original = record()
        for field in ("position","normal","materials","uv"):
            candidate = copy.deepcopy(original)
            if field == "position": candidate.position[0,0] += 5e-6
            if field == "normal": candidate.normal[0,2] = -1
            if field == "materials": candidate.materials[0] += 1
            if field == "uv": candidate.fields["uv:UVMap"][0,0] = -0.
            with self.assertRaises(RuntimeError): subject.compare_records(original,candidate)
        candidate = copy.deepcopy(original); candidate.position[0,0] += 1e-7
        self.assertTrue(subject.compare_records(original,candidate)["passed"])

    def test_missing_attribute_values_only_ignored_where_original_attribute_absent(self):
        original,candidate = record(),record()
        original.present["attr:custom_normal"][0] = False
        candidate.fields["attr:custom_normal"][0] = [-8,-9]
        self.assertTrue(subject.compare_records(original,candidate)["passed"])
        original.present["attr:custom_normal"][0] = True
        with self.assertRaises(RuntimeError): subject.compare_records(original,candidate)

    def test_typed_population_budget_refuses_before_payload_allocation(self):
        mesh = NS(calc_loop_triangles=lambda:None,loop_triangles=range(2_000_000),attributes=[],uv_layers=[])
        with patch.object(subject.np,"empty",side_effect=AssertionError("No allocation permitted")):
            with self.assertRaisesRegex(ValueError,"128MiB"): subject.CornerRecords([(NS(data=mesh),0)],semantic={})

    def test_actual_reader_and_complete_copy_signature_use_typed_native_rows(self):
        original,candidate = mesh_object(),mesh_object(201,tagged=True)
        semantic = {201:101}
        self.assertEqual(subject.signature(original),subject.signature(candidate,semantic=semantic))
        before = subject.CornerRecords([(original,7)],semantic=semantic)
        after = subject.CornerRecords([(candidate,None)],semantic=semantic)
        proof = subject.compare_records(before,after)
        self.assertEqual(proof["triangles"],1)
        self.assertIn("attr:custom_normal",proof["exact_fields"])
        self.assertIn("attr:CAT_Native_Coord_0",proof["exact_fields"])
        self.assertEqual(after.fields["attr:custom_normal"].dtype,np.dtype("i2"))
        candidate.data.attributes["CAT_Native_Coord_0"].data.values[0,0] += 1
        with self.assertRaisesRegex(RuntimeError,"exact field"):
            subject.compare_records(before,subject.CornerRecords([(candidate,None)],semantic=semantic))

    def test_worker_budget_receipt_and_real_guard_key(self):
        for value in (True,0,-1,worker.MAX_JOB_BYTES+1):
            with self.assertRaises(RuntimeError): worker.validate_budget(value)
        good = dict(complete=True,native_geometry_verified=True,source_hidden_sets=3,source_material_assignments=5,
            geometry_not_duplicated=True,render_calls=0,pool_integrated=False,
            joined_cohort_count=6,geometry_before=dict(meshes=80),geometry_after=dict(meshes=34))
        self.assertIs(worker.require_build(good),good)
        for key,value in (("native_geometry_verified",False),("source_hidden_sets",2),("pool_integrated",True),
                          ("geometry_not_duplicated",False)):
            with self.assertRaises(RuntimeError): worker.require_build(good|{key:value})
        source = ast.parse((HERE.parents[1]/"art/cataphract/production/full_variants_20261028/capture.py").read_bytes())
        cls = next(n for n in source.body if isinstance(n,ast.ClassDef) and n.name == "Capture")
        verify = next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name == "verify")
        keys = [n.value for n in ast.walk(verify) if isinstance(n,ast.Constant) and isinstance(n.value,str)]
        self.assertIn(worker.SOURCE_OK,keys)

    def test_worker_failures_still_attempt_cleanup_source_image_and_snapshot_bookends(self):
        for failing in ("build","zero_reduction","close","image","none_close","none_image",None):
            events = []
            class Owner:
                def build(self):
                    events.append("build")
                    if failing == "build": raise RuntimeError("injected build")
                    return dict(complete=True,native_geometry_verified=True,source_hidden_sets=3,
                        source_material_assignments=5,geometry_not_duplicated=True,render_calls=0,pool_integrated=False,
                        joined_cohort_count=0 if failing=="zero_reduction" else 6,
                        geometry_before=dict(meshes=80),geometry_after=dict(meshes=80 if failing=="zero_reduction" else 34))
                def close(self):
                    events.append("close")
                    if failing == "close": raise RuntimeError("injected close")
                    return None if failing == "none_close" else dict(complete=True)
            class Images:
                def begin_bookend(self): events.append("image_before"); return {"ready":True}
                def finish_bookend(self):
                    events.append("image_after")
                    if failing == "image": raise RuntimeError("injected image")
                    return None if failing == "none_image" else dict(preserved=True)
            def guard(): events.append("source_guard"); return {"preserved":True}
            def clear(): events.append("snapshot_clear"); return {"complete":True}
            with tempfile.TemporaryDirectory() as directory:
                result = worker.run_no_render(adapter_factory=Owner,source_guard=guard,state=lambda:{"identity":1},
                    images=Images(),clear_snapshot=clear,stage=lambda *a:None,out=Path(directory))
                self.assertEqual(result["complete"],failing is None)
                self.assertEqual(events.count("source_guard"),2)
                self.assertIn("snapshot_clear",events); self.assertIn("image_after",events)
                self.assertTrue((Path(directory)/"EXPERIMENT.json").exists())
                self.assertFalse((Path(directory)/"API_PROBE.json").exists())
                if failing=="zero_reduction": self.assertEqual(result["build"]["joined_cohort_count"],0)

    def test_worker_start_precedes_assets_and_native_import(self):
        tree = ast.parse((HERE/"occluder_join_probe.py").read_bytes())
        main = next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name == "main")
        imports = [n.lineno for n in ast.walk(main) if isinstance(n,ast.Import) and any(a.name == "bpy" for a in n.names)]
        budget = [n.lineno for n in ast.walk(main) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id == "validate_budget"]
        execution = [n.lineno for n in ast.walk(main) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id == "ExecutionInputs"]
        self.assertLess(budget[0],imports[0]); self.assertLess(budget[0],execution[0])


class RenderDescriptorTests(unittest.TestCase):
    def fixture(self):
        class Prototype:
            def __getattribute__(self, name):
                if name in {"name", "data", "matrix_world", "as_pointer"}:
                    raise AssertionError("Coverage consulted native prototype state")
                return object.__getattribute__(self, name)
        prototype, single = Prototype(), Prototype()
        joined = subject.RenderDescriptor("joined", prototype, "body", (("body", (101,)), ("helmet", (102,))))
        piece = subject.RenderDescriptor("piece", single, "plume", (("plume", (103,)),))
        records = dict(joined=joined, piece=piece)
        cases = dict(core=("joined", "piece"), other=("joined",))
        expected = dict(core=joined.logical_assignments+piece.logical_assignments, other=joined.logical_assignments)
        return records, cases, expected

    def test_constructor_owner_expression_omits_default_keyword_and_forwards_exact_preserved_map(self):
        tree = ast.parse((HERE/"occluder_join.py").read_bytes())
        owner = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "OccluderJoin")
        constructor = next(n for n in owner.body if isinstance(n, ast.FunctionDef) and n.name == "__init__")
        defaults = dict(zip((arg.arg for arg in constructor.args.kwonlyargs), constructor.args.kw_defaults))
        self.assertIsInstance(defaults["preserved_ids"], ast.Constant)
        self.assertIsNone(defaults["preserved_ids"].value)
        allocation = next(n for n in ast.walk(constructor) if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Attribute) and isinstance(t.value, ast.Name)
                    and t.value.id == "self" and t.attr == "owner" for t in n.targets))
        # Run the actual allocation expression without executing the native-heavy
        # constructor. Strict call signatures make an unwanted default kw fail.
        expression = compile(ast.Expression(allocation.value), "<actual owner allocation>", "eval")
        bpy, created = object(), object()
        for preserved in (None, {}, {"objects": {11: 2}, "meshes": {21: 1}}):
            with self.subTest(preserved=preserved):
                calls = []
                def legacy_owner(actual_bpy):
                    self.assertIs(actual_bpy, bpy); calls.append(None)
                    return created
                def explicit_owner(actual_bpy, *, preserved_ids):
                    self.assertIs(actual_bpy, bpy); self.assertIs(preserved_ids, preserved)
                    calls.append(preserved_ids)
                    return created
                factory = legacy_owner if preserved is None else explicit_owner
                result = eval(expression, dict(OwnedIDs=factory, bpy=bpy, preserved_ids=preserved,owner=None))
                self.assertIs(result, created)
                self.assertEqual(len(calls), 1)
                self.assertIs(calls[0], preserved)
        provided=object()
        def unexpected(*args,**kwargs):raise AssertionError("Injected arena owner was replaced")
        self.assertIs(eval(expression,dict(OwnedIDs=unexpected,bpy=bpy,preserved_ids={},owner=provided)),provided)

    def test_close_forwarding_keeps_legacy_signature_exact_maps_and_retry_order(self):
        for explicit,preserved in ((False, None), (True, None), (True, {}),
                                   (True, {"objects": {11: 2}, "meshes": {21: 1}})):
            with self.subTest(explicit=explicit, preserved=preserved):
                records, cases, _ = self.fixture()
                adapter = subject.OccluderJoin.__new__(subject.OccluderJoin)
                adapter._closed = False
                adapter.render_descriptors, adapter.case_descriptors = records, cases
                for name in ("descriptors", "cache", "tile_mats", "semantic", "points", "coordinate_matrices", "coordinates"):
                    setattr(adapter, name, {"retained": object()})
                adapter.capture = capture = object()
                test = self
                def attempt(owner):
                    owner.calls += 1
                    test.assertEqual(adapter.render_descriptors, {})
                    test.assertEqual(adapter.case_descriptors, {})
                    if owner.calls == 1:raise RuntimeError("Injected forwarding close refusal")
                    owner.owned["objects"].clear()
                    return dict(complete=True, remaining_owned_ids=0)
                class LegacyOwner:
                    def __init__(self):self.calls, self.owned = 0, {"objects": {11}}
                    def close(self):return attempt(self)
                class ExplicitOwner(LegacyOwner):
                    def close(self, *, preserved_ids):
                        test.assertIs(preserved_ids, preserved)
                        return attempt(self)
                adapter.owner = original_owner = LegacyOwner() if preserved is None else ExplicitOwner()
                kwargs = {"preserved_ids": preserved} if explicit else {}
                with self.assertRaisesRegex(RuntimeError, "forwarding close refusal"):
                    adapter.close(**kwargs)
                self.assertIs(adapter.owner, original_owner)
                self.assertEqual(original_owner.owned["objects"], {11})
                self.assertIs(adapter.capture, capture)
                self.assertFalse(adapter._closed)
                self.assertTrue(adapter.close(**kwargs)["complete"])
                self.assertEqual(original_owner.calls, 2)
                self.assertTrue(adapter._closed)
                self.assertIsNone(adapter.capture)
                self.assertEqual(adapter.descriptors, {})
                self.assertTrue(adapter.close(**kwargs)["already_closed"])
                self.assertEqual(original_owner.calls, 2)

    def test_frozen_records_retain_exact_prototype_anchor_and_original_assignments(self):
        records, cases, expected = self.fixture()
        record = records["joined"]
        self.assertIs(record.prototype, records["joined"].prototype)
        self.assertEqual(record.facing_anchor, "body")
        self.assertEqual(record.logical_assignments, (("body", (101,)), ("helmet", (102,))))
        self.assertIs(record.already_baked_coords_and_materials, True)
        for name,value in (("key", "other"), ("prototype", object()), ("facing_anchor", "helmet"),
                           ("logical_assignments", ()), ("already_baked_coords_and_materials", False)):
            with self.subTest(field=name), self.assertRaises(FrozenInstanceError):setattr(record, name, value)
        self.assertIs(subject.descriptor_coverage(records, cases, expected), True)
        self.assertIs(subject.descriptor_coverage(records, cases, expected), True)

    def test_coverage_refuses_near_valid_records_and_case_assignment_mismatches(self):
        records, cases, expected = self.fixture()
        joined, piece = records["joined"], records["piece"]
        faults = [
            ("wrong mapping key", dict(records, joined=replace(joined, key="wrong")), cases, expected),
            ("untyped record", dict(records, joined=NS(**vars(joined))), cases, expected),
            ("missing prototype", dict(records, joined=replace(joined, prototype=None)), cases, expected),
            ("foreign anchor", dict(records, joined=replace(joined, facing_anchor="missing")), cases, expected),
            ("unbaked", dict(records, joined=replace(joined, already_baked_coords_and_materials=False)), cases, expected),
            ("truthy flag", dict(records, joined=replace(joined, already_baked_coords_and_materials=1)), cases, expected),
            ("empty assignments", dict(records, joined=replace(joined, logical_assignments=())), cases, expected),
            ("mutable assignments", dict(records, joined=replace(joined, logical_assignments=list(joined.logical_assignments))), cases, expected),
            ("duplicate own assignment", dict(records, joined=replace(joined, logical_assignments=joined.logical_assignments*2)), cases, expected),
            ("missing case", records, dict(core=cases["core"]), expected),
            ("mutable IDs", records, dict(cases, core=list(cases["core"])), expected),
            ("unsorted IDs", records, dict(cases, core=("piece", "joined")), expected),
            ("duplicate IDs", records, dict(cases, core=("joined", "joined", "piece")), expected),
            ("unknown ID", records, dict(cases, core=("joined", "piece", "unknown")), expected),
            ("missing original", records, dict(cases, core=("joined",)), expected),
            ("wrong material identity", records, cases, dict(expected, core=(("body", (999,)),)+expected["core"][1:])),
            ("extra original", records, cases, dict(expected, core=expected["core"]+(("extra", (104,)),))),
            ("duplicate expected", records, cases, dict(expected, core=expected["core"]+(expected["core"][0],))),
            ("duplicate across records", dict(records, piece=replace(piece, facing_anchor="body", logical_assignments=(joined.logical_assignments[0],))), cases, expected),
            ("unreferenced record", dict(records, unused=subject.RenderDescriptor("unused", object(), "unused", (("unused", (104,)),))), cases, expected),
            ("float pointer", dict(records, joined=replace(joined, logical_assignments=(("body", (101.0,)), ("helmet", (102,))))), cases, expected),
            ("float expected pointer", records, cases, dict(expected, core=(("body", (101.0,)),)+expected["core"][1:])),
            ("mutable material slots", dict(records, joined=replace(joined, logical_assignments=(("body", [101]), ("helmet", (102,))))), cases, expected),
            ("missing original name", dict(records, joined=replace(joined, facing_anchor="", logical_assignments=(("", (101,)), ("helmet", (102,))))), cases, expected),
            ("negative material pointer", dict(records, piece=replace(piece, logical_assignments=(("plume", (-1,)),))), cases, expected),
            ("empty descriptor key", {"":replace(joined, key=""), "piece":piece}, dict(core=("", "piece"), other=("",)), expected),
        ]
        zero_piece = replace(piece, logical_assignments=(("plume", (0,)),))
        zero_records = dict(records, piece=zero_piece)
        zero_expected = dict(expected, core=joined.logical_assignments+zero_piece.logical_assignments)
        self.assertTrue(subject.descriptor_coverage(zero_records, cases, zero_expected))
        faults.extend([
            ("bool pointer aliasing zero", dict(records, piece=replace(piece, logical_assignments=(("plume", (False,)),))), cases, zero_expected),
            ("bool expected pointer aliasing zero", zero_records, cases,
             dict(zero_expected, core=joined.logical_assignments+(("plume", (False,)),))),
        ])
        for name,actual_records,actual_cases,actual_expected in faults:
            with self.subTest(fault=name), self.assertRaises(RuntimeError):
                subject.descriptor_coverage(actual_records, actual_cases, actual_expected)

    def test_actual_build_captures_logical_keys_before_join_and_publishes_only_after_proofs(self):
        tree = ast.parse((HERE/"occluder_join.py").read_bytes())
        owner = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "OccluderJoin")
        build = next(n for n in owner.body if isinstance(n, ast.FunctionDef) and n.name == "build")
        calls = [n for n in ast.walk(build) if isinstance(n, ast.Call)]
        capture = next(n for n in ast.walk(build) if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == "assignments" for t in n.targets))
        join = next(n for n in calls if isinstance(n.func, ast.Attribute) and n.func.attr == "_join_common")
        coverage = next(n for n in calls if isinstance(n.func, ast.Name) and n.func.id == "descriptor_coverage")
        publication = next(n for n in ast.walk(build) if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Attribute) and t.attr == "render_descriptors" for target in n.targets for t in ast.walk(target)))
        built = next(n for n in ast.walk(build) if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Attribute) and t.attr == "_built" for t in n.targets))
        self.assertEqual(ast.unparse(capture.value), "tuple(bucket)")
        self.assertLess(capture.lineno, join.lineno)
        self.assertLess(coverage.lineno, publication.lineno)
        self.assertLess(publication.lineno, built.lineno)
        self.assertEqual({n.attr for target in publication.targets for n in ast.walk(target)
                          if isinstance(n, ast.Attribute)}, {"render_descriptors", "case_descriptors"})
        for call in calls:
            if ((isinstance(call.func, ast.Name) and call.func.id == "compare_records")
                    or (isinstance(call.func, ast.Attribute) and call.func.attr == "remove")):
                self.assertLess(call.lineno, coverage.lineno)
        # Evaluate the actual joined-record constructor with no accessible source
        # objects: anchor and memberships must come from pre-join primitive keys.
        record_call = next(n for n in calls if isinstance(n.func, ast.Name) and n.func.id == "RenderDescriptor"
                           and isinstance(n.args[0], ast.Name) and n.args[0].id == "group_id")
        records, _, _ = self.fixture()
        prototype = records["joined"].prototype
        assignments = records["joined"].logical_assignments
        result = eval(compile(ast.Expression(record_call), "<actual joined record>", "eval"),
            dict(RenderDescriptor=subject.RenderDescriptor, group_id="joined", active=prototype, assignments=assignments))
        self.assertIs(result.prototype, prototype)
        self.assertEqual(result.facing_anchor, assignments[0][0])
        self.assertIs(result.logical_assignments, assignments)
        # Execute the actual final gate/publication statements. A refused proof
        # must leave both public typed maps empty, even after earlier local work.
        adapter = NS(render_descriptors={}, case_descriptors={}, _built=False)
        def refuse(*args):raise RuntimeError("Injected descriptor coverage refusal")
        statements = ast.fix_missing_locations(ast.Module(body=[ast.Expr(coverage), publication, built], type_ignores=[]))
        with self.assertRaisesRegex(RuntimeError, "coverage refusal"):
            exec(compile(statements, "<actual typed publication gate>", "exec"), dict(self=adapter,
                descriptor_coverage=refuse, records=records, verified_cases={}, expected={}))
        self.assertEqual(adapter.render_descriptors, {})
        self.assertEqual(adapter.case_descriptors, {})
        self.assertFalse(adapter._built)

    def test_failed_close_clears_typed_references_before_owner_and_keeps_retry_identity(self):
        records, cases, _ = self.fixture()
        adapter = subject.OccluderJoin.__new__(subject.OccluderJoin)
        adapter._closed = False
        adapter.render_descriptors, adapter.case_descriptors = records, cases
        for name in ("descriptors", "cache", "tile_mats", "semantic", "points", "coordinate_matrices", "coordinates"):
            setattr(adapter, name, {"retained": object()})
        adapter.capture = capture = object()
        test = self
        class Owner:
            def __init__(self):self.calls, self.owned = 0, {"objects": {11}}
            def close(self):
                self.calls += 1
                test.assertEqual(adapter.render_descriptors, {})
                test.assertEqual(adapter.case_descriptors, {})
                if self.calls == 1:raise RuntimeError("Injected owned close refusal")
                self.owned["objects"].clear()
                return dict(complete=True, remaining_owned_ids=0)
        adapter.owner = original_owner = Owner()
        with self.assertRaisesRegex(RuntimeError, "owned close refusal"):adapter.close()
        self.assertIs(adapter.owner, original_owner)
        self.assertEqual(original_owner.owned["objects"], {11})
        self.assertIs(adapter.capture, capture)
        self.assertFalse(adapter._closed)
        self.assertTrue(adapter.close()["complete"])
        self.assertIs(adapter.owner, original_owner)
        self.assertTrue(adapter._closed)
        self.assertIsNone(adapter.capture)
        self.assertEqual(adapter.descriptors, {})
        self.assertTrue(adapter.close()["already_closed"])
        self.assertEqual(original_owner.calls, 2)


class NormalDomainPartitionTests(unittest.TestCase):
    def fixture(self):
        keys = tuple((name, (index+100,)) for index,name in enumerate(("first", "second", "third", "fourth")))
        domains = ("POINT", "FACE", "POINT", "CORNER")
        parts = {}
        for key,domain in zip(keys, domains):
            obj = mesh_object()
            obj.data.normals_domain, obj.data.has_custom_normals = domain, False
            parts[key] = obj
        return keys, parts

    def test_mixed_domains_partition_without_loss_reorder_or_cross_cohort_merge(self):
        keys, parts = self.fixture()
        second = (("separate", (999,)),)
        parts[second[0]] = NS(data=NS(normals_domain="POINT"))
        cohorts = (keys, second)
        actual = subject.normal_domain_cohorts(cohorts, parts)
        self.assertEqual(actual, ((keys[0], keys[2]), (keys[1],), (keys[3],), second))
        self.assertEqual(sorted(key for cohort in actual for key in cohort), sorted(parts))
        self.assertTrue(all(len({parts[key].data.normals_domain for key in cohort}) == 1 for cohort in actual))
        homogeneous = ((keys[0], keys[2]), (keys[1],), (keys[3],))
        self.assertEqual(subject.normal_domain_cohorts(homogeneous, parts), homogeneous)
        self.assertEqual(cohorts, (keys, second))

    def test_unknown_native_domain_refuses_instead_of_guessing_or_dropping_part(self):
        keys, parts = self.fixture()
        for value in (None, "UNKNOWN", "point", 1):
            parts[keys[1]].data.normals_domain = value
            with self.subTest(domain=value), self.assertRaisesRegex(ValueError, "Unknown native normal domain"):
                subject.normal_domain_cohorts((keys,), parts)

    def test_actual_build_iterates_partition_and_diagnostics_include_domain_singletons(self):
        keys, parts = self.fixture()
        tree = ast.parse((HERE/"occluder_join.py").read_bytes())
        owner = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "OccluderJoin")
        build = next(n for n in owner.body if isinstance(n, ast.FunctionDef) and n.name == "build")
        loop = next(n for n in ast.walk(build) if isinstance(n, ast.For)
                    and isinstance(n.target, ast.Name) and n.target.id == "cohort")
        self.assertIsInstance(loop.iter, ast.Call)
        self.assertEqual(loop.iter.func.id, "normal_domain_cohorts")
        namespace = dict(self=NS(plan={"part_cohorts":(keys,)}), parts=parts,
            normal_domain_cohorts=subject.normal_domain_cohorts, normal_features=subject.normal_features,
            ordinals={key[0]:index for index,key in enumerate(keys)})
        actual = eval(compile(ast.Expression(loop.iter), "<actual build iteration>", "eval"), namespace)
        self.assertEqual(actual, ((keys[0], keys[2]), (keys[1],), (keys[3],)))
        emit = next(n for n in ast.walk(build) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                    and n.func.attr == "_emit" and n.args and isinstance(n.args[0], ast.Constant)
                    and n.args[0].value == "normal_domain_partition")
        metadata = eval(compile(ast.Expression(emit.args[1]), "<actual build diagnostics>", "eval"), namespace)
        self.assertEqual([row["name"] for row in metadata["members"]], [key[0] for key in keys])
        self.assertEqual([row["normal_features"]["domain"] for row in metadata["members"]],
                         ["POINT", "FACE", "POINT", "CORNER"])
        self.assertEqual(json.loads(json.dumps(metadata, allow_nan=False)), metadata)


class NormalFeatureDiagnosticsTests(unittest.TestCase):
    def test_native_normal_metadata_counts_are_primitive_readonly_diagnostics(self):
        obj = mesh_object()
        obj.data.normals_domain, obj.data.has_custom_normals = "CORNER", True
        for name, domain, values in (("sharp_face", "FACE", [[True]]),
                                     ("sharp_edge", "EDGE", [[True], [False], [True]])):
            obj.data.attributes[name] = NS(name=name, data_type="BOOLEAN", domain=domain,
                                           data=Data(values, "value"))
        before = {name:attr.data.values.copy() for name,attr in obj.data.attributes.items()}
        result = subject.normal_features(obj)
        self.assertEqual(result["domain"], "CORNER")
        self.assertIs(result["has_custom_normals"], True)
        self.assertEqual(result["custom_storage"], dict(type="INT16_2D", domain="CORNER", count=3))
        self.assertEqual(result["sharp_face"], dict(present=True, type="BOOLEAN", domain="FACE", true_count=1, count=1))
        self.assertEqual(result["sharp_edge"]["true_count"], 2)
        self.assertEqual((result["vertices"], result["faces"], result["corners"]), (3, 1, 3))
        self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)
        for name,values in before.items():np.testing.assert_array_equal(obj.data.attributes[name].data.values, values)

    def test_absent_and_nonboolean_sharp_storage_is_reported_without_payload_guess(self):
        obj = mesh_object()
        obj.data.normals_domain, obj.data.has_custom_normals = "POINT", False
        del obj.data.attributes["custom_normal"]
        obj.data.attributes["sharp_face"] = NS(data_type="INT", domain="FACE", data=object())
        result = subject.normal_features(obj)
        self.assertIsNone(result["custom_storage"])
        self.assertEqual(result["sharp_face"], dict(present=True, type="INT", domain="FACE"))
        self.assertEqual(result["sharp_edge"], dict(present=False, true_count=0))
        self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)


if __name__ == "__main__": unittest.main(verbosity=2)
