"""Offline entry/receipt controls only; no native lifecycle claim."""
import ast
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import persistent_join_probe as probe
import hybrid_batch_probe as worker


class Tests(unittest.TestCase):
    def test_only_stdlib_and_non_native_receipt_helpers_import_before_start(self):
        tree=ast.parse(Path(probe.__file__).read_text())
        for node in tree.body:
            if isinstance(node,ast.Import):
                self.assertFalse(any(name.name in ("bpy","numpy","persistent_join","hybrid_batch") for name in node.names))
        main=next(node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name=="main")
        gate=next(node.lineno for node in ast.walk(main) if isinstance(node,ast.Call) and ast.unparse(node.func)=="await_budget")
        native=next(node.lineno for node in ast.walk(main) if isinstance(node,ast.Import) and node.names[0].name=="bpy")
        self.assertLess(gate,native)

    def test_job_budget_refuses_before_native_import_or_output(self):
        argv=["fixture","--","--source-ref","a"*40,"--out","unused","--start-token","unused"]
        with patch.object(sys,"argv",argv),patch.object(worker,"pin_sources",return_value={}), \
                patch.dict(sys.modules,{"assembly_probe":NS(await_budget=lambda _:2*2**30+1)}), \
                self.assertRaisesRegex(RuntimeError,"at most2GiB"):
            probe.main()

    def test_fixture_exercises_actual_join_compile_pool_and_three_fresh_snapshots(self):
        tree=ast.parse(Path(probe.__file__).read_text())
        calls={ast.unparse(node.func) for node in ast.walk(tree) if isinstance(node,ast.Call)}
        for name in ("self._join_common","self._compile_recipe","PersistentJoinedRenderCatalog",
                "cap._stage_pool","cap._assign","cap._release_meshes","cap.render_catalog.release_pose","retire_snapshot_ids"):
            self.assertIn(name,calls)
        self.assertNotIn("recipe.prove",calls)
        self.assertNotIn("recipe.layout.gather",calls)
        self.assertIn("mesh.normals_split_custom_set",calls)
        loops=[node for node in ast.walk(tree) if isinstance(node,ast.For) and isinstance(node.iter,ast.Tuple)]
        self.assertTrue(any(ast.unparse(node.iter)=="(96, 97, 96)" for node in loops))

    def test_shared_receipt_limit_refuses_nonfinite_and_oversize(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"receipt.json"
            with self.assertRaises(ValueError):probe.publish(path,dict(value=float("nan")))
            with self.assertRaises(RuntimeError):probe.publish(path,dict(value="x"*256*1024))


if __name__=="__main__":unittest.main()
