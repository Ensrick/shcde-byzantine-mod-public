"""File readiness for individually pinned frame-1 shield films."""

from functools import partial
from hashlib import sha256
import importlib.util
from pathlib import Path
import sys
from types import SimpleNamespace


PROJECT = Path(__file__).resolve().parents[2]
FAST = Path(__file__).resolve().parent
FRAMEWORK = PROJECT.parent / "shcde-framework-plan/.local/autonomous-20261130"
BASE = FRAMEWORK / "ordinary-depth14-single-arm-binding-3"
WORK = PROJECT / "_work/cataphract-fast-export-20261102/phase1_owned_film_20261209"
SOURCE = "ebc048f7329c313b965883da4d77ba7016925955"
PROPOSALS = {
    "phase1-team-4-original": ("PROPOSED_ROOT_DECLARATIONS-20261210T052154Z.json",
                               "bf708496fa006c8cfdd739f127cd97f02a12fb22ac9d232df5b6a95faf00446d"),
    "phase1-team-4-current": ("PROPOSED_CURRENT_FACE4-20261210T061912Z.json",
                              "d0df0bff18a5fd76bfed779c150a316b9d1c5e821300e98f9ef3d6cb103fb766"),
    "phase1-team-5-original": ("PROPOSED_ORIGINAL_FACE5-20261210T062552Z.json",
                               "3b50b8b98c4f33d7aa9b958d9705a3649512d0ff2303ae2b7a78b8f733255c5f"),
    "phase1-team-5-current": ("PROPOSED_CURRENT_FACE5-20261210T063136Z.json",
                              "a2398a5249aece320e21ad094071101dca1633da2a0078aa60d33fe1b671bba8"),
}
ORIGINAL_RECEIPTS = {
    "phase1-team-4-current": ("PHASE1_TEAM_FACE4_ORIGINAL_CLOSED.json",
                              "3c916aabdd093c7206027e3dc15b9a1277eee6548218b0573d24424b1e4f712c"),
    "phase1-team-5-current": ("PHASE1_TEAM_FACE5_ORIGINAL_CLOSED.json",
                              "64218e64b979dffdb131759e2bb0186cfce1b51dc1465ba1c4ed45ca7ae4ded1"),
}
BASE_VERIFIER_SHA = "abb37f9ff1f30d1c8e084fbe63e3504da7f4e7c3f6101ae7eb3fa31047cd43bc"

sys.path.insert(0, str(FAST))
from raw_float_mode import need, parsed, read_regular


def load_verifier():
    path = BASE / "verify_tight_inputs.py"
    raw = read_regular(path, 256 * 1024)
    need(sha256(raw).hexdigest() == BASE_VERIFIER_SHA, "Maintained ordinary verifier changed")
    # The old successor check consumes a two-film phase-0 depth checkpoint.
    # Phase-1 uses its separately retired one-film witness in calibrate().
    old = b"and profile.split_arm=='current':"
    need(raw.count(old) == 1, "Maintained predecessor gate changed")
    raw = raw.replace(old, b"and profile.split_arm=='current' and not profile.phase1_team:")
    spec = importlib.util.spec_from_file_location("phase1_verified_ordinary_readiness", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


def calibrate(inputs, source_ref, root, pins):
    role = inputs["holdTemplate"]["phase1Team"]
    need(role in PROPOSALS, "Exact fixed shield film proposal required")
    name, digest = PROPOSALS[role]
    raw = read_regular(WORK / name, 128 * 1024)
    need(sha256(raw).hexdigest() == digest, "Pinned shield declaration changed")
    proposal = parsed(raw)
    scope = proposal["scope"]
    need(root == PROJECT and source_ref == scope["sourceRef"] == SOURCE
         and inputs["scopeTemplate"] == scope and inputs["holdTemplate"] == proposal["proposedHold"]
         and pins == scope["sourcePins"] and len(pins) == 176,
         "Exact committed phase-1 source pins and declaration required")
    need(proposal["nativeLaunchAuthorized"] is False and proposal["launched"] is False,
         "Prospective source declaration only")
    evidence = dict(proposalSha256=digest, admittedFiles=len(pins), exactCommittedBytes=True,
                priorParentAdmissionCredit=False, launchAuthority=False, executedNewSourceClaim=False)
    if role in ORIGINAL_RECEIPTS:
        original_name, original_sha = ORIGINAL_RECEIPTS[role]
        raw = read_regular(WORK / original_name, 32 * 1024)
        need(sha256(raw).hexdigest() == original_sha, "Exact closed original shield evidence required")
        restored = parsed(raw)
        need(restored["source"] == source_ref and restored["arm"] == "original"
             and restored["observation"]["sample"]["entry"] == proposal["proposedHold"]["qualificationScope"]["target"]
             and restored["sampling"]["verified"] is True,
             "Current shield must match the measured original film source and target")
        evidence["closedOriginalSha256"] = original_sha
    return evidence


def actor_admission(ordinary_admission, actor, hold, profile):
    # The maintained verifier's existing negative control disables native and
    # subprocess creation, and restores all process-local doubles afterwards.
    need(profile.name in PROPOSALS and len(profile.arms) == 1, "Exact fixed shield role required")

    def authorize(*, depth_arm):
        need(depth_arm == profile.arms[0], "Exact selected phase-1 film required")
        return actor.authorize(phase1_team=profile.name)

    return ordinary_admission(SimpleNamespace(authorize=authorize), hold, profile)


def main():
    verifier = load_verifier()
    verifier.calibrated_source_domain = calibrate
    verifier.actor_pre_model_admission = partial(actor_admission, verifier.actor_pre_model_admission)
    return verifier.main()


if __name__ == "__main__":
    raise SystemExit(main())
