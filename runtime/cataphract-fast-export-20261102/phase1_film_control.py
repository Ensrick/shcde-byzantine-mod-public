"""One source-frame-1 shield film under the existing retained actor owner."""

from hashlib import sha256
import os
import sys
import time


def preload_phase1_helpers():
    """Authenticate both observer modules before the actor seals its imports."""
    import phase1_original_observer
    import phase1_team_observer

    return (phase1_original_observer.__name__, phase1_team_observer.__name__)


def _observe(cap, np, out, scope, capture, check, gpu_check, report, *, wait_gpu_entry):
    """The maintained actor parses this exact marked native sampling span."""
    entry = scope["target"]
    nonce = f"{os.getpid()}-{time.time_ns()}"
    jobs = report.setdefault("jobs", [])
    if jobs:
        raise RuntimeError("One native phase 1 shield film per process")
    gpu_entry = report.setdefault("phase1_gpu_entry", {})

    def before_sampling():
        wait_gpu_entry(check, gpu_check, gpu_entry)
        if jobs:
            raise RuntimeError("Second native phase 1 shield film refused")
        jobs.append(dict(label=scope["arm"], nonce=nonce))
        print("CAT_CATALOGUE_FILM_BEGIN " + nonce, file=sys.stderr, flush=True)

    receipt, packet = capture(cap, np, entry, before_sampling=before_sampling)
    if len(jobs) != 1:
        raise RuntimeError("Phase 1 TEAM film did not enter native sampling")
    print("CAT_CATALOGUE_FILM_END " + nonce, file=sys.stderr, flush=True)
    check("after_phase1_team")
    if (receipt["sample"]["entry"] != entry or receipt["sample"]["source_frame"] != 1
            or receipt["sample"]["native_xy"] != scope["targetNativeXY"]
            or (receipt["facing"], receipt["group"], receipt["width"], receipt["height"]) !=
            (scope["facing"], scope["groupIndex"], scope["width"], scope["height"])):
        raise RuntimeError("Phase 1 TEAM observation differs from the owned film scope")
    if not 16 <= len(packet) <= 256 * 1024:
        raise ValueError("Bounded phase 1 packet required")
    path = out / "PHASE1_TARGET.cly"
    with path.open("xb") as stream:
        stream.write(packet)
        stream.flush()
        os.fsync(stream.fileno())
    if path.read_bytes() != packet:
        raise RuntimeError("Phase 1 packet readback changed")
    report["phase1_observation"] = dict(receipt, arm=scope["arm"],
        packet=dict(file=path.name, bytes=len(packet), sha256=sha256(packet).hexdigest()))


def run_original(item, scratch, prepared, np, bpy, out, scope, *,
                 check, verify_sources, reference, recipe, gpu_check, report, target_getters,
                 wait_gpu_entry, coverage=False):
    """The original capture's native resources retire with its proven process exit."""
    from assembly_probe import shadow_catalog
    from hybrid_batch import staged
    from image_residency import ImageResidency
    from phase1_original_observer import capture_original_film

    cache = staged.efficient.speed_capture.cache
    if cache.LowMemoryCapture.snapshot is not cache.frozen.TiledCapture.snapshot:
        raise RuntimeError("Original phase 1 film requires the preserved snapshot method")
    check("before_original_phase1_constructor")
    extra, _ = shadow_catalog()
    cap = cache.LowMemoryCapture(item, scratch, extra=extra, mask_mode="native", **prepared)
    identity = lambda: (bpy.data.filepath, tuple((s.name, s.as_pointer()) for s in bpy.data.scenes))
    images = ImageResidency(lambda: bpy.data.images, lambda: cap.images.keys, lambda: bpy.context.scene,
        materials_getter=lambda: bpy.data.materials, main_identity=identity, max_trees=4096)
    primary = None
    try:
        report["phase1_image_before"] = images.begin_bookend()
        if (report["phase1_image_before"]["unknown_graphs"]
                or not report["phase1_image_before"]["graph_inventory"]["inventory_complete"]):
            raise RuntimeError("Original phase 1 image graph is incomplete")
        verify_sources("after-construction")
        check("before_original_phase1_snapshot")
        cap.snapshot(2 if coverage else 1)
        cap.verify()
        reference.frozen_sources(recipe)
        verify_sources("before_original_phase1_film")
        if coverage:
            from phase2_coverage import capture_original, run_observation
            run_observation(cap, np, scope, capture_original, check, gpu_check, report,
                            wait_gpu_entry=wait_gpu_entry)
        else:
            _observe(cap, np, out, scope, capture_original_film, check, gpu_check, report,
                     wait_gpu_entry=wait_gpu_entry)
    except BaseException as error:
        primary = error
        raise
    finally:
        try:
            report["phase1_source_after"] = cap.verify()
            reference.frozen_sources(recipe)
            report["phase1_image_after"] = images.finish_bookend()
            if report["phase1_image_after"]["preserved"] is not True:
                raise RuntimeError("Original phase 1 image source bookend changed")
            verify_sources("after_original_phase1_film")
        except BaseException as cleanup:
            if primary is None:
                raise
            primary.add_note("Original phase 1 source bookend: " + repr(cleanup))
            report["cleanup_errors"].append(repr(cleanup))
        finally:
            report["target_original_getters"] = target_getters.close(cache_keys=cap.images.keys)


def run_current(cap, np, out, scope, *, check, guard, gpu_check, report, wait_gpu_entry):
    from phase1_team_observer import capture_one_film
    from pool_readback import DirectPoolReadback

    def capture(cap, np, entry, *, before_sampling):
        return capture_one_film(cap, np, entry, action=scope["action"], before_sampling=before_sampling)

    with DirectPoolReadback(cap, "pbr2x", guard) as owner:
        _observe(cap, np, out, scope, capture, check, gpu_check, report,
                 wait_gpu_entry=wait_gpu_entry)
    if owner.closed is not True or owner.calls != 1:
        raise RuntimeError("Current direct readback did not close after one film")
    report["phase1_readback_owner"] = owner.record
