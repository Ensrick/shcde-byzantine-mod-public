"""Pure/fake API controls; only Root qualifies actual native RNA/compositor."""
import ast
import json
from pathlib import Path
import struct
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import render_postprocess_probe as subject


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
