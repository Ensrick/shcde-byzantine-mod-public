"""Finite same-source pass calibration; actual worker execution belongs to Root.

No asset or Blender import occurs before the supervisor's hard-Job token gate.
The original selected native PBR render supplies Combined/depth/team. This adds
observational passes, not a changed-material or complete-bank qualification.
"""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import re
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PASSES = {
    "diffuse_color": ("use_pass_diffuse_color", "DiffCol"),
    "diffuse_direct": ("use_pass_diffuse_direct", "DiffDir"),
    "diffuse_indirect": ("use_pass_diffuse_indirect", "DiffInd"),
    "glossy_color": ("use_pass_glossy_color", "GlossCol"),
    "glossy_direct": ("use_pass_glossy_direct", "GlossDir"),
    "glossy_indirect": ("use_pass_glossy_indirect", "GlossInd"),
}
ALBEDO = "CAT_FAST_BASE_COLOR"
PASS_NAMES = (*PASSES, "albedo", "coverage")


def assign_output_paths(observations, prefix):
    # file_slots.new() returns a socket; iteration returns SlotFile(path only).
    slots = list(observations.file_slots)
    if len(slots) != len(PASS_NAMES):
        raise RuntimeError("Observational file-slot count differs from semantic pass order")
    for name, slot in zip(PASS_NAMES, slots):
        slot.path = prefix + name + "_"


def calibrate(arrays, np):
    """Nine explicit lobe conventions; no residual derived from Combined."""
    from transfer import Association, combine_lobe
    alpha = arrays["rgba"][:, :, 3]
    rows = []
    for color in Association:
        for light in Association:
            options = dict(color_association=color, direct_association=light, indirect_association=light)
            diffuse = combine_lobe(arrays["diffuse_color"], arrays["diffuse_direct"],
                arrays["diffuse_indirect"], alpha, arrays["coverage"], **options).rgba
            glossy = combine_lobe(arrays["glossy_color"], arrays["glossy_direct"],
                arrays["glossy_indirect"], alpha, arrays["coverage"], **options).rgba
            difference = np.abs(diffuse[:, :, :3] + glossy[:, :, :3] - arrays["rgba"][:, :, :3])
            covered = difference[alpha > 0]
            rows.append(dict(color_association=color.value, light_association=light.value,
                maximum_abs=float(difference.max()), mean_abs=float(difference.mean()),
                rmse=float(np.sqrt(np.mean(np.square(difference, dtype=np.float64)))),
                covered_p99=float(np.quantile(covered, .99)) if covered.size else None))
    return sorted(rows, key=lambda x: (x["rmse"], x["maximum_abs"]))


def install_observations(capture, bpy):
    from transfer import MaterialSignature
    view = bpy.context.view_layer
    for flag, _ in PASSES.values():
        setattr(view, flag, True)
    aov = view.aovs.get(ALBEDO) or view.aovs.add()
    aov.name, aov.type = ALBEDO, "COLOR"
    materials = {}
    for material in capture.materials.values():
        tree = material.node_tree
        outputs = [n for n in tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output]
        principled = [n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"]
        supported = len(outputs) == len(principled) == 1
        if supported:
            links = list(outputs[0].inputs["Surface"].links)
            supported = len(links) == 1 and links[0].from_node == principled[0]
        row = dict(base_color_aov_supported=supported,
                   signature=asdict(MaterialSignature.capture(material, resolve_image_path=bpy.path.abspath)))
        if supported:
            base = principled[0].inputs["Base Color"]
            output = tree.nodes.new("ShaderNodeOutputAOV")
            output.aov_name = ALBEDO
            if base.is_linked:
                tree.links.new(base.links[0].from_socket, output.inputs["Color"])
            else:
                output.inputs["Color"].default_value = base.default_value
        else:
            row["reason"] = "Not a directly connected single Principled surface; no guessed albedo"
        materials[material.name] = row
    if hasattr(view, "update_render_passes"):
        view.update_render_passes()
    bpy.context.view_layer.update()
    tree = capture.s.node_tree
    layers = [n for n in tree.nodes if n.type == "R_LAYERS"]
    if len(layers) != 1:
        raise RuntimeError("One existing native render-layer node is required")
    layer = layers[0]
    output = tree.nodes.new("CompositorNodeOutputFile")
    output.base_path = str(capture.scratch)
    output.format.file_format, output.format.color_mode = "OPEN_EXR", "RGBA"
    output.format.color_depth, output.format.exr_codec = "32", "ZIP"
    output.file_slots.clear()
    for name, socket in [(k, v[1]) for k, v in PASSES.items()] + [
            ("albedo", ALBEDO), ("coverage", "CAT_NATIVE_WEIGHT")]:
        if layer.outputs.get(socket) is None:
            raise RuntimeError("Missing actual render pass socket: " + socket)
        slot = output.file_slots.new(name)
        tree.links.new(layer.outputs[socket], output.inputs[slot.name])
    return output, materials


def classify_roles(capture, materials):
    """Compare actual temporary role materials, paired by original object/slot."""
    from transfer import MaterialSignature, classify
    roles = {}
    for key, case in capture.cases.items():
        roles[key] = {name: [capture.material(m).name if m else None for m in case["slots"][name]]
                      for name in case["objects"] if case["groups"][name] == case["role"]}
    source = next(iter(roles))
    rows = []
    for target in list(roles)[1:]:
        if set(roles[source]) != set(roles[target]):
            rows.append(dict(source=source, target=target, mode="separate_context",
                             reasons=["Camera-role geometry/object membership differs"]))
            continue
        for obj in sorted(roles[source]):
            base_slots, target_slots = roles[source][obj], roles[target][obj]
            if len(base_slots) != len(target_slots):
                raise RuntimeError("Role material slot counts differ; no guessed pairing")
            for index, (base, changed) in enumerate(zip(base_slots, target_slots)):
                decision = (asdict(classify(MaterialSignature(**materials[base]["signature"]),
                                           MaterialSignature(**materials[changed]["signature"])))
                            if base and changed else dict(mode="separate_context", reasons=["Missing material"]))
                rows.append(dict(source=source, target=target, object=obj, slot=index,
                                 base_material=base, target_material=changed, **decision))
    return roles, rows


def main():
    parser = argparse.ArgumentParser()
    for name in ("start-token", "out", "scratch"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--action", default="lance_walk")
    parser.add_argument("--phase", type=int, default=96)
    parser.add_argument("--face", type=int, default=0)
    parser.add_argument("--cases", nargs="+", default=["horse_Bay", "horse_White"])
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    sys.path.insert(0, str(HERE))
    from material_probe import await_start
    await_start(args.start_token)
    # Import order is a protection: no .blend/material work before the hard Job.
    import bpy
    import numpy as np
    from selective import SelectiveCapture
    from buffers import NativeFieldReader
    out, scratch = args.out.resolve(), args.scratch.resolve()
    if not out.is_relative_to((ROOT / "_work").resolve()):
        raise ValueError("AOV evidence must remain in owned project work")
    if not scratch.is_relative_to((ROOT / "_work/cataphract-full-variants-20261028").resolve()):
        raise ValueError("Native scratch must remain under its original owned export root")
    if (not 0 <= args.face < 8 or not 1 <= len(args.cases) <= 10
            or len(args.cases) != len(set(args.cases))
            or any(not re.fullmatch(r"[A-Za-z0-9_]+", key) for key in args.cases)):
        raise ValueError("Finite native facing and safe case identifiers required")
    if list(scratch.glob("fast_*.exr")):
        raise ValueError("Retain interrupted observational EXRs; choose new owned scratch")
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("Retain previous calibration evidence; choose an empty owned output")
    frozen = ROOT / "art/cataphract/production/full_variants_20261028"
    item = next(x for x in json.loads((frozen / "inputs.json").read_text(encoding="utf-8"))["actions"]
                if x["action"] == args.action)
    if not 0 <= args.phase < item["phases"]:
        raise ValueError("Phase outside the frozen action")
    began = time.monotonic()
    capture = SelectiveCapture(item, scratch, selected=args.cases)
    constructed = time.monotonic()
    assert capture.s.cycles.samples == 64 and capture.s.render.threads == 2
    observations, materials = install_observations(capture, bpy)
    role_materials, classifications = classify_roles(capture, materials)
    capture.snapshot(item["frames"][args.phase])
    capture.assert_render_isolation()
    snapshotted = time.monotonic()
    reader = NativeFieldReader(lambda: bpy.data.images)
    rows = []
    for key in args.cases:
        prefix = "fast_" + key + "_"
        assign_output_paths(observations, prefix)
        render_start = time.monotonic()
        packet, info, (rgba, depth, team) = capture.render(key, args.face)
        rendered = time.monotonic()
        capture.assert_render_isolation()
        arrays = dict(rgba=rgba, depth=depth, team=team)
        extent = (rgba.shape[1], rgba.shape[0])
        for name in PASS_NAMES:
            paths = list(scratch.glob(prefix + name + "_*.exr"))
            if len(paths) != 1:
                raise RuntimeError("Expected exactly one observational EXR: " + name)
            arrays[name] = (reader.read_scalar if name == "coverage" else reader.read_rgba)(paths[0], extent)
        read = time.monotonic()
        calibration = calibrate(arrays, np)
        calibrated = time.monotonic()
        np.savez_compressed(out / (key + ".npz"), **arrays)
        archived = time.monotonic()
        guard = capture.verify()
        rows.append(dict(case=key, native_info=info, native_render_and_fields_seconds=rendered-render_start,
            observation_read_seconds=read-rendered, calibration_seconds=calibrated-read,
            archive_seconds=archived-calibrated, source_guard_seconds=time.monotonic()-archived,
            source_guard=guard,
            material_names=sorted({capture.material(m).name for name in capture.cases[key]["objects"]
                if capture.cases[key]["groups"][name] == capture.cases[key]["role"]
                for m in capture.cases[key]["slots"][name] if m}), conventions=calibration))
        del arrays, rgba, depth, team, packet
    result = dict(schema="cat-fast-native-aov-calibration/1", action=args.action, phase=args.phase,
        facing=args.face, source_frame=item["frames"][args.phase], cases=rows, materials=materials,
        role_materials=role_materials, material_classifications=classifications,
        source_guard=guard, construction_seconds=constructed-began,
        snapshot_and_pass_setup_seconds=snapshotted-constructed, total_seconds=time.monotonic()-began,
        settings=dict(samples=64, supersampling=2, threads=2),
        diagnostics=capture.diagnostics(), complete_bank=False, target_transfer_qualified=False,
        convention_threshold_passed=False,
        modeled_lobes=["diffuse", "glossy"], unmodeled_lobes=["emission", "transmission", "volume"],
        limitation="Measured same-source lobe errors only; no Combined-derived residual, changed-material GI or full-bank claim")
    (out / "CALIBRATION.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(dict(calibration=str(out / "CALIBRATION.json"), total_seconds=result["total_seconds"],
        cases=[dict(case=x["case"], best=x["conventions"][0]) for x in rows])), flush=True)


if __name__ == "__main__":
    main()
