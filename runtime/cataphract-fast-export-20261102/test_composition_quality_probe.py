"""Source-only synthetic controller/manifest controls; never starts .NET/native."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("composition_quality_under_test", HERE/"composition_quality_probe.py")
q = importlib.util.module_from_spec(spec); spec.loader.exec_module(q)


class Fixture:
    def __init__(self, base, *, phase=False, with_recipe=False):
        self.base, self.records, self.providers = base, {}, {}
        self.phase, self.with_recipe, self.folders = phase, with_recipe, {}
        yellow = {1, 3, 4, 5, 6, 9, 12, 13, 14, 17, 19, 20, 21, 22}
        parts = list(q.CORES)+["horse_"+c for c in ("Bay", "Black", "IronGrey", "Chestnut", "Palomino", "White")]
        parts += [f"shield_{i:02d}"+s for i in range(23) for s in (("", "_black", "_yellow") if i in yellow else ("", "_black"))]
        parts += ["shadow_"+s+"_"+h for s in ("lamellar", "scale") for h in ("almond_kite", "sentinel_round", "long_kite")]
        assert len(parts) == 80
        for name in ("fresh", "baseline", "bank"):
            folder = base/name
            if name == "fresh" and with_recipe:
                folder = base/("actor_phase_20261105T060000Z" if phase else "actor_slice_20261105T032401Z")/"numeric"
            folder.mkdir(parents=True); self.folders[name] = folder
            rows = []
            for face in range(8):
                for part in parts:
                    if name == "baseline" and part.startswith("shadow_"): continue
                    if name == "fresh" and (part.startswith("shadow_") or not phase and (face, part) not in q.FRESH): continue
                    # Synthetic opaque bytes for controller/links; no production decoder claim.
                    path = folder/f"f{face}_{part}.cly"
                    path.write_bytes((name+str(face)+part).encode())
                    row = dict(action=q.ACTION, phase=q.PHASE, face=face, part=part, case=part,
                        file=path.name, bytes=path.stat().st_size, sha256=q.file_sha(path))
                    rows.append(row)
            self.records[name] = rows
        if not phase: self.records["fresh"].sort(key=lambda r: q.FRESH.index((r["face"], r["part"])))
        self.docs = dict(
            fresh=dict(schema="cat-catalogue-single-film/1", complete=True, experiment_complete=True,
                quality_equivalence_verified=False, complete_phase=False, phase=96, selected_plan_indices=[0],
                render_calls=1, expected_views=11, packets=self.records["fresh"], backend=dict(complete=True),
                pool_cleanup=dict(complete=True, remaining_owned_ids=0), source_cleanup=dict(complete=True,
                    native_owner=dict(all_main_ids_users_and_incoming_exact=True, original_context_exact=True))),
            baseline=dict(schema="cat-native-bounded-pool-probe/1", complete=True, phase=96, action=q.ACTION,
                passes=[dict(packets=self.records["baseline"])]),
            bank=dict(schema="cat-low-memory-packets/1", synthetic=False, scenarios=q.SCENARIOS,
                packets=self.records["bank"]),
            bank_receipt=dict(complete=True, inputs_exact=True, packet_count=640),
            supervision=dict(schema="cat-fast-pilot-supervision/1", exitCode=0, ownedJobCloseCompleted=True,
                cleanupErrors=[], reason=None, error=None))
        if with_recipe:
            worker = "runtime/cataphract-fast-export-20261102/"+("catalogue_phase_probe.py" if phase else "catalogue_slice_probe.py")
            fresh = self.docs["fresh"]
            fresh.update(schema="cat-catalogue-original-phase/1" if phase else "cat-catalogue-single-film/1",
                errors=[], cleanup_errors=[], complete_bank=False, complete_color_phase=phase,
                selected_plan_indices=list(range(24)) if phase else [0], render_calls=24 if phase else 1,
                expected_views=592 if phase else 11, original_plan_sha256=q.quality_case_recipe.PLAN_SHA,
                source_ref="a"*40, source_files={worker: dict(sha256="b"*64)},
                canonical_verification=dict(calls=6, guards_skipped=0, rows=[dict(complete=True) for _ in range(6)]),
                backend=dict(complete=True, calls=24 if phase else 1, manager_cleanup=dict(complete=True)),
                device_cleanup=dict(complete=True), input_files_before=dict(complete=True), input_files_after=dict(complete=True),
                native_sampling=dict(verified=True, samples=64, render_calls=24 if phase else 1, samples_per_film=64),
                fresh_color_packets=592 if phase else 11, fresh_shadow_packets=0,
                films=[dict(index=i, state="COMPLETE", packets=25 if i < 16 else 24,
                    native_job=dict(sequence=i+1, render_calls=1, finish_calls=1, errors=[])) for i in range(24)] if phase else [])
            fresh["source_cleanup"]["remaining_owned_ids"] = 0
            fresh["source_cleanup"]["native_owner"]["remaining_owned_ids"] = 0
            self.docs["supervision"].update(argv=["Blender", "--python", str(q.ROOT/worker), "--source-ref", "a"*40,
                "--out", str(self.folders["fresh"]), "--start-token", str(self.folders["fresh"].parent/"START")],
                sources=[dict(path=str(q.ROOT/worker), sha256="b"*64)])
        self.refresh()

    def refresh(self):
        for name in ("fresh", "baseline", "bank", "bank_receipt", "supervision"):
            path = self.folders[name]/"manifest.json" if name in self.records else self.base/(name+".json")
            if self.with_recipe and name == "fresh": path = self.folders[name]/("CATALOGUE_PHASE.json" if self.phase else "CATALOGUE_SLICE.json")
            if self.with_recipe and name == "supervision": path = self.folders["fresh"].parent/"SUPERVISION.json"
            if name == "bank_receipt": self.docs[name]["manifest_sha256"] = self.providers["bank"][1]
            path.write_text(json.dumps(self.docs[name]), encoding="utf-8")
            self.providers[name] = path, q.file_sha(path)

    def overlay(self, *, actual_links=False, recipe=None):
        return q.PacketOverlay(self.providers, links=None if actual_links else SourceTestLinks(), recipe=recipe)

    def make_recipe(self):
        assert self.with_recipe
        case = "phase592-phase96" if self.phase else "slice11-phase96"
        record = dict(schema="cat-quality-case-recipe/1", recipeId=case,
            freshReceipt=self.providers["fresh"][0].relative_to(self.base).as_posix(),
            freshReceiptSha256=self.providers["fresh"][1], supervisionSha256=self.providers["supervision"][1],
            sourceRef="a"*40, workerSha256="b"*64)
        raw = json.dumps(record).encode(); sha = q.hashlib.sha256(raw).hexdigest()
        folder = self.base/"quality_recipes"; folder.mkdir(exist_ok=True)
        (folder/(case+"-"+sha+".json")).write_bytes(raw)
        self.hold = dict(schema="cat-export-resource-safety-hold/1", active=False, qualityCase=dict(recipeId=case, sha256=sha))
        return q.QualityCaseRecipe.from_hold(self.hold, work=self.base)


class SourceTestLinks:
    """Explicit synthetic filesystem boundary; never native hardlink qualification.

    The sandbox refuses actual CreateHardLinkW. Copy only these tiny synthetic
    test bytes to exercise controller manifests; production has no copy branch.
    """
    def __init__(self): self.aliases = {}
    def link(self, source, target):
        target.write_bytes(source.read_bytes()); self.aliases[target] = source


def fake_report(manifests):
    return dict(schema="cat-low-memory-comparison/1", passed=True, synthetic=False,
        actualProductionDecoderCompositorAndShadow=True, productionSourceCommit=q.PRODUCTION_SOURCE,
        productionSourceHashes=q.PRODUCTION_HASHES, scenarios=q.SCENARIOS, packetPairs=640, compositions=13248,
        rawOriginExtentChanges=0, rawAlphaChanges=0, rawTeamChanges=0, extentChanges=0,
        changedColourAlphaBytes=0, changedMaskBytes=0, changedShadowBytes=0,
        maximumColourByteDifference=1, coveredDepthChanges=653, maximumCoveredDepthDifferenceMetres=.001001358,
        manifests={label: dict(path=str(path), sha256=q.file_sha(path))
            for label, path in zip(("left", "right"), manifests)})


class FakeChild:
    pid = 123456
    def __init__(self, *, running=False): self.returncode = None if running else 0; self.killed = False; self.waited = False
    def poll(self): return self.returncode
    def kill(self): self.killed = True; self.returncode = -9
    def wait(self, timeout): self.waited = True; return self.returncode


class Controls(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="composition_source_test_", dir=q.WORK)
        self.base = Path(self.temp.name); self.fixture = Fixture(self.base)
        self.output = self.base/"output"; self.output.mkdir()
    def tearDown(self): self.temp.cleanup()

    def test_exact_complete_domain_and_fresh_subset(self):
        overlay = self.fixture.overlay().load()
        self.assertEqual((len(overlay.left), len(overlay.right), len(overlay.files)), (640, 640, 651))
        changed = {k for k in overlay.left if overlay.left[k] != overlay.right[k]}
        self.assertEqual(changed, set(q.FRESH))
        self.assertEqual(sum(p.startswith("shadow_") for _, p in overlay.left), 48)

    def test_source_link_boundary_preserves_arm_names_and_shared_identities(self):
        overlay = self.fixture.overlay().load(); paths = overlay.materialize(self.output)
        for left, right in zip(q.read_json(paths[0])["packets"], q.read_json(paths[1])["packets"]):
            a, b = paths[0].parent/left["file"], paths[1].parent/right["file"]
            self.assertNotEqual(a, b)
            if (left["face"], left["part"]) not in q.FRESH:
                self.assertEqual(overlay.links.aliases[a], overlay.links.aliases[b])
        self.assertEqual(overlay.link_receipt["owned_link_names"], 1280)
        overlay.bookend()

    def test_missing_color_refuses_before_materialization(self):
        self.fixture.docs["baseline"]["passes"][0]["packets"].pop(); self.fixture.refresh()
        with self.assertRaisesRegex(RuntimeError, "Complete592"): self.fixture.overlay().load()

    def test_duplicate_identity_refuses(self):
        rows = self.fixture.docs["bank"]["packets"]; rows[-1] = dict(rows[-2]); self.fixture.refresh()
        with self.assertRaisesRegex(RuntimeError, "Exact80"): self.fixture.overlay().load()

    def test_first_film_cannot_expand_to_32_or_other_views(self):
        self.fixture.docs["fresh"]["packets"][0]["face"] = 3; self.fixture.refresh()
        with self.assertRaisesRegex(RuntimeError, "eleven"): self.fixture.overlay().load()

    def test_incomplete_native_close_refuses(self):
        self.fixture.docs["supervision"]["ownedJobCloseCompleted"] = False; self.fixture.refresh()
        with self.assertRaisesRegex(RuntimeError, "not closed"): self.fixture.overlay().load()

    def test_path_escape_refuses(self):
        self.fixture.docs["baseline"]["passes"][0]["packets"][0]["file"] = "../bank_receipt.json"; self.fixture.refresh()
        with self.assertRaisesRegex(RuntimeError, "escapes"): self.fixture.overlay().load()

    def test_changed_provider_and_receipt_bookends_refuse(self):
        overlay = self.fixture.overlay(actual_links=True).load()
        path = next(iter(overlay.files)); Path(path).write_bytes(b"changed")
        with self.assertRaisesRegex(RuntimeError, "packet bookend"): overlay.bookend()
        self.fixture.providers["bank"][0].write_bytes(b"{}")
        with self.assertRaisesRegex(RuntimeError, "receipt bookend"): overlay.bookend()

    def test_failed_link_has_no_copy_fallback(self):
        overlay = self.fixture.overlay(actual_links=True).load()
        with patch.object(q.os, "link", side_effect=OSError("cross-volume")):
            with self.assertRaisesRegex(OSError, "cross-volume"): overlay.materialize(self.output)
        self.assertEqual(list((self.output/"left").iterdir()), [])

    def test_reparse_boundary_refuses(self):
        with patch.object(q.Path, "lstat", return_value=type("S", (), {"st_mode": 0, "st_file_attributes": 0x400})()):
            with self.assertRaisesRegex(RuntimeError, "Reparse"): q.reject_reparse(self.base)

    def test_unchanged_csharp_report_and_external_rawteam_gate(self):
        paths = self.fixture.overlay().load().materialize(self.output)
        report = fake_report(paths); self.assertTrue(q.validate_comparison(report, paths))
        for key, value in (("rawTeamChanges", 1), ("packetPairs", 11), ("compositions", 2346),
                ("maximumColourByteDifference", 2), ("synthetic", True), ("passed", False)):
            with self.subTest(key=key):
                wrong = dict(report, **{key: value})
                with self.assertRaises(RuntimeError): q.validate_comparison(wrong, paths)

    def test_report_must_bind_exact_manifests(self):
        paths = self.fixture.overlay().load().materialize(self.output); report = fake_report(paths)
        report["manifests"]["left"]["sha256"] = "0"*64
        with self.assertRaisesRegex(RuntimeError, "binding"): q.validate_comparison(report, paths)

    def run_fake(self, *, alter=None, running=False, checkpoint=lambda: None, permit=lambda: None, recipe=None):
        child, seen = FakeChild(running=running), []
        def spawn(argv, **kwargs):
            seen.append((argv, kwargs)); paths = [Path(argv[3]), Path(argv[5])]
            report = fake_report(paths)
            if alter: alter(report)
            q.publish(Path(argv[7]), report)
            return child
        result = q.QualityRun(self.fixture.overlay(recipe=recipe), self.output, checkpoint, spawn=spawn,
            tools=lambda _: {"fake_source_tools": "source-only"}, permit=permit).run()
        return result, child, seen

    def test_success_keeps_partial_coverage_and_reports_depth(self):
        result, child, seen = self.run_fake()
        self.assertTrue(result["complete"] and result["finite_overlay_quality_passed"] and child.waited)
        self.assertFalse(result["quality_equivalence_verified"] or result["complete_bank"] or result["complete_fresh_phase"])
        self.assertEqual(result["coverage"]["fresh_influenced_compositions"], 2346)
        self.assertEqual(result["comparison"]["coveredDepthChanges"], 653)
        argv, options = seen[0]
        self.assertEqual(argv[:2], [str(q.DOTNET), str(q.DLL)])
        self.assertEqual(argv[2::2], ["--left", "--right", "--out"])
        self.assertEqual(options["env"]["DOTNET_ADD_GLOBAL_TOOLS_TO_PATH"], "false")
        self.assertFalse(options["creationflags"] & getattr(q.subprocess, "CREATE_BREAKAWAY_FROM_JOB", 0))

    def test_failure_keeps_csharp_metrics_and_cannot_complete(self):
        result, _, _ = self.run_fake(alter=lambda r: r.update(rawTeamChanges=1))
        self.assertFalse(result["complete"]); self.assertEqual(result["comparison"]["rawTeamChanges"], 1)

    def test_authority_refusal_prevents_csharp_spawn(self):
        def refuse(): raise RuntimeError("current stage revoked")
        result, _, seen = self.run_fake(permit=refuse)
        self.assertFalse(result["complete"]); self.assertEqual(seen, [])

    def test_cancel_during_child_kills_waits_and_never_completes(self):
        state = {"child": False}; original = FakeChild.poll
        def mark(child): state["child"] = True; return original(child)
        def checkpoint():
            if state["child"]: raise RuntimeError("source cancellation")
        with patch.object(FakeChild, "poll", mark): result, child, _ = self.run_fake(running=True, checkpoint=checkpoint)
        self.assertTrue(child.killed and child.waited); self.assertFalse(result["complete"])

    def test_dirty_input_after_child_keeps_partial_failure_truthful(self):
        def mutate(report):
            path = self.fixture.base/"baseline"/self.fixture.records["baseline"][0]["file"]
            path.write_bytes(b"foreign mutation")
        result, _, _ = self.run_fake(alter=mutate)
        self.assertFalse(result["complete"]); self.assertTrue(result["cleanup_errors"])

    def test_child_environment_clears_startup_hook_and_profiler_overrides(self):
        with patch.dict(os.environ, {"DOTNET_STARTUP_HOOKS": "bad", "CORECLR_ENABLE_PROFILING": "1", "COMPlus_ReadyToRun": "0"}):
            env = q.child_environment()
        self.assertNotIn("DOTNET_STARTUP_HOOKS", env); self.assertNotIn("CORECLR_ENABLE_PROFILING", env)
        self.assertEqual(env["DOTNET_PROCESSOR_COUNT"], "1")
        self.assertEqual(env["DOTNET_GENERATE_ASPNET_CERTIFICATE"], "false")

    def test_strict_cli_has_no_executable_runtime_asset_or_case_override(self):
        args = ["--out", str(self.output), "--source-ref", "a"*40, "--start-token", "START"]
        self.assertEqual(q.parse_args(args).source_ref, "a"*40)
        with contextlib.redirect_stderr(io.StringIO()):
            for bad in ("--runtime", "--dotnet", "--manifest", "--phase", "--case", "--scratch", "--ou"):
                with self.subTest(bad=bad), self.assertRaises(SystemExit): q.parse_args(args+[bad, "x"])

    def test_main_authority_refuses_before_start_input_or_output(self):
        args = type("Args", (), dict(out=self.output/"new", source_ref="a"*40, start_token=self.base/"START"))()
        with patch.object(q, "parse_args", return_value=args), patch.object(q, "authorize", side_effect=RuntimeError("HOLD blocks")):
            with self.assertRaisesRegex(RuntimeError, "HOLD blocks"): q.main()
        self.assertFalse(args.out.exists()); self.assertFalse(args.start_token.exists())


class RecipeIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="quality_case_integration_", dir=q.WORK)
        self.base = Path(self.temp.name)
    def tearDown(self): self.temp.cleanup()
    def setup_case(self, phase):
        self.fixture = Fixture(self.base, phase=phase, with_recipe=True)
        self.output = self.base/"output"; self.output.mkdir()
        return self.fixture.make_recipe()

    def test_both_fixed_recipes_share_controller_and_unchanged_full_csharp_domain(self):
        case = self.setup_case(False)
        result, _, seen = Controls.run_fake(self, recipe=case, permit=lambda: case.renew(self.fixture.hold))
        self.assertTrue(result["complete"], result)
        self.assertEqual(result["coverage"]["fresh_color_packets"], 11)
        self.assertEqual(result["quality_case"]["sha256"], case.recipe_sha256)
        self.assertEqual(len(seen), 1)

    def test_phase592_overlay_and_provenance_leave_only48_shadow_companions(self):
        case = self.setup_case(True)
        result, _, seen = Controls.run_fake(self, recipe=case, permit=lambda: case.renew(self.fixture.hold))
        self.assertTrue(result["complete"], result)
        self.assertEqual(result["coverage"]["fresh_color_packets"], 592)
        self.assertEqual(result["coverage"]["reused_companions"], 48)
        self.assertEqual(result["coverage"]["fresh_influenced_compositions"], 13248)
        self.assertEqual(result["coverage"]["fresh_shadow_packets"], 0)
        manifest = q.read_json(self.output/"right/manifest.json")
        self.assertEqual((len(manifest["packets"]), manifest["provenance"]["fresh_packets"], manifest["provenance"]["reused_companions"]), (640, 592, 48))
        self.assertFalse(result["complete_bank"] or result["quality_equivalence_verified"])
        self.assertEqual(len(seen), 1)

    def test_failed_phase_refuses_before_links_or_csharp_without_slice_fallback(self):
        self.setup_case(True); self.fixture.docs["fresh"]["complete_color_phase"] = False; self.fixture.refresh()
        case = self.fixture.make_recipe()
        result, _, seen = Controls.run_fake(self, recipe=case)
        self.assertFalse(result["complete"]); self.assertEqual(seen, [])
        self.assertFalse((self.output/"left").exists())
        self.assertFalse(result["coverage_verified"])
        self.assertEqual(result["coverage"]["fresh_color_packets"], 592)

    def test_switched_authority_after_materialization_blocks_child(self):
        case = self.setup_case(True)
        hold = dict(self.fixture.hold, qualityCase=dict(recipeId="slice11-phase96", sha256="c"*64))
        result, _, seen = Controls.run_fake(self, recipe=case, permit=lambda: case.renew(hold))
        self.assertFalse(result["complete"]); self.assertEqual(seen, [])
        self.assertTrue((self.output/"right/manifest.json").is_file())

    def test_changed_recipe_bookend_blocks_completion(self):
        case = self.setup_case(True)
        def mutate(report): case.recipe_path.write_bytes(b"{}")
        result, _, _ = Controls.run_fake(self, recipe=case, alter=mutate)
        self.assertFalse(result["complete"]); self.assertTrue(result["cleanup_errors"])


if __name__ == "__main__": unittest.main()
