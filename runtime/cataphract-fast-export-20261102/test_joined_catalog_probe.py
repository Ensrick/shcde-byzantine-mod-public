"""Finite fixture entry/receipt controls; real ID/RNA coverage belongs to Blender."""
import ast
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import joined_catalog_probe as probe
import hybrid_batch_probe as worker


class Tests(unittest.TestCase):
    def test_module_does_not_import_native_runtime_before_the_gate(self):
        tree=ast.parse(Path(probe.__file__).read_text())
        self.assertFalse(any(isinstance(node,ast.Import) and any(name.name in ("bpy","numpy","hybrid_batch")
            for name in node.names) for node in tree.body))
        main=next(node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name=="main")
        calls={ast.unparse(node.func):node.lineno for node in ast.walk(main) if isinstance(node,ast.Call)}
        native=min(node.lineno for node in ast.walk(main) if isinstance(node,ast.Import)
                   and any(name.name in ("bpy","numpy") for name in node.names))
        self.assertLess(calls["await_budget"],native)

    def test_bad_budget_refuses_before_any_blender_import_or_output(self):
        argv=["fixture","--","--source-ref","a"*40,"--out","unused","--start-token","unused"]
        with patch.object(sys,"argv",argv),patch.object(worker,"pin_sources",return_value={}), \
             patch.dict(sys.modules,{"assembly_probe":NS(await_budget=lambda _:2*2**30+1)}), \
             self.assertRaisesRegex(RuntimeError,"at most2GiB"):
            probe.main()

    def test_numeric_receipt_rejects_oversize_and_nonfinite_values(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"receipt.json"
            probe.publish(path,dict(complete=False,render_calls=0))
            self.assertEqual(json.loads(path.read_text())["render_calls"],0)
            with self.assertRaises(RuntimeError):probe.publish(path,dict(value="x"*(256*1024)))
            with self.assertRaises(ValueError):probe.publish(path,dict(value=float("nan")))


if __name__=="__main__":unittest.main()
