"""Constructor seam controls; no Blender, source actor or native execution."""
import ast
import os
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import resident_full_probe as subject


class ConstructorTests(unittest.TestCase):
    def modules(self,pristine):
        class Pool: pass
        class Parent(Pool):
            full_source=True
            def __init__(self,*args,**kwargs): self.received=(args,kwargs)
        calls=[]
        def make(batch):
            calls.append(batch)
            return Parent
        batch=NS(_Pool=Pool,FullHybridFaceBatchCapture=Parent)
        return batch,NS(_capture_class=make),calls

    def test_ordinary_and_pristine_preserve_constructor_args_without_instance_patching(self):
        for enabled in (False,True):
            batch,shield,calls=self.modules(enabled)
            with patch.dict(sys.modules,hybrid_batch=batch,shield_pool=shield):
                result=subject.resident_capture_factory("item","scratch",enabled=enabled,full_inventory=True,
                    selected=None,prepared="recipe",max_contexts=32)
            self.assertEqual(result.received,(("item","scratch"),dict(selected=None,prepared="recipe",max_contexts=32)))
            self.assertEqual(len(calls),int(enabled))
            self.assertEqual(type(result).__name__,"ResidentFullPool")

    def test_invalid_inventory_subset_and_private_named_contract_refuse_before_constructor(self):
        for kwargs in (dict(full_inventory=False),dict(full_inventory=True,selected=["subset"]),dict(full_inventory=True,enabled=1)):
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):
                subject.resident_capture_factory(None,None,**kwargs)
        batch,shield,calls=self.modules(True)
        shield._capture_class=lambda renamed: batch.FullHybridFaceBatchCapture
        with patch.dict(sys.modules,hybrid_batch=batch,shield_pool=shield),self.assertRaisesRegex(RuntimeError,"contract"):
            subject.resident_capture_factory(None,None,enabled=True,full_inventory=True)


def actual_dispatch(source,*,custom,pristine):
    """Execute the actual maintained constructor assignment in a controlled boundary."""
    tree=ast.parse(source)
    main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="main")
    conditional=next(n for n in ast.walk(main) if isinstance(n,ast.If)
        and isinstance(n.test,ast.Compare) and isinstance(n.test.left,ast.Attribute)
        and n.test.left.attr=="shield_library_cache" and any(isinstance(x,ast.Assign)
            and any(isinstance(t,ast.Name) and t.id=="cap" for t in x.targets) for x in n.body))
    branch=conditional.body if pristine else conditional.orelse
    assignment=next(n for n in branch if isinstance(n,ast.Assign)
        and any(isinstance(t,ast.Name) and t.id=="cap" for t in n.targets))
    calls=[]
    def factory(label):
        def create(*args,**kwargs):
            calls.append((label,args,kwargs))
            return label
        return create
    scope=dict(capture_factory=factory("custom") if custom else None,create_shield_capture=factory("shield"),
        hybrid_batch=NS(create_capture=factory("ordinary")),item="item",scratch="scratch",prepared="recipe",
        cases=("case",),encode="encoder",stages="stages",catalog_options={},MAX_PIXELS=2**20,
        args=NS(full_inventory=True,max_contexts=32,reuse_cycle=False))
    exec(compile(ast.Module(body=[assignment],type_ignores=[]),"actual_maintained_constructor","exec"),scope)
    return calls


class DispatchHookTests(unittest.TestCase):
    def source(self):
        return Path(os.environ.get("RESIDENT_DISPATCH_SUBJECT",str(HERE/"hybrid_batch_probe.py"))).read_text(encoding="utf8")

    def test_actual_constructor_dispatch_preserves_both_defaults_and_custom_factory(self):
        for pristine in (False,True):
            for custom in (False,True):
                with self.subTest(pristine=pristine,custom=custom):
                    calls=actual_dispatch(self.source(),custom=custom,pristine=pristine)
                    self.assertEqual(len(calls),1)
                    label,args,kwargs=calls[0]
                    self.assertEqual(label,"custom" if custom else "shield" if pristine else "ordinary")
                    self.assertEqual(args,("item","scratch"))
                    self.assertIs(kwargs["full_inventory"],True)
                    self.assertIsNone(kwargs["selected"])
                    self.assertEqual(kwargs["prepared"],"recipe")
                    self.assertEqual(kwargs.get("enabled",False),pristine)

    def test_optional_factory_defaults_none_and_noncallable_refuses_before_native(self):
        tree=ast.parse(self.source())
        main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="main")
        defaults=dict(zip((n.arg for n in main.args.kwonlyargs),main.args.kw_defaults))
        self.assertIn("capture_factory",defaults)
        self.assertIsNone(ast.literal_eval(defaults["capture_factory"]))
        validation=next(n for n in main.body if isinstance(n,ast.If)
            and "capture_factory" in ast.unparse(n.test) and "callable" in ast.unparse(n.test))
        for value in (None,lambda:None,42):
            code=compile(ast.Module(body=[validation],type_ignores=[]),"actual_factory_admission","exec")
            if value==42:
                with self.assertRaises(ValueError):exec(code,dict(capture_factory=value))
            else:
                exec(code,dict(capture_factory=value))


if __name__=="__main__":
    unittest.main()
