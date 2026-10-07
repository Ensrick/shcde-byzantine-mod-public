import datetime as dt
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from audit_session import audit, classify_log


class AuditChecks(unittest.TestCase):
    load = "[Info : BepInEx] Loading [Byzantine Icon Bearer controller 0.1.1]\n"
    ready = "[IBDIAG] stage=controller-ready utc=fixture nativeHook=true\n"
    walk = "[IBDIAG] stage=paint speed=2 crossbow=2 selectedSlot=3 bank=walk\n"

    def test_loaded_is_not_ready(self):
        self.assertEqual(classify_log(self.load, "0.1.1")["status"], "LOADED_NOT_READY")

    def test_ready_without_motion_is_not_acceptance(self):
        r = classify_log(self.load + self.ready, "0.1.1")
        self.assertEqual(r["status"], "READY_NO_MOVEMENT_SAMPLE")
        self.assertFalse(r["accepted"])

    def test_old_version_session(self):
        self.assertEqual(classify_log(self.load, "0.1.2")["status"], "NO_CURRENT_VERSION_SESSION")

    def test_last_load_only(self):
        self.assertEqual(classify_log(self.load + self.ready + self.walk + self.load, "0.1.1")["status"], "LOADED_NOT_READY")

    def test_walk_and_camera(self):
        r = classify_log(self.load + self.ready + self.walk + "[IBDIAG] stage=camera-observation finalMatches=true", "0.1.1")
        self.assertEqual(r["status"], "WALK_ROUTE_OBSERVED")
        self.assertTrue(r["cameraObservationPresent"])

    def test_wrong_default_run(self):
        r = classify_log(self.load + self.ready + self.walk.replace("bank=walk", "bank=run").replace("selectedSlot=3", "selectedSlot=1475"), "0.1.1")
        self.assertEqual(r["status"], "MOVEMENT_ROUTE_VIOLATION")

    def test_faster_run_is_valid(self):
        r = classify_log(self.load + self.ready + self.walk.replace("speed=2", "speed=1").replace("bank=walk", "bank=run").replace("selectedSlot=3", "selectedSlot=1475"), "0.1.1")
        self.assertEqual(r["status"], "SPRINT_ROUTE_OBSERVED")

    def test_later_overwrite(self):
        self.assertEqual(classify_log(self.load + self.ready + self.walk + "[IBDIAG] stage=camera-observation finalMatches=false", "0.1.1")["status"], "PAINT_OVERWRITTEN")

    def test_inactive(self):
        self.assertEqual(classify_log(self.load + "[IBDIAG] stage=inactive reason=attach", "0.1.1")["status"], "CONTROLLER_ERROR")

    def test_file_hash_config_and_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / "BepInEx/plugins/ByzantineIconBearerController"
            target.mkdir(parents=True)
            file = target / "fixture.dll"
            file.write_bytes(b"fixture")
            log = root / "BepInEx/LogOutput.log"
            log.write_text(self.load + self.ready + self.walk)
            receipt = root / "receipt.json"
            receipt.write_text(json.dumps({"version": "0.1.1", "sourceCommit": "fixture", "target": str(target.relative_to(root)),
                "installed": (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=1)).isoformat(),
                "files": [{"name": "fixture.dll", "sha256": hashlib.sha256(b"fixture").hexdigest().upper()}]}))
            report = audit(root, receipt, log, root / "out/first")
            self.assertEqual(report["status"], "WALK_ROUTE_OBSERVED")
            self.assertTrue((root / "out/first/session.log").is_file())
            file.write_bytes(b"wrong")
            self.assertEqual(audit(root, receipt, log, root / "out/second")["status"], "INSTALLED_HASH_MISMATCH")
            file.write_bytes(b"fixture")
            cfg = root / "BepInEx/config/ByzantineIconBearerController.cfg"
            cfg.parent.mkdir(parents=True)
            cfg.write_text("[General]\nEnabled = false\n")
            self.assertEqual(audit(root, receipt, log, root / "out/third")["status"], "DISABLED_BY_CONFIG")


if __name__ == "__main__":
    unittest.main()
