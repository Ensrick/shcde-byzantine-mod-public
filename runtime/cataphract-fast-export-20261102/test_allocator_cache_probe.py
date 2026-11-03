"""Constructor probe decisions; no Blender, target DLL or native command runs."""
import ast
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import allocator_cache as cache
import allocator_cache_probe as probe
from test_allocator_cache import Bridge, fake_hash

ENTRYPOINT_SCRIPT = r'''
import json,pathlib,runpy,sys
root,worker,fast=map(pathlib.Path,sys.argv[1:])
assert pathlib.Path.cwd()==root
assert str(fast) not in sys.path
assert 'hybrid_batch_probe' not in sys.modules and 'material_probe' not in sys.modules
sys.argv=[str(worker),'--','--start-token','unused','--out',str(root),'--scratch',str(root),'--source-ref','a'*40]
try:
 runpy.run_path(str(worker),run_name='__main__')
except Exception as error:
 helpers={name:getattr(sys.modules.get(name),'__file__',None) for name in ('hybrid_batch_probe','material_probe')}
 result=dict(exception=type(error).__name__,message=str(error),helpers=helpers,bpy_imported='bpy' in sys.modules)
 print(json.dumps(result))
 expected=isinstance(error,ValueError) and 'Separate owned output' in str(error)
 assert expected,result
 assert all(pathlib.Path(value).parent==fast for value in helpers.values()),result
 assert not result['bpy_imported'],result
else:
 raise AssertionError('Deliberate unsafe path must refuse before START/assets')
'''


class Capture:
    def __init__(self):
        self.calls, self.fail_call = 0, None
        self.sources, self.cases = dict.fromkeys(range(170)), dict.fromkeys(range(78))
        self.images = NS(keys={})
    def verify(self):
        self.calls += 1
        if self.calls == self.fail_call:
            raise RuntimeError("fake source guard failure")
        return {probe.SOURCE_OK: True}


class Images:
    def __init__(self, *, begin_fail=False, capture_fail=False, preserved=True):
        self.begins, self.finishes, self.evictions = 0, 0, []
        self.begin_fail, self.capture_fail, self.preserved = begin_fail, capture_fail, preserved
    def begin_bookend(self):
        self.begins += 1
        if self.begin_fail:
            raise RuntimeError("fake image baseline failure")
        return dict(fake_packed_baseline=True)
    def capture(self, label, *, evict):
        self.evictions.append(evict)
        if self.capture_fail:
            raise RuntimeError("fake image capture failure")
        return dict(summary=dict(released_count=int(evict)), images=[])
    def finish_bookend(self):
        self.finishes += 1
        return dict(preserved=self.preserved)


def sampler():
    return dict(private_bytes=100, working_set_bytes=80, job_peak_commit_bytes=120)


class ProbeTests(unittest.TestCase):
    def test_real_entrypoint_from_repo_cwd_bootstraps_missing_script_directory(self):
        root, worker = probe.ROOT.resolve(), Path(probe.__file__).resolve()
        env = dict(os.environ)
        env.pop("PYTHONPATH", None)
        result = subprocess.run([sys.executable,"-I","-c",ENTRYPOINT_SCRIPT,
            str(root),str(worker),str(worker.parent)],cwd=root,env=env,text=True,capture_output=True,timeout=20)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        report=json.loads(result.stdout)
        self.assertEqual(report["exception"],"ValueError")
        self.assertFalse(report["bpy_imported"])

    def run_experiment(self, directory, *, bridge=None, images=None, cap=None, **kwargs):
        bridge, images, cap = bridge or Bridge(), images or Images(), cap or Capture()
        allocator = cache.AllocatorCache(bridge, hash_file=fake_hash)
        result = probe.experiment(cap, allocator, images, kwargs.pop("sample", sampler), directory, **kwargs)
        return result, bridge, images, cap

    def test_default_observes_without_image_eviction_or_allocator_call(self):
        with tempfile.TemporaryDirectory() as directory:
            result, bridge, images, cap = self.run_experiment(directory)
            self.assertTrue(result["complete"])
            self.assertTrue(result["command"]["default_off"])
            self.assertEqual(images.evictions, [False])
            self.assertFalse(any(call[0] == "command" for call in bridge.calls))
            self.assertEqual((cap.calls, images.begins, images.finishes), (2, 1, 1))

    def test_explicit_inactive_then_single_public_purge_preserves_bookends(self):
        for status in (0, 4):
            with self.subTest(status=status), tempfile.TemporaryDirectory() as directory:
                result, bridge, images, cap = self.run_experiment(directory,
                    bridge=Bridge(status), purge=True, image_mode="inactive")
                self.assertTrue(result["complete"])
                self.assertEqual(result["command"]["result"], status)
                self.assertEqual(images.evictions, [True])
                self.assertEqual(sum(call[0] == "command" for call in bridge.calls), 1)
                self.assertTrue((Path(directory)/"CALLING_COMMAND.json").exists())
                self.assertEqual([row["label"] for row in result["measurements"]],
                    ["before_image_policy", "after_image_policy", "after_allocator_policy"])

    def test_monitor_errors_before_or_after_call_never_skip_source_image_finally(self):
        for failure in (1, 2, 3):
            calls = []
            def sample():
                calls.append(1)
                if len(calls) == failure:
                    raise RuntimeError("fake monitor failure")
                return sampler()
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as directory:
                result, bridge, images, cap = self.run_experiment(directory, sample=sample, purge=True)
                self.assertFalse(result["complete"])
                self.assertEqual((cap.calls, images.finishes), (2, 1))
                self.assertEqual(sum(call[0] == "command" for call in bridge.calls), int(failure == 3))
                if failure == 3:
                    self.assertEqual(result["command"]["result"], 0)

    def test_native_error_and_image_or_source_errors_remain_incomplete(self):
        fixtures = [(Bridge(1), Images(), Capture()), (Bridge(), Images(capture_fail=True), Capture()),
                    (Bridge(), Images(preserved=False), Capture()), (Bridge(), Images(begin_fail=True), Capture())]
        broken = Capture(); broken.fail_call = 2
        fixtures.append((Bridge(), Images(), broken))
        for bridge, images, cap in fixtures:
            with self.subTest(bridge=bridge.result, images=vars(images)), tempfile.TemporaryDirectory() as directory:
                result, _, _, _ = self.run_experiment(directory, bridge=bridge, images=images, cap=cap, purge=True)
                self.assertFalse(result["complete"])
                self.assertTrue(result["errors"])
                self.assertEqual(cap.calls, 2)
                self.assertEqual(images.finishes, int(not images.begin_fail))

    def test_failed_precommand_breadcrumb_write_prevents_call_but_attempts_bookends(self):
        original = probe.publish
        def publish(path, value):
            if Path(path).name == "BEFORE_COMMAND.json":
                raise OSError("fake disk failure")
            return original(path, value)
        with tempfile.TemporaryDirectory() as directory, patch.object(probe, "publish", publish):
            result, bridge, images, cap = self.run_experiment(directory, purge=True)
            self.assertFalse(result["complete"])
            self.assertEqual((cap.calls, images.finishes), (2, 1))
            self.assertFalse(any(call[0] == "command" for call in bridge.calls))

    def test_start_and_hard_budget_precede_native_import_no_render_or_snapshot_calls(self):
        tree = ast.parse(Path(probe.__file__).read_text())
        calls = list(ast.walk(tree))
        self.assertFalse(any(isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and node.func.attr in ("render", "snapshot", "save_mainfile", "save_as_mainfile") for node in calls))
        main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main")
        gate = next(node for node in ast.walk(main) if isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name) and node.func.id == "await_start")
        imports = [node for node in ast.walk(main) if isinstance(node, ast.Import)
                   and any(alias.name == "bpy" for alias in node.names)]
        self.assertTrue(all(gate.lineno < node.lineno for node in imports))

    def test_oversized_invalid_job_budget_refuses_before_native_import_and_output(self):
        import hybrid_batch_probe as common
        for budget in (True, 0, probe.MAX_JOB+1, float(probe.MAX_JOB)):
            with self.subTest(budget=budget), tempfile.TemporaryDirectory() as directory:
                root = Path(directory);token = root/"START";out = root/"out"
                token.write_text(json.dumps(dict(jobCommitLimitBytes=budget)))
                args=["probe","--","--start-token",str(token),"--out",str(out),"--scratch",str(root/"scratch"),
                      "--source-ref","a"*40]
                with patch.dict(sys.modules, {"material_probe":NS(await_start=lambda path:None)}), \
                        patch.object(sys,"argv",args), \
                        patch.object(common,"validate_paths",return_value=(out,root/"scratch",root/"cache")), \
                        patch.object(common,"pin_sources",return_value={}), \
                        patch.object(common,"current_memory_sampler",side_effect=AssertionError("Budget gate must precede native sampling")):
                    with self.assertRaisesRegex(RuntimeError,"at most4GiB"):probe.main()
                self.assertFalse(out.exists())

    def test_real_main_forwards_optins_and_reports_postconstructor_monitor_failure(self):
        import hybrid_batch_probe as common
        for purge, monitor_failure, publish_failure in ((False, False, False), (True, False, False),
                                                       (True, True, False), (True, False, True)):
            with self.subTest(purge=purge, monitor_failure=monitor_failure,
                    publish_failure=publish_failure), tempfile.TemporaryDirectory() as directory:
                root = Path(directory); out, scratch, token = (root/name for name in ("out", "scratch", "START"))
                token.write_text(json.dumps(dict(jobCommitLimitBytes=probe.MAX_JOB)))
                cap, bridge, images, samples = Capture(), Bridge(), Images(), []
                allocator = cache.AllocatorCache(bridge, hash_file=fake_hash)
                def sample():
                    samples.append(1)
                    if monitor_failure and len(samples) == 3:
                        raise RuntimeError("fake postconstructor monitor failure")
                    return sampler()
                frozen = probe.HERE.parents[1]/"art/cataphract/production/full_variants_20261028"
                modules = dict(bpy=NS(app=NS(version=(4,4,0), version_string="4.4.0", build_hash=b"fake"),
                        data=NS(filepath="",scenes=[],images=[],materials=[]),context=NS(scene=NS())),
                    allocator_cache=NS(AllocatorCache=lambda boundary:allocator, WindowsModules=lambda:object()),
                    assembly_probe=NS(full_capture_class=lambda staged:lambda *a,**k:cap),
                    image_residency=NS(ImageResidency=lambda *a,**k:images),selective=NS(staged=object()),
                    source_refs=NS(load_prepared=lambda *a,**k:None),
                    view_probe=NS(verified_preparation=lambda *a,**k:({}, {"first":{"hit":True}})),
                    material_probe=NS(await_start=lambda path:None),loadout=NS(__file__=str(frozen/"loadout.py")))
                args=["probe","--","--start-token",str(token),"--out",str(out),"--scratch",str(scratch),
                      "--source-ref","a"*40]
                if purge:args += ["--purge","--image-residency","inactive"]
                original_publish = probe.publish
                def publish(path, value):
                    if publish_failure and Path(path).name == "EXPERIMENT.json":
                        raise OSError("fake final experiment publish failure")
                    return original_publish(path, value)
                with patch.dict(sys.modules,modules), patch.object(sys,"argv",args), patch.object(sys,"stdout",io.StringIO()), \
                        patch.object(probe,"publish",publish), \
                        patch.object(common,"validate_paths",return_value=(out,scratch,root/"cache")), \
                        patch.object(common,"pin_sources",return_value={}), \
                        patch.object(common,"current_memory_sampler",return_value=(sample,{})):
                    if monitor_failure or publish_failure:
                        with self.assertRaisesRegex(RuntimeError,"incomplete"):probe.main()
                    else:probe.main()
                result=json.loads((out/"RESULT.json").read_text())
                self.assertEqual(result["complete"],not (monitor_failure or publish_failure))
                self.assertEqual(sum(call[0]=="command" for call in bridge.calls),int(purge and not monitor_failure))
                if monitor_failure:
                    self.assertEqual(cap.calls,1)
                    self.assertTrue(result["pre_experiment_failure"]["packed_image_bookend_unverified"])
                    self.assertTrue(result["source_guard_after_failure"][probe.SOURCE_OK])
                elif publish_failure:
                    self.assertEqual((cap.calls,images.finishes),(3,1))
                    self.assertFalse(result["pre_experiment_failure"]["cleanup_not_attempted"])
                    self.assertTrue(result["allocator_final"]["command_attempted"])
                    self.assertEqual(result["allocator_final"]["last_command"]["result"],0)
                else:
                    self.assertEqual((cap.calls,images.finishes),(2,1))
                    self.assertEqual(images.evictions,[purge])


if __name__ == "__main__":
    unittest.main()
