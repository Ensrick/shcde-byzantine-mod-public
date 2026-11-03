"""Pure controls for the finite live-shield inventory; no Blender or assets."""
import ast
from contextlib import AbstractContextManager
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace as NS
import unittest

HERE=Path(__file__).resolve().parent


def load(name,file):
    spec=importlib.util.spec_from_file_location(name,HERE/file)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


worker=load("shield_inventory_tested","shield_inventory.py")
legacy=load("shield_inventory_legacy","material_probe.py")


class RNA:
    def __init__(self,**values):
        self.__dict__.update(values)
        self.bl_rna=NS(properties=[])
        self.custom={}
    def properties(self,**types):
        self.bl_rna=NS(properties=[NS(identifier=k,type=v) for k,v in types.items()])
        return self
    def keys(self):return self.custom.keys()
    def __getitem__(self,key):return self.custom[key]


class Image(RNA):
    def __init__(self,pointer=1,*,dirty=False,source="FILE"):
        super().__init__(name="packed",source=source,type="IMAGE",alpha_mode="STRAIGHT",
            is_dirty=dirty,channels=4,is_float=False,filepath="original.png")
        self.pointer,self.size_reads,self.has_data,self.format_reads=pointer,0,False,0
        self.colorspace_settings=RNA(name="sRGB").properties(name="STRING")
        self.packed_files=[NS(packed_file=NS(size=7,data=b"payload"),filepath="original.png",view="left",tile_number=1001)]
        self.tiles=[NS(number=1001,label="UV-grid")]
        self.properties(name="STRING",source="ENUM",pixels="FLOAT",size="INT",file_format="ENUM")
    def as_pointer(self):return self.pointer
    @property
    def size(self):
        self.size_reads+=1;self.has_data=True
        return [16,32]
    @property
    def pixels(self):raise AssertionError("Pixel buffer must never be read")
    @property
    def file_format(self):
        self.format_reads+=1;self.has_data=True
        return "PNG"


class Releaser:
    def __init__(self):self.calls=[]
    def release(self,image):
        self.calls.append((image.as_pointer(),image.has_data,image.is_dirty))
        if not image.is_dirty:image.has_data=False


class Scope(AbstractContextManager):
    def __exit__(self,*args):return False
    def report(self):return {"test_only":True}


def socket(name="Color",default=(.1,.2,.3,1)):
    return RNA(name=name,identifier=name,bl_socket_idname="NodeSocketColor",
        is_linked=False,default_value=default).properties(is_linked="BOOLEAN")


def node(image=None,kind="RGB"):
    values=dict(name="Node",type=kind,bl_idname="ShaderNodeRGB",inputs=[],
        outputs=[socket()],internal_links=[],parent=None)
    if image is not None:
        values.update(type="TEX_IMAGE",bl_idname="ShaderNodeTexImage",image=image,
            interpolation="Linear",image_user=RNA(frame_offset=7).properties(frame_offset="INT"))
    result=RNA(**values).properties(type="ENUM")
    return result


def material(pointer=1,nodes=None):
    result=RNA(name="same-looking",use_nodes=True,cycles=RNA().properties(),
        node_tree=RNA(nodes=list(nodes or []),links=[]).properties(nodes="COLLECTION",links="COLLECTION"))
    result.pointer=pointer;result.as_pointer=lambda:pointer
    result.properties(use_nodes="BOOLEAN",node_tree="POINTER")
    return result


def inventory():
    releaser=Releaser();calls=[]
    native=NS(graph=lambda m:calls.append(m) or "same-graph-sha")
    result=worker.MaterialInventory(native,legacy.material_description,Scope,releaser)
    return result,releaser,calls


class InventoryTests(unittest.TestCase):
    def test_actual_material_identity_not_digest_name_dedup(self):
        subject,_,calls=inventory();a,b=material(11),material(12)
        self.assertNotEqual(subject.material(a),subject.material(b))
        self.assertEqual(subject.material(a),"m11")
        self.assertEqual(len(calls),2)
        self.assertEqual(len(subject.materials),2)
        self.assertEqual(subject.materials["m11"]["native_graph_sha256"],
                         subject.materials["m12"]["native_graph_sha256"])
        with self.assertRaisesRegex(RuntimeError,"recycled"):subject.material(material(11))

    def test_image_bytes_dimensions_once_legacy_proxy_and_immediate_release(self):
        image=Image();subject,releaser,_=inventory()
        key=subject.material(material(nodes=[node(image)]))
        row=subject.images["i1"]
        self.assertEqual(row["packed"][0]["sha256"],hashlib.sha256(b"payload").hexdigest())
        self.assertEqual(row["size"],[16,32])
        self.assertEqual(image.size_reads,1)
        self.assertEqual(image.format_reads,1)
        self.assertFalse(image.has_data)
        self.assertIn((1,True,False),releaser.calls)
        actual=subject.materials[key]
        self.assertEqual(actual["legacy_readable_description"]["nodes"][0]["image"]["size"],[16,32])
        self.assertEqual(actual["nodes"][0]["image_user"]["scalars"]["frame_offset"],7)
        self.assertEqual(row["file_format"],"PNG")
        self.assertEqual(row["packed"][0]["tile_number"],1001)
        self.assertEqual(row["tiles"],[{"number":1001,"label":"UV-grid"}])
        self.assertFalse(actual["classification"].get("transfer_qualified",False))

    def test_dirty_image_preserved_and_nonpacked_static_unknown_explicit(self):
        subject,_,_=inventory();image=Image(dirty=True)
        subject.image(image)
        self.assertTrue(image.has_data)
        self.assertTrue(subject.images["i1"]["is_dirty"])
        other=Image(2,source="GENERATED");other.packed_files=[]
        subject.image(other)
        self.assertEqual(other.size_reads,0)
        self.assertEqual(other.format_reads,0)
        self.assertTrue(subject.images["i2"]["unsupported"])

    def test_node_output_constants_unknown_subtrees_and_coordinates_recorded(self):
        n=node(kind="GROUP");n.node_tree=RNA(name="nested");n.properties(node_tree="POINTER")
        n.object=RNA(name="UV-frame",matrix_world=[[1,0],[0,1]])
        n.object.as_pointer=lambda:3
        subject,_,_=inventory();key=subject.material(material(nodes=[n]))
        actual=subject.materials[key]["nodes"][0]
        self.assertEqual(actual["outputs"][0]["default"],[.1,.2,.3,1])
        self.assertTrue(actual["unsupported_subtree"])
        self.assertEqual(actual["rna"]["references"]["node_tree"]["classification"],"unsupported_or_identity_only")
        self.assertEqual(actual["coordinate_matrix_world"],[[1,0],[0,1]])

    def test_appearance_to_actual_pair_exact_and_stable(self):
        subject,_,_=inventory();source,actual=material(1),material(2)
        self.assertEqual(subject.appearance(source,actual),("a1","m2"))
        self.assertEqual(subject.appearance(source,actual),("a1","m2"))
        with self.assertRaisesRegex(RuntimeError,"changed"):subject.appearance(source,material(3))

    def test_caps_refuse_before_bulk_work_and_image_identity_reuse(self):
        subject,_,_=inventory();m=material(nodes=[node()]*(worker.MAX_NODES+1))
        with self.assertRaisesRegex(worker.InventoryLimit,"Node/link"):subject.material(m)
        image=Image();image.packed_files[0].packed_file.size=64*1024**2+1
        with self.assertRaisesRegex(worker.InventoryLimit,"byte bound"):subject.image(image)
        image=Image();subject.image(image)
        with self.assertRaisesRegex(RuntimeError,"recycled"):subject.image(Image())
        m=material(2);subject.material(m);subject.materials={str(i):{} for i in range(worker.MAX_MATERIALS)}
        with self.assertRaisesRegex(worker.InventoryLimit,"population"):subject.material(material(99))


class BoundaryTests(unittest.TestCase):
    def test_exact_frozen60_cases_and_unknown_missing_refuse(self):
        expected={"shield_"+str(i) for i in range(60)}
        capture=NS(cases={name:{} for name in expected}|{"core":{}})
        self.assertEqual(set(worker.case_selection(capture,expected)),expected)
        capture.cases.pop("shield_0")
        with self.assertRaises(worker.InventoryLimit):worker.case_selection(capture,expected)
        capture.cases["shield_unknown"]={}
        with self.assertRaises(worker.InventoryLimit):worker.case_selection(capture,expected)

    def test_scalar_bounds_ramps_unknown_values_and_unreadable_properties(self):
        r=RNA(roughness=.7,unknown=object()).properties(roughness="FLOAT",unknown="POINTER",gone="INT")
        value=worker.properties(r)
        self.assertEqual(value["scalars"]["roughness"],.7)
        self.assertEqual(value["references"]["unknown"]["classification"],"unsupported_or_identity_only")
        self.assertEqual(value["unreadable"],{"gone":"AttributeError"})
        self.assertEqual(worker.plain(float("nan")),{"nonfinite":"nan"})
        self.assertEqual(worker.plain(object()),{"unsupported_value_type":"object"})
        with self.assertRaises(worker.InventoryLimit):worker.plain("x"*4097)
        with self.assertRaises(worker.InventoryLimit):worker.sockets([socket()]*257)
        r=RNA(elements=[NS(position=.5,color=(1,0,0,1))]).properties()
        self.assertEqual(worker.ramp(r)["elements"][0]["color"],[1,0,0,1])

    def test_mesh_foreach_digests_and_unsupported_storage_explicit(self):
        class Data(list):
            def foreach_get(self,name,target):
                values={"uv":[.25,.5,.75,1.],"value":[1,2]}[name]
                target[:]=type(target)(target.typecode,values)
        uv=NS(name="UVMap",active_render=True,active_clone=False,data=Data([0,1]))
        class Layers(list):active_index=0
        mesh=NS(polygons=[NS(material_index=1),NS(material_index=1)],vertices=[0,1],
            uv_layers=Layers([uv]),attributes=[NS(name="mask",data_type="INT",domain="POINT",data=Data([0,1])),
                NS(name="unknown",data_type="STRING",domain="POINT",data=[])])
        value=worker.mesh_description(NS(type="MESH",data=mesh,modifiers=[]))
        self.assertEqual(value["face_material_counts"],{"1":2})
        self.assertEqual(value["uv_layers"][0]["uv"]["count"],2)
        self.assertEqual(value["attributes"][1]["classification"],"unsupported_attribute_storage")
        class TooLarge:
            def __len__(self):return worker.MAX_ELEMENTS+1
            def foreach_get(self,*args):raise AssertionError("Must reject before allocating")
        with self.assertRaises(worker.InventoryLimit):worker.array_digest(TooLarge(),"uv","f",2)
        unknown=worker.mesh_description(NS(type="CURVE"))
        self.assertEqual(unknown["classification"],"unsupported_nonmesh_geometry")

    def test_aggregate_node_and_metadata_caps_fail_before_all_records_accumulate(self):
        subject,_,calls=inventory();subject.total_nodes=worker.MAX_TOTAL_NODES
        with self.assertRaisesRegex(worker.InventoryLimit,"Aggregate node"):
            subject.material(material(nodes=[node()]))
        self.assertFalse(calls)
        subject.record_bytes=worker.MAX_RECORD_BYTES-1
        with self.assertRaisesRegex(worker.InventoryLimit,"metadata byte budget"):
            subject.account({"one_more_record":"x"*100})

    def test_streaming_output_cap_preserves_partial_and_no_false_publish(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"inventory.json"
            count=worker.write_bounded(path,{"evidence":[1,2,3]})
            self.assertEqual(count,path.stat().st_size)
            self.assertEqual(json.loads(path.read_text()),{"evidence":[1,2,3]})
            with self.assertRaisesRegex(ValueError,"Preserve"):worker.write_bounded(path,{})
            path=Path(root)/"failed.json"
            with self.assertRaises(worker.InventoryLimit):worker.write_bounded(path,{"x":"a"*100},20)
            self.assertFalse(path.exists())
            self.assertLessEqual(path.with_name(path.name+".partial").stat().st_size,20)

    def test_actual_worker_gate_source_pins_no_native_draw_or_mutation(self):
        tree=ast.parse((HERE/"shield_inventory.py").read_text())
        main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="main")
        calls=[n for n in ast.walk(main) if isinstance(n,ast.Call)]
        named={ast.unparse(n.func):n.lineno for n in calls}
        gate=named["assembly.await_budget"]
        pin=named["subprocess.check_output"]
        for node in ast.walk(main):
            if isinstance(node,(ast.Import,ast.ImportFrom)):
                names=[a.name for a in node.names]
                if any(v in ("bpy","selective","load_prepared","material_description") for v in names):
                    self.assertGreater(node.lineno,gate);self.assertGreater(node.lineno,pin)
        self.assertFalse(any("snapshot" in name or "render" in name or "save_as" in name or "advance" in name
                             for name in named))
        self.assertEqual(sum(ast.unparse(n.func)=="capture.verify" for n in calls),2)
        self.assertIn("capture.materials.get",named)
        self.assertNotIn("capture.material",named)
        self.assertGreater(named["write_bounded"],max(n.lineno for n in calls if ast.unparse(n.func)=="capture.verify"))


if __name__=="__main__":unittest.main()
