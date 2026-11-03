"""Finite entry/coverage controls; codec quality is covered by reused helper tests."""
import ast
import copy
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np

import joined_pool_probe as original
import persistent_pool_probe as worker


def manifest(phases):
    return dict(complete=True,full_inventory_measured=True,representation="pbr2x",source_ref="a"*40,
        passes=[dict(phase=phase,packets=[dict(case="case_"+str(case),face=face,phase=phase,
            file=f"pass{index}/case_{case}_{face}.cly") for case in range(74) for face in range(8)])
            for index,phase in enumerate(phases)])


class Tests(unittest.TestCase):
    def test_entry_is_explicit_full_pbr_and_catalog_import_is_lazy(self):
        tree=ast.parse(Path(worker.__file__).read_text())
        self.assertFalse(any(isinstance(node,ast.Import) and any(n.name in ("bpy","numpy","persistent_join") for n in node.names)
            for node in tree.body))
        main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="main")
        factory=next(n for n in main.body if isinstance(n,ast.FunctionDef) and n.name=="factory")
        self.assertTrue(any(isinstance(n,ast.ImportFrom) and n.module=="persistent_join" for n in factory.body))
        argv=["entry","--","--out","unused"]
        with patch.object(sys,"argv",argv),self.assertRaisesRegex(RuntimeError,"full-inventory PBR2x"):
            worker.main()
        with patch.object(sys,"argv",argv+["--full-inventory","--reuse-cycle"]),self.assertRaisesRegex(RuntimeError,"single-pose"):
            worker.main()

    def test_complete_three_passes_validate_every_phase_and_compare_both96s(self):
        reference=manifest((96,));old={(row["case"],row["face"]):(Path("reference.cly"),row)
            for row in reference["passes"][0]["packets"]}
        calls=[]
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory);(out/"MANIFEST.json").write_text(json.dumps(manifest((96,97,96))))
            with patch.object(original,"manifest_rows",return_value=({"source_ref":original.REFERENCE_SOURCE},old)), \
                    patch.object(original,"read_packet",side_effect=lambda path,row,np:calls.append((path,row)) or path), \
                    patch.object(original,"compare_pair",return_value=dict(stored_fields_exact=True)):
                result=worker.compare(out,np)
        self.assertEqual([row["validated"] for row in result["passes"]],[592,592,592])
        self.assertEqual([len(row["reference_comparisons"]) for row in result["passes"]],[592,0,592])
        self.assertEqual(len(result["repeat96"]),592)
        self.assertEqual(result["repeat96_exact_stored_fields"],592)
        self.assertEqual(len(calls),3552)
        self.assertFalse(result["quality_equivalence_verified"])
        self.assertFalse(result["promoted"])

    def test_incomplete_aliased_unsafe_or_wrong_phase_manifest_refuses(self):
        valid=manifest((96,));reference=manifest((96,));old={(row["case"],row["face"]):(Path("reference.cly"),row)
            for row in reference["passes"][0]["packets"]}
        variants=[]
        for change in ("coverage","identity","path_alias","escape","wrong_phase","face_bool","not_closed"):
            data=copy.deepcopy(valid);rows=data["passes"][0]["packets"]
            if change=="coverage":rows.pop()
            elif change=="identity":rows[-1]=copy.deepcopy(rows[0])
            elif change=="path_alias":rows[-1]["file"]=rows[0]["file"]
            elif change=="escape":rows[0]["file"]="../escape.cly"
            elif change=="wrong_phase":data["passes"][0]["phase"]=97
            elif change=="face_bool":rows[0]["face"]=False
            else:data["complete"]=False
            variants.append((change,data))
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory)
            with patch.object(original,"manifest_rows",return_value=({"source_ref":original.REFERENCE_SOURCE},old)):
                for change,data in variants:
                    (out/"MANIFEST.json").write_text(json.dumps(data))
                    with self.subTest(change=change),self.assertRaises(RuntimeError):worker.compare(out,np)

    def test_observation_failures_do_not_skip_actual_persistent_arena_close(self):
        from persistent_join import PersistentJoinedRenderCatalog
        for failure in ("write","report","native_and_write"):
            with self.subTest(failure=failure):
                calls=[];native=RuntimeError("native arena cleanup failed");write=OSError("receipt failed")
                def arena_close(clients):
                    calls.append("arena.close")
                    if failure=="native_and_write":raise native
                    return dict(complete=True,remaining_owned_ids=0)
                class ActualClose(PersistentJoinedRenderCatalog):
                    def __init__(self):
                        self.capture=NS(_owned={},_slots=[],_render_calls=0,cases={},clones={})
                        self.owner=NS(close=lambda **kw:calls.append("lease.close") or dict(complete=True,remaining_owned_ids=0))
                        self.records={};self.case_ids={};self.states={};self.borrowed=dict(objects=set(),meshes=set())
                        self.requested_entries=set();self.build_receipt=None;self.phase=96;self.closed=False
                        self.external_materials={};self.arena=NS(close=arena_close)
                    def report(self):
                        if failure=="report":raise ValueError("report failed")
                        return dict(scope="fake native owner, actual persistent/catalog close methods")
                def writer(path,value):
                    if failure!="report":raise write
                observed=worker.catalog_type(ActualClose,writer,Path("unused"))()
                with self.assertRaises(BaseException) as caught:observed.close()
                self.assertEqual(calls,["lease.close","arena.close"])
                if failure=="native_and_write":
                    self.assertIsInstance(caught.exception,BaseExceptionGroup)
                    self.assertIs(caught.exception.exceptions[0],native)
                    self.assertIs(caught.exception.exceptions[1],write)
                elif failure=="write":self.assertIs(caught.exception,write)


if __name__=="__main__":unittest.main()
