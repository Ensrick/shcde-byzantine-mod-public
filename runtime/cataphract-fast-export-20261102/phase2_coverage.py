"""Read actual float32 coverage for the one failed Cataphract walking film."""
from hashlib import sha256
import os
import sys
import time

ACTION = "lance_walk"
FRAME = 2
FACING = 6
GROUP = 0
EXTENT = (1536, 1034)
TARGET = "core_lamellar_steel"
REFERENCE_POSITIVE_ALPHA = 24150


def run_observation(cap, np, scope, capture, check, gpu_check, report, *, wait_gpu_entry):
    if (scope["sourceFrame"], scope["facing"], scope["groupIndex"], scope["contexts"],
        scope["width"], scope["height"]) != (FRAME,FACING,GROUP,14,*EXTENT):
        raise ValueError("Exact affected native film scope required")
    jobs = report.setdefault("jobs", [])
    if jobs:
        raise RuntimeError("Only one native frame-2 coverage film per process")
    observation = report.setdefault("phase2_coverage", {})
    nonce = f"{os.getpid()}-{time.time_ns()}"

    def before_sampling():
        if jobs:
            raise RuntimeError("Only one native frame-2 coverage film per process")
        wait_gpu_entry(check,gpu_check,report.setdefault("phase2_gpu_entry", {}))
        jobs.append(dict(label=scope["arm"],nonce=nonce))
        print("CAT_CATALOGUE_FILM_BEGIN " + nonce,file=sys.stderr,flush=True)

    try:
        capture(cap,np,before_sampling,observation)
    finally:
        if len(jobs) == 1:
            print("CAT_CATALOGUE_FILM_END " + nonce,file=sys.stderr,flush=True)
    if len(jobs) != 1 or "coverage" not in observation:
        raise RuntimeError("Actual bounded render and detached coverage required")
    check("after_phase2_coverage")


class FilmCoverage:
    """Observe one borrowed film. Keep only counts, tile locations and hashes."""

    def __init__(self, order, extent, boxes, positions, np):
        order = tuple(order)
        if (extent != EXTENT or len(order) != 14 or len(set(order)) != 14
                or TARGET not in order[:8] or any(not key.startswith("core_") for key in order[:8])
                or any(not key.startswith("horse_") for key in order[8:])
                or set(boxes) != set(positions) or set(boxes) != set(order)):
            raise ValueError("Exact frame-2 facing-6 core/horse film required")
        width, height = extent
        self.tiles = {}
        for key in order:
            _, _, w, h = boxes[key]
            x, y = positions[key]
            if not (0 <= x and 0 <= y and 0 < w <= width-x and 0 < h <= height-y):
                raise ValueError("Original context tile lies outside the film: " + key)
            self.tiles[key] = x, y, w, h
        self.np = np
        self.record = None

    def observe(self, fields):
        np = self.np
        if self.record is not None:
            raise RuntimeError("One detached coverage observation per rendered film")
        alpha = fields.rgba[:, :, 3]
        arrays = {"alpha": alpha, "weight": fields.weight, "depth": fields.aid, "team": fields.team}
        expected = (EXTENT[1], EXTENT[0])
        if any(array.shape != expected or array.dtype != np.float32 or array.flags.writeable
               for array in arrays.values()):
            raise ValueError("Borrowed exact float32 film arrays required")
        rows = []
        for key, tile in self.tiles.items():
            x, y, w, h = tile
            sample = np.s_[y:y+h, x:x+w]
            row = dict(case=key, tile=list(tile), positive={}, maxima={}, floatSha256={})
            for name, array in arrays.items():
                cropped = array[sample]
                if not np.isfinite(cropped).all():
                    raise ValueError("Nonfinite field in original context tile: " + key)
                row["positive"][name] = int(np.count_nonzero(cropped > 0))
                row["maxima"][name] = float(cropped.max())
                row["floatSha256"][name] = sha256(cropped.tobytes(order="C")).hexdigest()
            rows.append(row)
        self.record = dict(action=ACTION, sourceFrame=FRAME, facing=FACING,
                           group=GROUP, extent=list(EXTENT), tiles=rows,
                           fullFilmPositiveAlpha=int(np.count_nonzero(alpha > 0)),
                           originalRetainedTargetCoveredPixels=REFERENCE_POSITIVE_ALPHA)


def current_film(schedule):
    """Select the existing plan. Do not repack, split or change the tile order."""
    from original_facing_group import OriginalFacingGroupPlanner

    if type(schedule) is not OriginalFacingGroupPlanner:
        raise TypeError("Existing original facing planner required")
    matches = [film for film in schedule.films if (film.facing, film.group) == (FACING, GROUP)]
    if len(matches) != 1:
        raise ValueError("Exactly one original core/horse film required")
    film = matches[0]
    if (film.plan.width, film.plan.height) != EXTENT or len(film.cases) != 14:
        raise ValueError("Affected native film extent differs from the failed source frame")
    return film


def original_schedule(cap):
    from original_facing_group import OriginalFacingGroupPlanner
    from view_batch import plan_batches

    if cap.full_source is not True or cap.plan_policy is not OriginalFacingGroupPlanner:
        raise ValueError("Exact complete original-layout appearance planner required")
    boxes = cap._boxes(tuple(cap.entry_views))
    return boxes, OriginalFacingGroupPlanner(cap.render_keys, cap.entry_views, boxes, plan_batches,
        full_source=True, mode="pbr2x", max_contexts=cap.max_contexts, max_pixels=cap.max_pixels)


def current_observer(film, boxes, np):
    tiles = {entry: (x, y) for entry, x, y in film.plan.placements}
    entries = {case: f"{case}__face_{FACING}" for case in film.cases}
    return FilmCoverage(film.cases, EXTENT, {case: boxes[entry] for case, entry in entries.items()},
                        {case: tiles[entry] for case, entry in entries.items()}, np)


def capture_original(cap, np, before_sampling, report):
    """Observe the original renderer at its EXR read boundary."""
    import bpy
    from phase1_original_observer import instrumented_batch
    from hybrid_batch import inventory_cases, staged
    from types import SimpleNamespace

    original = staged.efficient.speed_capture.cache.frozen.TiledCapture.batch
    _check_source(cap, before_sampling)
    if cap.s.render.engine != "CYCLES" or type(cap).batch is not original:
        raise ValueError("Exact original stock batch with no live direct owner required")
    keys = tuple(key for key in cap.cases if not key.startswith("shadow_"))
    if keys != tuple(inventory_cases()) or len(keys) != 74:
        raise ValueError("Frozen complete appearance order required")
    order = keys[:14]
    coverage = None

    def before_render(width, height, boxes, packing):
        nonlocal coverage
        if coverage is not None or next(iter(cap.scratch.glob("current_*.exr")), None) is not None:
            raise ValueError("One original render in fresh EXR scratch required")
        coverage = FilmCoverage(order, (width, height), boxes, packing, np)
        report.update(transport="stock-exr", layout=list(order))
        before_sampling()

    def receive_fields(width, height, rgba, aid, weight, team):
        if coverage is None or (width, height) != EXTENT:
            raise ValueError("Original EXR fields lack their exact native layout")
        fields = SimpleNamespace(rgba=rgba.view(), aid=aid.view(), weight=weight.view(), team=team.view())
        for value in vars(fields).values():
            value.flags.writeable = False
        coverage.observe(fields)
        report["coverage"] = coverage.record

    batch = instrumented_batch(original, before_render, receive_fields)
    with bpy.context.temp_override(scene=cap.s, view_layer=cap.s.view_layers[0]):
        records = batch(cap, list(order), FACING)
    if tuple(records) != order or "coverage" not in report:
        raise ValueError("Original EXR capture did not return all fourteen components")
    report["packetDigests"] = {key: sha256(packet[0]).hexdigest() for key, packet in records.items()}


def capture_current(cap, np, before_sampling, report):
    """Observe the same film before its shared crop/coverage check."""
    import bpy
    from native_scale_probe import PixelScale
    from original_depth14_control import _restore_current
    from pool_readback import DirectPoolReadback

    _check_source(cap, before_sampling)
    backend = cap.render_backend
    if type(backend) is not DirectPoolReadback or backend.cap is not cap or not backend.entered or backend.closed:
        raise ValueError("One entered fresh direct film owner required")
    camera = PixelScale(cap)
    saved = None
    muted = cap.fields.mute
    report["cleanup_errors"] = []
    try:
        cap.restore_single()
        camera.set(2)
        boxes, schedule = original_schedule(cap)
        film = current_film(schedule)
        tiles = {entry: (x,y) for entry,x,y in film.plan.placements}
        entries = {case: f"{case}__face_{FACING}" for case in film.cases}
        observer = current_observer(film, boxes, np)
        active = {entry: index for index, entry in enumerate(tiles)}
        cap._stage_pool(tuple(active))
        saved = cap._field_layout()
        report.update(transport="direct", layout=list(film.cases))

        def observe(fields):
            observer.observe(fields)
            report["coverage"] = observer.record

        before_sampling()
        try:
            with bpy.context.temp_override(scene=cap.s, view_layer=cap.s.view_layers[0]):
                records, timing = cap._render_arm(film.plan, boxes, "pbr2x", active, field_observer=observe)
        except RuntimeError as error:
            # A fully observed blank tile is valid diagnostic evidence.
            # It still cannot produce even one packet or a completed bank.
            if not str(error).startswith("Empty native pbr2x component:") or "coverage" not in report:
                raise
            report["blankComponent"] = str(error)
            return
        if records.keys() != active.keys() or timing["transport"] != "direct" or "coverage" not in report:
            raise ValueError("Current direct film did not return its exact coverage")
        report["timing"] = timing
        digests = {}
        for case, entry in entries.items():
            record = records[entry]
            packet, _ = cap.encode(record["rgba"], record["depth"], record["team"], record["origin"])
            digests[case] = sha256(packet).hexdigest()
        report["packetDigests"] = digests
    finally:
        try:
            try:
                cap._set_pool_visibility()
            finally:
                cap.fields.mute = muted
        finally:
            _restore_current(cap,saved,camera,report)


def _check_source(cap, before_sampling):
    cycles = cap.s.cycles
    if (type(cap.phase) is not int or cap.phase != FRAME or cap.item["action"] != ACTION
            or not callable(before_sampling) or cap.mask_mode != "native"
            or cycles.samples != 64 or cycles.seed != 0 or cycles.use_animated_seed
            or cycles.use_adaptive_sampling or cycles.use_denoising):
        raise ValueError("Exact walking source frame 2, seed 0, native 64 samples and film guard required")
