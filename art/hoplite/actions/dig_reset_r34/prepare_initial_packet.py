"""Prepare a fresh, initial-only R34 review packet; never update shared authority.

Run with the same Python environment used for assemble_initial_review.py.
Requires a completed independent check and pixel note for the selected native SHA.
"""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import subprocess
import sys

H = Path(__file__).resolve().parent
R = H.parents[3]
V = R / "art/hoplite/review/dig_reset_r34"
SOURCE = R / "art/hoplite/actions/dig_r20/out/key/p14.blend"
SOURCE_SHA = "98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4"
KEY_SHA = "ed9d8f1e6946272c1230e3b117bb00da70a01df418c56f7c333e7ed8bb34cac6"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def path(value):
    p = Path(str(value).replace("\\", "/"))
    p = (p if p.is_absolute() else R / p).resolve()
    require(p.is_relative_to(R), "Input outside repository: " + str(p))
    return p


def rec(p):
    return {"path": p.relative_to(R).as_posix(), "sha256": sha(p),
            "bytes": p.stat().st_size}


def read(p):
    return json.loads(p.read_text(encoding="utf-8"))


def norm(value):
    if isinstance(value, str):
        value = value.replace("\\", "/")
        return value.replace(R.as_posix() + "/", "")
    if isinstance(value, list):
        return [norm(v) for v in value]
    if isinstance(value, dict):
        return {norm(k): norm(v) for k, v in value.items()}
    return value


def write_json(p, value):
    content = json.dumps(norm(value), indent=2, ensure_ascii=False) + "\n"
    if p.exists():
        require(p.read_text(encoding="utf-8") == content, "Refuse unrelated existing file: " + str(p))
        return
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("x", encoding="utf-8", newline="\n") as f:
        f.write(content)


def copy_bound(src, dst):
    if src.resolve() == dst.resolve():
        return
    if dst.exists():
        require(sha(src) == sha(dst), "Refuse unrelated existing file: " + str(dst))
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)


def pin_records(value, inputs):
    """Check and retain exact referenced helpers, including v4 body derivation."""
    if isinstance(value, dict):
        if "path" in value and "sha256" in value:
            p = path(value["path"])
            require(p.is_file() and sha(p) == value["sha256"],
                    "Stale dependency: " + str(p))
            inputs[p] = value["sha256"]
        for child in value.values():
            pin_records(child, inputs)
    elif isinstance(value, list):
        for child in value:
            pin_records(child, inputs)


def portable(src, dst):
    value = read(src)
    value["capture"] = {"raw_source": rec(src), "normalization":
                        "Repository prefix/separators only; raw verdicts and numerical values retained."}
    write_json(dst, value)


def render_inputs(raw, views, native_sha, case_sha, inputs):
    metadata = raw / "render_manifest.json"
    m = read(metadata)
    require(m["source_sha256"] == native_sha, "Render native SHA mismatch")
    # A byte-identical native alias is valid; preserve the actual render source name.
    require(sha(path(m["source_scene"])) == native_sha, "Render source alias changed")
    require(m["static_case_sha256"] == case_sha, "Render case mismatch")
    require(m["render_script_sha256"] == sha(H / "render_static.py"), "Render script changed")
    require(m["frames"] == [1] and m["views"] == views and len(m["records"]) == 1,
            "Expected one native frame and exactly the declared views")
    require(m["scene_saved"] is False, "Review render must not save scene")
    recipe = path(m["production_recipe"])
    sprite = R / "art/hoplite/sprites/candidates/sleeve_match/sprite_config.candidate.json"
    require(sha(recipe) == m["production_recipe_sha256"], "Production renderer changed")
    require(sha(sprite) == m["sprite_config_sha256"], "Sprite configuration changed")
    for p in (metadata, recipe, sprite, path(m["source_scene"]), H / "render_static.py"):
        inputs[p] = sha(p)
    images = {}
    require(set(m["records"][0]["views"]) == set(views), "Unexpected image coverage")
    for name, row in m["records"][0]["views"].items():
        p = (raw / row["image"].replace("\\", "/")).resolve()
        require(p.is_relative_to(raw) and p.is_file() and sha(p) == row["sha256"],
                "Missing or changed native image: " + name)
        inputs[p] = sha(p)
        images[name] = p
    return metadata, images


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--version", type=int, required=True)
    ap.add_argument("--pixel-note", type=Path, required=True)
    args = ap.parse_args()
    require(args.version >= 3, "Legacy AD packets are immutable")
    n = args.version
    dest = V / ("initial_v" + str(n))
    require(not (dest / "manifest.json").exists(), "Existing packet manifest is immutable: " + str(dest))
    require(not dest.exists() or (dest / "composite_manifest.json").is_file(),
            "Existing destination must be a verifiable native composite")
    scene = H / f"out/initial_pose_v{n}.blend"
    params = H / f"out/initial_pose_v{n}.json"
    checks = H / f"out/inspect_initial_v{n}_independent.json"
    case = H / "case.json"
    note = path(args.pixel_note)
    c = read(checks)
    inputs = {p: sha(p) for p in (scene, params, checks, case, note,
              H / "README.md", H / "FAILURE_REVIEW.md", Path(__file__).resolve(),
              H / "assemble_initial_review.py")}
    for field, p in (("scene", scene), ("params", params), ("case", case)):
        require(path(c[field]["path"]) == p and c[field]["sha256"] == sha(p),
                "Independent check binding mismatch: " + field)
    require(path(c["source"]["path"]) == SOURCE and sha(SOURCE) == SOURCE_SHA
            and c["source"]["sha256"] == SOURCE_SHA, "Protected p14 changed")
    require(c["key"]["sha256"] == KEY_SHA, "Protected key changed")
    pin_records([c[k] for k in ("source", "key", "script", "helpers", "source_comparison")], inputs)
    pin_records(read(params), inputs)
    require(c["one_initial_native_checks_passed"] and c["new_stricter_guard_passed"]
            and c["unchanged_original_checks_passed_with_explicit_declared_grip_and_prospective_task_rules"],
            "Independent native gates incomplete")
    require(c["rejected_R33"]["expected_RED_confirmed"] and not c["additional_geometry_failures"],
            "Missing refusal regression or geometry failure")
    require(not c["initial_new_strict_guard"]["historical_exact_source_exception"],
            "Candidate must not use source exception")
    require(not c["author_approved"] and not c["installed"], "Unexpected approval/install state")
    classification = c["explicit_prospective_task_failure_classification"]
    require(not c["original_R26_task_intervals_passed_without_correction"]
            and bool(c["original_R26_task_interval_failures_retained"])
            and bool(classification["expected_prospective_LH_task_floor_differences"])
            and not classification["remaining_original_failures"], "Original task-floor RED must remain explicit")
    clearance = c["source_identity_forearm_body_clearance"]
    require(clearance["passed"], "Forearm body clearance failed")
    baseline = clearance["untouched_original_source_baseline"]["snapshot"]
    candidate = clearance["candidate"]
    for side in ("l", "r"):
        comparison = clearance["source_identity_comparisons"][side]
        require(comparison["passed"] and not comparison["new_inside_centerline_sample_ids"]
                and not comparison["new_inside_forearm_skin_vertex_ids"], "New enclosed forearm identity")
        require(len(baseline["sides"][side]["centerline_samples"]) == 33
                and len(candidate["sides"][side]["centerline_samples"]) == 33,
                "Incomplete forearm centreline")
        ids = baseline["immutable_source_skin_selector"]["source_vertex_ids"][side]
        require(bool(ids) and ids == candidate["immutable_source_skin_selector"]["source_vertex_ids"][side],
                "Changed or empty source forearm selector")
    require(sha(scene) in note.read_text(encoding="utf-8"), "Pixel note is not bound to this native SHA")
    raw = H / "out" / ("waist_compensated_review_cpu" if n == 4 else f"initial_v{n}_review_cpu")
    grip_raw = H / "out" / f"grip_v{n}_review_cpu"
    rm, images = render_inputs(raw, ["right", "front34", "left", "game"], sha(scene), sha(case), inputs)
    gm, close = render_inputs(grip_raw, ["front"], sha(scene), sha(case), inputs)
    for name in ("guard_audit_v2.json", "guard_structural_regression.json", "wood_contact_symmetry.json"):
        p = H / "out" / name
        inputs[p] = sha(p)
    for p in sorted((H / "out").glob("case_definition_v[1-9].json")):
        inputs[p] = sha(p)
    # Preserve small prior notes/receipts and their source hashes, not every failed output.
    history = [V / "diagnostic_AD/static_pixel_review.md", V / "diagnostic_v3/static_pixel_review.md",
               H / "out/inspect_initial_v3_independent.json"]
    if n >= 4:
        for name in ("initial_pose_v3.blend", "initial_pose_v3.json", "waist_compensated_reach.py",
                     "waist_compensated_reach.json", "waist_compensated_reach_near10.json",
                     "replay_initial_v4_basis_cli.py", "v4_basis_replay_cli_check.json",
                     "v4_replay_cli_upgrade.json"):
            p = H / "out" / name
            require(p.is_file(), "Missing v4 reproduction dependency: " + name)
            inputs[p] = sha(p)
    for p in history:
        require(p.is_file(), "Missing preserved historical receipt: " + str(p))
        inputs[p] = sha(p)
    if not (dest / "composite_manifest.json").exists():
        subprocess.run([sys.executable, str(H / "assemble_initial_review.py"),
                        "--scene", str(scene), "--raw", str(raw), "--review", str(dest)], cwd=R, check=True)
    for name, p in images.items():
        require(sha(dest / "initial" / name / "f00001.png") == sha(p), "Assembler image changed")
    composite = read(dest / "composite_manifest.json")
    require(composite["native_initial"]["sha256"] == sha(scene)
            and len(composite["native_images"]) == 4, "Composite binding mismatch")
    require(composite["render_manifest"]["sha256"] == sha(rm)
            and not composite["author_approved"] and not composite["installed"],
            "Existing composite belongs to another render/case or approval state")
    for row in composite["native_images"] + composite["boards"]:
        p = path(row["path"])
        require(p.is_relative_to(dest) and sha(p) == row["sha256"], "Composite artifact changed")
    copy_bound(close["front"], dest / "initial_grips_close.png")
    require(sha(dest / "initial_grips_close.png") == sha(close["front"]), "Close-up copy changed")
    copies = [(checks, "saved_initial_checks.json"), (params, "initial_fit_receipt.json"),
              (case, "case.json"), (rm, "initial/render_manifest.json"), (gm, "grip_render_manifest.json"),
              (H / "out/guard_audit_v2.json", "guard_native_regression.json"),
              (H / "out/guard_structural_regression.json", "guard_structural_regression.json"),
              (H / "out/wood_contact_symmetry.json", "source_wood_grip_symmetry.json")]
    summary = H / f"out/fit_summary_v{n}.json"
    if summary.is_file():
        inputs[summary] = sha(summary)
        copies.append((summary, "initial_fit_summary.json"))
    for src, name in copies:
        portable(src, dest / name)
    for src, name in ((note, "static_pixel_review.md"), (H / "README.md", "README.md"),
                      (H / "FAILURE_REVIEW.md", "FAILURE_REVIEW.md")):
        copy_bound(src, dest / name)
    for src in history:
        if src == note:
            continue
        suffix = ("AD_pixel_review.md" if "diagnostic_AD" in src.parts else
                  "v3_pixel_review.md" if "diagnostic_v3" in src.parts else src.name)
        target = dest / "history" / suffix
        target.parent.mkdir(parents=True, exist_ok=True)
        copy_bound(src, target)
    require(all(sha(p) == digest for p, digest in inputs.items()), "Source input changed during packet capture")
    prefs = c["review_preferences"]
    owned_files = {p for p in H.rglob("*") if p.is_file()
                   and "out" not in p.relative_to(H).parts
                   and "__pycache__" not in p.parts and p.suffix != ".pyc"}
    owned_files.update(p for p in inputs if p.is_relative_to(H / "out"))
    owned_files.update(history)
    owned_files.update(p for p in dest.rglob("*") if p.is_file())
    manifest = {"schema": "hoplite_reset_initial_packet_r34/2", "version": n,
        "status": "PROPOSED_INITIAL_AUTHOR_PENDING" if prefs["near_body_haft_preference_met"] else "MECHANICAL_BASELINE_REVIEW_ONLY",
        "scope": "ONE initial static pose only; no finish, motion, bank approval, export or installation. U-HOP-02 open; B4 unchanged.",
        "author_approved": False, "installed": False, "installed_state": "B4 unchanged",
        "source": rec(SOURCE), "candidate": rec(scene), "params": rec(params), "case": rec(case),
        "checks": rec(dest / "saved_initial_checks.json"), "pixel_review": rec(dest / "static_pixel_review.md"),
        "preview": rec(dest / "initial_hold_four_views.png"), "grip_closeup": rec(dest / "initial_grips_close.png"),
        "composite_manifest": rec(dest / "composite_manifest.json"), "native_poses": 1, "rendered_native_images": 5,
        "native_checks_passed_with_explicit_declared_rules": True,
        "new_guard_policy": c["new_guard_frozen_policy_and_calibration"],
        "declared_contact_rule": c["independent_declared_complete_contact_rule"],
        "original_task_interval_failures_retained": c["original_R26_task_interval_failures_retained"],
        "prospective_task_failure_classification": classification, "review_preferences": prefs,
        "forearm_new_enclosed_identities": clearance["source_identity_comparisons"],
        "actual_blade_target": c["actual_blade_target"], "limitations": c["limitations"],
        "render_binding": "Actual raw source names retained; native byte SHA matches selected scene. Right view hides shield for diagnosis; other whole-body views equipped.",
        "dependencies": [rec(p) for p in sorted(inputs)],
        "files": [rec(p) for p in sorted(owned_files)]}
    write_json(dest / "manifest.json", manifest)
    print("Prepared fresh initial-only packet:", dest.relative_to(R).as_posix())


if __name__ == "__main__":
    main()
