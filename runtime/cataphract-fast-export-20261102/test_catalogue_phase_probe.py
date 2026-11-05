"""Real codec/shared lifecycle; native snapshot/render/query boundaries are fake."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch
import weakref

import numpy as np
from buffers import NativeFields
import catalogue_phase_probe as subject
import catalogue_slice_probe as shared
from exact_tile_materials import ExactTileMaterials
from catalogue_film_scope import FilmScope, field_receipt
from test_catalogue_slice_probe import fixture as single_fixture


def fixture(*, bad_last_plan=False, omit_last_packet=False, fail_film=None,
        exact_record_drift_at=None, wrong_exact_report=False, wrong_geometry_count=False, **options):
    value = single_fixture(**options)
    Pool = value.modules["catalogue_pool"].capture_class(resident=False)
    value.borrowed, value.stream_calls = [], []
    value.pool_options, value.exact_verifications = [], []
    original_init, original_verify = Pool.__init__, Pool.verify
    def initialize(self, snapshot, **settings):
        value.pool_options.append(dict(settings))
        original_init(self, snapshot, **settings)
        self.preserve_geometry_cohorts = settings.get("preserve_geometry_cohorts", False)
        self._exact_tile_materials, self.tile_mats = None, {}
        if settings.get("exact_tile_materials") is True:
            records = {str(i):dict(original_recipe={},settings={"value":i if i else 1},
                cycles={},custom={},full_tree={}) for i in range(6)}
            snapshot.bundle.manifest = dict(snapshot.bundle.manifest, fields=dict(materials=records))
            snapshot.loader.materials = {str(i):NS(name=str(i),as_pointer=lambda i=i:i+1) for i in range(6)}
            self._exact_tile_materials = ExactTileMaterials(records,snapshot.loader.materials)
            verify_records = self._exact_tile_materials.verify_records
            def checked(*args):
                value.exact_verifications.append(value.events.count("render_boundary"))
                return verify_records(*args)
            self._exact_tile_materials.verify_records = checked
    def verify(self):
        proof = original_verify(self)
        if self._exact_tile_materials is not None:
            self._exact_tile_materials.verify_records(self.snapshot.bundle.manifest["fields"]["materials"],self.snapshot.loader.materials)
        return proof
    def material_report(self):
        report = self._exact_tile_materials.report()
        if wrong_exact_report: report["complete_field_equality"] = False
        return report
    Pool.__init__,Pool.verify = initialize,verify
    Pool.exact_tile_material_report = material_report
    Pool.stats = lambda self:dict(owned_meshes=(188 if wrong_geometry_count else 237)
        if self.preserve_geometry_cohorts else len(self.tile_mats)+1)
    def stream(self, consume, **settings):
        value.stream_calls.append(settings["plan_indices"])
        assert settings["plan_indices"] == tuple(range(24)) and "requested" not in settings
        boxes = self._boxes(list(self.entry_views))
        for index, plan in enumerate(value.plans):
            settings["plan_validator"](index, NS(**dict(vars(plan), width=161)) if bad_last_plan and index == 23 else plan, boxes)
        reports = []
        for index, plan in enumerate(value.plans):
            self.stage("before_pool")
            if self._exact_tile_materials is not None:
                for material in self.snapshot.loader.materials.values():
                    representative=self._exact_tile_materials.representative(material)
                    self.tile_mats.setdefault(representative.as_pointer(),(object(),None))
                if exact_record_drift_at == index:
                    self.snapshot.bundle.manifest["fields"]["materials"]["0"]["settings"]["value"] = 100
            self.stage("after_pool"); self.stage("pre_render")
            value.events.append("render_boundary")
            if fail_film == index: raise RuntimeError("injected later native render failure")
            self._render_calls += 1; self.render_backend.calls += 1
            self.render_backend.record = dict(last_job=dict(sequence=index+1, render_calls=1, finish_calls=1,
                errors=[], seconds=.01, array_bytes=plan.pixels*28, extent=[plan.width, plan.height]))
            self.stage("post_render"); self.stage("after_field_read")
            rgba = np.zeros((plan.height, plan.width, 4), np.float32)
            for _, x, y in plan.placements: rgba[y+1:y+3, x+1:x+3] = [2., .5, .125, 1.]
            alpha = rgba[:, :, 3].copy()
            fields = NativeFields(rgba, alpha*np.float32(3.5), alpha, alpha*np.float32(.3))
            for array in fields: array.flags.writeable = False; value.borrowed.append(weakref.ref(array))
            settings["field_observer"](index, plan, boxes, fields)
            for ordinal, (entry, x, y) in enumerate(plan.placements):
                if omit_last_packet and index == 23 and ordinal == len(plan.placements)-1: continue
                case, face = self.entry_views[entry]; crop = rgba[y:y+4, x:x+4]
                weight = fields.weight[y:y+4, x:x+4]
                depth = np.divide(fields.aid[y:y+4, x:x+4], weight,
                    out=np.full((4, 4), np.inf, np.float32), where=weight > 0)
                team = fields.team[y:y+4, x:x+4]
                packet, info = self.encode(crop, depth, team, (2, 2)); info.update(origin=[2, 2], case=case, facing=face)
                consume(case, face, packet, info, (crop, depth, team), dict(representation="pbr2x"))
            self.stage("after_pool_release"); reports.append(dict(render_seconds=.01))
        return dict(views=sum(len(p.placements) for p in value.plans), batches=reports)
    Pool.stream_views = stream
    value.sample = lambda: dict(private_bytes=100, working_set_bytes=200,
        job_peak_commit_bytes=300, job_limit_bytes=subject.MAX_JOB_BYTES)
    return value


class PhaseTests(unittest.TestCase):
    def run_case(self, value, *, wrong_plan_authority=False, exact_tile_materials=False,
                 preserve_geometry_cohorts=False):
        with tempfile.TemporaryDirectory() as directory:
            out, scratch = Path(directory)/"out", Path(directory)/"scratch"; out.mkdir(); scratch.mkdir()
            fake_plan_sha = shared.digest([shared.plan_receipt(plan) for plan in value.plans])
            with patch.dict(sys.modules, value.modules), patch.object(shared, "gpu_entry_check", value.gpu_entry), \
                    patch.object(subject, "ORIGINAL_PLAN_SHA", "0"*64 if wrong_plan_authority else fake_plan_sha), \
                    contextlib.redirect_stderr(io.StringIO()):
                result = subject.run_phase(None, np, out, scratch, lambda *a, **k: None, object(), value.sample,
                    exact_tile_materials=exact_tile_materials, preserve_geometry_cohorts=preserve_geometry_cohorts)
            files = [p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()]
            return result, files

    def test_one_backend_one_stream_all_original24_and592_fresh_colors(self):
        value = fixture(); result, files = self.run_case(value)
        self.assertTrue(result["complete"] and result["complete_color_phase"], result)
        self.assertFalse(result["complete_phase"] or result["complete_bank"] or result["quality_equivalence_verified"])
        self.assertEqual((result["render_calls"], len(result["packets"]), len(result["films"])), (24, 592, 24))
        self.assertEqual(value.stream_calls, [tuple(range(24))])
        self.assertEqual(value.events.count("backend_constructor"), 1)
        self.assertEqual(value.events.count("backend_close"), 1)
        self.assertEqual(value.events.count("gpu_entry"), 1)
        self.assertEqual(result["canonical_verification"]["calls"], 6)
        self.assertFalse(result["exact_tile_materials_requested"] or result["exact_tile_materials_enabled"])
        self.assertNotIn("exact_tile_materials", value.pool_options[0])
        self.assertEqual(value.exact_verifications, [])
        self.assertEqual(len([p for p in files if p.endswith(".cly")]), 592)
        self.assertEqual([p for p in files if p.endswith(".npz")], ["FILM0_HDR.npz"])
        self.assertEqual({(r["case"], r["face"]) for r in result["packets"]}, set(value.pairs))

    def test_compact24film_receipts_and_borrowed_arrays_not_retained(self):
        value = fixture(); result, _ = self.run_case(value)
        for index, row in enumerate(result["films"]):
            self.assertEqual((row["index"], row["native_job"]["sequence"]), (index, index+1))
            self.assertEqual(row["state"], "COMPLETE"); self.assertEqual(len(row["fields"]), 4)
            self.assertEqual(row["raw_retained"], index == 0)
            self.assertEqual(row["memory_after_release"]["job_peak_commit_bytes"], 300)
            self.assertGreaterEqual(row["encode_seconds"], 0); self.assertGreaterEqual(row["sink_seconds"], 0)
        self.assertTrue(all(ref() is None for ref in value.borrowed))
        self.assertIn("cumulative", result["memory_scope"])

    def test_all_plans_preflight_before_any_render_and_close_owners(self):
        value = fixture(bad_last_plan=True); result, _ = self.run_case(value)
        self.assertFalse(result["complete_phase"] or result["complete"])
        self.assertNotIn("render_boundary", value.events); self.assertIn("snapshot_close", value.events)

    def test_closed_original_layout_sha_mismatch_refuses_before_gpu(self):
        value = fixture(); result, _ = self.run_case(value, wrong_plan_authority=True)
        self.assertFalse(result["complete"] or result["complete_color_phase"])
        self.assertNotIn("gpu_entry", value.events); self.assertNotIn("render_boundary", value.events)
        self.assertIn("snapshot_close", value.events)

    def test_later_render_failure_retains_truthful_partial_ledger_and_closes(self):
        value = fixture(fail_film=7); result, files = self.run_case(value)
        self.assertFalse(result["complete"] or result["complete_phase"])
        self.assertEqual(len(result["films"]), 8)
        self.assertEqual(sum(r["state"] == "COMPLETE" for r in result["films"]), 7)
        self.assertEqual((result["render_calls"], result["started_render_boundaries"]), (7, 8))
        self.assertLess(value.events.index("backend_close"), value.events.index("pool_close"))
        self.assertLess(value.events.index("pool_close"), value.events.index("snapshot_close"))
        self.assertEqual(len([p for p in files if p.endswith(".npz")]), 1)

    def test_missing_last_packet_cannot_complete_phase(self):
        result, _ = self.run_case(fixture(omit_last_packet=True))
        self.assertFalse(result["complete_phase"] or result["complete"])

    def test_unacknowledged_backend_blocks_pool_and_source_close(self):
        value = fixture(backend_close_failure=True); result, _ = self.run_case(value)
        self.assertFalse(result["complete_phase"] or result["complete"])
        self.assertNotIn("pool_close", value.events); self.assertNotIn("snapshot_close", value.events)

    def test_foreign_pool_user_blocks_source_close(self):
        value = fixture(pool_close_failure=True); result, _ = self.run_case(value)
        self.assertFalse(result["complete_phase"] or result["complete"]); self.assertNotIn("snapshot_close", value.events)

    def test_input_bookend_failure_resets_phase_complete(self):
        result, _ = self.run_case(fixture(exit_files_failure=True))
        self.assertFalse(result["complete_phase"] or result["complete"])

    def test_phase_budget_is_forecast_not_unconditional_lossless_bound(self):
        result, _ = self.run_case(fixture())
        budget = result["packet_budget_forecast"]
        self.assertEqual(budget["actual_hard_budget_bytes"], 32*2**20)
        self.assertIn("not a worst-case", budget["scope"])

    def test_actual_packet_cap_stops_before_oversized_write_without_quality_change(self):
        with patch.object(FilmScope, "packet_budget", property(lambda self: 100)):
            result, files = self.run_case(fixture())
        self.assertFalse(result["complete"] or result["complete_color_phase"])
        self.assertGreater(result["fresh_color_packets"], 0)
        self.assertLess(result["fresh_color_packets"], 25)
        self.assertEqual(result["render_calls"], 1)
        self.assertEqual(result["render_policy"]["samples"], 64)
        self.assertEqual(len([p for p in files if p.endswith(".cly")]), result["fresh_color_packets"])

    def test_opt_in_uses_existing_interner_and_proves_records_for_all24_without_more_native_guards(self):
        value=fixture();result,_=self.run_case(value,exact_tile_materials=True)
        self.assertTrue(result['complete'] and result['complete_color_phase'],result)
        self.assertTrue(result['exact_tile_materials_requested'] and result['exact_tile_materials_enabled'])
        self.assertIs(value.pool_options[0]['exact_tile_materials'],True)
        self.assertEqual(result['exact_material_film_proofs'],24)
        self.assertEqual(result['canonical_verification']['calls'],6)
        self.assertEqual(len(value.exact_verifications),27)  # Three unchanged pool guards plus24 supplemental registry proofs.
        self.assertEqual((result['render_calls'],len(result['packets']),len(result['films'])),(24,592,24))
        report=result['exact_tile_materials_report']
        self.assertEqual((report['source_materials'],report['unique_field_records'],report['requested_source_materials'],
            report['requested_derived_materials'],report['saved_derivative_copies']),(6,5,6,5,1))
        for row in result['films']:
            self.assertTrue(row['exact_material_records']['proof']['complete'])
            self.assertEqual(row['exact_material_records']['proof']['checked_materials'],6)
            self.assertEqual((row['derived_material_ids'],row['mesh_palette_cohorts']),(5,6))
        self.assertFalse(result['quality_equivalence_verified'] or result['complete_phase'] or result['complete_bank'])

    def test_opt_in_complete_record_drift_refuses_later_render_and_retains_guard_failure(self):
        value=fixture(exact_record_drift_at=7);result,_=self.run_case(value,exact_tile_materials=True)
        self.assertFalse(result['complete'] or result['complete_color_phase'])
        self.assertEqual((result['render_calls'],value.events.count('render_boundary')),(7,7))
        self.assertIn('Complete canonical material record changed',str(result['errors'])+str(result['cleanup_errors']))
        self.assertNotIn('snapshot_close',value.events)

    def test_opt_in_wrong_actual_helper_report_refuses_before_gpu_or_render(self):
        value=fixture(wrong_exact_report=True);result,_=self.run_case(value,exact_tile_materials=True)
        self.assertFalse(result['complete'])
        self.assertNotIn('gpu_entry',value.events);self.assertNotIn('render_boundary',value.events)
        self.assertIn('snapshot_close',value.events)

    def test_opt_in_partial_render_failure_keeps_truthful_mode_and_cleanup_order(self):
        value=fixture(fail_film=7);result,_=self.run_case(value,exact_tile_materials=True)
        self.assertTrue(result['exact_tile_materials_requested'] and result['exact_tile_materials_enabled'])
        self.assertFalse(result['complete'])
        self.assertEqual((result['render_calls'],result['exact_material_film_proofs']),(7,8))
        self.assertLess(value.events.index('backend_close'),value.events.index('pool_close'))
        self.assertLess(value.events.index('pool_close'),value.events.index('snapshot_close'))

    def test_material_only_control_forwards_flag_and_requires_actual_complete237_receipt(self):
        value=fixture();result,_=self.run_case(value,exact_tile_materials=True,preserve_geometry_cohorts=True)
        self.assertTrue(result['complete'],result)
        self.assertTrue(result['preserve_geometry_cohorts_requested'] and result['preserve_geometry_cohorts_enabled'])
        self.assertTrue(value.pool_options[0]['exact_tile_materials'] and value.pool_options[0]['preserve_geometry_cohorts'])
        self.assertEqual((result['geometry_cohorts_expected_complete'],result['geometry_cohorts_observed_peak'],
            result['geometry_cohorts_observed_final']),(237,237,237))
        self.assertEqual(result['exact_material_film_proofs'],24)
        self.assertEqual(result['canonical_verification']['calls'],6)
        self.assertTrue(all(row['mesh_palette_cohorts']==237 for row in result['films']))
        self.assertFalse(result['quality_equivalence_verified'] or result['complete_phase'] or result['complete_bank'])
        wrong,_=self.run_case(fixture(wrong_geometry_count=True),exact_tile_materials=True,preserve_geometry_cohorts=True)
        self.assertFalse(wrong['complete'] or wrong['complete_color_phase'])
        self.assertEqual(wrong['geometry_cohorts_observed_final'],188)
        self.assertIn('all237',str(wrong['errors']))

    def test_opt_in_keeps_all_fake_field_digests_and_cly_payloads_identical(self):
        baseline,_=self.run_case(fixture())
        candidate,_=self.run_case(fixture(),exact_tile_materials=True)
        self.assertTrue(baseline['complete'] and candidate['complete'])
        self.assertEqual(baseline['packets'],candidate['packets'])
        self.assertEqual([row['fields'] for row in baseline['films']],[row['fields'] for row in candidate['films']])
        self.assertEqual(baseline['render_policy'],candidate['render_policy'])

    def test_opt_in_proofs_precede_fresh_gpu_query_and_busy_deferral_closes(self):
        value=fixture(busy_gpu=True);result,_=self.run_case(value,exact_tile_materials=True)
        self.assertTrue(result['deferred_before_gpu'])
        self.assertEqual(result['exact_material_film_proofs'],1)
        self.assertIn('exact_material_records',result['films'][0])
        self.assertNotIn('render_boundary',value.events)
        self.assertLess(value.events.index('backend_close'),value.events.index('pool_close'))
        self.assertIn('snapshot_close',value.events)


class ContractTests(unittest.TestCase):
    def test_boolean_cli_opt_in_defaults_false_and_unsafe_variants_refuse(self):
        args=['--source-ref','a'*40,'--start-token','START','--out','out','--scratch','scratch']
        self.assertIs(subject.parse_args(args).exact_tile_materials,False)
        self.assertIs(subject.parse_args(args+['--exact-tile-materials']).exact_tile_materials,True)
        self.assertIs(subject.parse_args(args).preserve_geometry_cohorts,False)
        self.assertIs(subject.parse_args(args+['--preserve-geometry-cohorts']).preserve_geometry_cohorts,True)
        for extra in (['--exact-tile-materials=false'],['--exact-tile'],['--exact-tile-materials','true'],
                ['--actor'],['--resident'],['--samples','1'],['--input','foreign']):
            with self.subTest(extra=extra),contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):
                subject.parse_args(args+extra)

    def test_opt_in_factory_is_fixed_ordinary_only_and_cannot_be_overridden(self):
        calls=[]
        def factory(*,resident):
            self.assertIs(resident,False)
            return lambda *args,**kwargs:calls.append((args,kwargs))
        adapted=subject.ExactTilePoolFactory(factory)
        adapted(resident=False)('snapshot',max_contexts=32)
        self.assertEqual(calls,[(('snapshot',),dict(max_contexts=32,exact_tile_materials=True))])
        with self.assertRaises(RuntimeError):adapted(resident=True)
        with self.assertRaises(RuntimeError):adapted(resident=False)('snapshot',exact_tile_materials=False)
        with self.assertRaises(RuntimeError):adapted(resident=False)('snapshot',preserve_geometry_cohorts=False)
        controlled=subject.ExactTilePoolFactory(factory,preserve_geometry_cohorts=True)
        controlled(resident=False)('snapshot')
        self.assertEqual(calls[-1],(('snapshot',),dict(exact_tile_materials=True,preserve_geometry_cohorts=True)))

    def test_non_boolean_mode_refuses_before_snapshot_or_pool_factory(self):
        for flag in (None,0,1,'true',object()):
            with self.subTest(flag=flag),self.assertRaisesRegex(RuntimeError,'boolean'):
                subject.run_phase(None,np,None,None,None,None,None,exact_tile_materials=flag)
            with self.subTest(preserve=flag),self.assertRaisesRegex(RuntimeError,'boolean'):
                subject.run_phase(None,np,None,None,None,None,None,exact_tile_materials=True,preserve_geometry_cohorts=flag)
        with self.assertRaisesRegex(RuntimeError,'requires exact'):
            subject.run_phase(None,np,None,None,None,None,None,preserve_geometry_cohorts=True)

    def test_geometry_authority_is_exact_and_rechecked_without_weakening_explicit_material_authority(self):
        subject.validate_geometry_mode({},False,False)
        subject.validate_geometry_mode({'preserveGeometryCohorts':True,'exactTileMaterialsRequired':True},True,True)
        for hold,preserve,exact in (({},True,True),({'preserveGeometryCohorts':True},False,True),
                ({'preserveGeometryCohorts':1},True,True),({'preserveGeometryCohorts':True},True,False),
                ({'exactTileMaterialsRequired':True},False,False),({'exactTileMaterialsRequired':1},False,True)):
            with self.subTest(hold=hold),self.assertRaises(RuntimeError):
                subject.validate_geometry_mode(hold,preserve,exact)

    def test_geometry_authority_mismatch_stops_actual_main_before_start_or_output(self):
        def forbidden(*args,**kwargs):raise AssertionError('Work reached after authority mismatch')
        args=NS(preserve_geometry_cohorts=True,exact_tile_materials=True)
        with patch.object(subject,'parse_args',return_value=args),patch.object(subject,'authorize',return_value={}), \
                patch.object(Path,'mkdir',side_effect=forbidden),self.assertRaisesRegex(RuntimeError,'HOLD'):
            subject.main()

    def test_two_fixed_scopes_and_default_bounds(self):
        self.assertEqual((FilmScope.first().indices, FilmScope.first().packet_budget, FilmScope.first().file_budget), ((0,), 13*2**20, 128))
        self.assertEqual((FilmScope.phase().indices, FilmScope.phase().packet_budget, FilmScope.phase().file_budget), (tuple(range(24)), 32*2**20, 768))
        with self.assertRaises(RuntimeError): FilmScope("arbitrary-film-range")

    def test_field_hash_observer_refuses_mutable_or_wrong_fields(self):
        plan = NS(height=2, width=2)
        fields = NativeFields(np.zeros((2, 2, 4), np.float32), *(np.zeros((2, 2), np.float32) for _ in range(3)))
        with self.assertRaisesRegex(RuntimeError, "immutable"): field_receipt(np, plan, fields)
        for a in fields: a.flags.writeable = False
        self.assertEqual(len(field_receipt(np, plan, fields)), 4)

    def test_phase_file_count_cap_does_not_weaken_firstfilm(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); out, scratch = root/"out", root/"scratch"; out.mkdir(); scratch.mkdir()
            for i in range(129): (out/str(i)).write_bytes(b"x")
            with self.assertRaisesRegex(RuntimeError, "file count"): shared.check_output(out, scratch, 4096, reserve=0)
            self.assertEqual(shared.check_output(out, scratch, 4096, reserve=0, scope=FilmScope.phase()), 129*4096)

    def test_phase_authority_refuses_current_cpu_stage_before_start_or_output(self):
        import resource_safety as safety
        from test_work_envelope import authority
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            hold=root/'test_only_hold.json'
            hold.write_text(json.dumps(dict(schema='cat-export-resource-safety-hold/1',active=False,workEnvelope=authority())))
            arguments = ["worker", "--", "--source-ref", "a"*40, "--start-token", str(root/"START"), "--out", str(root/"out"), "--scratch", str(root/"scratch")]
            for optin in ([],['--exact-tile-materials']):
                with patch.object(safety,'HOLD_PATH',hold),patch.object(subject.sys,"argv",arguments+optin),self.assertRaises(ValueError):subject.main()
            self.assertEqual(list(root.iterdir()), [hold])


class SamplingTests(unittest.TestCase):
    def logs(self):
        device = "OPTIX_fixture"; rows, chunks = [], ["All OptiX knobs on default.\nBuffer allocate: __sbt, 864 bytes.\n"]
        for index in range(24):
            nonce = f"1-{100+index}"; rows.append(dict(index=index, log_nonce=nonce))
            chunks.append(f"CAT_CATALOGUE_FILM_BEGIN {nonce}\nPath tracing on: {shared.GPU_NAME} (OptiX) [{device}]\nRendered 64 samples in 0.003 seconds\nCAT_CATALOGUE_FILM_END {nonce}\n")
        return "".join(chunks).encode(), device, rows

    def test_warm_jobs_need_actual_path_samples_but_not_repeated_sbt_allocation(self):
        raw, device, films = self.logs(); result = subject.parse_phase_log(raw, device, films)
        self.assertEqual((result["render_calls"], len(result["films"])), (24, 24))
        self.assertAlmostEqual(result["total_sampling_seconds"], .072)

    def test_missing_extra_wrong_device_samples_scope_or_pipeline_refuses(self):
        raw, device, films = self.logs()
        for wrong in (raw.replace(b"Rendered 64", b"Rendered 32", 1), raw.replace(b"OPTIX_fixture", b"CPU", 1),
                raw.replace(b"Buffer allocate: __sbt", b"other"), raw.replace(b"CAT_CATALOGUE_FILM_END 1-100", b"missing", 1),
                raw+b"Rendered 64 samples in 0.003 seconds\n", raw.replace(b"0.003", b"1e999", 1)):
            with self.subTest(prefix=wrong[:20]), self.assertRaises(RuntimeError): subject.parse_phase_log(wrong, device, films)


if __name__ == "__main__": unittest.main()
