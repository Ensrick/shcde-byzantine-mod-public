"""Exercise the retained-owner role and one-film output without launching Blender."""

from copy import deepcopy
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from actor_same_film_probe import parse
from ordinary_profiles import PHASE1_TEAM_ROLES, phase1_profile_for_actor, profile_for_scope
from phase1_film_control import _observe


class PhaseOneNativeControlChecks(unittest.TestCase):
    def test_root_can_load_absolute_profile_without_renderer_on_sys_path(self):
        code = """
import importlib.util
import sys
spec = importlib.util.spec_from_file_location("root_profile", sys.argv[1])
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)
assert len(module.PHASE1_TEAM_ROLES) == 4
assert "phase1_team_observer" not in sys.modules
assert "bpy" not in sys.modules
"""
        result = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", code,
            str(Path(__file__).with_name("ordinary_profiles.py").resolve())],
            capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)

    def records(self, role):
        hold = dict(phase1Team=role.name, qualificationScope=role.qualification,
                    sameFilmScope=role.films, cyclesConcurrentStatesFactor="0.25",
                    ordinaryDiagnosticOwner=dict(schema=role.owner_schema))
        scope = dict(schema=role.scope_schema, selection=role.selection,
                     owner=hold["ordinaryDiagnosticOwner"])
        return hold, scope

    def test_roles_bind_exact_fixed_target_and_argv(self):
        self.assertEqual(len(PHASE1_TEAM_ROLES), 4)
        for role in PHASE1_TEAM_ROLES:
            with self.subTest(role=role.name):
                hold, scope = self.records(role)
                role.validate_hold(hold, scope, Path.cwd())
                self.assertIs(profile_for_scope(scope), role)
                self.assertIs(phase1_profile_for_actor(hold, role.name), role)
                self.assertEqual(len(role.arms), 1)
                self.assertEqual(role.films["renderJobs"], 1)
                paths = dict(out=Path("numeric"), scratch=Path("scratch"))
                args = parse([*role.worker_args(paths, "f" * 40, role.arms[0]), "--start-token", "START"])
                self.assertEqual(args.phase1_team, role.name)
                self.assertIsNone(args.depth_arm)
                self.assertEqual(role.limits["innerJobBytes"], 6 * 2**30)
                self.assertEqual(role.limits["outerJobBytes"], 15 * 2**29)

    def test_mixed_or_changed_authority_refused(self):
        role = PHASE1_TEAM_ROLES[0]
        hold, scope = self.records(role)
        for changed in (dict(hold, originalDepth14=True), dict(hold, residentWindow={}),
                        dict(hold, rawA0Authority={}), dict(hold, gpuScheduling={}),
                        dict(hold, phase1Team=PHASE1_TEAM_ROLES[1].name)):
            with self.assertRaises((ValueError, RuntimeError)):
                role.validate_hold(changed, scope, Path.cwd())
        changed = deepcopy(hold)
        changed["qualificationScope"]["width"] -= 1
        with self.assertRaisesRegex(RuntimeError, "exact ordinary phase 1"):
            phase1_profile_for_actor(changed, role.name)

    def test_only_one_admitted_film_binds_and_writes_packet(self):
        role = PHASE1_TEAM_ROLES[0]
        scope = role.qualification
        packet = b"CLY1" + b"\0" * 12
        events = []

        def capture(_cap, _np, entry, *, before_sampling):
            before_sampling()
            events.append("capture")
            self.assertEqual(entry, scope["target"])
            sample = dict(entry=entry, source_frame=1, native_xy=scope["targetNativeXY"])
            return dict(sample=sample, facing=scope["facing"], group=scope["groupIndex"],
                        width=scope["width"], height=scope["height"]), packet

        def admit(*_):
            events.append("admit")

        with TemporaryDirectory() as directory:
            path, report = Path(directory), {}
            _observe(None, None, path, scope, capture, events.append, None, report, wait_gpu_entry=admit)
            self.assertEqual((path / "PHASE1_TARGET.cly").read_bytes(), packet)
            self.assertEqual(report["jobs"][0]["label"], scope["arm"])
            self.assertEqual(events, ["admit", "capture", "after_phase1_team"])
            with self.assertRaisesRegex(RuntimeError, "One native"):
                _observe(None, None, path, scope, capture, events.append, None, report, wait_gpu_entry=admit)


if __name__ == "__main__":
    unittest.main()
