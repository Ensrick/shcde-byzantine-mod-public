"""Actual pilot/adapter/codec/storage flow; native/owner boundaries are fakes."""
import copy
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import cached_catalogue_probe as subject
import cached_catalogue_export as adapter
from exact_packet_store import ExactPacketStore
from pending_packet_publications import DeferredPacketPublications
from test_cached_catalogue_export import Cap, FakeBackend, Plan
from test_compact_packet_keys import fixture, sha


class GuardedBackend(FakeBackend):
    def close(self):
        super().close();self.record["pre_close_guard_passed"]=True


class PilotTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.base=Path(self.temp.name);self.output=self.base/"output";self.scratch=self.base/"scratch"
        self.output.mkdir();self.scratch.mkdir()
        self.store=ExactPacketStore(self.output/"cache");self.sessions={};self.snapshots=[];self.caps=[]

    def runtime(self, *, load_fail=False, pool_fail=False, input_fail=False, backend_fail=False,
                backend_entry_fail=False, source_fail=False):
        def snapshot(path):
            s=fixture();s.loaded=False;s.label=path.name
            def load():
                if load_fail:raise RuntimeError("partial source load failed")
                s.loaded=True;return s
            def close():s.closed=True;return dict(complete=True,remaining_owned_ids=0)
            s.load,s.close=load,close
            if input_fail:s.bundle.verify_files=lambda:(_ for _ in ()).throw(RuntimeError("input file changed"))
            self.snapshots.append(s);return s
        def capture(s,width):
            cap=Cap(s)
            class WidthPlan(Plan):pass
            WidthPlan.width=16 if width==1024 else 15
            cap._pool_module.plan_batches=lambda *a,**k:(WidthPlan(),)
            cap.verify=lambda:dict(complete=True)
            def close():
                if pool_fail:raise RuntimeError("pool owner refused")
                cap._closed=True;return dict(complete=True,remaining_owned_ids=0)
            cap.close=close;self.caps.append(cap);return cap
        def session(*args,**kwargs):
            value=adapter.PacketCacheSession(*args,**kwargs);self.sessions[id(value.cap.input)]=value;return value
        backend_type=GuardedBackend
        if backend_fail:
            class FailingBackend(GuardedBackend):
                def close(self):raise RuntimeError("backend owner refused")
            backend_type=FailingBackend
        if backend_entry_fail:
            class EntryFailingBackend(backend_type):
                def __enter__(self):raise RuntimeError("partial backend registration failed")
            backend_type=EntryFailingBackend
        def source_bookend():
            if source_fail:raise RuntimeError("executed source changed")
            return dict(complete=True,source_files={"named_fake_source":"a"*64})
        return NS(snapshot=snapshot,capture=capture,pending=DeferredPacketPublications,session=session,
            backend=adapter.cached_backend_class(backend_type),renderer=sha("real-arm-fake-native"),
            encoder_scope=sha("native-encode"),source_ref="a"*40,source_bookend=source_bookend)

    def observed_state(self,s):return copy.deepcopy(self.sessions[id(s)].keys.render_template)

    def test_actual_cold_hit_changed_film_corruption_and_all_closures(self):
        with patch.object(adapter,"actual_render_state",side_effect=self.observed_state):
            result=subject.run_pilot(self.runtime(),self.store,self.output,self.scratch,plan_index=0)
        self.assertTrue(result["complete"],result)
        self.assertEqual([row["label"] for row in result["cases"]],["cold","hit","changed_film","corrupt"])
        self.assertEqual([row["render_calls"] for row in result["cases"]],[1,0,1,0])
        self.assertTrue(all(s.closed for s in self.snapshots))
        self.assertTrue(all(cap._closed and cap.render_backend is None for cap in self.caps))
        self.assertTrue(result["cases"][-1]["expected_corruption_refusal"]["complete"])
        self.assertEqual(result["cases"][-1]["packets"],[])
        self.assertFalse(result["cache_acceptance"]);self.assertFalse(result["fresh_unit_qualified"])
        self.assertEqual(len(result["acceptance_prerequisites"]),2)
        self.assertEqual(result["cases"][0]["packets"][0]["sha256"],result["cases"][1]["packets"][0]["sha256"])
        self.assertNotEqual(result["corruption_control"]["before_sha256"],result["corruption_control"]["after_sha256"])

    def test_partial_source_load_failure_still_closes_its_owner(self):
        result=subject.run_lifetime(self.runtime(load_fail=True),self.store,self.output/"failed",self.scratch/"failed",
            "failed",width=1024,plan_index=0,budget=subject.ObservedPacketBudget())
        self.assertFalse(result["complete"]);self.assertTrue(self.snapshots[0].closed)
        self.assertIn("partial source load",result["errors"][0]);self.assertEqual(self.caps,[])
        self.assertEqual(list(self.store.root.iterdir()),[self.store.root/"CACHE.json"])

    def test_pool_or_backend_close_failure_defers_source_and_prevents_publication(self):
        for label,options in (("pool",dict(pool_fail=True)),("backend",dict(backend_fail=True))):
            with patch.object(adapter,"actual_render_state",side_effect=self.observed_state):
                result=subject.run_lifetime(self.runtime(**options),self.store,self.output/label,self.scratch/label,
                    label,width=1024,plan_index=0,budget=subject.ObservedPacketBudget())
            self.assertFalse(result["complete"]);self.assertFalse(self.snapshots[-1].closed)
            self.assertTrue(result["cleanup_errors"])
            self.assertEqual(list(self.store.root.iterdir()),[self.store.root/"CACHE.json"])

    def test_input_bookend_failure_closes_but_never_publishes(self):
        with patch.object(adapter,"actual_render_state",side_effect=self.observed_state):
            result=subject.run_lifetime(self.runtime(input_fail=True),self.store,self.output/"input",self.scratch/"input",
                "input",width=1024,plan_index=0,budget=subject.ObservedPacketBudget())
        self.assertFalse(result["complete"]);self.assertTrue(self.snapshots[-1].closed)
        self.assertTrue(any("input file changed" in error for error in result["errors"]))
        self.assertEqual(list(self.store.root.iterdir()),[self.store.root/"CACHE.json"])

    def test_execution_source_failure_is_checked_before_first_publication(self):
        with patch.object(adapter,"actual_render_state",side_effect=self.observed_state),\
                patch.object(self.store,"publish") as publish:
            result=subject.run_lifetime(self.runtime(source_fail=True),self.store,self.output/"source",self.scratch/"source",
                "source",width=1024,plan_index=0,budget=subject.ObservedPacketBudget())
            publish.assert_not_called()
        self.assertFalse(result["complete"]);self.assertTrue(self.snapshots[-1].closed)
        self.assertTrue(any("executed source changed" in error for error in result["errors"]))

    def test_partial_backend_entry_failure_retains_object_and_defers_source_if_close_fails(self):
        result=subject.run_lifetime(self.runtime(backend_fail=True,backend_entry_fail=True),self.store,
            self.output/"entry",self.scratch/"entry","entry",width=1024,plan_index=0,budget=subject.ObservedPacketBudget())
        self.assertFalse(result["complete"]);self.assertFalse(self.snapshots[-1].closed)
        self.assertTrue(any("backend owner refused" in error for error in result["cleanup_errors"]))
        self.assertFalse(self.caps[-1]._closed)

    def test_report_is_exclusive_bounded_and_never_promotes_cache_acceptance(self):
        path=self.output/"report.json";subject.publish(path,dict(complete=False,cache_acceptance=False))
        with self.assertRaisesRegex(RuntimeError,"fresh"):subject.publish(path,dict(complete=True))
        with patch.object(subject,"MAX_REPORT",8):
            with self.assertRaisesRegex(RuntimeError,"Bounded"):subject.publish(self.output/"large.json",dict(data="x"*10))
        budget=subject.ObservedPacketBudget()
        with self.assertRaisesRegex(RuntimeError,"budget"):budget.reserve(subject.MAX_OBSERVED_PACKETS+1)

    def test_isolated_file_entry_pins_before_start_native_or_output(self):
        environment=dict(os.environ);environment.pop("PYTHONPATH",None);environment.pop("PYTHONHOME",None)
        worker=Path(subject.__file__).resolve()
        code="import runpy,sys; worker=sys.argv.pop(1); runpy.run_path(worker,run_name='__main__')"
        folder=self.base/"cold";folder.mkdir()
        run=subprocess.run([sys.executable,"-I","-B","-c",code,str(worker),"--","--source-ref","invalid",
            "--start-token",str(folder/"START.json"),"--out",str(folder/"out"),"--scratch",str(folder/"scratch"),
            "--input",str(folder/"input")],cwd=folder,env=environment,capture_output=True,text=True,timeout=20)
        self.assertNotEqual(run.returncode,0);self.assertEqual(list(folder.iterdir()),[])
        self.assertNotIn("ModuleNotFoundError",run.stderr)
        self.assertIn("A complete committed source reference is required",run.stderr)

    def test_device_scope_and_hard_job_guard_are_initial_pins_before_start(self):
        import assembly_probe
        import hybrid_batch_probe
        observed=[]
        def pin(ref,*,paths):
            observed.extend(path.name for path in paths);raise RuntimeError("stopped at initial pins")
        args=["worker","--source-ref","a"*40,"--start-token",str(self.base/"START.json"),
            "--out",str(self.base/"newout"),"--scratch",str(self.base/"newscratch"),"--input",str(self.base/"input")]
        with patch.object(sys,"argv",args),patch.object(hybrid_batch_probe,"pin_sources",pin),\
                patch.object(assembly_probe,"await_budget",side_effect=AssertionError("must not reach START")):
            with self.assertRaisesRegex(RuntimeError,"initial pins"):subject.main()
        self.assertIn("shield_frozen_render.py",observed);self.assertIn("catalogue_gpu_probe.py",observed)
        self.assertFalse((self.base/"newout").exists())


if __name__=="__main__":unittest.main()
