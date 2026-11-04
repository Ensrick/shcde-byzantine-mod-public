"""Asset-free default-off A/B/A geometry-retention fixture, Root launches only.

Two different Mesh IDs alternate camera visibility across separate native jobs.
Compare unchanged fields with/without camera-only off-film keepers. Actual OptiX
BLAS allocations must be counted from the named debug log independently.
"""
import argparse
import hashlib
from pathlib import Path
import sys
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from camera_geometry_keeper import CameraGeometryKeepers
from cycles_readback_probe import ReadbackFixture, pin_sources, fields_dict
from cycles_callback_probe import need, save, differences, pointer
from cycles_readback import CyclesReadback, official_signature


def qualify_fields(left, right, np):
    rows = differences(left, right, np)
    need(all(r["bit_changes"] == 0 for r in rows.values()), "Camera-only keeper changed native fields")
    return rows


class KeeperFixture(ReadbackFixture):
    def __init__(self, *args, device):
        super().__init__(*args)
        self.device, self.keepers, self.gpu_saved = device, None, None
        self.result.update(mode="geometry-keeper-native-aba", fixed=dict(film=[32, 32],
            samples=64, threads=2, states=["A", "B", "A"], device=device),
            native_blas_counts_require_supervisor_log=True,
            hardware_blas_reuse_proven=False, keeper_records=[], candidate=[], comparisons=[])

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
        self.second.hide_render = True
        self.first.hide_render = False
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
        need(state in ("A", "B"), "Finite geometry state required")
        self.first.hide_render, self.second.hide_render = state != "A", state != "B"
        if self.keepers is not None:
            self.result["keeper_records"].append(self.keepers.validate())

    def arm(self, label, retained):
        if retained:
            self.keepers = CameraGeometryKeepers(self.bpy, self.scene, self.camera,
                (self.first.data, self.second.data), protected_meshes=self.before["meshes"],
                on_create=lambda ob: self.own("objects", ob))
            self.result["keeper_build"] = self.keepers.build()
        self.manager = CyclesReadback(self.bpy, self.np, self.cycles, self.scene,
            self.scene.view_layers[0], max_pixels=32*32, pre_close=self.pre_close_guard)
        rows = []
        with self.manager:
            for i, state in enumerate(("A", "B", "A")):
                self.activate(state)
                self.at(label+".before_render."+str(i))
                print("CAT_KEEPER_JOB_BEGIN "+label+" "+str(i), flush=True)
                fields, receipt = self.manager.render()
                print("CAT_KEEPER_JOB_END "+label+" "+str(i), flush=True)
                values = fields_dict(fields)
                row = dict(arm=label, index=i, state=state, receipt=receipt,
                    fields=self.archive(label+"_"+str(i), values))
                rows.append(row)
                self.result["candidate"].append(row)
                self.at(label+".after_render."+str(i))
            self.result[label+"_repeat"] = qualify_fields(self.arrays[label+"_0"], self.arrays[label+"_2"], self.np)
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
            self.result["comparisons"].append(qualify_fields(self.arrays["baseline_"+str(i)],
                self.arrays["keepers_"+str(i)], self.np))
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
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    native = sys.argv[:sys.argv.index("--")]
    need("--debug-cycles" in native and any(native[i:i+2] == ["--verbose", "3"] for i in range(len(native)-1)),
         "Named native allocation logging required")
    sources = pin_sources(args.source_ref, (Path(__file__), HERE/"camera_geometry_keeper.py"))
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
    fixture = KeeperFixture(bpy, np, cycles, out, device=args.device)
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
        need(pin_sources(args.source_ref, (Path(__file__), HERE/"camera_geometry_keeper.py")) == sources,
             "Committed source bookend changed")
    except BaseException as error:
        fixture.result["errors"].append(dict(stage="source_bookend", error=repr(error)))
    result = fixture.result
    result.update(source_ref=args.source_ref, source_files=sources, hard_job_bytes=budget,
        complete=bool(result["api_supported"] and result.get("cleanup", {}).get("complete")
                      and not result["errors"] and not result["cleanup_errors"]))
    save(out/"API_PROBE.json", result)
    need(result["complete"], "Keeper fixture failed; preserve API_PROBE.json")
    save(out/"NATIVE_COMPLETE.json", dict(source_ref=args.source_ref,
        api_probe_sha256=hashlib.sha256((out/"API_PROBE.json").read_bytes()).hexdigest(), native_jobs=6))


if __name__ == "__main__":
    main()
