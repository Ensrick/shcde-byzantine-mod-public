"""Pure fixture entry/receipt controls; Root runs actual bpy separately."""
import json
import ast
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock, patch

import shield_rna_fixture as fixture


class FixtureTests(unittest.TestCase):
    def test_historical_clone_extracts_only_one_class_method_without_top_level_execution(self):
        class Rejected(RuntimeError):pass
        helper=NS(UnsupportedLibrary=Rejected)
        source=("raise AssertionError('Never execute historical module')\n"
                "class Other:\n    def _clone(self,*a):raise AssertionError('Wrong class')\n"
                "class PristineShieldCache:\n"
                "    raise AssertionError('Never execute class body')\n"
                "    def _clone(self, source, holder):\n"
                "        if source=='bad':raise UnsupportedLibrary('Historical boundary')\n"
                "        return self,source,holder\n")
        method=fixture.historical_clone(source,helper);owner=object();holder=object()
        self.assertEqual(method(owner,"raw",holder),(owner,"raw",holder))
        with self.assertRaisesRegex(Rejected,"Historical boundary"):method(owner,"bad",holder)
        for bad in ("x=1",source+"\nclass PristineShieldCache:pass\n",source.replace("    def _clone", "    def different")):
            with self.subTest(bad=bad[-35:]),self.assertRaisesRegex(RuntimeError,"ambiguous"):
                fixture.historical_clone(bad,helper)

    def test_slot_history_fixture_has_no_asset_load_render_or_save_calls(self):
        tree=ast.parse(Path(fixture.__file__).read_text())
        history=next(node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name=="run_slot_history")
        for node in ast.walk(history):
            if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute):
                self.assertNotIn(node.func.attr,("render","open_mainfile","save_mainfile","save_as_mainfile","orphans_purge"))

    def test_historical_gate_executes_only_selected_function_and_reproduces_old_bug(self):
        class Rejected(RuntimeError): pass
        helper = NS(UnsupportedLibrary=Rejected, _properties=Mock())
        source = "raise AssertionError('Do not run top-level historical code')\n" + (
            "def _pointers(owner,bpy,allowed):\n"
            "    if isinstance(owner.rna_type,bpy.types.ID):\n"
            "        raise UnsupportedLibrary('Unknown ID dependency: rna_type')\n")
        gate = fixture.historical_pointers(source, helper)
        with self.assertRaisesRegex(Rejected, "rna_type"):
            gate(NS(rna_type=object()), NS(types=NS(ID=object)), lambda *a: False)
        helper._properties.assert_not_called()
        with self.assertRaisesRegex(RuntimeError, "ambiguous"):
            fixture.historical_pointers("x=1", helper)

    def test_schema_record_outputs_only_strict_json_primitives(self):
        schema = NS(as_pointer=lambda: 31)
        owner = NS(bl_rna=NS(properties={"rna_type":NS(is_readonly=True,fixed_type=NS(identifier="Struct"))},as_pointer=lambda:31),
                   rna_type=schema)
        owner.id_data = owner
        row = fixture.schema_record(owner, NS(types=NS(ID=object)))
        self.assertTrue(row["same_schema_pointer"])
        self.assertEqual(row["fixed_type"], "Struct")
        self.assertTrue(row["id_data_is_self"])
        self.assertEqual(json.loads(json.dumps(row, allow_nan=False)), row)

    def test_publish_refuses_non_json_nonfinite_and_oversized_receipts(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"receipt.json"
            fixture.publish(path, {"complete":False,"checks":{}})
            self.assertFalse(json.loads(path.read_text())["complete"])
            for value in (object(), float("nan"), "x"*(2**20+1)):
                with self.assertRaises((TypeError,ValueError,RuntimeError)):
                    fixture.publish(path, {"value":value})

    def test_actual_entry_checks_start_and_one_GiB_before_native_import(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); work = root/"_work"; work.mkdir()
            token = root/"START.json"
            args = ["worker", "--", "--source-ref","committed", "--start-token",str(token),
                    "--out",str(work/"out"),"--scratch",str(work/"scratch")]
            gate = Mock(side_effect=RuntimeError("hard Job not admitted"))
            pins = Mock(return_value={"source.py":"sha"})
            local_modules = {"material_probe":NS(await_start=gate),"hybrid_batch_probe":NS(pin_sources=pins)}
            original_path = list(sys.path)
            try:
                with patch.object(fixture,"ROOT",root),patch.object(sys,"argv",args),patch.dict(sys.modules,local_modules):
                    with self.assertRaisesRegex(RuntimeError,"not admitted"):
                        fixture.main()
                    gate.assert_called_once_with(token)
                    self.assertFalse((work/"out").exists())
                    gate.side_effect = None
                    token.write_text(json.dumps({"jobCommitLimitBytes":2**30+1}))
                    with self.assertRaisesRegex(RuntimeError,"at most1GiB"):
                        fixture.main()
                    self.assertFalse((work/"out").exists())
            finally:
                sys.path[:] = original_path


if __name__ == "__main__":
    unittest.main()
