"""Asset-free default-off A/B/A geometry-retention fixture, Root launches only.

Two different Mesh IDs alternate camera visibility across separate native jobs.
Compare unchanged fields with/without camera-only off-film keepers. Actual OptiX
BLAS allocations must be counted from the named debug log independently.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from camera_geometry_keeper import CameraGeometryKeepers, VISIBILITY
from cycles_readback_probe import ReadbackFixture, pin_sources, fields_dict
from cycles_callback_probe import need, save, differences, pointer, source_state
from cycles_readback import CyclesReadback, official_signature


def qualify_fields(left, right, np):
    rows = differences(left, right, np)
    need(all(r["bit_changes"] == 0 for r in rows.values()), "Camera-only keeper changed native fields")
    return rows


def comparison_record(left, right, np, label):
    """Publish exact raw differences before the unchanged strict verdict."""
    rows = differences(left, right, np)
    return dict(label=label, exact=all(r["bit_changes"] == 0 for r in rows.values()), fields=rows)


def semantic_digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def set_changed_bool(owner, name, value):
    """Avoid RNA invalidation for an equal bool; verify the actual setter readback."""
    need(name in (*VISIBILITY, "hide_render") and type(value) is bool,
         "Only declared bool visibility properties are writable")
    actual = getattr(owner, name)
    need(type(actual) is bool, "Native visibility property must be a bool")
    if actual == value:
        return False
    setattr(owner, name, value)
    need(getattr(owner, name) is value, "Native visibility setter did not read back")
    return True


def activate_geometry(first, second, state, activation):
    """Hide arm preserves its historical writes; opt-in ray arm never hides."""
    need(state in ("A", "B") and activation in ("hide", "ray-flags"), "Explicit finite activation/state required")
    if activation == "hide":
        first.hide_render, second.hide_render = state != "A", state != "B"
        return dict(mode=activation, state=state, writes=["first.hide_render", "second.hide_render"])
    need(first.hide_render is False and second.hide_render is False,
         "Ray-flag activation requires both originals unhidden during build")
    writes = []
    for label, ob, enabled in (("first", first, state == "A"), ("second", second, state == "B")):
        for name in VISIBILITY:
            if set_changed_bool(ob, name, enabled):
                writes.append(label+"."+name)
    return dict(mode=activation, state=state, writes=writes)


class KeeperFixture(ReadbackFixture):
    def __init__(self, *args, device, collect_after_raw_mismatch=False, activation="hide", keepers_per_mesh=1):
        super().__init__(*args)
        need(type(collect_after_raw_mismatch) is bool, "Explicit diagnostic continuation flag required")
        need(activation in ("hide", "ray-flags"), "Explicit finite activation mode required")
        need(type(keepers_per_mesh) is int and keepers_per_mesh in (1, 2), "One or two explicit keepers per mesh required")
        self.activation = activation
        self.keepers_per_mesh = keepers_per_mesh
        self.collect_after_raw_mismatch = collect_after_raw_mismatch
        self.device, self.keepers, self.gpu_saved = device, None, None
        self.result.update(mode="geometry-keeper-native-aba", fixed=dict(film=[32, 32],
            samples=64, threads=2, states=["A", "B", "A"], device=device, activation=activation,
            keepers_per_mesh=keepers_per_mesh),
            native_blas_counts_require_supervisor_log=True,
            hardware_blas_reuse_proven=False, keeper_records=[], candidate=[], comparisons=[],
            collect_after_raw_mismatch=collect_after_raw_mismatch, raw_float_comparisons=[],
            strict_raw_float_failures=[], activation_records=[], shipping_pixel_gate="NOT_RUN_EXTERNAL_COMPOSITOR_REQUIRED")

    def build(self):
        super().build()
        s, b = self.scene, self.bpy
        s.render.resolution_x = s.render.resolution_y = 32
        self.camera.location = (0., 0., 3.)
        self.material.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (.8, .12, .04, 1.)
        self.first = next(o for o in self.owned["objects"] if o.type == "MESH")
        second_mesh = self.own("meshes", b.data.meshes.new("CAT_Keeper_B_Mesh"))
        second_mesh.from_pydata([(-.9, -.8, 0.), (.9, -.8, 0.), (.2, .9, 0.)], [], [(0, 1, 2)])
        second_mesh.materials.append(self.material)
        second_mesh.update()
        self.second = self.own("objects", b.data.objects.new("CAT_Keeper_B_Object", second_mesh))
        s.collection.objects.link(self.second)
        if self.activation == "hide":
            self.second.hide_render = True
            self.first.hide_render = False
        else:
            # These are the only allowed hide_render setters in the ray arm;
            # equal native defaults deliberately issue no RNA write at all.
            for ob in (self.first, self.second):
                set_changed_bool(ob, "hide_render", False)
            self.result["activation_records"].append(activate_geometry(self.first, self.second, "A", self.activation))
        if self.device == "optix":
            prefs = b.context.preferences.addons["cycles"].preferences
            self.gpu_saved = dict(type=prefs.compute_device_type, devices=[])
            prefs.compute_device_type = "OPTIX"
            prefs.get_devices()
            self.gpu_saved["devices"] = [(d.id, d.type, bool(d.use)) for d in prefs.devices]
            selected = [d for d in prefs.devices if d.type == "OPTIX" and d.name == "NVIDIA GeForce RTX 3080 Ti"]
            need(len(selected) == 1, "Exact RTX3080Ti OptiX device required")
            for d in prefs.devices:
                d.use = d == selected[0]
            s.cycles.device = "GPU"
            self.result["gpu"] = dict(backend=prefs.compute_device_type,
                devices=[dict(name=d.name, id=d.id, type=d.type, use=bool(d.use)) for d in prefs.devices])
        with b.context.temp_override(scene=s, view_layer=s.view_layers[0]):
            b.context.view_layer.update()

    def activate(self, state):
        need(len(self.result["activation_records"]) < 8, "Finite activation receipt bound exceeded")
        self.result["activation_records"].append(activate_geometry(self.first, self.second, state, self.activation))
        if self.keepers is not None:
            self.result["keeper_records"].append(self.keepers.validate())

    def semantic(self):
        """Actual original fixture inputs; renderer outputs/extra scene user are excluded."""
        s = self.scene
        objects = [self.first, self.second, self.camera, *self.lights]
        return dict(source=source_state({
            "objects": {pointer(o): o for o in objects},
            "meshes": {pointer(m): m for m in (self.first.data, self.second.data)},
            "materials": {pointer(self.material): self.material},
            "worlds": {pointer(s.world): s.world}}),
            object_visibility=[dict(pointer=pointer(o), flags={k: bool(getattr(o, k)) for k in
                ("visible_camera", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_shadow", "visible_volume_scatter")},
                materials=[dict(link=v.link, material=pointer(v.material)) for v in o.material_slots]) for o in objects],
            camera={k: getattr(self.camera.data, k) for k in ("type", "ortho_scale", "clip_start", "clip_end", "shift_x", "shift_y")},
            lights=[{k: getattr(o.data, k) for k in ("type", "energy", "size", "use_shadow", "diffuse_factor", "specular_factor")}
                    for o in self.lights],
            render={k: getattr(s.render, k) for k in ("engine", "resolution_x", "resolution_y", "resolution_percentage",
                "use_border", "use_crop_to_border", "film_transparent", "use_motion_blur", "threads_mode", "threads", "use_persistent_data")},
            cycles={k: getattr(s.cycles, k) for k in ("device", "samples", "seed", "use_animated_seed", "use_adaptive_sampling",
                "use_denoising", "max_bounces", "diffuse_bounces", "glossy_bounces", "filter_width", "pixel_filter_type")})

    def compare(self, left, right, label):
        row = comparison_record(left, right, self.np, label)
        self.result["raw_float_comparisons"].append(row)
        if not row["exact"]:
            self.result["strict_raw_float_failures"].append(label)
            self.at(label+".raw_float_FAIL")
            need(self.collect_after_raw_mismatch,
                 "Raw float bit-identity failed; diagnostics preserved before strict refusal")
        return row

    def shipping_archive(self, label, fields):
        # This is the unchanged shipping encoder. Its half-float quantization is
        # not itself the final production-compositor byte gate.
        from native_packet import encode
        np = self.np
        rgba, weight = fields["Combined"], fields["CAT_API_WEIGHT"][:, :, 0]
        depth = np.divide(fields["CAT_API_Z"][:, :, 0], weight,
            out=np.full_like(weight, np.inf), where=weight > 0)
        team = np.divide(fields["CAT_API_TEAM"][:, :, 0], weight,
            out=np.zeros_like(weight), where=weight > 0)*rgba[:, :, 3]
        packet, info = encode(rgba, depth, team)
        path = self.out/(label+".cly")
        need(not path.exists(), "Preserve existing shipping packet")
        path.write_bytes(packet)
        return dict(file=path.name, sha256=hashlib.sha256(packet).hexdigest(), bytes=len(packet), info=info)

    def arm(self, label, retained):
        if retained:
            self.keepers = CameraGeometryKeepers(self.bpy, self.scene, self.camera,
                (self.first.data, self.second.data), protected_meshes=self.before["meshes"],
                on_create=lambda ob: self.own("objects", ob), keepers_per_mesh=self.keepers_per_mesh)
            self.result["keeper_build"] = self.keepers.build()
        self.manager = CyclesReadback(self.bpy, self.np, self.cycles, self.scene,
            self.scene.view_layers[0], max_pixels=32*32, pre_close=self.pre_close_guard)
        rows = []
        with self.manager:
            for i, state in enumerate(("A", "B", "A")):
                self.activate(state)
                with self.bpy.context.temp_override(scene=self.scene, view_layer=self.scene.view_layers[0]):
                    self.bpy.context.view_layer.update()
                semantic = self.semantic()
                semantic_sha = semantic_digest(semantic)
                self.at(label+".before_render."+str(i))
                print("CAT_KEEPER_JOB_BEGIN "+label+" "+str(i), flush=True)
                fields, receipt = self.manager.render()
                print("CAT_KEEPER_JOB_END "+label+" "+str(i), flush=True)
                values = fields_dict(fields)
                row = dict(arm=label, index=i, state=state, receipt=receipt,
                    fields=self.archive(label+"_"+str(i), values),
                    shipping_packet=self.shipping_archive(label+"_"+str(i), values),
                    semantic_before=semantic, semantic_before_sha256=semantic_sha)
                copies = self.keepers_per_mesh if retained else 0
                row["expected_native_mesh_object_users"] = dict(
                    first=copies+int(state == "A"), second=copies+int(state == "B"),
                    scope="Expected Cycles object inclusion from explicit ray flags; native debug log must independently establish actual geometry builds")
                after = self.semantic()
                row.update(semantic_after_sha256=semantic_digest(after), semantic_exact=semantic == after)
                if semantic != after:
                    row["semantic_after"] = after
                rows.append(row)
                self.result["candidate"].append(row)
                need(row["semantic_exact"], "Actual source/camera/light/geometry/sampling changed during render")
                self.at(label+".after_render."+str(i))
            self.result[label+"_repeat"] = self.compare(self.arrays[label+"_0"], self.arrays[label+"_2"], label+"_repeat")
            need(rows[0]["semantic_before"] == rows[2]["semantic_before"], "A state did not restore identical actual inputs")
            changed = differences(self.arrays[label+"_0"], self.arrays[label+"_1"], self.np)
            need(changed["Combined"]["max_abs"] > .1, "Geometry B did not actually alter the image")
            self.result[label+"_changed"] = changed
            self.result[label+"_stats"] = self.manager.stats()
        self.result[label+"_close"] = self.manager.close()

    def run(self):
        self.build()
        self.arm("baseline", False)
        self.arm("keepers", True)
        for i in range(3):
            self.result["comparisons"].append(self.compare(self.arrays["baseline_"+str(i)],
                self.arrays["keepers_"+str(i)], "baseline_vs_keepers_"+str(i)))
        self.result.update(api_supported=True, native_jobs=6,
            support_scope="Two synthetic geometries, exact four-field ABA comparison only; BLAS retention requires separate log audit")

    def close(self):
        try:
            if self.manager is not None:
                self.result["manager_close"] = self.manager.close()
            if self.keepers is not None:
                ids = {pointer(o) for o in self.keepers.objects}
                other = [o for o in self.owned["objects"] if pointer(o) not in ids]
                self.result["keeper_close"] = self.keepers.close()
                self.owned["objects"] = other
            super().close()
        finally:
            if self.gpu_saved is not None:
                prefs = self.bpy.context.preferences.addons["cycles"].preferences
                saved = {(key, typ): use for key, typ, use in self.gpu_saved["devices"]}
                for d in prefs.devices:
                    if (d.id, d.type) in saved:
                        d.use = saved[(d.id, d.type)]
                prefs.compute_device_type = self.gpu_saved["type"]
                actual = {(d.id, d.type): bool(d.use) for d in prefs.devices}
                self.result["gpu_preferences_restored"] = (prefs.compute_device_type == self.gpu_saved["type"]
                    and all(actual.get(k) == v for k, v in saved.items()))
                need(self.result["gpu_preferences_restored"], "Process-local GPU preference restoration failed")


def main():
    parser = argparse.ArgumentParser()
    for key in ("out", "start-token"):
        parser.add_argument("--"+key, required=True, type=Path)
    parser.add_argument("--source-ref", required=True)
    parser.add_argument("--device", choices=("cpu", "optix"), default="cpu")
    parser.add_argument("--activation", choices=("hide", "ray-flags"), default="hide")
    parser.add_argument("--keepers-per-mesh", type=int, choices=(1, 2), default=1)
    parser.add_argument("--collect-after-raw-mismatch", action="store_true",
        help="Diagnostics only: collect remaining jobs after a raw-float FAIL; never change the strict verdict.")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    native = sys.argv[:sys.argv.index("--")]
    need("--debug-cycles" in native and any(native[i:i+2] == ["--verbose", "3"] for i in range(len(native)-1)),
         "Named native allocation logging required")
    extras = (Path(__file__), HERE/"camera_geometry_keeper.py", HERE/"native_packet.py")
    sources = pin_sources(args.source_ref, extras)
    from assembly_probe import await_budget
    budget = await_budget(args.start_token)
    need(0 < budget <= (4 if args.device == "optix" else 2)*2**30, "Finite tiny-fixture Job required")
    out, root = args.out.resolve(), (ROOT/"_work/cataphract-fast-export-20261102").resolve()
    need(out != root and out.is_relative_to(root), "Owned numeric output required")
    out.mkdir(parents=True, exist_ok=True)
    need(not any(out.iterdir()), "Preserve existing output")
    import bpy
    import numpy as np
    import cycles
    official_signature(bpy, cycles)
    fixture = KeeperFixture(bpy, np, cycles, out, device=args.device,
        collect_after_raw_mismatch=args.collect_after_raw_mismatch, activation=args.activation,
        keepers_per_mesh=args.keepers_per_mesh)
    try:
        fixture.run()
    except BaseException as error:
        fixture.result["errors"].append(dict(stage=fixture.result["stage"], error=repr(error), traceback=traceback.format_exc()[-12000:]))
    finally:
        try:
            fixture.close()
        except BaseException as error:
            fixture.result["cleanup_errors"].append(dict(error=repr(error), traceback=traceback.format_exc()[-12000:]))
    try:
        need(pin_sources(args.source_ref, extras) == sources,
             "Committed source bookend changed")
    except BaseException as error:
        fixture.result["errors"].append(dict(stage="source_bookend", error=repr(error)))
    result = fixture.result
    closed = bool(result["api_supported"] and result.get("cleanup", {}).get("complete")
                  and not result["errors"] and not result["cleanup_errors"])
    result.update(source_ref=args.source_ref, source_files=sources, hard_job_bytes=budget,
        observations_complete=closed, strict_raw_float_verdict="FAIL" if result["strict_raw_float_failures"] else "PASS",
        complete=closed and not result["strict_raw_float_failures"])
    save(out/"API_PROBE.json", result)
    if closed:
        save(out/"NATIVE_OBSERVATIONS_CLOSED.json", dict(source_ref=args.source_ref,
            api_probe_sha256=hashlib.sha256((out/"API_PROBE.json").read_bytes()).hexdigest(), native_jobs=6,
            strict_raw_float_verdict=result["strict_raw_float_verdict"], shipping_pixel_gate=result["shipping_pixel_gate"]))
    need(result["complete"], "Keeper fixture failed; preserve API_PROBE.json")
    save(out/"NATIVE_COMPLETE.json", dict(source_ref=args.source_ref,
        api_probe_sha256=hashlib.sha256((out/"API_PROBE.json").read_bytes()).hexdigest(), native_jobs=6))


if __name__ == "__main__":
    main()
