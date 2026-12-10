"""Exercise closed observer readback with real packets and explicit owner fixtures."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import numpy as np

from catalogue_slice_probe import parse_native_log
from native_packet import encode
from ordinary_profiles import PHASE1_TEAM_ROLES
from phase1_film_receipt import read_observation
from phase1_team_observer import PhaseOneTeamObserver
from raw_float_mode import pin


class ClosedShieldObservationChecks(unittest.TestCase):
    def fixture(self, root, profile):
        def write(path, value):
            path.write_text(json.dumps(value), encoding="utf-8")
            return pin(path)

        run = root / "owner-run"
        output = run / "renderer-run" / "numeric"
        output.mkdir(parents=True)
        scope_path = root / "SCOPE.json"
        log_path = output.parent / "stderr.log"
        nonce, device = "123-456", "test-id"
        content = (f"CAT_CATALOGUE_FILM_BEGIN {nonce}\nAll OptiX knobs on default.\nBuffer allocate: __sbt, 123"
            f"\nPath tracing on: NVIDIA GeForce RTX 3080 Ti (OptiX) [{device}]\nRendered 64 samples in .51 seconds"
            f"\nCAT_CATALOGUE_FILM_END {nonce}\n").encode()
        log_path.write_bytes(content)
        arm = profile.arms[0]
        q = profile.qualification
        x, y = q["targetNativeXY"]
        fields = SimpleNamespace(rgba=np.ones((1, 1, 4), np.float32), aid=np.full((1, 1), 14.286, np.float32),
            weight=np.full((1, 1), .5, np.float32), team=np.full((1, 1), .243, np.float32))
        for value in vars(fields).values():
            value.flags.writeable = False
        plan = SimpleNamespace(width=1, height=1, placements=((q["target"], 0, 0),))
        observer = PhaseOneTeamObserver(q["target"], plan, {q["target"]: (x, y, 1, 1)}, np,
                                        action="lance_walk", source_frame=1)
        observer.observe(fields)
        packet, _ = encode(fields.rgba, fields.aid / fields.weight, fields.team / fields.weight,
                           (x, y), original_facing_groups=True)
        packet_path = output / "PHASE1_TARGET.cly"
        packet_path.write_bytes(packet)
        packet_info = pin(packet_path)
        packet_info["file"] = Path(packet_info.pop("path")).name
        sample = dict(arm=arm, width=q["width"], height=q["height"], group=q["groupIndex"], facing=q["facing"],
            sample=observer.finish(packet), packet=packet_info, quality_credit=False, bank_credit=False,
            timing=dict(transport="direct", entries=30))
        source = "a" * 40
        sources = {"runtime/unit/worker.py": dict(bytes=1, sha256="a"*64)}
        scope = dict(schema=profile.scope_schema, selection=profile.selection, limits=profile.limits, sourceRef=source,
            paths=dict(out=str(output), scratch=str(output.parent / "scratch"), python=str(root / "python.exe")),
            sourcePins=[dict(path=str(root / key), **value) for key, value in sources.items()],
            owner=dict(entry=dict(path=str(root / "runtime/unit/owner.py"))))
        scope_pin = write(scope_path, scope)
        actor = dict(source_ref=source, phase1_team_scope=q, experiment_complete=True, yielded_for_memory=False,
            gpu_deferred=False, errors=[], cleanup_errors=[], phase_credit=False, quality_equivalence_verified=False,
            source_files=sources, final_source=dict(schema="cat-fast-action-source-witness/1", stage="final-close",
                complete=True, construction_verified=True, newly_authenticated_helpers=[], source_files=sources),
            complete=arm == "current", numeric_observation_complete=True, worker_retirement_required=arm == "original",
            cleanup=dict(pendingProcessExit=arm == "original", complete=arm == "current", remaining_owned_resources=0),
            phase1_image_after=dict(preserved=True), target_original_getters=dict(method_restored=True),
            image_after=dict(preserved=True), jobs=[dict(label=arm, nonce=nonce)],
            native_sampling=[parse_native_log(content, device, nonce)],
            gpu_selection=dict(devices=[dict(use=True, type="OPTIX", name="NVIDIA GeForce RTX 3080 Ti", id=device)]),
            phase1_observation=sample)
        renderer = dict(pid=123, creationFileTime=5678)
        supervision = write(output.parent / "SUPERVISION.json",
            dict(pid=123, exitCode=0, ownedJobCloseCompleted=True, cleanupErrors=[]))
        closure = dict(rendererIdentity=renderer, proofHandlesClosed=True, processHandleSignalled=True,
            jobMembersAbsent=True, exactMemberExits=[dict(identity=renderer, identityExact=True, signaled=True, exitCode=0)],
            emptyJobSnapshot=dict(querySucceeded=True, win32Error=0, assigned=0, count=0,
                                  decodedTruncated=False, decodedPids=[]))

        def read():
            latest = write(output / "ACTOR_SAME_FILM.json", actor)
            owner = dict(schema=profile.protocol("owner-result"), scope=scope_pin, sourceRef=source,
                selection=profile.selection, limits=profile.limits, passed=True, outerJobCloseCompleted=True,
                outerJobCloseError=None, watchdogStopped=True, workloadSequence=[arm],
                arms=[dict(arm=arm, actor=latest, supervision=supervision, closure=closure)])
            owner_pin = write(run / "RESULT.json", owner)
            return read_observation(scope_pin, owner_pin, pin(log_path), np)

        return read, actor, closure, packet_path, log_path

    def test_both_arms_and_facings_bind_real_packet_and_log(self):
        for profile in PHASE1_TEAM_ROLES:
            with self.subTest(profile=profile.name), TemporaryDirectory() as folder:
                read, _, _, packet, _ = self.fixture(Path(folder), profile)
                self.assertEqual(read()["packet"], packet.read_bytes())

    def test_yield_retirement_packet_and_native_log_refusals(self):
        for change, reason in (
            (lambda a, c, p, l: a.update(yielded_for_memory=True), "completed phase-1"),
            (lambda a, c, p, l: c.update(proofHandlesClosed=False), "retirement required"),
            (lambda a, c, p, l: p.write_bytes(p.read_bytes() + b"extra"), "Readback packet differs"),
            (lambda a, c, p, l: l.write_bytes(l.read_bytes() * 2), "Exactly one complete film"),
            (lambda a, c, p, l: a["phase1_observation"]["sample"].update(stored_team=0), "Exact observed scalar"),
        ):
            with self.subTest(reason=reason), TemporaryDirectory() as folder:
                read, *arguments = self.fixture(Path(folder), PHASE1_TEAM_ROLES[0])
                change(*arguments)
                with self.assertRaisesRegex(RuntimeError, reason):
                    read()


if __name__ == "__main__":
    unittest.main()
