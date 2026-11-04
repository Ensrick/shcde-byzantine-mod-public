"""Single full-capture canonical catalogue export/census, never a renderer.

Uses the maintained capture runner for source loading, prepared inputs, image
bookends and cleanup. No historical producer file or approved source is edited.
Root launches one committed CPU-t1 process; GPU-t2 consumption is a later gate.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
MAX_REPORT_BYTES = 2*2**20
MAX_CATALOGUE_JOB_BYTES = 7*2**29  # Existing 3.5GiB producer hard cap; never enlarged here.
SHADOW_PROJECTION = HERE.parent/"cataphract-export-speed-20261029/shadow_union.py"


def need(value, message):
    if not value:
        raise RuntimeError(message)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
        allow_nan=False).encode()).hexdigest()


def publish(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False)+"\n").encode()
    need(len(raw) <= MAX_REPORT_BYTES, "Full catalogue diagnostic exceeds2MiB")
    temporary = path.with_suffix(path.suffix+".pending")
    with temporary.open("wb") as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
    temporary.replace(path)


def start_budget(path):
    """Read only after the maintained runner has awaited/validated START."""
    path = Path(path)
    need(path.is_file() and path.stat().st_size <= 65536, "Bounded validated START required")
    value = json.loads(path.read_text(encoding="utf-8"))
    limit = value.get("jobCommitLimitBytes") if type(value) is dict else None
    need(type(limit) is int and 0 < limit <= MAX_CATALOGUE_JOB_BYTES,
        "Full catalogue START must preserve the existing3.5GiB whole-Job cap")
    return limit


def spec_from_capture(cap, expected_cases):
    """Bind authoritative evaluated clones to original render-copy materials."""
    import frozen_catalogue as api
    import frozen_pose as native
    from assembly_probe import shadow_catalog
    expected_cases = tuple(expected_cases)
    need(cap.full_source and cap.phase is not None and len(expected_cases) == 74
        and len(set(expected_cases)) == 74 and set(cap.base_cases) == set(expected_cases),
        "Exact prepared full74-color-case snapshot required")
    need(len(cap.clones) == 170 and set(cap.clones) == set(cap.sources),
        "Exact170 evaluated source clones required")
    roles = Counter(case["role"] for case in cap.base_cases.values())
    need(roles == dict(core=8, horse=6, shield=60), "Exact8core/6horse/60shield color inventory required")
    shadow_extra, _ = shadow_catalog()
    need(len(shadow_extra) == 4 and set(cap.cases) == set(expected_cases) | set(shadow_extra),
        "Exact four original shadow source cases required; unknown/missing auxiliary cases refuse")
    need(len({ob.name for ob in cap.clones.values()}) == 170, "Evaluated clone aliases repeat")
    cases, covered = [], set()
    color_covered = set()
    for key in (*expected_cases, *sorted(shadow_extra)):
        is_shadow = key in shadow_extra
        case = cap.cases[key] if is_shadow else cap.base_cases[key]
        need(not is_shadow or case["role"] == "core", "Original shadow source case role differs")
        names = sorted(case["objects"])
        need(0 < len(names) <= 40 and set(names) <= set(cap.clones)
            and set(names) <= set(case["slots"]) and set(names) <= set(case["groups"]),
            "Original case membership/material/group contract differs")
        bindings = []
        for name in names:
            source, slots = cap.clones[name], case["slots"][name]
            need(len(slots) == len(source.material_slots)
                and case["groups"][name] in ("core", "horse", "shield"),
                "Original effective slot count or component role differs")
            materials = []
            for original in slots:
                material = cap.material(original) if original is not None else None
                need(original is None or material is not None
                    and cap.materials.get(native.pointer(original)) is material
                    and native.pointer(material) not in {native.pointer(mask) for mask in cap.masks.values()},
                    "Case material did not resolve to the authoritative original PBR render copy")
                materials.append(material)
            materials = tuple(materials)
            bindings.append(native.FrozenBinding(source, materials,
                # Shadow definitions select the whole assembly. The native
                # projector separately excludes lance/Blood objects; these
                # four tables are geometry metadata, never extra PBR jobs.
                visible_camera=is_shadow or case["groups"][name] == case["role"]))
        cases.append(native.FrozenCase(key, tuple(bindings))); covered.update(names)
        if not is_shadow: color_covered.update(names)
    need(len(color_covered) == 162 and len(set(cap.clones)-color_covered) == 8,
        "Frozen74 color cases must cover162 sources plus eight original shadow-only parts")
    need(covered == set(cap.clones), "Complete color+shadow catalogue omits declared source geometry")
    spec = api.CatalogueSpec(cap.s, tuple(cap.clones[name] for name in sorted(cap.clones)), tuple(cases),
        coordinates=tuple(pair[1] for pair in cap.coordinates.values()), lights=tuple(cap.source_lights),
        name="CAT_Full_Colour_P96_F3")
    return spec.validate()


def capture_census(cap, expected_cases):
    """Retain actual membership BEFORE any completeness refusal or native copy."""
    expected = set(expected_cases)
    color = {key: case for key, case in cap.base_cases.items() if key in expected}
    color_union = set().union(*(set(case["objects"]) for case in color.values())) if color else set()
    all_union = set().union(*(set(case["objects"]) for case in cap.cases.values())) if cap.cases else set()
    missing = sorted(set(cap.clones)-color_union)
    extra = {key: case for key, case in cap.cases.items() if key not in expected}
    rows = []
    for name in missing:
        source = cap.sources.get(name)
        rows.append(dict(source=name, source_type=getattr(source, "type", None), clone=cap.clones[name].name,
            cases=[dict(case=key, primary_role=case["role"], component_role=case["groups"].get(name),
                material_sources=[m.name if m is not None else None for m in case["slots"][name]])
                for key, case in extra.items() if name in case["objects"]]))
    return dict(schema="cat-full-capture-membership/1", source_objects=sorted(cap.clones),
        color_case_keys=sorted(color), color_role_counts=dict(Counter(c["role"] for c in color.values())),
        color_union=sorted(color_union), noncolor_case_keys=sorted(extra), color_omitted_sources=rows,
        omitted_by_every_source_case=sorted(set(cap.clones)-all_union),
        source_case_count=len(cap.cases), color_case_count=len(color), color_view_metadata=len(color)*8)


def coordinate_bindings(cap, builder):
    """Preserve shader attribute strings; capture keys are never live GPU IDs."""
    import frozen_pose as native
    rows = []
    for i, (key, (original, copy)) in enumerate(cap.coordinates.items()):
        attribute_name = "CAT_Native_Coord_"+str(key)
        need(len(attribute_name) <= 256, "Coordinate attribute name exceeds finite source contract")
        rows.append(dict(symbol="coord_"+str(i), source=original.name, capture_copy=copy.name,
            prototype=builder.coordinates[native.pointer(copy)].name,
            attribute_name=attribute_name))
    known = {row["attribute_name"] for row in rows}
    for material in cap.materials.values():
        for node in material.node_tree.nodes:
            if node.type == "ATTRIBUTE" and node.attribute_name.startswith("CAT_Native_Coord_"):
                need(node.attribute_name in known, "Source shader uses an undeclared coordinate attribute")
    return rows


class CaptureCloseLease:
    """Defer source cleanup only while an explicit borrowing builder is live.

    The maintained runner always calls cap.close(). A failed builder cleanup
    must not allow that call to remove borrowed source image IDs. This local
    gate never deletes or unlinks anything and restores the prior Python
    instance attribute exactly once the explicit borrower has closed.
    """
    def __init__(self, cap):
        self.cap, self.borrower = cap, None
        self.had_attribute = "close" in vars(cap)
        self.previous = vars(cap).get("close")
        self.delegate = cap.close
        need(callable(self.delegate), "Source capture has no callable close contract")
        self.installed = True
        cap.close = self.close

    def attach(self, borrower):
        need(self.installed and self.borrower is None and borrower is not None,
            "One explicit catalogue borrower lease required")
        self.borrower = borrower

    def close(self):
        need(self.borrower is None, "Source cleanup deferred: canonical builder still borrows source IDs")
        return self.delegate()

    def release(self):
        need(self.installed and self.borrower is not None, "No live catalogue borrower to release")
        receipt = self.borrower.close()
        need(receipt.get("complete") is True and receipt.get("remaining_owned_ids", 0) == 0
            and self.borrower.owner.closed is True, "Catalogue builder ownership did not close")
        self.borrower = None
        self.restore()
        return receipt

    def restore(self):
        need(self.borrower is None, "Cannot restore source close while its borrower is unresolved")
        if not self.installed:
            return
        need(getattr(self.cap.close, "__self__", None) is self
            and getattr(self.cap.close, "__func__", None) is CaptureCloseLease.close,
            "Another owner replaced the local source-close lease")
        if self.had_attribute:
            self.cap.close = self.previous
        else:
            del self.cap.close
        self.installed = False


class CatalogueExperiment:
    def __init__(self, cap, out, cases, frames, np, native, quantize, stage, *, mode,
                 reuse_cycle=False, geometry_controls=False, backend_scope_factory=None,
                 backend_pre_close=None, expected_job_limit_bytes=None, **options):
        need(mode == "pbr2x" and cap.full_source and len(cases) == 74 and len(cap.sources) == 170
            and not reuse_cycle and not geometry_controls and backend_scope_factory is None and not options,
            "Explicit full-source single-pose no-render catalogue gate required")
        need(type(expected_job_limit_bytes) is int and 0 < expected_job_limit_bytes <= MAX_CATALOGUE_JOB_BYTES,
            "Validated START hard-Job cap required for catalogue producer")
        self.cap, self.out, self.cases, self.frames = cap, Path(out), tuple(cases), frames
        self.np, self.stage = np, stage
        self.expected_job_limit_bytes = expected_job_limit_bytes

    def run(self):
        import bpy
        import frozen_catalogue as api
        import frozen_pose as native
        cap = self.cap
        result = dict(complete=False, errors=[], cleanup_errors=[], passes=[], render_calls=0,
            render_attempts=0, numeric_catalogue_only=True, quality_equivalence_verified=False,
            complete_bank=False, installed=False, gpu_consumer_qualified=False,
            action="lance_walk", phase=96, source_frame=self.frames[96], canonical_facing=3)
        lease, builder = CaptureCloseLease(cap), None
        timings = {}
        try:
            self.stage("before_full_catalogue_snapshot")
            began = time.monotonic(); cap.snapshot(self.frames[96])
            cap.restore_single(); cap.facing(3)
            timings["snapshot_seconds"] = time.monotonic()-began
            self.stage("before_full_catalogue_spec")
            census = capture_census(cap, self.cases)
            publish(self.out/"CATALOGUE_SOURCE_CENSUS.json", census)
            result["source_membership_census"] = dict(file="CATALOGUE_SOURCE_CENSUS.json", sha256=digest(census),
                color_union=len(census["color_union"]), shadow_only_sources=len(census["color_omitted_sources"]))
            began = time.monotonic(); spec = spec_from_capture(cap, self.cases)
            timings["spec_seconds"] = time.monotonic()-began
            budget = api.SceneMemoryBudget.from_sample(expected_job_limit_bytes=self.expected_job_limit_bytes,
                sample=self.stage.sample())
            builder = api.CatalogueBuilder(bpy, self.np, spec); lease.attach(builder)
            self.stage("before_full_catalogue_build")
            began = time.monotonic(); result["build"] = builder.build()
            timings["native_copy_seconds"] = time.monotonic()-began
            self.stage("before_full_catalogue_write")
            def retain_estimate(resources):
                publish(self.out/"CATALOGUE_RESOURCE_ESTIMATE.json", resources)
                result["resource_estimate"] = dict(file="CATALOGUE_RESOURCE_ESTIMATE.json",
                    sha256=digest(resources))
            began = time.monotonic(); manifest = builder.write(self.out/"FROZEN_FULL_CATALOGUE.blend",
                memory_budget=budget, estimate_callback=retain_estimate)
            timings["union_witness_and_write_seconds"] = time.monotonic()-began
            raw = (native.canonical(manifest)+"\n").encode()
            need(len(raw) <= native.MAX_NUMERIC_BYTES, "Full catalogue manifest exceeds128MiB")
            path = self.out/"CATALOGUE_INPUT.json"
            with path.open("xb") as stream: stream.write(raw)
            aliases = {key: manifest["object_aliases"][clone.name] for key, clone in sorted(cap.clones.items())}
            coordinates = coordinate_bindings(cap, builder)
            from assembly_probe import shadow_catalog
            shadow_extra, shadow_routes = shadow_catalog()
            bindings = dict(schema="cat-capture-catalogue-bindings/1", catalogue_sha256=manifest["catalogue_sha256"],
                logical_objects=aliases, coordinates=coordinates, color_case_order=list(self.cases),
                noncolor_capture_case_keys=sorted(set(cap.cases)-set(self.cases)),
                shadow_metadata_case_order=sorted(shadow_extra), shadow_output_routes=shadow_routes,
                shadow_projection=dict(source=SHADOW_PROJECTION.relative_to(HERE.parents[1]).as_posix(),
                    sha256=hashlib.sha256(SHADOW_PROJECTION.read_bytes()).hexdigest(),
                    membership="Whole original case objects; exclude names containing Cataphract_Lance or Blood",
                    extra_pbr_jobs=0, rasterized=False),
                native_canvas=[cap.cam.W, cap.cam.H], pixels_per_metre=float(cap.cam.ppm),
                native_source_config=cap.native_cfg)
            bindings["sha256"] = digest(bindings)
            publish(self.out/"CAPTURE_BINDINGS.json", bindings)
            result.update(input=dict(file=path.name, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()),
                native_file=dict(file="FROZEN_FULL_CATALOGUE.blend", **manifest["file"]),
                catalogue_sha256=manifest["catalogue_sha256"],
                source_census=dict(objects=len(spec.objects), cases=len(spec.cases),
                    color_cases=len(self.cases), color_view_metadata=len(self.cases)*8,
                    shadow_metadata_cases=len(shadow_extra), shadow_output_streams=len(shadow_routes),
                    maximum_case_objects=max(len(case.bindings) for case in spec.cases),
                    materials=len(manifest["material_names"]), images=len(manifest["fields"]["images"]),
                    coordinates=len(spec.coordinates), image_payload_bytes=sum(row["bytes"] for row in manifest["fields"]["images"].values()),
                    scene_bytes_estimate=manifest["resources"]["estimate"]["scene_bytes_estimate"],
                    native_file_limit_bytes=manifest["resources"]["native_file_limit_bytes"]),
                actual_source_thread_policy=manifest["fields"]["policy"]["render"]["threads"],
                consumer_thread_bridge="UNQUALIFIED: preserve recorded CPU policy; no GPU rebase",
                capture_bindings_sha256=bindings["sha256"])
            result["complete"] = True
        except BaseException as error:
            result["errors"].append(repr(error))
            (self.out/"CATALOGUE_FAILED.log").write_bytes(traceback.format_exc().encode()[-65536:])
            if hasattr(error, "diagnostic"):
                diagnostic = native.canonical(error.diagnostic)
                if len(diagnostic.encode()) <= 65536: result["failure_diagnostic"] = json.loads(diagnostic)
        finally:
            if builder is not None:
                try:
                    self.stage("before_full_catalogue_builder_close")
                except BaseException as error:
                    result["cleanup_errors"].append("close-stage observation: "+repr(error))
                try:
                    result["builder_cleanup"] = lease.release()
                    builder = None
                except BaseException as error:
                    result["cleanup_errors"].append(repr(error))
                    result["source_cleanup_deferred"] = "Borrowing builder did not close; local source-close gate remains installed"
            else:
                lease.restore()
            try:
                result["source_guard"] = cap.verify()
                need(result["source_guard"].get("original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged") is True,
                    "Original full-source guard did not prove preservation")
            except BaseException as error: result["errors"].append("source guard: "+repr(error))
            result["timings"] = timings
            result["complete"] = bool(result["complete"] and not result["errors"] and not result["cleanup_errors"])
            publish(self.out/"FULL_CATALOGUE_EXPORT.json", result)
        return result


def main():
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--full-inventory", action="store_true")
    parser.add_argument("--start-token", required=True, type=Path)
    for key in ("hybrid1x", "reuse-cycle", "geometry-controls"):
        parser.add_argument("--"+key, action="store_true")
    parser.add_argument("--allocator-cache", default="off")
    args, _ = parser.parse_known_args(sys.argv[sys.argv.index("--")+1:])
    need(args.full_inventory and not args.hybrid1x and not args.reuse_cycle and not args.geometry_controls
        and args.allocator_cache == "off", "Full catalogue requires one native PBR pose and no allocator/render controls")
    from hybrid_batch_probe import main as run
    def experiment_factory(*positional, **options):
        return CatalogueExperiment(*positional, expected_job_limit_bytes=start_budget(args.start_token), **options)
    return run(experiment_factory=experiment_factory, extra_sources=(Path(__file__), HERE/"frozen_catalogue.py",
        HERE/"frozen_pose.py", HERE/"frozen_shader_fields.py", SHADOW_PROJECTION))


if __name__ == "__main__": main()
