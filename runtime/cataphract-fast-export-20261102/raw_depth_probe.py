"""Finite same-layout stock/direct raw-depth causal control, not qualification.

One original full snapshot; three original complete plans; stock/stock/direct/
direct/stock. Shared pool stages/renders/crops/encodes every retained context.
Only the three implicated target crops are archived, never full render images.
"""
import hashlib
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hybrid_batch_probe import PoolExperiment, failure_traceback

ARMS = ("stock_A0", "stock_A1", "direct_B0", "direct_B1", "stock_A2_bookend")
MAX_TARGET_PIXELS = 200000  # Per arm, all three crops combined; <70MiB raw+normalized+CLY for5arms.
TARGETS = {4: ("core_lamellar_steel", 5), 8: ("horse_IronGrey", 5),
           23: ("shield_11_black", 1)}
FILMS = {4: (1024, 871), 8: (1024, 1022), 23: (1024, 132)}
POINTS = {4: (391, 365), 8: (391, 365), 23: (430, 286)}
# These are complete original batches, including secondary-ray context geometry.
MEMBERS = {
    4: tuple((case, face) for case, face in (
        ("core_lamellar_steel", 5), ("core_lamellar_steel_black", 5),
        ("core_scale_fire_gilded", 5), ("core_scale_fire_gilded_black", 5),
        ("core_scale_steel", 5), ("core_scale_steel_black", 5),
        ("horse_Bay", 0), ("horse_Bay", 6), ("horse_Black", 0),
        ("horse_Black", 6), ("horse_Chestnut", 0))),
    8: tuple(("horse_"+coat, face) for face, coats in (
        (5, ("Chestnut", "IronGrey", "Palomino", "White")),
        (2, ("Bay", "Black", "Chestnut", "IronGrey", "Palomino", "White")),
        (4, ("Bay", "Black", "Chestnut", "IronGrey", "Palomino", "White")))
        for coat in coats) + tuple(("shield_"+str(index).zfill(2)+suffix, 4)
            for index, suffixes in ((16, ("", "_black")), (17, ("", "_black", "_yellow")),
                (18, ("", "_black")), (19, ("", "_black", "_yellow")),
                (20, ("", "_black", "_yellow")), (21, ("", "_black", "_yellow")))
            for suffix in suffixes),
    23: (("shield_09_yellow", 1),) + tuple(("shield_"+str(index).zfill(2)+suffix, 1)
        for index in range(10, 16) for suffix in
        (("", "_black", "_yellow") if index in (12, 13, 14) else ("", "_black"))),
}


def require(value, text):
    if not value:
        raise RuntimeError(text)


def array_proof(value):
    require(value.flags.c_contiguous, "Full-film hash requires native contiguous fields")
    return dict(shape=list(value.shape), dtype=value.dtype.str, bytes=value.nbytes,
                sha256=hashlib.sha256(memoryview(value).cast("B")).hexdigest())


def plan_proof(cap, index, plan, boxes):
    require(index in TARGETS and (plan.width, plan.height) == FILMS[index],
            "Original implicated film dimensions changed")
    members = tuple(cap.entry_views[entry] for entry, _, _ in plan.placements)
    require(members == MEMBERS[index], "Complete original implicated plan membership/order changed")
    return dict(original_plan_index=index, film=[plan.width, plan.height],
        placements=[dict(case=cap.entry_views[entry][0], face=cap.entry_views[entry][1],
            position=[px, py], box=list(boxes[entry])) for entry, px, py in plan.placements])


def render_state(cap, plan, np):
    """Read actual settings and every active context matrix; never write RNA."""
    cycles = {name: getattr(cap.s.cycles, name) for name in ("seed", "use_animated_seed",
        "samples", "use_adaptive_sampling", "use_denoising", "pixel_filter_type", "filter_width",
        "max_bounces", "diffuse_bounces", "glossy_bounces", "transmission_bounces",
        "transparent_max_bounces", "volume_bounces", "caustics_reflective", "caustics_refractive",
        "sample_clamp_direct", "sample_clamp_indirect")}
    require(cycles["samples"] == 64 and cycles["use_animated_seed"] is False,
            "Causal probe requires actual fixed64 samples and non-animated seed")
    digest = hashlib.sha256()
    count = 0
    for slot_index, _ in enumerate(plan.placements):
        for name, obj in sorted(cap.tiles[slot_index].items()):
            digest.update(name.encode("utf-8")+b"\0")
            digest.update(np.asarray(obj.matrix_world, dtype="<f8").tobytes())
            count += 1
        for light in cap._slots[slot_index]["lights"]:
            digest.update(np.asarray(light.matrix_world, dtype="<f8").tobytes())
    camera = cap.cam.cam
    semantic = dict(cycles=cycles, source_frame=float(cap.phase),
        film=[cap.s.render.resolution_x, cap.s.render.resolution_y, cap.s.render.resolution_percentage],
        camera_matrix=[list(map(float, row)) for row in camera.matrix_world],
        ortho_scale=float(camera.data.ortho_scale), clip_end=float(camera.data.clip_end),
        active_context_matrix_sha256=digest.hexdigest(), active_objects=count)
    return dict(semantic=semantic, transport=dict(engine=cap.s.render.engine,
        compositing=cap.s.render.use_compositing, sequencer=cap.s.render.use_sequencer,
        persistent_data=cap.s.render.use_persistent_data))


class TargetArchive:
    """Synchronous bounded observer/sink; retain filenames and numeric receipts only."""
    def __init__(self, cap, out, label, np, quantize):
        self.cap, self.out, self.label, self.np, self.quantize = cap, Path(out), label, np, quantize
        self.rows, self.seen, self.views = {}, set(), 0
        self.planned = {}
        self.plan_proofs = {}
        self.out.mkdir(exist_ok=False)

    def publish(self):
        (self.out/"TARGETS.json").write_text(json.dumps(dict(label=self.label,
            views_consumed=self.views, targets=list(self.rows.values())), indent=2, allow_nan=False))

    def preflight(self, index, plan, boxes):
        proof = plan_proof(self.cap, index, plan, boxes)
        entry = next(entry for entry, _, _ in plan.placements if self.cap.entry_views[entry] == TARGETS[index])
        width, height = boxes[entry][2:]
        require(index not in self.planned and width > 0 and height > 0,
                "Unique positive bounded target crop required")
        self.planned[index] = width*height
        require(sum(self.planned.values()) <= MAX_TARGET_PIXELS,
                "Combined causal target crops exceed200k pixel proof budget")
        self.plan_proofs[index] = proof
        (self.out/"PLANS.json").write_text(json.dumps(list(self.plan_proofs.values()), indent=2))

    def observe(self, index, plan, boxes, fields):
        np = self.np
        require(index not in self.rows, "Repeated original plan observer")
        require(set(self.planned) == set(TARGETS), "All three target plans must preflight before raw readback")
        proof = plan_proof(self.cap, index, plan, boxes)
        require(all(v.dtype == np.float32 and not v.flags.writeable for v in fields),
                "Borrowed raw fields must be read-only native float32")
        entry, px, py = next(row for row in plan.placements
                            if self.cap.entry_views[row[0]] == TARGETS[index])
        left, top, width, height = boxes[entry]
        crops = {name: value[py:py+height, px:px+width].copy()
                 for name, value in zip(("rgba", "aid", "weight", "team_sum"), fields)}
        path = self.out/("plan"+str(index)+"_raw.npz")
        np.savez_compressed(path, **crops, origin=np.array((left, top), np.int32))
        self.rows[index] = dict(plan=proof, target=list(TARGETS[index]),
            actual_render_state=render_state(self.cap, plan, np),
            raw_file=path.name, raw_bytes=path.stat().st_size,
            raw_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            full_film={name: array_proof(value) for name, value in
                zip(("rgba", "aid", "weight", "team_sum"), fields)}, packet=None)
        self.publish()

    def consume(self, case, face, packet, info, fields, extras):
        self.views += 1
        indices = [index for index, target in TARGETS.items() if target == (case, face)]
        if not indices:
            return
        index, = indices
        require(index in self.rows and index not in self.seen, "Target sink/observer pairing changed")
        np = self.np
        rgba, depth, team = fields
        origin = tuple(info["origin"])
        x, y = POINTS[index][0]-origin[0], POINTS[index][1]-origin[1]
        require(0 <= y < depth.shape[0] and 0 <= x < depth.shape[1] and rgba[y, x, 3] > 0,
                "Established causal source pixel absent from target crop")
        codes = np.full(depth.shape, 65535, np.uint16)
        covered = rgba[:, :, 3] > 0
        codes[covered] = self.quantize(depth[covered])
        prefix = "plan"+str(index)
        path, cly = self.out/(prefix+"_normalized.npz"), self.out/(prefix+".cly")
        np.savez_compressed(path, rgba=rgba, depth=depth, team=team, depth_mm=codes,
                            origin=np.array(origin, np.int32))
        cly.write_bytes(packet)
        with np.load(self.out/self.rows[index]["raw_file"], allow_pickle=False) as raw:
            sample = {name: float(raw[name][y, x]) for name in ("aid", "weight", "team_sum")}
        sample.update(source_xy=list(POINTS[index]), rgba=[float(v) for v in rgba[y, x]],
            depth=float(depth[y, x]), depth_float32_bits=int(depth[y:y+1, x:x+1].view(np.uint32)[0, 0]),
            depth_mm=int(codes[y, x]), team=float(team[y, x]),
            team_half=float(np.float16(team[y, x])),
            millimetre_half_boundary_delta=float(float(depth[y, x])*1000-(self.np.floor(float(depth[y, x])*1000)+.5)))
        self.rows[index].update(normalized_file=path.name, normalized_bytes=path.stat().st_size,
            normalized_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            packet={**info, "case":case, "face":face, "file":str(cly.relative_to(self.out.parent)),
                "bytes":len(packet), "sha256":hashlib.sha256(packet).hexdigest()}, sample=sample)
        self.seen.add(index)
        self.publish()

    def finish(self):
        require(self.seen == set(TARGETS) and set(self.rows) == set(TARGETS),
                "All three causal target raw/normalized/packet records required")
        require(self.views == sum(len(row) for row in MEMBERS.values()),
                "Every context in original selected plans must be consumed")
        return [self.rows[index] for index in TARGETS]


def compare_archives(out, np):
    """No tolerances: retain all float-bit/code changes, including stock repeats."""
    pairs = ((ARMS[0], ARMS[1]), (ARMS[0], ARMS[4]), (ARMS[2], ARMS[3]),
             (ARMS[0], ARMS[2]), (ARMS[1], ARMS[3]), (ARMS[4], ARMS[3]))
    comparisons = []
    for left, right in pairs:
        targets = []
        for index in TARGETS:
            fields = {}
            a_meta = json.loads((Path(out)/left/"TARGETS.json").read_text())
            b_meta = json.loads((Path(out)/right/"TARGETS.json").read_text())
            a_row = next(row for row in a_meta["targets"] if row["plan"]["original_plan_index"] == index)
            b_row = next(row for row in b_meta["targets"] if row["plan"]["original_plan_index"] == index)
            require(a_row["plan"] == b_row["plan"] and
                a_row["actual_render_state"]["semantic"] == b_row["actual_render_state"]["semantic"],
                "Same-plan camera/geometry/light matrices, source frame, seed or render controls changed")
            for kind, names in (("raw", ("rgba", "aid", "weight", "team_sum")),
                                ("normalized", ("depth", "team", "depth_mm"))):
                with np.load(Path(out)/left/("plan"+str(index)+"_"+kind+".npz"), allow_pickle=False) as a, \
                     np.load(Path(out)/right/("plan"+str(index)+"_"+kind+".npz"), allow_pickle=False) as b:
                    require(np.array_equal(a["origin"], b["origin"]), "Same-plan target origin changed")
                    for name in names:
                        aa, bb = a[name], b[name]
                        require(aa.shape == bb.shape and aa.dtype == bb.dtype, "Target field layout changed")
                        finite = np.isfinite(aa) & np.isfinite(bb)
                        bits = np.uint32 if aa.dtype == np.float32 else np.uint16
                        delta = np.abs(aa[finite].astype(np.float64)-bb[finite].astype(np.float64))
                        fields[kind+"_"+name] = dict(values=aa.size,
                            changed_bits=int((aa.view(bits) != bb.view(bits)).sum()),
                            finite_pattern_changes=int((np.isfinite(aa) != np.isfinite(bb)).sum()),
                            maximum_absolute=float(delta.max()) if delta.size else None)
            targets.append(dict(plan=index, fields=fields))
        comparisons.append(dict(left=left, right=right, targets=targets))
    return dict(comparisons=comparisons, interpretation="Diagnostic only; no tolerance, codec or compositor change")


class RawDepthExperiment(PoolExperiment):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        require(self.mode == "pbr2x" and not self.reuse and not self.geometry_controls
            and len(self.cases) == 74 and len(self.cap.entry_views) == 592
            and self.cap.max_contexts == 32 and self.cap.tile_width == 1024
            and self.backend_scope_factory is None and callable(self.backend_pre_close),
            "Raw depth control requires one full original 32-context PBR2x snapshot and guard")

    def run(self):
        from contextlib import ExitStack
        from pool_readback import DirectPoolReadback
        cap, passes, backends, errors = self.cap, [], [], []
        result = dict(passes=passes, errors=errors, render_backends=backends, complete=False,
            schema="cat-raw-depth-causal/1", representation="pbr2x", quality_equivalence_verified=False,
            complete_bank=False, installed=False, reuse_cycle_measured=False,
            limits=["Three original plans only; one original snapshot; no source-renderer/codec correction",
                    "Stock repeat and direct differences remain separate; no final-pixel qualification"])
        try:
            self.stage("before_snapshot", phase=96)
            cap.snapshot(self.frames[96])
            self.stage("after_snapshot", phase=96)
            with ExitStack() as stack:
                for label in ARMS:
                    if label == "direct_B0":
                        scope = DirectPoolReadback(cap, "pbr2x", self.backend_pre_close)
                        backends.append(scope.record)
                        stack.enter_context(scope)
                    elif label == "stock_A2_bookend":
                        stack.close()  # Heavy protected pre-close proof precedes stock engine restoration.
                    archive = TargetArchive(cap, self.out, label, self.np, self.quantize)
                    began = time.monotonic()
                    stats = cap.stream_views(archive.consume, mode="pbr2x",
                        plan_indices=tuple(TARGETS), field_observer=archive.observe,
                        plan_validator=archive.preflight)
                    targets = archive.finish()
                    passes.append(dict(label=label, phase=96, stream_seconds=time.monotonic()-began,
                        stats=stats, targets=targets, packets=[row["packet"] for row in targets]))
                    (self.out/"RAW_DEPTH_PROGRESS.json").write_text(json.dumps(result, indent=2, allow_nan=False))
            result["raw_comparison"] = compare_archives(self.out, self.np)
            result["source_guard"] = cap.verify()
            result["adapter_stats"] = cap.stats()
            result["complete"] = len(passes) == 5 and cap.render_backend is None
        except Exception as error:
            errors.append(repr(error))
            failure_traceback(self.out, error)
        return result


def main():
    from hybrid_batch_probe import main as shared_main
    args = sys.argv[sys.argv.index("--")+1:]
    def option(name):
        if args.count(name) != 1 or args.index(name)+1 >= len(args):
            return None
        return args[args.index(name)+1]
    require("--full-inventory" in args and "--reuse-cycle" not in args and "--hybrid1x" not in args
        and "--geometry-controls" not in args and option("--max-contexts") == "32"
        and option("--image-residency") in ("observe", "inactive"),
        "Explicit full inventory/32 contexts/PBR2x/image bookends required before START")
    return shared_main(experiment_factory=RawDepthExperiment,
        extra_sources=(Path(__file__).resolve(), HERE/"pool_readback.py", HERE/"cycles_readback.py"))


if __name__ == "__main__":
    main()
