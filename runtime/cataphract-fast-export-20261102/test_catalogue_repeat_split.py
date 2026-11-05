"""Candidate entry/default-mode tests; no real HOLD, GPU, native or Git work."""
import builtins
import contextlib
import hashlib
import importlib.util
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2] if HERE.name=="actor_split_source" else HERE.parents[1]
FAST=ROOT/"runtime/cataphract-fast-export-20261102"
sys.path.insert(0,str(FAST))
spec=importlib.util.spec_from_file_location("repeat_split_candidate",HERE/"catalogue_repeat_probe.py")
subject=importlib.util.module_from_spec(spec);sys.modules[spec.name]=subject;spec.loader.exec_module(subject)
subject.ROOT=ROOT


class EntryTests(unittest.TestCase):
    def test_literal_bool_and_exact_helper_sha_authority(self):
        with tempfile.TemporaryDirectory() as directory:
            helper=Path(directory)/"helper.py";helper.write_bytes(b"owned source\n")
            digest=hashlib.sha256(helper.read_bytes()).hexdigest()
            subject.validate_split_mode({},False,helper)
            subject.validate_split_mode(dict(splitAOVStock=True,splitAOVHelperSha256=digest),True,helper)
            for hold,requested in (({},True),(dict(splitAOVStock=True),False),
                (dict(splitAOVStock=1),True),(dict(splitAOVStock="true"),True),
                (dict(splitAOVStock=True,splitAOVHelperSha256="0"*64),True)):
                with self.subTest(hold=hold),self.assertRaises(RuntimeError):subject.validate_split_mode(hold,requested,helper)

    def main_case(self, *, renew_failure=False, extra=()):
        class Stop(Exception):pass
        events=[]
        def authorize(mode=False):
            events.append(("authority",mode))
            if renew_failure and len(events)==3:raise Stop("renewal refused")
            return {}
        def budget(token):
            events.append(("START",token))
            if not renew_failure:raise Stop("START withheld")
            return subject.MAX_JOB_BYTES
        def forbidden(*args,**kwargs):raise AssertionError("Work reached before renewed authority")
        original_import=builtins.__import__
        def imports(name,*args,**kwargs):
            if name in ("bpy","numpy","cycles","actor_split_aov"):raise AssertionError("Native/split import reached before authority")
            return original_import(name,*args,**kwargs)
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);token=root/"START"
            argv=["worker","--background","--factory-startup","-t","2","--python-exit-code","1",
                "--debug-cycles","--verbose","3","--python",str(Path(subject.__file__).resolve()),"--",
                "--source-ref","a"*40,"--out",str(root/"out"),"--scratch",str(root/"scratch"),"--start-token",str(token),*extra]
            with patch.object(subject,"authorize",authorize),patch.object(sys,"argv",argv), \
                patch.dict(sys.modules,dict(assembly_probe=NS(await_budget=budget))), \
                patch.object(Path,"mkdir",side_effect=forbidden),patch.object(builtins,"__import__",imports),self.assertRaises(Stop):
                subject.main()
            self.assertEqual(list(root.iterdir()),[])
        return events

    def test_default_off_and_explicit_opt_in_are_checked_before_START(self):
        self.assertEqual(self.main_case()[0],("authority",False))
        self.assertEqual(self.main_case(extra=("--split-aov-stock",))[0],("authority",True))

    def test_mode_authority_is_renewed_before_git_output_or_native_imports(self):
        events=self.main_case(renew_failure=True,extra=("--split-aov-stock",))
        self.assertEqual([value[0] for value in events],["authority","START","authority"])
        self.assertTrue(events[-1][1])

    def test_job_receipt_keeps_default_false_and_requires_true_only_for_opt_in(self):
        receipt=dict(sequence=1,render_calls=1,finish_calls=1,errors=[],diagnostic_compositor=False)
        subject.job_receipt(receipt,1)
        with self.assertRaises(RuntimeError):subject.job_receipt(receipt,1,diagnostic_compositor=True)
        receipt["diagnostic_compositor"]=True
        subject.job_receipt(receipt,1,diagnostic_compositor=True)
        with self.assertRaises(RuntimeError):subject.job_receipt(receipt,1)

    def test_missing_split_capability_refuses_before_snapshot_work(self):
        with self.assertRaisesRegex(RuntimeError,"capability"):
            subject.run_control(None,None,None,None,None,None,None,split_aov_stock=True)

    def test_opt_in_wires_two_stock_observations_and_true_receipts_before_CLYs(self):
        import numpy as np
        import test_catalogue_repeat_probe as legacy
        old_subject=legacy.subject;legacy.subject=subject
        try:value=legacy.fixture()
        finally:legacy.subject=old_subject
        capability=object()
        class Scope:
            def __init__(self):self.rows=[]
            def read_job(self,sequence,plan,direct):
                value.events.append("stock_"+str(sequence));row=dict(sequence=sequence,arithmetic_valid=True)
                self.rows.append(row);return row
        class Factory:
            def __init__(self,factory,*args):self.factory=factory
            def __call__(self,*,resident):
                base=self.factory(resident=resident)
                class Pool(base):
                    def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);self.split_aov_scope=Scope()
                    def close(self):
                        self.split_aov_cleanup=dict(complete=True);return super().close()
                return Pool
        original=value.modules["pool_readback"].DirectPoolReadback
        def backend(*args,**kwargs):
            self.assertEqual(kwargs,dict(diagnostic_compositor=True,postprocess_capability=capability))
            instance=original(*args);render=instance.render
            def observed(*args):
                fields,receipt=render(*args);receipt["diagnostic_compositor"]=True;return fields,receipt
            instance.render=observed;return instance
        value.modules["pool_readback"]=NS(DirectPoolReadback=backend)
        value.modules["actor_split_aov"]=NS(SplitPoolFactory=Factory)
        with tempfile.TemporaryDirectory() as directory,contextlib.ExitStack() as stack:
            root=Path(directory);out=root/"out";scratch=root/"scratch";out.mkdir();scratch.mkdir()
            stack.enter_context(patch.dict(sys.modules,value.modules))
            stack.enter_context(patch.object(subject.shared,"gpu_entry_check",value.gpu_entry))
            stack.enter_context(patch.object(subject,"PLAN_SHA",subject.shared.digest([subject.shared.plan_receipt(p) for p in value.plans])))
            stack.enter_context(patch.object(subject,"POINTS",value.points))
            stack.enter_context(patch.object(subject,"staged_input_witness",value.witness))
            stack.enter_context(contextlib.redirect_stderr(__import__("io").StringIO()))
            result=subject.run_control(None,np,out,scratch,lambda *a,**k:None,object(),value.sample,
                split_aov_stock=True,postprocess_capability=capability)
        self.assertTrue(result["complete"],result)
        self.assertEqual([row["sequence"] for row in result["split_aov_rows"]],[1,2])
        self.assertLess(value.events.index("job1"),value.events.index("stock_1"))
        self.assertLess(value.events.index("stock_1"),value.events.index("job2"))
        self.assertLess(value.events.index("job2"),value.events.index("stock_2"))
        self.assertLess(value.events.index("stock_2"),value.events.index("encode_A"))
        self.assertTrue(all(row["diagnostic_compositor"] for row in value.jobs))


if __name__=="__main__":unittest.main()
