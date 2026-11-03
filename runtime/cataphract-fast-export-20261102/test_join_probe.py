"""Pure join-policy/comparator/ownership guards. Native operator is not emulated."""
import ast
import copy
import importlib.util
from pathlib import Path
from types import SimpleNamespace as NS
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("join_probe_subject", HERE/"join_probe.py")
subject = importlib.util.module_from_spec(spec); spec.loader.exec_module(subject)


def records():
    rows = {str(i):dict(position=[float(i),0.,0.],normal=[0.,0.,1.],uv={"UVMap":[i/4,.5]},
        coordinate=[i/3,.2,.3],team=.5,piece=4,material=123) for i in range(3)}
    return dict(corners=rows,triangles=[["0","1","2"]])


def node(kind, output=None, **kwargs):
    return NS(type=kind,outputs=[] if output is None else [NS(name=output,is_linked=True,links=[])],**kwargs)


def policy_object(materials=()):
    flags = {name:(0 if name == "pass_index" else False if name in ("hide_render","is_holdout","is_shadow_catcher") else True)
             for name in subject.FLAGS}
    return NS(type="MESH",parent=None,constraints=[],modifiers=[],material_slots=[NS(link="DATA") for _ in materials],
        data=NS(materials=list(materials),attributes=[],uv_layers=[NS(name="UVMap",active_render=True)]),**flags)


class ID:
    count = 10
    def __init__(self,kind,**kwargs):
        ID.count += 1
        self.pointer,self.kind,self.users,self.use_fake_user = ID.count,kind,0,False
        self.name = "id"+str(self.pointer); self.__dict__.update(kwargs)
    def as_pointer(self): return self.pointer


class Links(list):
    def __contains__(self,value):
        return any(item.name == value for item in self) if isinstance(value,str) else super().__contains__(value)
    def unlink(self,item): self.remove(item); item.users -= 1


def runtime():
    deleted = []
    class IDs(list):
        def remove(self,item,**kwargs):
            deleted.append((item.kind,item.pointer))
            if item.kind == "objects":
                if item.data: item.data.users -= 1
                for collection in item.users_collection: collection.objects.remove(item)
            if item.kind == "meshes":
                for material in item.materials: material.users -= 1
            super().remove(item)
    master = NS(children=Links())
    data = NS(**{kind:IDs() for kind in subject.KINDS},scenes=[NS(collection=master)])
    return NS(data=data,context=NS(scene=NS(collection=master))),deleted


def allocated(bpy,owner):
    collection = ID("collections",objects=Links(),children=Links()); collection.users = 1
    mesh = ID("meshes",materials=[])
    material = ID("materials"); mesh.materials.append(material); material.users = 1
    obj = ID("objects",data=mesh,users_collection=[collection]); obj.users = mesh.users = 1
    collection.objects.append(obj); bpy.context.scene.collection.children.append(collection)
    for kind,item in (("collections",collection),("objects",obj),("meshes",mesh),("materials",material)):
        getattr(bpy.data,kind).append(item); owner.add(kind,item)
    return obj,mesh,material,collection


class Tests(unittest.TestCase):
    def test_budget_and_main_keep_native_import_after_start_and_source_gate(self):
        for bad in (True,0,-1,2*2**30+1,2.0):
            with self.assertRaises(RuntimeError): subject.validate_budget(bad)
        self.assertEqual(subject.validate_budget(2*2**30),2*2**30)
        tree = ast.parse((HERE/"join_probe.py").read_bytes())
        self.assertFalse(any(isinstance(n,ast.Import) and any(a.name in ("bpy","numpy","mathutils") for a in n.names) for n in tree.body))
        main = next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name == "main")
        native_line = next(n.lineno for n in main.body if isinstance(n,ast.Import) and n.names[0].name == "bpy")
        budget_line = next(n.lineno for n in ast.walk(main) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id == "validate_budget")
        self.assertLess(budget_line,native_line)

    def test_exact_corner_properties_and_explicit_position_normal_tolerances(self):
        original = records(); self.assertTrue(subject.compare(original,copy.deepcopy(original))["passed"])
        candidate = copy.deepcopy(original); candidate["corners"]["0"]["position"][0] += 3e-6
        report = subject.compare(original,candidate)
        self.assertTrue(report["passed"]); self.assertFalse(report["world_position_and_normal_bits_exact"])
        candidate["corners"]["0"]["position"][0] += 2e-6
        self.assertFalse(subject.compare(original,candidate)["passed"])
        for field in ("uv","coordinate","team","piece","material"):
            candidate = copy.deepcopy(original); candidate["corners"]["0"][field] = "different"
            self.assertFalse(subject.compare(original,candidate)["passed"])

    def test_normal_reversal_winding_nonfinite_and_missing_corners_are_never_hidden(self):
        original = records(); reversed_normal = copy.deepcopy(original)
        reversed_normal["corners"]["0"]["normal"] = [0.,0.,-1.]
        result = subject.compare(original,reversed_normal)
        self.assertFalse(result["passed"] or result["normal_sign_preserved"])
        for kind in ("winding","missing","nonfinite"):
            candidate = copy.deepcopy(original)
            if kind == "winding": candidate["triangles"][0].reverse()
            if kind == "missing": candidate["corners"].pop("0")
            if kind == "nonfinite": candidate["corners"]["0"]["normal"][0] = float("nan")
            with self.assertRaises(RuntimeError): subject.compare(original,candidate)
        with self.assertRaises(ValueError): subject.compare(original,original,position_atol=float("inf"))

    def test_signed_zero_bit_changes_are_reported_and_uv_exactness_is_strict(self):
        original = records(); candidate = copy.deepcopy(original)
        candidate["corners"]["0"]["position"][1] = -0.0
        self.assertFalse(subject.compare(original,candidate)["world_position_and_normal_bits_exact"])
        candidate = copy.deepcopy(original); candidate["corners"]["0"]["uv"]["UVMap"][0] = -0.0
        self.assertFalse(subject.compare(original,candidate)["uv_generic_attributes_and_face_material_identity_exact"])

    def test_rigid_control_never_launders_failed_nonuniform_contract_or_bookends(self):
        cases = {label:dict(supported=label != "nonuniform",native_operator_finished=True) for label in subject.CASES}
        result = subject.case_summary(cases,True)
        self.assertTrue(result["rigid_control_supported"] and result["native_operator_supported"])
        self.assertTrue(result["positive_controls_supported"] and result["rigid_rotation_supported"]
                        and result["positive_uniform_scale_supported"])
        self.assertFalse(result["native_api_supported"] or result["nonuniform_supported"])
        cases["nonuniform"]["supported"] = True
        self.assertTrue(subject.case_summary(cases,True)["native_api_supported"])
        self.assertFalse(subject.case_summary(cases,False)["native_api_supported"])
        self.assertFalse(subject.case_summary({"rigid_control":cases["rigid_control"]},True)["native_api_supported"])
        self.assertFalse(subject.case_summary(cases,False)["positive_controls_supported"])
        cases.pop("rigid_rotation")
        self.assertFalse(subject.case_summary(cases,True)["positive_controls_supported"])

    def test_explicit_rigid_rotation_and_positive_uniform_matrices_keep_negative_original(self):
        import numpy as np
        class Matrix:
            @staticmethod
            def Translation(values):
                result = np.eye(4); result[:3,3] = values; return result
            @staticmethod
            def Rotation(angle,dimensions,axis):
                self.assertEqual(dimensions,4)
                c,s = np.cos(angle),np.sin(angle)
                result = np.eye(4)
                if axis == "Z": result[:3,:3] = [[c,-s,0],[s,c,0],[0,0,1]]
                elif axis == "Y": result[:3,:3] = [[c,0,s],[0,1,0],[-s,0,c]]
                else: self.fail("Unexpected rotation axis")
                return result
            @staticmethod
            def Diagonal(values): return np.diag(values)
        translation = subject.control_matrix(Matrix,"rigid_control")
        rotation = subject.control_matrix(Matrix,"rigid_rotation")
        uniform = subject.control_matrix(Matrix,"positive_uniform_scale")
        np.testing.assert_array_equal(translation[:3,:3],np.eye(3))
        self.assertFalse(np.array_equal(rotation[:3,:3],np.eye(3)))
        np.testing.assert_allclose(rotation[:3,:3].T@rotation[:3,:3],np.eye(3),atol=1e-15)
        np.testing.assert_allclose(np.linalg.svd(uniform[:3,:3],compute_uv=False),[1.75]*3,atol=1e-15)
        np.testing.assert_allclose(uniform[:3,:3]/1.75,rotation[:3,:3],atol=1e-15)
        self.assertGreater(np.linalg.det(rotation[:3,:3]),0)
        self.assertGreater(np.linalg.det(uniform[:3,:3]),0)
        self.assertIsNone(subject.control_matrix(Matrix,"nonuniform"))
        with self.assertRaises(ValueError): subject.control_matrix(Matrix,"unknown")

    def test_coordinate_geometry_instancer_and_reserved_attribute_policy_rejects(self):
        for n in (node("TEX_COORD","Generated"),node("TEX_COORD","Object"),node("NEW_GEOMETRY","Position"),
                  node("OBJECT_INFO","Random"),node("GROUP"),node("SCRIPT"),node("TEX_NOISE"),
                  node("AMBIENT_OCCLUSION"),node("BEVEL"),
                  node("ATTRIBUTE","Vector",attribute_type="OBJECT",attribute_name="foo"),
                  node("ATTRIBUTE","Vector",attribute_type="GEOMETRY",attribute_name="position"),
                  node("UVMAP","UV",from_instancer=True)):
            material = NS(use_nodes=True,node_tree=NS(nodes=[n]))
            self.assertTrue(subject.material_rejections(material),n.type)
        for n in (node("TEX_COORD","UV"),node("ATTRIBUTE","Vector",attribute_type="GEOMETRY",attribute_name="CAT_Native_Coord_0")):
            self.assertFalse(subject.material_rejections(NS(use_nodes=True,node_tree=NS(nodes=[n]))))
        n = node("BSDF_PRINCIPLED",inputs=[NS(name="Subsurface Weight",is_linked=False,default_value=.1)])
        self.assertTrue(subject.material_rejections(NS(use_nodes=True,node_tree=NS(nodes=[n]))))

    def test_only_reserved_depth_object_index_is_eligible(self):
        socket = NS(name="Object Index",is_linked=True,links=[])
        target = NS(type="MATH",name="CAT_Tile_Depth_Offset",operation="SUBTRACT",inputs=[object(),object()])
        socket.links.append(NS(to_node=target,to_socket=target.inputs[1]))
        material = NS(use_nodes=True,node_tree=NS(nodes=[NS(type="OBJECT_INFO",outputs=[socket])]))
        self.assertFalse(subject.material_rejections(material))
        target.operation = "ADD"; self.assertTrue(subject.material_rejections(material))

    def test_object_flags_uvs_attribute_schema_and_object_material_links_require_split(self):
        a,b = policy_object(),policy_object()
        self.assertFalse(subject.join_rejections([a,b]))
        b.visible_shadow = False; self.assertTrue(subject.join_rejections([a,b])); b.visible_shadow = True
        a.data.attributes = [NS(name="field",data_type="FLOAT",domain="POINT")]
        b.data.attributes = [NS(name="field",data_type="INT",domain="FACE")]
        self.assertTrue(subject.join_rejections([a,b]))
        b.data.attributes = []; b.data.uv_layers[0].name = "OtherUV"
        self.assertTrue(subject.join_rejections([a,b]))
        b.data.uv_layers[0].name = "UVMap"; b.material_slots = [NS(link="OBJECT")]
        self.assertTrue(subject.join_rejections([a,b]))

    def test_whole_owned_cleanup_orders_dependencies_and_is_idempotent(self):
        bpy,deleted = runtime(); owner = subject.OwnedIDs(bpy); allocated(bpy,owner)
        report = owner.close()
        self.assertEqual([kind for kind,_ in deleted],["objects","meshes","materials","collections"])
        self.assertEqual(report["remaining_owned_ids"],0)
        owner.close(); self.assertEqual(len(deleted),4)

    def test_foreign_mesh_material_and_unknown_id_refuse_before_any_delete(self):
        for kind in ("mesh","material","unknown"):
            bpy,deleted = runtime()
            foreign = ID("objects",data=None,users_collection=[]); bpy.data.objects.append(foreign)
            foreign_mesh = ID("meshes",materials=[]); bpy.data.meshes.append(foreign_mesh)
            owner = subject.OwnedIDs(bpy); obj,mesh,material,collection = allocated(bpy,owner)
            if kind == "mesh": foreign.data = mesh; mesh.users += 1
            if kind == "material": foreign_mesh.materials.append(material); material.users += 1
            if kind == "unknown": bpy.data.meshes.append(ID("meshes",materials=[]))
            with self.assertRaises(RuntimeError): owner.close()
            self.assertEqual(deleted,[])

    def test_allocation_alias_and_extra_nonobject_mesh_user_are_refused(self):
        bpy,deleted = runtime(); original = ID("meshes",materials=[]); bpy.data.meshes.append(original)
        owner = subject.OwnedIDs(bpy)
        with self.assertRaises(RuntimeError): owner.add("meshes",original)
        obj,mesh,material,collection = allocated(bpy,owner); mesh.users += 1
        with self.assertRaises(RuntimeError): owner.close()
        self.assertEqual(deleted,[])


if __name__ == "__main__": unittest.main(verbosity=2)
