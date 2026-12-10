"""File readiness for the original frame-1 shield on facing four."""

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
ROLE = "phase1-team-4-original"
PROPOSAL = WORK / "PROPOSED_ROOT_DECLARATIONS-20261210T052154Z.json"
PROPOSAL_SHA = "bf708496fa006c8cfdd739f127cd97f02a12fb22ac9d232df5b6a95faf00446d"
BASE_VERIFIER_SHA = "abb37f9ff1f30d1c8e084fbe63e3504da7f4e7c3f6101ae7eb3fa31047cd43bc"

sys.path.insert(0, str(FAST))
from raw_float_mode import need, parsed, read_regular


def load_verifier():
    path = BASE / "verify_tight_inputs.py"
    raw = read_regular(path, 256 * 1024)
    need(sha256(raw).hexdigest() == BASE_VERIFIER_SHA, "Maintained ordinary verifier changed")
    spec = importlib.util.spec_from_file_location("phase1_verified_ordinary_readiness", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


def exact_proposal():
    raw = read_regular(PROPOSAL, 128 * 1024)
    need(sha256(raw).hexdigest() == PROPOSAL_SHA, "Independently reviewed shield declaration changed")
    return parsed(raw)


def calibrate(inputs, source_ref, root, pins):
    proposal = exact_proposal()
    scope = proposal["scope"]
    need(root == PROJECT and source_ref == scope["sourceRef"] == SOURCE
         and inputs["scopeTemplate"] == scope and inputs["holdTemplate"] == proposal["proposedHold"]
         and pins == scope["sourcePins"] and len(pins) == 176,
         "Exact committed phase-1 source pins and declaration required")
    need(proposal["nativeLaunchAuthorized"] is False and proposal["launched"] is False,
         "Prospective source declaration only")
    return dict(proposalSha256=PROPOSAL_SHA, admittedFiles=len(pins), exactCommittedBytes=True,
                priorParentAdmissionCredit=False, launchAuthority=False, executedNewSourceClaim=False)


def actor_admission(ordinary_admission, actor, hold, profile):
    # The maintained verifier's existing negative control disables native and
    # subprocess creation, and restores all process-local doubles afterwards.
    need(profile.name == ROLE and profile.arms == ("original",), "Exact original frame-1 shield role required")

    def authorize(*, depth_arm):
        need(depth_arm == "original", "Exact original phase-1 film required")
        return actor.authorize(phase1_team=ROLE)

    return ordinary_admission(SimpleNamespace(authorize=authorize), hold, profile)


def main():
    verifier = load_verifier()
    verifier.calibrated_source_domain = calibrate
    verifier.actor_pre_model_admission = partial(actor_admission, verifier.actor_pre_model_admission)
    return verifier.main()


if __name__ == "__main__":
    raise SystemExit(main())
