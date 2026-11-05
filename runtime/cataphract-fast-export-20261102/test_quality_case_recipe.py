"""Tiny pure/file metadata controls; no tools, packet corpus or native process."""
from copy import deepcopy
from dataclasses import FrozenInstanceError
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import quality_case_recipe as q


def digest(raw): return hashlib.sha256(raw).hexdigest()


class RecipeFixture:
    def __init__(self, base, *, phase=False):
        self.base, self.phase = base, phase
        self.case = "phase592-phase96" if phase else "slice11-phase96"
        run = "actor_phase_20261105T060000Z" if phase else "actor_slice_20261105T032401Z"
        self.run = base/run; (self.run/"numeric").mkdir(parents=True)
        self.fresh = self.run/"numeric"/("CATALOGUE_PHASE.json" if phase else "CATALOGUE_SLICE.json")
        self.supervisor = self.run/"SUPERVISION.json"
        self.fresh.write_bytes(b"{}"); self.supervisor.write_bytes(b"{}")
        self.record = dict(schema="cat-quality-case-recipe/1", recipeId=self.case,
            freshReceipt=self.fresh.relative_to(base).as_posix(), freshReceiptSha256=digest(b"{}"),
            supervisionSha256=digest(b"{}"), sourceRef="a"*40, workerSha256="b"*64)
        self.write()

    def write(self, raw=None):
        raw = json.dumps(self.record).encode() if raw is None else raw
        sha = digest(raw); root = self.base/"quality_recipes"; root.mkdir(exist_ok=True)
        self.path = root/(self.case+"-"+sha+".json"); self.path.write_bytes(raw)
        self.hold = dict(schema="cat-export-resource-safety-hold/1", active=False,
            qualityCase=dict(recipeId=self.case, sha256=sha))

    def load(self): return q.QualityCaseRecipe.from_hold(self.hold, work=self.base)

    def receipts(self):
        phase = self.phase; count, renders = (592, 24) if phase else (11, 1)
        domain = tuple((f, "part_"+str(p)) for f in range(8) for p in range(74)); selected = domain[:11]
        worker = "runtime/cataphract-fast-export-20261102/"+("catalogue_phase_probe.py" if phase else "catalogue_slice_probe.py")
        fresh = dict(schema="cat-catalogue-original-phase/1" if phase else "cat-catalogue-single-film/1",
            complete=True, experiment_complete=True, errors=[], cleanup_errors=[], complete_phase=False,
            complete_bank=False, quality_equivalence_verified=False, phase=96,
            selected_plan_indices=list(range(24)) if phase else [0], render_calls=renders, expected_views=count,
            original_plan_sha256=q.PLAN_SHA, source_ref="a"*40, source_files={worker: dict(sha256="b"*64)},
            canonical_verification=dict(calls=6, guards_skipped=0, rows=[dict(complete=True) for _ in range(6)]),
            backend=dict(complete=True, calls=renders, manager_cleanup=dict(complete=True)),
            pool_cleanup=dict(complete=True, remaining_owned_ids=0),
            source_cleanup=dict(complete=True, remaining_owned_ids=0, native_owner=dict(
                all_main_ids_users_and_incoming_exact=True, original_context_exact=True, remaining_owned_ids=0)),
            device_cleanup=dict(complete=True), input_files_before=dict(complete=True, pins={"mock": "c"*64}),
            input_files_after=dict(complete=True, pins={"mock": "c"*64}),
            packets=[dict(face=f, case=p, phase=96) for f, p in (domain if phase else selected)],
            native_sampling=dict(verified=True, samples=64, render_calls=renders, samples_per_film=64),
            complete_color_phase=phase, fresh_color_packets=count, fresh_shadow_packets=0,
            films=[dict(index=i, state="COMPLETE", packets=25 if i < 16 else 24,
                native_job=dict(sequence=i+1, render_calls=1, finish_calls=1, errors=[])) for i in range(24)] if phase else [])
        supervision = dict(schema="cat-fast-pilot-supervision/1", exitCode=0, ownedJobCloseCompleted=True,
            cleanupErrors=[], reason=None, error=None,
            argv=["Blender", "--python", str(q.ROOT/worker), "--source-ref", "a"*40,
                "--out", str(self.fresh.parent), "--start-token", str(self.run/"START")],
            sources=[dict(path=str(q.ROOT/worker), sha256="b"*64)])
        return fresh, supervision, domain, selected


class RecipeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="quality_recipe_test_", dir=q.WORK)
        self.base = Path(self.temp.name)
    def tearDown(self): self.temp.cleanup()

    def test_strict_two_cases_frozen_and_same_run_derived_paths(self):
        for phase in (False, True):
            base = self.base/("phase" if phase else "slice"); base.mkdir()
            fixture = RecipeFixture(base, phase=phase); case = fixture.load()
            self.assertEqual(case.supervision_path, case.fresh_path.parent.parent/"SUPERVISION.json")
            self.assertEqual(case.count, 592 if phase else 11)
            self.assertEqual(case.coverage["reused_companions"], 48 if phase else 629)
            self.assertEqual(case.coverage["fresh_influenced_compositions"], 13248 if phase else 2346)
            with self.assertRaises(FrozenInstanceError): case.source_ref = "d"*40
            case.validate(*fixture.receipts())

    def test_missing_active_unknown_or_extra_authority_refuses(self):
        fixture = RecipeFixture(self.base)
        bad = [dict(fixture.hold, active=True), dict(fixture.hold, qualityCase=None),
            dict(fixture.hold, qualityCase=dict(recipeId="arbitrary", sha256="c"*64)),
            dict(fixture.hold, qualityCase=dict(fixture.hold["qualityCase"], executable="bad"))]
        for hold in bad:
            with self.subTest(hold=hold), self.assertRaises(ValueError): q.QualityCaseRecipe.from_hold(hold, work=self.base)

    def test_unknown_fields_hash_types_and_unsafe_paths_refuse(self):
        fixture = RecipeFixture(self.base); original = fixture.record.copy()
        for changes in (dict(executable="bad"), dict(budget=1), dict(sourceRef="A"*40),
                dict(workerSha256=True), dict(freshReceipt="../outside.json"),
                dict(freshReceipt="C:/outside.json"), dict(freshReceipt="actor_phase_20261105T060000Z/numeric/CATALOGUE_PHASE.json"),
                dict(freshReceipt=original["freshReceipt"].replace(".json", "Xjson"))):
            fixture.record = dict(original, **changes); fixture.write()
            with self.subTest(changes=changes), self.assertRaises(ValueError): fixture.load()

    def test_duplicate_nonfinite_oversized_and_wrong_digest_refuse(self):
        fixture = RecipeFixture(self.base)
        for raw in (b'{"schema":"one","schema":"two"}', b'{"x":NaN}', b"x"*(q.MAX_RECIPE_BYTES+1)):
            fixture.write(raw)
            with self.assertRaises(ValueError): fixture.load()
        fixture.write(); fixture.path.write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "bytes changed"): fixture.load()

    def test_recipe_and_input_reparse_fences_refuse(self):
        fixture = RecipeFixture(self.base)
        with patch.object(q.Path, "lstat", return_value=type("S", (), dict(st_mode=0, st_file_attributes=0x400))()):
            with self.assertRaisesRegex(ValueError, "reparse"): fixture.load()

    def test_renew_requires_identical_current_authority_and_recipe_bookend(self):
        fixture = RecipeFixture(self.base); case = fixture.load(); case.renew(fixture.hold)
        wrong = deepcopy(fixture.hold); wrong["qualityCase"]["sha256"] = "c"*64
        with self.assertRaisesRegex(ValueError, "revoked/switched"): case.renew(wrong)
        fixture.path.write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "bookend changed"): case.bookend()

    def test_failed_incomplete_or_wrong_592_phase_never_falls_back(self):
        fixture = RecipeFixture(self.base, phase=True); case = fixture.load()
        for changes in (dict(complete=False), dict(complete_color_phase=False), dict(render_calls=23),
                dict(selected_plan_indices=[0]), dict(fresh_color_packets=11), dict(fresh_shadow_packets=48),
                dict(errors=["incomplete"]), dict(original_plan_sha256="c"*64)):
            fresh, sup, domain, selected = fixture.receipts(); fresh.update(changes)
            with self.subTest(changes=changes), self.assertRaises(ValueError): case.validate(fresh, sup, domain, selected)

    def test_receipt_source_supervisor_guard_and_owner_bindings_refuse(self):
        fixture = RecipeFixture(self.base); case = fixture.load()
        for category in ("source", "supervisor", "guard", "owner", "inputs", "bool_count", "pairs"):
            fresh, sup, domain, selected = fixture.receipts()
            if category == "source": fresh["source_ref"] = "c"*40
            if category == "supervisor": sup["sources"][0]["sha256"] = "c"*64
            if category == "guard": fresh["canonical_verification"]["rows"][0]["complete"] = False
            if category == "owner": fresh["source_cleanup"]["native_owner"]["remaining_owned_ids"] = 1
            if category == "inputs": fresh["input_files_after"] = {}
            if category == "bool_count": fresh["backend"]["calls"] = True
            if category == "pairs": fresh["packets"][0]["face"] = True
            with self.subTest(category=category), self.assertRaises(ValueError): case.validate(fresh, sup, domain, selected)

    def test_592_domain_ledger_and_shadow_scope_are_exact(self):
        fixture = RecipeFixture(self.base, phase=True); case = fixture.load()
        for category in ("missing", "duplicate", "ledger", "index_type", "shadow"):
            fresh, sup, domain, selected = fixture.receipts()
            if category == "missing": fresh["packets"].pop()
            if category == "duplicate": fresh["packets"][-1] = fresh["packets"][0]
            if category == "ledger": fresh["films"][-1]["state"] = "READBACK"
            if category == "index_type": fresh["films"][0]["index"] = False
            if category == "shadow": fresh["packets"][0]["case"] = "shadow_lamellar_long_kite"
            with self.subTest(category=category), self.assertRaises(ValueError): case.validate(fresh, sup, domain, selected)

    def test_other_run_missing_or_duplicate_output_start_arguments_refuse(self):
        fixture = RecipeFixture(self.base); case = fixture.load()
        for flag in ("--out", "--start-token"):
            for mode in ("wrong_run", "missing", "duplicate"):
                fresh, sup, domain, selected = fixture.receipts()
                index = sup["argv"].index(flag)
                if mode == "wrong_run": sup["argv"][index+1] = str(self.base/"other_run"/Path(sup["argv"][index+1]).name)
                if mode == "missing": del sup["argv"][index:index+2]
                if mode == "duplicate": sup["argv"] += [flag, sup["argv"][index+1]]
                with self.subTest(flag=flag, mode=mode), self.assertRaises(ValueError): case.validate(fresh, sup, domain, selected)


if __name__ == "__main__": unittest.main()
