"""Pure controls for the finite live-shield inventory; no Blender or assets."""
import ast
from contextlib import AbstractContextManager
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace as NS,ModuleType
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
    def props(self,**values):
        self.__dict__.update(values)
        return self.properties(**{k:"BOOLEAN" if type(v) is bool else "STRING" if type(v) is str else "INT"
                                  for k,v in values.items()})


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


def repeated_material(pointer,special=False):
    s=RNA(name="Default",identifier="Default",bl_socket_idname="NodeSocketFloat",default_value=.5).props(
        **{"metadata_"+str(i):"unchanged RNA scalar metadata value" for i in range(16)})
    n=RNA(name="Fixture",bl_idname="ShaderNodeRGB",type="RGB",inputs=[s]*12,outputs=[s],
          internal_links=[],parent=None).props(type="RGB",name="Fixture",mute=False)
    if special:
        s.default_value=-0.0
        s.props(**{**{p.identifier:getattr(s,p.identifier) for p in s.bl_rna.properties},"boolean":True,"integer":1})
        n.custom={"literal":{"ref":"m0","rna_ref":"r0","inputs_refs":["s0"]}}
    result=RNA(name="distinct-live-material",use_nodes=True,node_tree=RNA(nodes=[n]*8,links=[]),cycles=RNA())
    result.as_pointer=lambda:pointer
    return result


def repeated_inventory(module):
    return module.MaterialInventory(NS(graph=lambda value:"same-original-graph"),
        lambda value:{"readable_only":True},Scope,NS(release=lambda image:None))


def frozen_worker():
    ref="0b3f68b09cbf54792e61be957c21be723b327811"
    path="runtime/cataphract-fast-export-20261102/shield_inventory.py"
    raw=subprocess.check_output(["git","-C",str(HERE.parents[1]),"show",ref+":"+path])
    if hashlib.sha256(raw).hexdigest()!="aadf7bb513e4051f83b29ae7b053c7623574dab959587532be0131eed8d3533b":
        raise AssertionError("Failed source pin changed")
    result=ModuleType("shield_inventory_frozen_red");result.__file__=str(HERE/"shield_inventory.py")
    exec(compile(raw,result.__file__,"exec"),result.__dict__)
    return result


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
        actual=worker.expand_material(subject.materials[key],subject.metadata.rows)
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
        actual=worker.expand_material(subject.materials[key],subject.metadata.rows)["nodes"][0]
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
        attempt=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="inventory_attempt")
        self.assertEqual(sum(ast.unparse(n.func)=="capture.verify" for n in ast.walk(attempt) if isinstance(n,ast.Call)),3)
        collect=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="collect_shields")
        methods=[ast.unparse(n.func) for n in ast.walk(collect) if isinstance(n,ast.Call)]
        self.assertIn("capture.materials.get",methods)
        self.assertNotIn("capture.material",methods)
        self.assertIn("inventory_attempt",named)


class CompactRegressionTests(unittest.TestCase):
    def test_failed_source_red_then240_exact_distinct_materials_under_original_caps(self):
        old=frozen_worker();baseline=repeated_inventory(old);completed=0
        with self.assertRaisesRegex(old.InventoryLimit,"metadata byte budget"):
            for pointer in range(1,241):
                baseline.material(repeated_material(pointer));completed+=1
        self.assertEqual(completed,141)
        self.assertEqual(baseline.record_bytes,14_680_093)
        candidate=repeated_inventory(worker)
        for pointer in range(1,241):
            key=candidate.material(repeated_material(pointer,special=(pointer==240)))
            oracle=repeated_inventory(old)
            expected=oracle.materials[oracle.material(repeated_material(pointer,special=(pointer==240)))]
            expanded=worker.expand_material(candidate.materials[key],candidate.metadata.rows)
            self.assertEqual(json.dumps(expanded,sort_keys=True,allow_nan=False),
                             json.dumps(expected,sort_keys=True,allow_nan=False))
        self.assertEqual(len(candidate.materials),240)
        self.assertLess(candidate.record_bytes,worker.MAX_RECORD_BYTES)
        self.assertLess(worker.encoded_size(dict(materials=candidate.materials,metadata=candidate.metadata.rows)),worker.MAX_JSON_BYTES)
        self.assertLess(len(candidate.metadata.rows),30)
        self.assertEqual(candidate.progress()["material_identities"],240)
        self.assertTrue(candidate.progress()["largest_records"])

    def test_metadata_typed_interning_preserves_literals_and_exact_value_types(self):
        subject,_,_=inventory();pool=subject.metadata
        keys=[pool.intern("rna",v) for v in (True,1,1.0,-0.0,0.0,{"rna_ref":"d0","inputs_refs":["d1"]})]
        self.assertEqual(len(set(keys)),6)
        self.assertEqual(pool.resolve(keys[-1],"rna"),{"rna_ref":"d0","inputs_refs":["d1"]})
        with self.assertRaisesRegex(ValueError,"typed"):pool.resolve(keys[0],"socket")

    def test_all_optional_shader_fields_and_images_expand_to_original_records(self):
        def source():
            n=node(Image());n.custom={"looks_like_ref":{"rna_ref":"d0"}}
            n.color_ramp=RNA(elements=[NS(position=.4,color=(1.,.2,.3,1.))]).properties()
            n.texture_mapping=RNA(translation=(1,2,3)).properties(translation="FLOAT")
            n.color_mapping=RNA(bright=.8,color_ramp=RNA(elements=[]).properties()).properties(bright="FLOAT")
            value=material(77,[n]);value.node_tree.custom={"raw_dictionary":{"inputs_refs":["not-an-id"]}}
            return value
        old=frozen_worker()
        reference=old.MaterialInventory(NS(graph=lambda v:"native-graph"),legacy.material_description,Scope,Releaser())
        candidate=worker.MaterialInventory(NS(graph=lambda v:"native-graph"),legacy.material_description,Scope,Releaser())
        key=reference.material(source());candidate.material(source())
        self.assertEqual(json.dumps(reference.materials[key],sort_keys=True),
                         json.dumps(worker.expand_material(candidate.materials[key],candidate.metadata.rows),sort_keys=True))
        self.assertEqual(reference.images["i1"],worker.expand_image(candidate.images["i1"],candidate.metadata.rows))

    def test_logical_expansion_cap_and_wrong_reference_kind_fail(self):
        subject,_,_=inventory();subject.expanded_bytes=worker.MAX_EXPANDED_BYTES
        with self.assertRaisesRegex(worker.InventoryLimit,"logical metadata expansion"):
            subject.account_expansion({"next":"row"})
        subject,_,_=inventory()
        key=subject.material(material(1))
        row=subject.materials[key]
        subject.metadata.rows[row["rna_ref"]]["kind"]="not-rna"
        with self.assertRaisesRegex(ValueError,"typed"):worker.expand_material(row,subject.metadata.rows)

    def test_failure_receipt_original_guard_bookend_and_primary_error_preserved(self):
        subject,_,_=inventory();subject.current=dict(case="shield_01",object="source",slot=2)
        subject.account({"example":"record"},"material","m1")
        calls=[];capture=NS(verify=lambda:calls.append("guard") or {"all_original_checks":True})
        failure=worker.InventoryLimit("original metadata failure")
        def collect():raise failure
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(worker.InventoryLimit) as caught:
                worker.inventory_attempt(root,capture,subject,collect,lambda:calls.append("bookend"),
                    context={"source_ref":"pinned","hard_job_bytes":4*1024**3})
            self.assertIs(caught.exception,failure)
            report=json.loads((Path(root)/"FAILURE.json").read_text())
            self.assertEqual(calls,["guard","guard","bookend"])
            self.assertTrue(report["source_guard_equal"])
            self.assertEqual(report["stage"],"collection")
            self.assertEqual(report["source_context"]["source_ref"],"pinned")
            self.assertEqual(report["progress"]["current"]["slot"],2)
            self.assertEqual(report["progress"]["last_record"]["identity"],"m1")
            self.assertEqual(report["progress"]["categories"]["material"]["attempts"],1)
            self.assertLess((Path(root)/"FAILURE.json").stat().st_size,256*1024)

    def test_cleanup_guard_failure_does_not_replace_original_error_and_publish_failure_is_reported(self):
        subject,_,_=inventory();calls=[]
        def verify():
            calls.append("guard")
            if len(calls)>1:raise RuntimeError("close guard failed")
            return {"all_original_checks":True}
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaisesRegex(ValueError,"primary"):
                worker.inventory_attempt(root,NS(verify=verify),subject,
                    lambda:(_ for _ in ()).throw(ValueError("primary")),
                    lambda:(_ for _ in ()).throw(RuntimeError("bookend failed")))
            report=json.loads((Path(root)/"FAILURE.json").read_text())
            self.assertIn("close guard failed",report["source_guard_error"])
            self.assertIn("bookend failed",report["source_bookend_error"])
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaisesRegex(ValueError,"publication failed"):
                worker.inventory_attempt(root,NS(verify=lambda:{"pass":True}),subject,lambda:None,lambda:None,
                    lambda *_:(_ for _ in ()).throw(ValueError("publication failed")))
            report=json.loads((Path(root)/"FAILURE.json").read_text())
            self.assertEqual(report["stage"],"publication")


if __name__=="__main__":unittest.main()
