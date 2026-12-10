"""Read one closed phase-1 observation from the retained owner, offline."""

from hashlib import sha256
from pathlib import Path
import re
import struct
from types import SimpleNamespace

from catalogue_slice_probe import parse_native_log
from ordinary_profiles import exact, profile_for_scope
from phase1_team_observer import PhaseOneTeamObserver
from raw_float_mode import need, parsed, pinned, read_regular


def read_observation(scope_pin, owner_pin, log_pin, np):
    """Require one actual film beyond the retained owner's lifecycle result.

    The caller authenticates the outer launch, its scope pin, and hold
    restoration before using this reader. It confers no export or quality credit.
    """
    scope = parsed(pinned(scope_pin, 128 * 1024))
    profile = profile_for_scope(scope)
    need(profile.phase1_team, "Select one exact phase-1 shield profile")
    source, arm = scope["sourceRef"], profile.arms[0]
    need(type(source) is str and re.fullmatch("[0-9a-f]{40}", source)
         and exact(scope["limits"], profile.limits), "Exact committed phase-1 scope required")
    paths = profile.arm_paths(scope["paths"], arm)
    output = paths["out"]
    owner = parsed(pinned(owner_pin, 2**20))
    need(Path(owner_pin["path"]) == output.parent.parent / "RESULT.json"
         and owner.get("schema") == profile.protocol("owner-result")
         and owner.get("scope") == scope_pin and owner.get("sourceRef") == source
         and exact(owner.get("selection"), profile.selection) and exact(owner.get("limits"), profile.limits)
         and owner.get("passed") is True and owner.get("outerJobCloseCompleted") is True
         and owner.get("outerJobCloseError") is None and owner.get("watchdogStopped") is True
         and owner.get("workloadSequence") == [arm] and len(owner.get("arms", ())) == 1,
         "Exact successfully retired phase-1 owner required")
    owned_arm = owner["arms"][0]
    need(owned_arm["arm"] == arm
         and Path(owned_arm["actor"]["path"]) == output / "ACTOR_SAME_FILM.json"
         and Path(owned_arm["supervision"]["path"]) == output.parent / "SUPERVISION.json"
         and Path(log_pin["path"]) == output.parent / "stderr.log", "Exact owned observation paths required")
    closure = owned_arm["closure"]
    renderer = closure["rendererIdentity"]
    profile.validate_retirement(closure, renderer)
    retired = parsed(pinned(owned_arm["supervision"]))
    need(retired.get("ownedJobCloseCompleted") is True and exact(retired.get("exitCode"), 0)
         and retired.get("cleanupErrors") == [] and retired.get("pid") == renderer["pid"],
         "Actual renderer supervision and retirement required")
    actor = parsed(pinned(owned_arm["actor"]))
    qualification = profile.qualification
    need(actor.get("source_ref") == source and exact(actor.get("phase1_team_scope"), qualification)
         and actor.get("experiment_complete") is True and actor.get("yielded_for_memory") is False
         and actor.get("gpu_deferred") is False and actor.get("errors") == [] and actor.get("cleanup_errors") == []
         and actor.get("phase_credit") is False and actor.get("quality_equivalence_verified") is False,
         "A completed phase-1 observation is required after retirement")
    _check_sources(actor, scope)
    if arm == "original":
        need(actor.get("numeric_observation_complete") is True and actor.get("complete") is False
             and actor.get("worker_retirement_required") is True
             and actor.get("cleanup", {}).get("pendingProcessExit") is True
             and actor.get("phase1_image_after", {}).get("preserved") is True
             and actor.get("target_original_getters", {}).get("method_restored") is True,
             "Original capture requires its pending-exit and image evidence")
    else:
        need(actor.get("complete") is True and actor.get("cleanup", {}).get("complete") is True
             and exact(actor.get("cleanup", {}).get("remaining_owned_resources"), 0)
             and actor.get("image_after", {}).get("preserved") is True,
             "Current direct readback requires its cleanup and image evidence")
    sampling = _replay_sampling(actor, pinned(log_pin, 8 * 2**20), arm, renderer["pid"])
    observation = actor["phase1_observation"]
    need((observation["arm"], observation["facing"], observation["group"],
          observation["width"], observation["height"]) ==
         (arm, qualification["facing"], qualification["groupIndex"], qualification["width"], qualification["height"])
         and observation.get("quality_credit") is False and observation.get("bank_credit") is False,
         "Exact phase-1 film geometry and diagnostic scope required")
    if arm == "current":
        need(observation.get("timing", {}).get("transport") == "direct"
             and exact(observation["timing"].get("entries"), qualification["contexts"]),
             "Current observation requires all direct film entries")
    packet = _check_sample(output, observation, qualification, np)
    return dict(source=source, arm=arm, observation=observation, sampling=sampling,
                packet=packet, quality_credit=False, bank_credit=False)


def _check_sources(actor, scope):
    witness = actor.get("final_source", {})
    files = witness.get("source_files")
    need(witness.get("schema") == "cat-fast-action-source-witness/1"
         and witness.get("stage") == "final-close" and witness.get("complete") is True
         and witness.get("construction_verified") is True and witness.get("newly_authenticated_helpers") == []
         and type(files) is dict and 0 < len(files) <= 256 and exact(files, actor.get("source_files")),
         "Exact complete constructed source witness required")
    project = Path(scope["owner"]["entry"]["path"]).parents[2]
    admitted = {row["path"]: dict(bytes=row["bytes"], sha256=row["sha256"]) for row in scope["sourcePins"]}
    need(all(admitted.get(str(project / relative)) == pin for relative, pin in files.items()),
         "Actor source witness differs from the admitted source cohort")


def _replay_sampling(actor, log, arm, renderer_pid):
    jobs, sampling = actor["jobs"], actor["native_sampling"]
    need(len(jobs) == len(sampling) == 1 and jobs[0].get("label") == arm
         and jobs[0]["nonce"].partition("-")[0] == str(renderer_pid),
         "One native sample from the actual retired renderer required")
    devices = [row for row in actor["gpu_selection"]["devices"] if row.get("use") is True]
    need(len(devices) == 1 and devices[0]["type"] == "OPTIX"
         and devices[0]["name"] == "NVIDIA GeForce RTX 3080 Ti", "Exact renderer device required")
    markers = [line for line in log.splitlines() if line.startswith(b"CAT_CATALOGUE_FILM_")]
    nonce = jobs[0]["nonce"]
    need(markers == [b"CAT_CATALOGUE_FILM_BEGIN " + nonce.encode("ascii"),
                     b"CAT_CATALOGUE_FILM_END " + nonce.encode("ascii")],
         "Exactly one complete film must appear in the final log")
    length = sampling[0]["log_bytes"]
    need(type(length) is int and 0 < length <= len(log), "Exact actor log prefix required")
    replay = parse_native_log(log[:length], devices[0]["id"], nonce)
    need(exact(replay, sampling[0]), "Saved native sample differs from the actual log")
    return replay


def _check_sample(output, observation, qualification, np):
    info = observation["packet"]
    need(info["file"] == "PHASE1_TARGET.cly", "Exact owned shield packet required")
    packet = read_regular(output / info["file"], 256 * 1024)
    need(exact(info, dict(file=info["file"], bytes=len(packet), sha256=sha256(packet).hexdigest())),
         "Readback packet differs from the actor receipt")
    entry = qualification["target"]
    x, y = qualification["targetNativeXY"]
    sample = observation["sample"]
    names = ("alpha_bits", "depth_aid_bits", "weight_bits", "raw_team_bits")
    alpha, aid, weight, team = struct.unpack("<4f", struct.pack("<4I", *(sample[key] for key in names)))
    # Replay the detached pixel through the production scalar check and decode the original packet.
    replay = SimpleNamespace(rgba=np.array([[[0, 0, 0, alpha]]], dtype=np.float32),
        aid=np.array([[aid]], dtype=np.float32), weight=np.array([[weight]], dtype=np.float32),
        team=np.array([[team]], dtype=np.float32))
    for field in vars(replay).values():
        field.flags.writeable = False
    plan = SimpleNamespace(width=1, height=1, placements=((entry, 0, 0),))
    observer = PhaseOneTeamObserver(entry, plan, {entry: (x, y, 1, 1)}, np,
        action=qualification["action"], source_frame=qualification["sourceFrame"])
    observer.observe(replay)
    need(exact(observer.finish(packet), sample), "Exact observed scalar and decoded packet readback required")
    return packet
