"""Delegated test author buffer_peer; Root independently reviews the candidate.

Actual smoke/controller and pristine-cache paths use the documented fake Main
from test_shield_library_cache. Native library I/O, RNA evaluation, numeric
semantic extraction and packed payload reads are named controlled boundaries.
No Blender launch, native API, image decoding or source-asset write occurs.
"""
import ast
import copy
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import shield_library_cache as helper
import shield_library_smoke as smoke
from test_shield_library_cache import Environment


class ThreeLibraries(Environment):
    def __init__(self):
        super().__init__()
        self.catalogs=[dict(key=key,library="shield"+str(i)+".blend",sha256="sha"+str(i)) for i,key in enumerate(smoke.KEYS)]
        self.native.read=lambda path:{"shields":copy.deepcopy(self.catalogs)}
        self.data.images=[self.image]
        self.active_cache=None
    def sha(self,path):
        self.sha_calls.append(str(path))
        return next(row["sha256"] for row in self.catalogs if Path(path).name==row["library"])
    def append_original(self,key,holder):
        self.catalog=next(row for row in self.catalogs if row["key"]==key)
        root,parts,entry=super().append_original(key,holder)
        root["smoke_library_key"]=key
        return root,parts,entry


class SmokeTests(unittest.TestCase):
    def execute(self,*,fallback=False,mismatch=False,close_corruption=False,checkpoint_failure=False):
        env=ThreeLibraries();events=[];semantic_calls=[];calls_by_key={};corrupted=[]
        if fallback:env.qualification_fault=lambda root,board,material:board.modifiers.append(object())
        def factory(bpy,select,append,*,enabled):
            self.assertIs(bpy,env);self.assertTrue(enabled)
            candidate=helper.PristineShieldCache(bpy,select,append,enabled=enabled,stamp=env.stamp)
            env.active_cache=candidate
            if close_corruption:
                original_close=candidate.close
                def close():
                    result=original_close()
                    if not corrupted:
                        roots=[ob for ob in env.data.objects if ob.get("smoke_library_key")==smoke.KEYS[0]]
                        first=min(roots,key=lambda ob:ob.as_pointer())
                        part=next(ob for ob in env.data.objects if ob.parent is first and ob.type=="MESH")
                        part.data.vertices[0][0]=999.;corrupted.append(first.as_pointer())
                    return result
                candidate.close=close
            return candidate
        def signature(root,parts,*args):
            key=root.get("smoke_library_key")
            self.assertIsNotNone(key)
            closed=bool(env.active_cache and env.active_cache.report()["closed"])
            semantic_calls.append((root.as_pointer(),key,closed))
            calls_by_key[key]=calls_by_key.get(key,0)+1
            value=dict(key=key,vertices=[[list(v) for v in part.data.vertices] for part in parts],
                material_tints=[[slot.material.tint for slot in part.material_slots] for part in parts],
                image=env.image.as_pointer())
            if mismatch and not closed and calls_by_key[key]==2:value["vertices"][0][0][0]=123.
            return value
        def inventory(images):return [dict(pointer=image.as_pointer(),name=image.name) for image in images]
        def checkpoint(result):
            events.append(copy.deepcopy(result))
            if checkpoint_failure and len(events)==1:raise RuntimeError("Injected checkpoint failure")
        selector=NS(select=env.original_select,append=env.original_append,n=env.native)
        boundary=NS(PristineShieldCache=factory)
        with patch.object(smoke,"semantic",signature):
            result=smoke.run_smoke(env,None,selector,boundary,None,None,inventory,checkpoint)
        return result,env,events,semantic_calls

    def test_three_libraries_twice_are_exact_fresh_and_all_six_survive_close(self):
        result,env,events,calls=self.execute()
        self.assertTrue(result["complete"],result["errors"])
        report=result["cache_before_close"]
        self.assertEqual((report["logical_appends"],report["native_library_loads"],report["cache_hits"],report["keys"]),(6,3,3,3))
        self.assertEqual(report["fallback_reasons"],{})
        self.assertEqual(len(result["rows"]),3)
        self.assertTrue(all(row["fresh_objects_and_meshes"] and row["fresh_material_IDs"] for row in result["rows"]))
        after_close=[call for call in calls if call[2]]
        self.assertEqual(len(after_close),6)
        self.assertEqual({key:sum(call[1]==key for call in after_close) for key in smoke.KEYS},dict.fromkeys(smoke.KEYS,2))
        self.assertTrue(result["cases_preserved_after_close"])
        self.assertEqual(result["cleanup"]["remaining_owned_IDs"],0)
        self.assertTrue(result["cleanup"]["factory_IDs_preserved"])
        self.assertEqual((len(env.data.objects),len(env.data.meshes),len(env.data.materials)),(0,0,0))
        self.assertFalse(env.image.deleted)
        self.assertEqual(len(events),4)

    def test_unsupported_libraries_fail_closed_and_cleanup_original_append_cases(self):
        result,env,events,calls=self.execute(fallback=True)
        self.assertFalse(result["complete"])
        self.assertEqual(len(result["cache_before_close"]["fallback_reasons"]),3)
        self.assertEqual(result["cache_before_close"]["native_library_loads"],6)
        self.assertTrue(result["errors"])
        self.assertTrue(result["cleanup"]["complete"])
        self.assertEqual(result["cleanup"]["remaining_owned_IDs"],0)
        self.assertFalse(env.image.deleted)

    def test_semantic_mismatch_cannot_be_promoted_but_cleanup_still_runs(self):
        result,env,events,calls=self.execute(mismatch=True)
        self.assertFalse(result["complete"])
        self.assertFalse(result["rows"][0]["two_instances_exact"])
        self.assertTrue(result["cleanup"]["factory_IDs_preserved"])
        self.assertEqual(result["cleanup"]["remaining_owned_IDs"],0)

    def test_first_library_corruption_after_close_is_checked_not_only_last_pair(self):
        result,env,events,calls=self.execute(close_corruption=True)
        self.assertFalse(result["complete"])
        self.assertFalse(result["cases_preserved_after_close"])
        self.assertTrue(any(closed and key==smoke.KEYS[0] for _,key,closed in calls))
        self.assertEqual(result["cleanup"]["remaining_owned_IDs"],0)

    def test_checkpoint_error_remains_incomplete_with_explicit_cleanup(self):
        result,env,events,calls=self.execute(checkpoint_failure=True)
        self.assertFalse(result["complete"])
        self.assertIn("checkpoint failure",str(result["errors"]))
        self.assertTrue(result["cleanup"]["complete"])
        self.assertTrue(result["cleanup"]["factory_IDs_preserved"])
        self.assertEqual(result["cleanup"]["remaining_owned_IDs"],0)

    def test_publish_is_strict_finite_json(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"result.json"
            with self.assertRaises(ValueError):smoke.publish(path,dict(value=float("nan")))
            self.assertFalse(path.exists())
            with self.assertRaisesRegex(RuntimeError,"8MiB"):smoke.publish(path,dict(value="x"*(8*2**20)))
            self.assertFalse(path.exists())
            smoke.publish(path,dict(complete=False,reason="controlled"))
            self.assertEqual(json.loads(path.read_text()),dict(complete=False,reason="controlled"))

    def test_start_and_two_gib_cap_precede_heavy_imports_no_actor_render_or_save(self):
        tree=ast.parse(Path(smoke.__file__).read_text());main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="main")
        gate=next(n for n in ast.walk(main) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=="await_start")
        imports=[n for n in ast.walk(main) if isinstance(n,ast.Import) and any(a.name in ("bpy","numpy") for a in n.names)]
        self.assertTrue(imports and all(n.lineno>gate.lineno for n in imports))
        for node in ast.walk(tree):
            if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute):
                self.assertNotIn(node.func.attr,("render","open_mainfile","save_mainfile","save_as_mainfile","orphans_purge"))

    def test_invalid_hard_job_budget_stops_before_native_import_or_output(self):
        for budget in (True,0,2*2**30+1,float(2*2**30)):
            with self.subTest(budget=budget),tempfile.TemporaryDirectory() as directory:
                root=Path(directory);work=root/"_work";work.mkdir();out=work/"out";scratch=work/"scratch";token=work/"START"
                token.write_text(json.dumps(dict(jobCommitLimitBytes=budget)))
                argv=["smoke","--","--start-token",str(token),"--out",str(out),"--scratch",str(scratch),"--source-ref","a"*40]
                modules={"material_probe":NS(await_start=lambda path:None),"hybrid_batch_probe":NS(pin_sources=lambda *args,**kwargs:{})}
                with patch.dict(sys.modules,modules),patch.object(sys,"argv",argv),patch.object(smoke,"ROOT",root):
                    with self.assertRaisesRegex(RuntimeError,"2GiB"):smoke.main()
                self.assertFalse(out.exists())


if __name__=="__main__":unittest.main()
