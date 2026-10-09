"""Verify full R36 review media and publish a compact manifest without moving files.

python publish_review.py --media REVIEW/media_manifest.json [--out REVIEW/publication_manifest.json]
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

ACTION = Path(__file__).resolve().parent
REPO = ACTION.parents[3]
REVIEW_ROOT = REPO / "art/hoplite/review/dig_natural_arms_r38"
CARDINAL = ("front", "back", "left", "right")
SCHEMA = "hoplite_r36_native_motion_review_media/1"
PREFIX = "dig_natural_arms_r38"


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inside(path, root):
    path, root = Path(path).resolve(), Path(root).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"Path must remain within {root}: {path}")
    return path


def portable(path):
    return inside(path, REPO).relative_to(REPO).as_posix()


def repo_path(raw):
    path = Path(raw)
    return inside(path if path.is_absolute() else REPO / path, REPO)


def load(path):
    def unique(pairs):
        result = {}
        for name, value in pairs:
            if name in result:
                raise ValueError("Duplicate JSON field: " + name)
            result[name] = value
        return result
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError("Nonfinite JSON: " + x)))


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("Finite numeric metadata required")
    return float(value)


def integer(value):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("Integer native frame/count required")
    return value


def verify(media_path):
    media = load(media_path)
    if media.get("schema") != SCHEMA or media.get("status") != "complete":
        raise ValueError("A complete full review media manifest is required")
    if media.get("manifest_kind") == "publication_selection":
        raise ValueError("Use the full media manifest, not a publication selection")
    pins = {media_path: sha(media_path)}
    for path_key, hash_key in (("source_scene", "source_sha256"),
                               ("cycle_path", "cycle_sha256"),
                               ("render_manifest", "render_manifest_sha256")):
        path = repo_path(media[path_key])
        digest = sha(path)
        if digest != media[hash_key]:
            raise ValueError("Changed pinned input: " + str(path))
        pins[path] = digest
    render_path = repo_path(media["render_manifest"])
    inside(render_path, ACTION / "out")
    render, recipe = load(render_path), load(repo_path(media["cycle_path"]))
    if (render.get("schema") != "hoplite_r36_native_motion_render/1"
            or render.get("status") != "complete" or render.get("diagnostic_static_checkpoint")):
        raise ValueError("Complete motion render metadata required")
    runtime = [(render["render_script"], render["render_script_sha256"]),
               (media["assembly_script"], media["assembly_script_sha256"]),
               (render["direction_receipt"], render["direction_receipt_sha256"])]
    runtime.extend((item["path"], item["sha256"]) for item in media["configurations"].values() if isinstance(item, dict))
    for raw, expected in runtime:
        path = repo_path(raw)
        digest = sha(path)
        if digest != expected:
            raise ValueError("Changed pinned runtime script/configuration/direction: " + str(path))
        pins[path] = digest
    for field in ("source_scene", "source_sha256", "cycle_path", "cycle_sha256", "fps",
                  "saved_timeline", "frames", "views", "cameras"):
        if media[field] != render[field]:
            raise ValueError("Full media/render metadata disagree: " + field)
    if media["renderer_script_sha256"] != render.get("render_script_sha256"):
        raise ValueError("Renderer identity differs between manifests")
    if media["native_image_size_px"] != render["size_px"]:
        raise ValueError("Native image sizes disagree")
    camera_bytes = json.dumps(media["cameras"], sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    if hashlib.sha256(camera_bytes).hexdigest() != media["camera_metadata_sha256"]:
        raise ValueError("Camera metadata hash differs")
    for field, item in media["configurations"].items():
        if isinstance(item, dict):
            hash_key = "sprite_config_sha256" if field == "sprite_config_path" else field + "_sha256"
            if item != {"path": render[field], "sha256": render[hash_key]}:
                raise ValueError("Configuration metadata differs: " + field)
        elif item != render.get(field):
            raise ValueError("Configuration hash differs: " + field)
    views = media["views"]
    if len(set(views)) != len(views) or not set(CARDINAL).issubset(views):
        raise ValueError("All four anatomical level views required")
    if not set(views).issubset((*CARDINAL, "front34", "game")) or not set(views).issubset(media["cameras"]):
        raise ValueError("Unknown or unrecorded camera view")
    fps = number(media["fps"])
    timeline = media["saved_timeline"]
    start, end = integer(timeline["start"]), integer(timeline["end"])
    duration = number(timeline["duration_s"])
    if fps <= 0 or end <= start or abs(duration - (end-start)/fps) > 1e-6:
        raise ValueError("Native timeline/fps disagree")
    if abs(number(recipe["fps"])-fps) > 1e-6 or abs(number(recipe["duration"])-duration) > 1e-6:
        raise ValueError("Live recipe timing differs from saved review")
    records, frames = render["records"], media["frames"]
    if frames != [integer(r["frame"]) for r in records] or not frames:
        raise ValueError("Native records/frame list disagree")
    if frames[0] != start or frames[-1] != end or any(b <= a for a, b in zip(frames, frames[1:])):
        raise ValueError("Increasing frames including full recovery required")
    if render.get("full_timeline_endpoints_rendered") is not True:
        raise ValueError("Render must explicitly confirm both full-timeline endpoints")
    if render.get("all_native_frames_rendered") is not (frames == list(range(start, end+1))):
        raise ValueError("All-native coverage flag differs from the actual native frame list")
    if integer(media["native_frame_count"]) != len(records):
        raise ValueError("Native frame count differs")
    if integer(render["native_image_count"]) != len(records)*len(views):
        raise ValueError("Render native image count differs")
    # Exactly the assembler's cumulative-centisecond quantization, including
    # the10ms endpoint hold borrowed from an earlier interval.
    times = [number(r["t"]) for r in records]
    edges = [round(t*100) for t in times]
    ticks = [b-a for a, b in zip(edges, edges[1:])]
    if any(t <= 0 for t in ticks):
        raise ValueError("Collapsed interior GIF interval")
    donor = next((i for i in range(len(ticks)-1, -1, -1) if ticks[i] > 1), None)
    if donor is None:
        raise ValueError("Missing visible recovery endpoint duration")
    ticks[donor] -= 1
    durations = [t*10 for t in ticks] + [10]
    timing = {"native_duration_s": duration, "quantized_duration_ms": sum(durations),
              "quantization_error_ms": sum(durations)-duration*1000,
              "endpoint_hold_ms": 10, "borrowed_from_sample_index": donor}
    if media["timing"] != timing:
        raise ValueError("Full media GIF timing differs from native records")
    outputs = media["outputs"]
    if not isinstance(outputs, dict) or not outputs:
        raise ValueError("Nonempty full output inventory required")
    native = {}
    for raw, item in outputs.items():
        path = inside(repo_path(raw), media_path.parent)
        if portable(path) != raw or path in pins or sha(path) != item["sha256"]:
            raise ValueError("Missing, duplicated or changed full output: " + raw)
        if path.stat().st_size != integer(item["bytes"]):
            raise ValueError("Full output byte count differs: " + raw)
        pins[path] = item["sha256"]
        if item["kind"] == "unaltered_native_png":
            key = (integer(item["frame"]), item["view"])
            if key in native:
                raise ValueError("Duplicated native frame/view")
            native[key] = (raw, item)
    if set(native) != {(frame, view) for frame in frames for view in views}:
        raise ValueError("Full inventory lost native frame/view coverage")
    for record in records:
        frame, t = record["frame"], number(record["t"])
        if abs(t-(frame-start)/fps) > 1e-6 or set(record["views"]) != set(views):
            raise ValueError("Invalid native record timing/views")
        for view in views:
            _, item = native[(frame, view)]
            rendered = record["views"][view]
            path = inside(render_path.parent / rendered["image"], render_path.parent)
            if item["sha256"] != rendered["sha256"] or item["native_t"] != t or sha(path) != rendered["sha256"]:
                raise ValueError("Copied/rendered native PNG identity differs")
            pins[path] = rendered["sha256"]
    phases = render.get("phases") or [{"phase": k["phase"], "t": k["t"]} for k in recipe.get("knots", [])]
    phases = phases or [{"phase": name, "t": t} for name, t in recipe.get("phase_times", {}).items()]
    phases = [{"phase": records[0]["phase"], "t": times[0]}, *phases,
              {"phase": records[-1]["phase"], "t": times[-1]}]
    expected_phases, phase_ids = [], set()
    for phase in phases:
        name, t = str(phase["phase"]), number(phase["t"])
        if not name or not 0 <= t <= duration:
            raise ValueError("Invalid native phase knot")
        if (name, t) in phase_ids:
            continue
        phase_ids.add((name, t))
        record = min(records, key=lambda r: (abs(r["t"]-t), r["frame"]))
        expected_phases.append({"phase": name, "requested_t": t, "native_frame": record["frame"],
            "native_t": record["t"], "sample_delta_s": record["t"]-t, "record_phase": record["phase"]})
    if media["key_phase_samples"] != expected_phases:
        raise ValueError("Full key phase labels/samples differ from native phase knots")
    phase_frames = []
    by_frame = {r["frame"]: r for r in records}
    for phase in media["key_phase_samples"]:
        frame = integer(phase["native_frame"])
        requested = number(phase["requested_t"])
        if frame not in by_frame or not 0 <= requested <= duration:
            raise ValueError("Key phase sample is outside the rendered motion")
        nearest = min(records, key=lambda r: (abs(r["t"]-requested), r["frame"]))
        if nearest["frame"] != frame or phase["native_t"] != nearest["t"] or phase["record_phase"] != nearest["phase"]:
            raise ValueError("Key phase sample differs from nearest native record")
        if abs(number(phase["sample_delta_s"])-(nearest["t"]-requested)) > 1e-8:
            raise ValueError("Key phase sample time delta differs")
        if frame not in phase_frames:
            phase_frames.append(frame)
    if not phase_frames or start not in phase_frames or end not in phase_frames:
        raise ValueError("Key phases must include initial and complete recovery")
    selected = []
    for name, kind in ((PREFIX+"_4view.gif", "looping_native_size_gif"),
                       (PREFIX+"_4view_key_phases.png", "native_size_contact_sheet")):
        matches = [raw for raw in outputs if Path(raw).name == name]
        if len(matches) != 1 or outputs[matches[0]]["kind"] != kind:
            raise ValueError("Exactly one unchanged four-view media file required: " + name)
        selected.append(matches[0])
    gif = outputs[selected[0]]
    if media["gif_readbacks"]["4view"] != {k:v for k, v in gif.items() if k not in ("sha256", "bytes", "kind")}:
        raise ValueError("Four-view GIF inventory/readback metadata differ")
    if gif["source_sample_count"] != len(records) or gif["source_sample_durations_ms"] != durations or gif["actual_duration_ms"] != sum(durations):
        raise ValueError("Four-view GIF timing/sample metadata differ")
    if (not 1 <= integer(gif["actual_gif_frame_count"]) <= len(records)
            or gif["pillow_merged_sample_count"] != len(records)-gif["actual_gif_frame_count"]
            or len(gif["actual_gif_frame_durations_ms"]) != gif["actual_gif_frame_count"]
            or sum(gif["actual_gif_frame_durations_ms"]) != sum(durations)):
        raise ValueError("Four-view GIF readback count/duration differ")
    if not gif.get("final_endpoint_display_checked") or not gif.get("duplicate_merge_equivalence_checked") or gif.get("loop") != 0:
        raise ValueError("Four-view GIF lacks completed readback")
    for frame in phase_frames:
        selected.extend(native[(frame, view)][0] for view in CARDINAL)
    return media, render, pins, selected, phase_frames


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--media", required=True, type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    media_path = inside(args.media, REVIEW_ROOT)
    out = inside(args.out or media_path.parent / "publication_manifest.json", media_path.parent)
    if out.parent != media_path.parent or out.suffix.lower() != ".json" or out.exists():
        raise ValueError("Publication manifest must be a fresh JSON in the same media folder")
    media, render, pins, selected, phase_frames = verify(media_path)
    compact_fields = ("sha256", "bytes", "kind", "frame", "view", "native_t", "cells", "size_px",
                      "source_sample_count", "actual_gif_frame_count", "pillow_merged_sample_count",
                      "actual_duration_ms", "canvas_size_px", "loop", "final_endpoint_display_checked")
    outputs = {raw: {k:v for k, v in media["outputs"][raw].items() if k in compact_fields} for raw in selected}
    raw_dir = repo_path(media["render_manifest"]).parent
    fresh_raw = portable(raw_dir)+"_regenerated_FRESH"
    hidden_shield = "Byzantine_Left_Forearm_Shield"
    global_hidden = render["diagnostic_hidden_objects"]
    if global_hidden not in ([], [hidden_shield]):
        raise ValueError("Recorded global diagnostic visibility cannot be reconstructed")
    hide_shield = bool(global_hidden)
    clear_right = (render.get("view_labels", {}).get("right") == "right (arm view)"
                   or not hide_shield and render["diagnostic_hidden_objects_by_view"].get("right") == [hidden_shield])
    expected_hidden = {v: [hidden_shield] if hide_shield or clear_right and v == "right" else [] for v in media["views"]}
    if render["diagnostic_hidden_objects_by_view"] != expected_hidden:
        raise ValueError("Recorded per-view diagnostic visibility cannot be reconstructed")
    focus = render["focus"]
    if not isinstance(focus, list) or len(focus) != 3:
        raise ValueError("Three recorded camera-focus coordinates required")
    samples, step = integer(render["samples"]), integer(render["default_sample_step"])
    ortho, device = number(render["ortho_scale"]), render["render_device"]
    if min(samples, step) <= 0 or ortho <= 0 or device not in ("CPU", "OPTIX"):
        raise ValueError("Recorded render settings cannot be reconstructed")
    render_argv = ["blender", "--background", media["source_scene"], "--python", render["render_script"], "--",
                   "--out", fresh_raw, "--views", ",".join(media["views"]),
                   "--frames", ",".join(str(f) for f in media["frames"]), "--step", str(step),
                   "--size", str(integer(media["native_image_size_px"])), "--samples", str(samples),
                   "--device", device, "--focus", *[str(number(v)) for v in focus],
                   "--ortho", str(ortho), "--recipe-json", media["cycle_path"]]
    if render["preview_soil"]["enabled"]:
        render_argv.append("--soil-preview")
    if hide_shield:
        render_argv.append("--diagnostic-hide-shield")
    if clear_right:
        render_argv.append("--diagnostic-clear-right")
    regen_argv = ["python", portable(ACTION / "assemble_review.py"), "--scene", media["source_scene"],
                  "--raw", fresh_raw, "--review", portable(media_path.parent)+"_regenerated_FRESH",
                  "--recipe-json", media["cycle_path"]]
    dependency_path = ACTION / "out/final_packaging_render_dependencies.json"
    if not dependency_path.is_file():
        dependency_path = ACTION.parent / "dig_complete_r36_motion/out/final_packaging_render_dependencies.json"
    cache_prerequisite = {"required": True,
        "note": "Before rendering in a clean clone, restore the native helmet PBR cache from the pinned upstream archive and validate extracted map hashes; the saved scene alone does not supply this runtime cache.",
        "dependency_inventory": None}
    if dependency_path.is_file():
        pins[dependency_path] = sha(dependency_path)
        cache_prerequisite["dependency_inventory"] = {"path": portable(dependency_path), "sha256": pins[dependency_path]}
    command = lambda argv: " ".join('"'+v+'"' if " " in v else v for v in argv)
    local = {raw: {k:item[k] for k in ("sha256", "bytes", "kind")} for raw, item in media["outputs"].items() if raw not in outputs}
    copied = ("source_scene", "source_sha256", "cycle_path", "cycle_sha256", "render_manifest",
              "render_manifest_sha256", "assembly_script", "assembly_script_sha256", "renderer_script_sha256",
              "configurations", "cameras", "camera_metadata_sha256", "fps", "saved_timeline", "frames",
              "native_frame_count", "views", "native_image_size_px", "label_band_px", "timing",
              "key_phase_samples", "limitations", "phase_display_annotation")
    result = {"schema": SCHEMA, "status": "complete", "manifest_kind": "publication_selection",
              "publication_schema": "hoplite_r36_native_motion_review_publication/1", "author_approved": False,
              "scope": "Verified publication selection only. Native preview timing is the saved scene's declared duration; no game-speed, motion acceptance or installation claim.",
              **{field: media[field] for field in copied},
              "publication_script": portable(Path(__file__)), "publication_script_sha256": sha(__file__),
              "full_media_manifest": {"path": portable(media_path), "sha256": pins[media_path], "output_count": len(media["outputs"])},
              "selected_key_phase_frames": phase_frames, "outputs": outputs,
              "all_native_frames_rendered": render.get("all_native_frames_rendered"),
              "full_timeline_endpoints_rendered": render.get("full_timeline_endpoints_rendered"),
              "local_uncommitted": {"status": "RETAINED_LOCAL_FULL_INVENTORY_NOT_SELECTED_FOR_PUBLICATION",
                  "full_inventory": {"path": portable(media_path), "sha256": pins[media_path]},
                  "remaining_output_count": len(local), "outputs": local,
                  "render_regeneration_argv": render_argv, "render_regeneration_command": command(render_argv),
                  "required_render_script_sha256": render["render_script_sha256"],
                  "native_PBR_cache_restore_prerequisite": cache_prerequisite,
                  "regeneration_argv": regen_argv,
                  "regeneration_command": command(regen_argv),
                  "note": "Existing full inventory, per-view GIFs and remaining native PNGs are retained unchanged. Run rendering first, then assembly, from the repository root with the recorded script/configuration pins and fresh raw/review output folders."},
              "verification": {"full_inventory_sha256_verified": True, "output_count": len(media["outputs"]),
                  "native_png_copies_match_render_manifest": True, "source_recipe_live_hashes_verified": True,
                  "render_manifest_hash_and_metadata_verified": True}, "manifest_self_hash_excluded": True}
    for path, digest in pins.items():
        if sha(path) != digest:
            raise ValueError("Input changed during publication: " + str(path))
    with out.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(result, indent=2, allow_nan=False)+"\n")
    print("R36_PUBLICATION_COMPLETE", portable(out), len(outputs), len(local), flush=True)
    return result


if __name__ == "__main__":
    main()
