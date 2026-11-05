"""Pure/fake API controls; only Root qualifies actual native RNA/compositor."""
import ast
from copy import copy
import json
from pathlib import Path
import struct
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import render_postprocess_probe as subject


def node_build_fixture(directory, *, fault=None):
    """Named native boundary: context-init node scene and callback-only sockets.

    Model exact05377985 node_composite_image224-301/545-552 and rna_layer146-158;
    no native engine, ID deletion, EXR decoder or compositor is emulated here.
    """
    import cycles_callback_probe as lifecycle
    registry={"CYCLES":type("Stock",(),dict(bl_idname="CYCLES"))};events=[];serial=[100]
    def native_id(**fields):
        serial[0]+=1;return NS(as_pointer=lambda p=serial[0]:p,library=None,**fields)
    class Sockets(dict):
        def __iter__(self):return iter(self.values())
    class Engine:
        bl_rna_get_subclass_py=staticmethod(lambda name,default=None:registry.get(name,default))
        def __getattribute__(self,name):
            if name=="bl_use_postprocess":return type(self).__dict__.get(name,True)
            return object.__getattribute__(self,name)
        def register_pass(self,scene,view,name,channels,channel_id,kind):
            if fault=="missing_socket":return
            for node in scene.node_tree.nodes.values:
                if node.bl_idname=="CompositorNodeRLayers" and node.scene is scene and node.layer==view.name:
                    node.outputs[name]=NS(name=name,type="RGBA" if fault=="wrong_socket" else kind)
    factory_scene=native_id(name="Factory",render=NS(engine="CYCLES"))
    class Nodes:
        def __init__(self,tree):self.tree=tree;self.values=[]
        def clear(self):self.values.clear()
        def new(self,kind):
            events.append("new:"+kind)
            if kind=="CompositorNodeRLayers":
                class Layer:
                    bl_idname=kind;name="Render Layers";id_data=self.tree
                    layer="Factory"
                    _scene=factory_scene
                    @property
                    def scene(self):return self._scene
                    @scene.setter
                    def scene(self,value):self._scene=factory_scene if fault=="foreign_scene" else value
                    def as_pointer(self):return 999
                value=Layer();value.outputs=Sockets()
            else:
                slots=NS(clear=lambda:None,new=lambda name:None)
                value=native_id(format=NS(),file_slots=slots,inputs=[NS()])
            self.values.append(value);return value
        def get(self,name):
            value=next((x for x in self.values if getattr(x,"name",None)==name),None)
            return copy(value) if value is not None and fault=="wrapper_alias" else value
        def remove(self,node):events.append("remove:owned_layer");self.values.remove(node)
        def __iter__(self):return iter(self.values)
    def new_scene(name):
        scene=native_id(name=name,render=NS(engine=None),collection=NS(objects=NS(link=lambda obj:None)),
            frame_set=lambda value:None)
        tree=native_id(links=NS(new=lambda source,target:events.append("link")))
        tree.nodes=Nodes(tree);scene.node_tree=tree
        def update():
            events.append("requery")
            cls=registry[scene.render.engine];engine=cls();engine.bl_rna=NS(identifier=cls.bl_idname)
            engine.update_render_passes(scene,scene.view_layers[0])
        scene.view_layers=[NS(name="Owned View",update_render_passes=update)]
        return scene
    bpy=NS(types=NS(RenderEngine=Engine),utils=NS(register_class=lambda cls:registry.__setitem__(cls.bl_idname,cls)),
        data=NS(filepath="",images=[],scenes=NS(new=new_scene),cameras=NS(new=lambda name:native_id(name=name)),
            objects=NS(new=lambda name,data:native_id(name=name,data=data))))
    def setup(self,bpy,np,cycles,out):
        self.bpy,self.cycles,self.out=bpy,cycles,out;self.stock_class=cycles.CyclesRender
        self.before={kind:{} for kind in lifecycle.KINDS};self.owned={kind:[] for kind in lifecycle.KINDS};self.classes=[]
    with patch.object(lifecycle.Fixture,"__init__",setup):
        fixture=subject.make_fixture(bpy,directory,"omitted",None,True,lambda *a,**k:None)
    return fixture,events,lifecycle


def callback_fixture(declaration=None, expected=True, *, actual=True, channels=1):
    calls, registry = [], {}
    class Base:
        def __getattribute__(self, name):
            if name == "bl_use_postprocess": return actual
            return object.__getattribute__(self, name)
        def begin_result(self, *args):
            calls.append(("begin",args))
            return NS(resolution_x=4,resolution_y=4,layers=[NS(passes={
                "Combined":NS(channels=4,rect=None),subject.SCALAR:NS(channels=channels,rect=None)})])
        def end_result(self, result, *, cancel): calls.append(("end",cancel))
        def register_pass(self,*args): calls.append(("pass",args))
    owner = NS(result=dict(observations=[],render_calls=0,result_delivered=False),
        registered=lambda name:registry.get(name),at=lambda stage:calls.append(("stage",stage)))
    cls = subject.engine_class(NS(types=NS(RenderEngine=Base)),owner,"control",declaration,expected)
    registry[cls.bl_idname] = cls
    engine = cls(); engine.bl_rna = NS(identifier=cls.bl_idname); engine.resolution_x=engine.resolution_y=4
    return owner,cls,engine,calls,registry


def exr(*, pixel_type=2, width=4, compression=3, second_channel=False):
    def attr(name,kind,value):
        return name+b"\0"+kind+b"\0"+struct.pack("<I",len(value))+value
    channel=b"V\0"+struct.pack("<iB3xii",pixel_type,0,1,1)
    channels=channel+(b"X\0"+struct.pack("<iB3xii",2,0,1,1) if second_channel else b"")+b"\0"
    box=struct.pack("<4i",0,0,width-1,3)
    return b"\x76\x2f\x31\x01\x02\0\0\0"+attr(b"channels",b"chlist",channels)+attr(b"dataWindow",b"box2i",box)+\
        attr(b"displayWindow",b"box2i",box)+attr(b"compression",b"compression",bytes([compression]))+b"\0"


class RenderPostprocessProbeTests(unittest.TestCase):
    def test_equal_native_node_distinct_wrapper_passes_with_wrapper_mismatch_still_recorded(self):
        with tempfile.TemporaryDirectory() as temp:
            fixture,events,lifecycle=node_build_fixture(Path(temp),fault="wrapper_alias")
            fixture.build()
            with patch.object(lifecycle.Fixture,"close",lambda self:events.append("parent_close")):
                fixture.close()
        rows=fixture.result["owned_layer_diagnostics"]
        self.assertEqual([row["phase"] for row in rows],["build","cleanup"])
        for row in rows:
            self.assertEqual(row["actual"]["node_pointer"],row["actual"]["named_node_pointer"])
            self.assertIn(row["actual"]["node_pointer"],row["actual"]["enumerated_node_pointers"])
            self.assertFalse(row["predicates"]["named_node_wrapper_same"])
            self.assertTrue(row["predicates"]["named_node_pointer_same"])
            self.assertTrue(all(value for key,value in row["predicates"].items() if key!="named_node_wrapper_same"))
        self.assertLess(events.index("remove:owned_layer"),events.index("parent_close"))

    def test_foreign_native_pointer_tree_scene_missing_or_invalid_node_still_refuses_before_removal(self):
        for fault in ("foreign_pointer","zero_pointer","allocation_mismatch","tree","scene","missing","rna"):
            with self.subTest(fault=fault),tempfile.TemporaryDirectory() as temp:
                fixture,events,lifecycle=node_build_fixture(Path(temp),fault="wrapper_alias");fixture.build()
                node=fixture.layer;nodes=fixture.scene.node_tree.nodes
                if fault in ("foreign_pointer","zero_pointer"):
                    other=copy(node);other.as_pointer=lambda:1001 if fault=="foreign_pointer" else 0
                    nodes.values[0]=other
                if fault=="allocation_mismatch":fixture.layer_pointer=1001
                if fault=="tree":node.id_data=object()
                if fault=="scene":node._scene=NS(as_pointer=lambda:2001,name="Foreign")
                if fault=="missing":nodes.values.remove(node)
                if fault=="rna":node.bl_idname="FOREIGN"
                with patch.object(lifecycle.Fixture,"close",side_effect=AssertionError("must refuse first")):
                    with self.assertRaisesRegex(RuntimeError,"owned Render Layers"):fixture.close()
                self.assertNotIn("remove:owned_layer",events)

    def test_render_layer_binds_owned_scene_then_requeries_existing_node_before_socket_link(self):
        with tempfile.TemporaryDirectory() as temp:
            fixture,events,lifecycle=node_build_fixture(Path(temp));fixture.build()
        layer=next(n for n in fixture.scene.node_tree.nodes if n.bl_idname=="CompositorNodeRLayers")
        self.assertIs(layer.scene,fixture.scene);self.assertEqual(layer.layer,"Owned View")
        self.assertLess(events.index("new:CompositorNodeRLayers"),events.index("requery"))
        self.assertLess(events.index("requery"),events.index("link"))

    def test_wrong_scene_or_value_socket_refuses_before_link_and_does_not_delete_foreign_reference(self):
        for fault in ("foreign_scene","wrong_socket","missing_socket"):
            with self.subTest(fault=fault),tempfile.TemporaryDirectory() as temp:
                fixture,events,lifecycle=node_build_fixture(Path(temp),fault=fault)
                with self.assertRaisesRegex(RuntimeError,"owned Render Layers|scalar VALUE"):fixture.build()
                self.assertNotIn("link",events)
                if fault=="foreign_scene":
                    with patch.object(lifecycle.Fixture,"close",side_effect=AssertionError("must refuse first")):
                        with self.assertRaisesRegex(RuntimeError,"owned Render Layers"):fixture.close()
                    self.assertNotIn("remove:owned_layer",events)

    def test_owned_node_reference_is_released_before_unchanged_cleanup_and_missing_identity_refuses(self):
        with tempfile.TemporaryDirectory() as temp:
            fixture,events,lifecycle=node_build_fixture(Path(temp));fixture.build()
            with patch.object(lifecycle.Fixture,"close",lambda self:events.append("parent_close")):
                fixture.close()
            self.assertLess(events.index("remove:owned_layer"),events.index("parent_close"))
        with tempfile.TemporaryDirectory() as temp:
            fixture,events,lifecycle=node_build_fixture(Path(temp));fixture.build()
            fixture.scene.node_tree.nodes.values.clear()
            with patch.object(lifecycle.Fixture,"close",side_effect=AssertionError("must refuse first")):
                with self.assertRaisesRegex(RuntimeError,"owned Render Layers"):fixture.close()
            self.assertNotIn("remove:owned_layer",events)

    def test_three_fixed_declarations_preserve_omission_and_observe_native_value(self):
        self.assertEqual(subject.CONTROLS,(("omitted",None,True),("true",True,True),("false",False,False)))
        for declaration,expected in ((None,True),(True,True),(False,False)):
            with self.subTest(declaration=declaration):
                owner,cls,engine,calls,registry=callback_fixture(declaration,expected,actual=expected)
                self.assertEqual("bl_use_postprocess" in cls.__dict__,declaration is not None)
                cls.update_render_passes(engine,object(),object());cls.render(engine,object())
                self.assertEqual([x["actual_value"] for x in owner.result["observations"]],[expected,expected])
                self.assertEqual(calls[-1],("end",False));self.assertTrue(owner.result["result_delivered"])
                self.assertEqual(owner.result["render_calls"],1)

    def test_class_true_cannot_substitute_for_actual_false_or_nonbool(self):
        for value in (False,None,1,"True"):
            with self.subTest(value=value):
                owner,cls,engine,calls,registry=callback_fixture(True,True,actual=value)
                with self.assertRaisesRegex(RuntimeError,"instance postprocess bool"):
                    cls.render(engine,object())
                self.assertEqual(calls,[]);self.assertEqual(owner.result["render_calls"],0)

    def test_wrong_native_identity_or_registry_refuses_before_result_allocation(self):
        for fault in ("registry","rna","type"):
            owner,cls,engine,calls,registry=callback_fixture()
            if fault=="registry":registry[cls.bl_idname]=object()
            if fault=="rna":engine.bl_rna.identifier="FOREIGN"
            if fault=="type":engine=NS(bl_rna=NS(identifier=cls.bl_idname),bl_use_postprocess=True)
            with self.subTest(fault=fault),self.assertRaisesRegex(RuntimeError,"identity|registration"):
                cls.render(engine,object())
            self.assertEqual(calls,[])

    def test_wrong_dimensions_or_second_render_never_allocates_another_result(self):
        owner,cls,engine,calls,registry=callback_fixture()
        engine.resolution_x=8
        with self.assertRaisesRegex(RuntimeError,"4x4"):cls.render(engine,object())
        self.assertFalse(any(x[0]=="begin" for x in calls))
        engine.resolution_x=4;cls.render(engine,object())
        with self.assertRaisesRegex(RuntimeError,"Exactly one render"):cls.render(engine,object())
        self.assertEqual(sum(x[0]=="begin" for x in calls),1)

    def test_failed_pass_layout_cancels_result_without_delivery_ack(self):
        owner,cls,engine,calls,registry=callback_fixture(channels=4)
        with self.assertRaisesRegex(RuntimeError,"pass layout"):cls.render(engine,object())
        self.assertEqual(calls[-1],("end",True));self.assertFalse(owner.result["result_delivered"])

    def test_declaration_requires_exact_bool(self):
        for value in (0,1,"True",object()):
            with self.subTest(value=type(value).__name__),self.assertRaisesRegex(RuntimeError,"Exact bool"):
                callback_fixture(value)

    def test_actual_exr_header_checks_single_float32_scalar_zip_and_dimensions(self):
        self.assertEqual(subject.exr_header(exr()),dict(channel="V",pixel_type="FLOAT32",film=[4,4],compression="ZIP"))
        for raw in (exr(pixel_type=1),exr(width=8),exr(compression=2),exr(second_channel=True),exr()[:-4],b"bad"):
            with self.subTest(raw=raw[:16]),self.assertRaises(RuntimeError):subject.exr_header(raw)

    def test_false_control_refuses_any_output_and_true_requires_exact_membership(self):
        with tempfile.TemporaryDirectory() as temp:
            directory=Path(temp)
            self.assertIsNone(subject.scalar_file(directory,False))
            with self.assertRaisesRegex(RuntimeError,"membership"):subject.scalar_file(directory,True)
            path=directory/"scalar_0001.exr";path.write_bytes(exr())
            actual,metadata=subject.scalar_file(directory,True)
            self.assertEqual(actual,path);self.assertEqual(metadata["header"]["pixel_type"],"FLOAT32")
            with self.assertRaisesRegex(RuntimeError,"unexpectedly wrote"):subject.scalar_file(directory,False)
            (directory/"foreign").mkdir()
            with self.assertRaisesRegex(RuntimeError,"Unexpected"):subject.scalar_file(directory,True)

    def test_oversized_file_refuses_before_reading_payload(self):
        with tempfile.TemporaryDirectory() as temp:
            directory=Path(temp);(directory/"scalar_0001.exr").write_bytes(bytes(65537))
            with patch.object(Path,"read_bytes",side_effect=AssertionError("must not read")):
                with self.assertRaisesRegex(RuntimeError,"Bounded actual"):subject.scalar_file(directory,True)

    def test_controller_cleanup_always_runs_and_failure_stops_later_controls(self):
        for failure in ("run","close",None):
            closed=[];emitted=[]
            def factory(bpy,directory,label,declaration,expected,checkpoint):
                row=dict(complete=False,errors=[],cleanup_errors=[])
                def run():
                    checkpoint(row)
                    if failure=="run":raise RuntimeError("injected run failure")
                def close():
                    closed.append(label)
                    if failure=="close":raise RuntimeError("injected cleanup failure")
                    row["cleanup"]=dict(complete=True)
                return NS(result=row,run=run,close=close)
            with self.subTest(failure=failure),tempfile.TemporaryDirectory() as temp,patch.object(subject,"make_fixture",factory):
                result=subject.run_fixture(object(),Path(temp),emit=lambda row:emitted.append(json.loads(json.dumps(row))))
            self.assertEqual(result["complete"],failure is None)
            self.assertEqual(closed,["omitted","true","false"] if failure is None else ["omitted"])
            self.assertFalse(result["actual_stock_instance_observed"])
            self.assertTrue(emitted)

    def test_deadline_refusal_still_enters_cleanup_and_does_not_start_next_control(self):
        now=[0.];closed=[]
        def factory(bpy,directory,label,declaration,expected,checkpoint):
            row=dict(errors=[],cleanup_errors=[])
            def run():now[0]=21.;checkpoint(row)
            def close():
                checkpoint(row,cleanup=True);closed.append(label);row["cleanup"]=dict(complete=True)
            return NS(result=row,run=run,close=close)
        with tempfile.TemporaryDirectory() as temp,patch.object(subject,"make_fixture",factory):
            result=subject.run_fixture(object(),Path(temp),clock=lambda:now[0])
        self.assertFalse(result["complete"]);self.assertEqual(closed,["omitted"])
        self.assertIn("inner deadline",result["controls"][0]["errors"][0])

    def test_source_entry_requires_authority_then_exact_cli_start_before_bpy_or_output(self):
        tree=ast.parse(Path(subject.__file__).read_text())
        main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="main")
        calls=[(n.lineno,getattr(n.func,"id",None)) for n in ast.walk(main) if isinstance(n,ast.Call)]
        line=lambda name:next(n for n,f in calls if f==name)
        bpyline=next(n.lineno for n in ast.walk(main) if isinstance(n,ast.Import) and n.names[0].name=="bpy")
        self.assertLess(line("authorize"),line("pin_sources"));self.assertLess(line("await_budget"),bpyline)
        self.assertLess(line("await_budget"),line("pin_sources"))
        self.assertLess(line("current_memory_sampler"),line("pin_sources"))
        imports={x.name for n in ast.walk(tree) if isinstance(n,ast.Import) for x in n.names}
        self.assertTrue({"cycles","_cycles","numpy"}.isdisjoint(imports))
        self.assertNotIn("bpy",sys.modules)


if __name__=="__main__":unittest.main()
