"""Assemble hash-pinned native R36 review images; never render or edit a scene.

python assemble_review.py --scene out/motion.blend --raw out/rendered --review REVIEW
"""
import argparse
import hashlib
import json
import math
import shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ACTION = Path(__file__).resolve().parent
REPO = ACTION.parents[3]
RAW_ROOT = ACTION / "out"
REVIEW_ROOT = REPO / "art/hoplite/review/dig_natural_arms_r38"
LEVEL_VIEWS = ("front", "back", "left", "right")
LABEL = 48
BG = (219, 217, 209)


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


def repo_path(value):
    path = Path(value)
    return inside(path if path.is_absolute() else REPO / path, REPO)


def finite(value, label):
    if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value):
        raise ValueError(f"Finite numeric {label} required")
    return float(value)


def integer(value, label):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"Native integer {label} required")
    return value


def typeface(size=16):
    for path in (Path("C:/Windows/Fonts/arial.ttf"), Path("C:/Windows/Fonts/segoeui.ttf")):
        if path.is_file():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def gif_durations(records, duration_s):
    """Quantize cumulative boundaries, preserving a visible exact endpoint."""
    times = [finite(row["t"], "record time") for row in records]
    if len(times) < 2 or any(b <= a for a, b in zip(times, times[1:])):
        raise ValueError("At least two strictly increasing native timestamps required")
    duration_s = finite(duration_s, "native duration")
    if duration_s <= 0 or abs(times[0]) > 1e-6 or abs(times[-1] - duration_s) > 1e-6:
        raise ValueError("Records must include t=0 and the exact full-recovery endpoint")
    edges = [round(t * 100) for t in times]
    intervals = [b - a for a, b in zip(edges, edges[1:])]
    if any(ticks <= 0 for ticks in intervals):
        raise ValueError("Interior GIF interval collapsed at 10ms precision; reduce sampling rate")
    donor = next((i for i in range(len(intervals)-1, -1, -1) if intervals[i] > 1), None)
    if donor is None:
        raise ValueError("No interval can donate 10ms to display the final recovery endpoint")
    intervals[donor] -= 1
    durations = [ticks * 10 for ticks in intervals] + [10]
    assert sum(durations) == edges[-1] * 10
    return durations, {"native_duration_s": duration_s,
                       "quantized_duration_ms": sum(durations),
                       "quantization_error_ms": sum(durations) - duration_s * 1000,
                       "endpoint_hold_ms": 10, "borrowed_from_sample_index": donor}


def run_sequence(hashes, durations):
    result = []
    for index, (digest, duration) in enumerate(zip(hashes, durations)):
        if result and result[-1]["pixel_sha256"] == digest:
            result[-1]["duration_ms"] += duration
            result[-1]["indices"].append(index)
        else:
            result.append({"pixel_sha256": digest, "duration_ms": duration, "indices": [index]})
    return result


def save_gif(path, frames, durations, palette):
    """Read back composited GIF pixels/timing; accept only equivalent duplicate runs."""
    encoded = [im.quantize(palette=palette, dither=Image.Dither.NONE) for im in frames]
    hashes = [hashlib.sha256(im.convert("RGB").tobytes()).hexdigest() for im in encoded]
    expected_runs = run_sequence(hashes, durations)
    encoded[0].save(path, save_all=True, append_images=encoded[1:], duration=durations,
                    loop=0, disposal=2, optimize=False)
    actual_hashes, actual_durations = [], []
    with Image.open(path) as saved:
        if saved.info.get("loop") != 0 or saved.size != frames[0].size:
            raise ValueError("Saved GIF lost loop or native canvas dimensions")
        for i in range(saved.n_frames):
            saved.seek(i)
            dt = saved.info.get("duration", 0)
            if not isinstance(dt, int) or dt <= 0 or dt % 10:
                raise ValueError("Saved GIF has invalid centisecond duration")
            actual_durations.append(dt)
            actual_hashes.append(hashlib.sha256(saved.convert("RGB").tobytes()).hexdigest())
    actual_runs = run_sequence(actual_hashes, actual_durations)
    same = lambda rows: [(r["pixel_sha256"], r["duration_ms"]) for r in rows]
    if same(actual_runs) != same(expected_runs) or sum(actual_durations) != sum(durations):
        raise ValueError("Saved GIF changed its displayed frame sequence or duration")
    if actual_hashes[-1] != hashes[-1] or len(actual_hashes) > len(frames):
        raise ValueError("Saved GIF lost the final endpoint or added frames")
    return {"source_sample_count": len(frames), "actual_gif_frame_count": len(actual_hashes),
            "pillow_merged_sample_count": len(frames)-len(actual_hashes),
            "encoding_identical_run_count": len(expected_runs),
            "actual_gif_frame_durations_ms": actual_durations,
            "actual_duration_ms": sum(actual_durations),
            "source_sample_durations_ms": durations,
            "encoding_runs": expected_runs, "decoded_runs": actual_runs,
            "canvas_size_px": list(frames[0].size), "duplicate_merge_equivalence_checked": True,
            "final_endpoint_display_checked": True, "loop": 0}


def phase_samples(manifest, cycle, records):
    phases = manifest.get("phases")
    if not phases:
        phases = [{"phase": k["phase"], "t": k["t"]} for k in cycle.get("knots", [])]
    if not phases:
        phases = [{"phase": name, "t": t} for name, t in cycle.get("phase_times", {}).items()]
    if not phases:
        raise ValueError("Actual phase knots required for contact sheets")
    # Keep the complete action's initial and final samples visible in phase media.
    phases = [{"phase": records[0]["phase"], "t": records[0]["t"]}, *phases,
              {"phase": records[-1]["phase"], "t": records[-1]["t"]}]
    result, seen = [], set()
    for phase in phases:
        t = finite(phase["t"], "phase knot time")
        name = str(phase["phase"])
        if not name or t < -1e-6 or t > records[-1]["t"] + 1e-6:
            raise ValueError("Phase knot lies outside the saved action")
        key = (name, t)
        if key in seen:
            continue
        seen.add(key)
        record = min(records, key=lambda r: abs(r["t"]-t))
        result.append({"phase": name, "requested_t": t, "native_frame": record["frame"],
                       "native_t": record["t"], "sample_delta_s": record["t"]-t,
                       "record_phase": record["phase"], "record": record})
    return result


def verify_inputs(scene, raw, recipe):
    manifest_path = raw / "render_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    cycle = json.loads(recipe.read_text(encoding="utf-8"))
    if manifest.get("status") != "complete":
        raise ValueError("Only a complete render manifest may be assembled")
    if repo_path(manifest["source_scene"]) != scene or sha(scene) != manifest["source_sha256"]:
        raise ValueError("Saved scene differs from the rendered source")
    if repo_path(manifest["cycle_path"]) != recipe or sha(recipe) != manifest["cycle_sha256"]:
        raise ValueError("Cycle recipe differs from the rendered recipe")
    fps = finite(manifest["fps"], "fps")
    if fps <= 0:
        raise ValueError("Positive native fps required")
    timeline = manifest["saved_timeline"]
    start, end = integer(timeline["start"], "start"), integer(timeline["end"], "end")
    duration = finite(timeline["duration_s"], "timeline duration")
    if end <= start or abs(duration-(end-start)/fps) > 1e-6:
        raise ValueError("Timeline bounds, fps and native duration disagree")
    frames = [integer(f, "frame") for f in manifest["frames"]]
    records = manifest["records"]
    if not records or frames != [r["frame"] for r in records]:
        raise ValueError("Frame records differ from the complete manifest frame list")
    if any(b <= a for a, b in zip(frames, frames[1:])) or frames[0] != start or frames[-1] != end:
        raise ValueError("Unique increasing frames including both full-action endpoints required")
    views = manifest["views"]
    if len(set(views)) != len(views) or not set(LEVEL_VIEWS).issubset(views):
        raise ValueError("All four anatomical level front/back/left/right views required")
    if any(v not in (*LEVEL_VIEWS, "front34", "game") for v in views):
        raise ValueError("Unknown view in render manifest")
    size = integer(manifest["size_px"], "native image size")
    if not 1 <= size <= 600:
        raise ValueError("Native review size must be at most 600px (draft normally 480)")
    cameras = manifest.get("cameras")
    if not isinstance(cameras, dict) or not set(views).issubset(cameras):
        raise ValueError("Every rendered view requires recorded camera metadata")
    for record in records:
        integer(record["frame"], "record frame")
        t = finite(record["t"], "record time")
        if abs(t-(record["frame"]-start)/fps) > 1e-6:
            raise ValueError("Record time differs from the native timeline")
        if not isinstance(record["phase"], str) or not record["phase"]:
            raise ValueError("Each native record requires a phase label")
        if set(record["views"]) != set(views):
            raise ValueError("Incomplete or inconsistent views in native record")
        for view in views:
            item = record["views"][view]
            path = inside(raw / item["image"], raw)
            if not path.is_file() or sha(path) != item["sha256"]:
                raise ValueError("Missing or changed native PNG: "+str(path))
            with Image.open(path) as image:
                if image.format != "PNG" or image.size != (size, size):
                    raise ValueError("Native PNG size/type differs from render manifest")
    configurations = {}
    for path_key, hash_key in (("sprite_config_path", "sprite_config_sha256"),
                               ("production_recipe", "production_recipe_sha256")):
        if path_key in manifest:
            path = repo_path(manifest[path_key])
            if hash_key not in manifest or sha(path) != manifest[hash_key]:
                raise ValueError("Rendered configuration changed: "+str(path))
            configurations[path_key] = {"path": portable(path), "sha256": sha(path)}
        elif hash_key in manifest:
            configurations[hash_key] = manifest[hash_key]
    durations, timing = gif_durations(records, duration)
    return manifest_path, manifest, cycle, configurations, durations, timing


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", required=True, type=Path)
    parser.add_argument("--raw", required=True, type=Path)
    parser.add_argument("--review", required=True, type=Path)
    parser.add_argument("--recipe-json", type=Path, default=ACTION / "cycle.json")
    args = parser.parse_args(argv)
    scene = inside(args.scene, REPO)
    raw = inside(args.raw, RAW_ROOT)
    review = inside(args.review, REVIEW_ROOT)
    recipe = inside(args.recipe_json, REPO)
    if not scene.is_file() or scene.suffix.lower() != ".blend":
        raise ValueError("An existing repository saved .blend scene is required")
    if review.exists() and any(review.iterdir()):
        raise ValueError("Review output must be fresh and empty; never overwrite prior media")
    manifest_path, manifest, cycle, configurations, durations, timing = verify_inputs(scene, raw, recipe)
    input_manifest_sha256 = sha(manifest_path)
    records, views, size = manifest["records"], manifest["views"], manifest["size_px"]
    selections = phase_samples(manifest, cycle, records)
    review.mkdir(parents=True, exist_ok=True)
    outputs, native = {}, {}
    def record_output(path, kind, **extra):
        outputs[portable(path)] = {"sha256": sha(path), "bytes": path.stat().st_size,
                                   "kind": kind, **extra}
    for record in records:
        for view in views:
            source = inside(raw / record["views"][view]["image"], raw)
            target = review / "native" / view / f"f{record['frame']:06d}.png"
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            if sha(target) != record["views"][view]["sha256"]:
                raise ValueError("Unaltered native PNG copy hash mismatch")
            native[(record["frame"], view)] = target
            record_output(target, "unaltered_native_png", frame=record["frame"], view=view,
                          native_t=record["t"])
    font = typeface(16)
    # The immutable renderer uses the coarse lever interval. Show the recipe's
    # separately declared rejoin in captions without changing native pixels or
    # the source render manifest's recorded phases.
    rejoin_start = float(cycle.get("phase_times", {}).get("shove", -1))
    rejoin_duration = float(cycle.get("arm_post_burial_rejoin_duration_s", 0))
    def display_phase(record):
        if rejoin_duration > 0 and rejoin_start < record["t"] < rejoin_start + rejoin_duration:
            return "post-burial tool/body rejoin"
        return record["phase"]
    def panel(record, view, selection=None):
        canvas = Image.new("RGB", (size, size+LABEL), BG)
        with Image.open(native[(record["frame"], view)]) as image:
            canvas.paste(image.convert("RGB"), (0, LABEL))
        draw = ImageDraw.Draw(canvas)
        draw.text((8, 4), f"{view} | f{record['frame']} | {record['t']:.3f}s", fill=(28,28,28), font=font)
        label = display_phase(record) if selection is None else f"{selection['phase']} | knot {selection['requested_t']:.3f}s"
        draw.text((8, 25), label, fill=(28,28,28), font=font)
        return canvas
    def four(record, selection=None):
        canvas = Image.new("RGB", (size*2, (size+LABEL)*2), BG)
        for i, view in enumerate(LEVEL_VIEWS):
            canvas.paste(panel(record, view, selection), ((i%2)*size, (i//2)*(size+LABEL)))
        return canvas
    # A shared palette is learned from actual native pixel colours without resizing.
    indices = sorted(set([0, len(records)-1, *[round(i*(len(records)-1)/8) for i in range(9)]]))
    samples = [BG, (28,28,28)]
    for index in indices:
        for view in views:
            image = panel(records[index], view)
            pixels = list(image.getdata())
            samples.extend(pixels[::max(1, len(pixels)//4096)])
    atlas = Image.new("RGB", (256, math.ceil(len(samples)/256)), BG)
    atlas.putdata(samples+[BG]*(atlas.width*atlas.height-len(samples)))
    palette = atlas.quantize(colors=256, method=Image.Quantize.MEDIANCUT)
    del atlas, samples
    prefix = "dig_natural_arms_r38"
    gifs = {}
    def gif(name, factory):
        images = [factory(record) for record in records]
        path = review / f"{prefix}_{name}.gif"
        result = save_gif(path, images, durations, palette)
        gifs[name] = result
        record_output(path, "looping_native_size_gif", **result)
        print("R36_ASSEMBLED_GIF", portable(path), result["actual_gif_frame_count"], result["actual_duration_ms"], flush=True)
    gif("4view", four)
    for view in views:
        gif(view, lambda record, view=view: panel(record, view))
    phase_dir = review / "key_phases"
    phase_dir.mkdir()
    phase_boards = []
    for i, selection in enumerate(selections):
        board = four(selection["record"], selection)
        path = phase_dir / f"phase_{i:02d}_f{selection['native_frame']:06d}.png"
        board.save(path)
        phase_boards.append(board)
        record_output(path, "native_4view_phase_board", phase=selection["phase"],
                      requested_t=selection["requested_t"], native_t=selection["native_t"],
                      native_frame=selection["native_frame"], size_px=list(board.size))
    def contact_sheet(images, cols, path):
        width, height = images[0].size
        sheet = Image.new("RGB", (width*cols, height*math.ceil(len(images)/cols)), BG)
        for i, image in enumerate(images):
            sheet.paste(image, ((i%cols)*width, (i//cols)*height))
        sheet.save(path)
        record_output(path, "native_size_contact_sheet", cells=len(images), size_px=list(sheet.size))
    contact_sheet(phase_boards, 2, review / f"{prefix}_4view_key_phases.png")
    for view in views:
        contact_sheet([panel(s["record"], view, s) for s in selections], 3,
                      review / f"{prefix}_{view}_key_phases.png")
    # Refuse a source or render-manifest mutation during media assembly.
    if sha(scene) != manifest["source_sha256"] or sha(recipe) != manifest["cycle_sha256"]:
        raise ValueError("Scene/recipe changed during assembly")
    original_manifest_hash = sha(manifest_path)
    if original_manifest_hash != input_manifest_sha256 or json.loads(manifest_path.read_text(encoding="utf-8")) != manifest:
        raise ValueError("Render manifest changed during assembly")
    camera_json = json.dumps(manifest["cameras"], sort_keys=True, separators=(",", ":"), allow_nan=False)
    receipt = {"schema": "hoplite_r36_native_motion_review_media/1", "status": "complete",
               "scope": "Review media only; native PNGs copied byte-for-byte, panels never resized or warped. GIFs use a shared 256-colour palette. No motion, anatomy, contact, author approval or installation verdict.",
               "author_approved": False,
               "source_scene": portable(scene), "source_sha256": manifest["source_sha256"],
               "cycle_path": portable(recipe), "cycle_sha256": manifest["cycle_sha256"],
               "render_manifest": portable(manifest_path), "render_manifest_sha256": original_manifest_hash,
               "assembly_script": portable(Path(__file__)), "assembly_script_sha256": sha(__file__),
               "renderer_script_sha256": manifest.get("render_script_sha256"),
               "configurations": configurations, "cameras": manifest["cameras"],
               "camera_metadata_sha256": hashlib.sha256(camera_json.encode()).hexdigest(),
               "fps": manifest["fps"], "saved_timeline": manifest["saved_timeline"],
               "frames": manifest["frames"], "native_frame_count": len(records), "views": views,
               "native_image_size_px": size, "label_band_px": LABEL, "timing": timing,
               "gif_readbacks": gifs,
               "key_phase_samples": [{k:v for k,v in s.items() if k!="record"} for s in selections],
               "outputs": outputs, "manifest_self_hash_excluded": True,
               "phase_display_annotation": {"scope": "Caption only; immutable native pixels and raw recorded phases unchanged.",
                   "post_burial_rejoin_start_s": rejoin_start,
                   "post_burial_rejoin_duration_s": rejoin_duration},
               "limitations": ["Only the listed rendered native frames are shown; skipped timeline frames remain unreviewed.",
                               "GIF colours are quantized; unaltered native PNGs retain the rendered pixels.",
                               "Labels occupy added bands outside each native image."]}
    path = review / "media_manifest.json"
    path.write_text(json.dumps(receipt, indent=2)+"\n", encoding="utf-8")
    print("R36_ASSEMBLY_COMPLETE", portable(path), len(outputs), flush=True)
    return receipt


if __name__ == "__main__":
    main()

