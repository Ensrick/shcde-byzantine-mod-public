"""Candidate role gate; real pure WorkEnvelope and unchanged closed-proof fixture.

No real HOLD, native APIs, Blender, resources, assets or publication.
"""
from copy import deepcopy
import importlib.util
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FAST = ROOT / "runtime/cataphract-fast-export-20261102"
sys.path.insert(0, str(FAST))
spec = importlib.util.spec_from_file_location("postprocess_capability", HERE / "postprocess_capability.py")
subject = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = subject
spec.loader.exec_module(subject)
import test_postprocess_capability as legacy
from test_work_envelope import (authority, gpu_authority, actor_authority,
    composition_authority, phase_authority, repeat_authority)


class CandidateCapabilityTests(legacy.CapabilityTests):
    def split_hold(self):
        self.fixture.hold.update(workEnvelope=repeat_authority(), splitAOVStock=True)
        return self.fixture.hold

    def test_repeat_explicit_true_mints_same_immutable_closed_capability(self):
        self.split_hold()
        cap = self.load()
        self.assertIs(type(cap), subject.PostprocessCapability)
        self.assertEqual(cap.recheck(legacy.SIGNATURE), cap.record())
        self.assertEqual(cap.paths, self.fixture.write())
        self.assertFalse(cap.record()["actual_stock_instance_observed"])

    def test_repeat_missing_false_coerced_and_old_spelling_refuse_before_evidence_io(self):
        original = deepcopy(self.split_hold())
        changes = []
        for value in (False, None, 0, 1, "true", [], {}):
            changes.append(dict(original, splitAOVStock=value))
        missing = deepcopy(original)
        missing.pop("splitAOVStock")
        changes.append(missing)
        changes.append(dict(missing, splitAovStock=True))
        for hold in changes:
            with self.subTest(hold=hold), patch.object(subject, "_raw", side_effect=AssertionError("No evidence IO")):
                with self.assertRaises(subject.CapabilityError):
                    subject.load_postprocess_capability(hold, legacy.SIGNATURE)

    def test_all_other_roles_wrong_or_extra_workers_refuse(self):
        original = deepcopy(self.split_hold())
        changes = [dict(original, workEnvelope=make()) for make in
            (authority, gpu_authority, actor_authority, composition_authority, phase_authority)]
        wrong = deepcopy(original)
        wrong["workEnvelope"]["allowedWorkers"][0]["path"] = subject.CONSUMER
        changes.append(wrong)
        extra = deepcopy(original)
        extra["workEnvelope"]["allowedWorkers"].append(dict(path=subject.CONSUMER, sha256="7"*64))
        changes.append(extra)
        for hold in changes:
            with self.subTest(hold=hold), patch.object(subject, "_raw", side_effect=AssertionError("No evidence IO")):
                with self.assertRaises((subject.CapabilityError, ValueError)):
                    subject.load_postprocess_capability(hold, legacy.SIGNATURE)

    def test_transport_legacy_role_does_not_depend_on_new_mode_key(self):
        original = deepcopy(self.fixture.hold)
        for value in (None, False, True):
            self.fixture.hold = deepcopy(original)
            if value is not None:
                self.fixture.hold["splitAOVStock"] = value
            self.assertIs(type(self.load()), subject.PostprocessCapability)

    def test_repeat_retains_signature_and_each_fresh_evidence_pin(self):
        self.split_hold()
        with patch.object(subject, "_raw", side_effect=AssertionError("No evidence IO")):
            with self.assertRaises(subject.CapabilityError):
                subject.load_postprocess_capability(self.fixture.hold, dict(legacy.SIGNATURE, build_hash="other"))
        for index in range(3):
            self.fixture.write()
            self.split_hold()
            cap = self.load()
            cap.paths[index].write_bytes(cap.paths[index].read_bytes() + b" ")
            with self.subTest(index=index), self.assertRaises(subject.CapabilityError):
                cap.recheck(legacy.SIGNATURE)

    def test_repeat_does_not_relax_closed_source_build_audit_or_callback_proof(self):
        mutators = (
            lambda f: f.report["native_build"].update(build_hash="other"),
            lambda f: f.report.update(source_ref="bad"),
            lambda f: f.report["controls"][0]["observations"][0].update(actual_value=False),
            lambda f: f.supervision.update(ownedJobCloseCompleted=False),
            lambda f: f.audit["primary_source_sha256"].update({"rna_render.cc": "0"*64}),
            lambda f: f.audit["source_checks"].update(all_exact=False),
        )
        for mutate in mutators:
            self.fixture = legacy.Fixture(self.root)
            mutate(self.fixture)
            self.fixture.write()
            self.split_hold()
            with self.subTest(mutate=mutate), self.assertRaises((subject.CapabilityError, ValueError)):
                self.load()


if __name__ == "__main__":
    import unittest
    unittest.main()
