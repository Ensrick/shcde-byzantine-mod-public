"""One-pose native PBR1x color plus emission2x fields experiment, not a bank.

Fourteen original direct renders retain the source motion/material inputs. The
emission arm changes only temporary derived closure copies, never source graphs
or images. Native field equality and appearance are hypotheses measured here.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CASE, ROLES = "core_scale_steel", ("core", "horse", "shield")
AOVS = {"CAT_NATIVE_Z", "CAT_NATIVE_TEAM", "CAT_NATIVE_WEIGHT"}
RECIPES = ("AUTO", "NONE")


def aov_signature(material):
    rows = {}
    for node in material.node_tree.nodes:
        if node.type == "OUTPUT_AOV" and node.aov_name in AOVS:
            if node.aov_name in rows:
                raise ValueError("Duplicate native AOV output")
            socket = node.inputs["Value"]
            rows[node.aov_name] = (float(socket.default_value),
                tuple((link.from_node.name, link.from_socket.identifier) for link in socket.links))
    if set(rows) != AOVS:
        raise ValueError("Derived material lacks the three original native AOV outputs")
    return rows


def shader_signature(material):
    """Bookend source shader controls without opening/decoding any image buffer."""
    def value(socket):
        raw = getattr(socket, "default_value", None)
        if raw is None or isinstance(raw, (bool, int, float, str)):
            return raw
        return list(raw)
    nodes = []
    for node in material.node_tree.nodes:
        row = dict(name=node.name, type=node.bl_idname,
            inputs=[(s.identifier, value(s)) for s in node.inputs.values()],
            outputs=[(s.identifier, value(s)) for s in node.outputs.values()])
        for name in ("operation", "blend_type", "data_type", "attribute_name", "interpolation",
                     "projection", "extension", "distribution"):
            if hasattr(node, name):
                row[name] = getattr(node, name)
        image = getattr(node, "image", None)
        if image:
            row["image"] = (image.as_pointer(), image.filepath, image.alpha_mode, image.colorspace_settings.name)
        nodes.append(row)
    links = [(link.from_node.name, link.from_socket.identifier, link.to_node.name, link.to_socket.identifier)
             for link in material.node_tree.links]
    payload = dict(nodes=nodes, links=links, emission_sampling=material.cycles.emission_sampling)
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()


def white_geometry_material(source, derived, sampling):
    """Whiten ONLY helper-created emission closures; preserve authored branches."""
    if sampling not in RECIPES:
        raise ValueError("Only explicit AUTO/NONE geometry-light sampling recipes allowed")
    prop = derived.cycles.bl_rna.properties.get("emission_sampling")
    supported = {item.identifier for item in prop.enum_items} if prop is not None and prop.type == "ENUM" else set()
    if (prop is None or prop.type != "ENUM" or prop.is_readonly
            or not set(RECIPES) <= supported):
        raise RuntimeError("Installed material emission_sampling RNA lacks writable AUTO/NONE")
    original_emission = {node.name for node in source.node_tree.nodes if node.type == "EMISSION"}
    created = [node for node in derived.node_tree.nodes if node.type == "EMISSION" and node.name not in original_emission]
    if not created:
        raise ValueError("Mask helper created no distinct emission closure to whiten")
    changed = []
    for node in created:
        color, strength = node.inputs["Color"], node.inputs["Strength"]
        if strength.links or strength.default_value != 1:
            raise ValueError("Unexpected helper emission strength; retain failed candidate")
        removed = len(color.links)
        for link in list(color.links):
            derived.node_tree.links.remove(link)
        color.default_value = (1., 1., 1., 1.)
        if color.links or tuple(color.default_value) != (1., 1., 1., 1.):
            raise RuntimeError("Helper emission white-color readback failed")
        changed.append(dict(name=node.name, removed_eligibility_color_links=removed, color=list(color.default_value)))
    inherited = derived.cycles.emission_sampling
    derived.cycles.emission_sampling = sampling
    if derived.cycles.emission_sampling != sampling:
        raise RuntimeError("Derived emission sampling readback differs")
    return dict(helper_created_emissions=changed, inherited_emission_sampling=inherited,
                actual_emission_sampling=derived.cycles.emission_sampling,
                material_sampling_rna=dict(type=prop.type, writable=not prop.is_readonly,
                                           supported_modes=sorted(supported)))


class DerivedEmissionScope:
    """Swap only the derived lookup; restore clone object-slot bindings exactly."""
    def __init__(self, capture, copy_mask, remove_material, *, emission_sampling="AUTO"):
        self.cap, self.copy_mask, self.remove = capture, copy_mask, remove_material
        self.original, self.copies, self.routes, self.bindings = capture.materials, [], [], []
        self.sampling, self.before = emission_sampling, {}

    def __enter__(self):
        cap = self.cap
        if cap.mask_mode != "native":
            raise ValueError("The original single-render native AOV route is required")
        source_ids = {m.as_pointer() for case in cap.cases.values()
                      for slots in case["slots"].values() for m in slots if m}
        derived_ids = {m.as_pointer() for m in self.original.values()}
        if not source_ids <= self.original.keys() or source_ids & derived_ids:
            raise ValueError("Only already-derived PBR materials may be copied")
        for ob in cap.clones.values():
            for slot in ob.material_slots:
                if slot.link != "OBJECT":
                    raise ValueError("Probe requires existing clone-only object material bindings")
                self.bindings.append((slot, slot.material))
        replacement = {}
        try:
            for key, material in self.original.items():
                before = aov_signature(material)
                self.before[key] = shader_signature(material)
                copy, route = self.copy_mask(material)
                if copy.as_pointer() in source_ids | derived_ids or copy.as_pointer() in {m.as_pointer() for m in self.copies}:
                    raise ValueError("Mask helper did not return a distinct derived material")
                self.copies.append(copy)
                geometry = white_geometry_material(material, copy, self.sampling)
                if aov_signature(material) != before or aov_signature(copy) != before:
                    raise ValueError("Mask helper changed native AOV wiring")
                if shader_signature(material) != self.before[key]:
                    raise ValueError("Mask helper changed the protected PBR shader graph")
                replacement[key] = copy
                self.routes.append(dict(source_key=key, material=material.name, derived=copy.name, route=route,
                                        geometry=geometry, source_shader_before=self.before[key]))
            cap.materials = replacement
            return self
        except Exception:
            self.__exit__(*sys.exc_info())
            raise

    def __exit__(self, kind, error, tb):
        self.cap.materials = self.original
        errors = []
        for key, before in self.before.items():
            try:
                after = shader_signature(self.original[key])
                for row in self.routes:
                    if row["source_key"] == key:
                        row["source_shader_after"] = after
                if after != before:
                    errors.append("protected PBR shader graph changed: " + str(key))
            except Exception as failure:
                errors.append("source graph bookend: " + repr(failure))
        for slot, material in self.bindings:
            try:
                slot.material = material
            except Exception as failure:
                errors.append("clone binding: " + repr(failure))
        for material in reversed(self.copies):
            try:
                self.remove(material)
            except Exception as failure:
                errors.append("owned material: " + repr(failure))
        if errors:
            raise RuntimeError(("Derived geometry material restoration failed", errors, repr(error))) from error
        return False


def field_equality(pbr, geometry, np):
    if pbr["origin"] != geometry["origin"] or pbr["rgba"].shape != geometry["rgba"].shape:
        raise ValueError("Same-role native field origins/shapes differ")
    pa, ga = pbr["rgba"][:, :, 3], geometry["rgba"][:, :, 3]
    covered = (pa > 0) | (ga > 0)
    def bits(array):
        return np.ascontiguousarray(array, dtype=np.float32).view(np.uint32)
    def difference(a, b, mask):
        delta = np.abs(a.astype(np.float64)-b)
        return dict(changed_float32_bits=int(((bits(a) != bits(b)) & mask).sum()),
                    maximum_absolute=float(delta[mask].max()) if mask.any() else 0.,
                    changed_float16_bits=int(((a.astype(np.float16).view(np.uint16)
                                              != b.astype(np.float16).view(np.uint16)) & mask).sum()))
    alpha = difference(pa, ga, np.ones(pa.shape, bool))
    team = difference(pbr["team"], geometry["team"], np.ones(pa.shape, bool))
    pd, gd = pbr["depth"], geometry["depth"]
    valid = covered & np.isfinite(pd) & np.isfinite(gd) & (pd > 0) & (gd > 0)
    raw_depth = np.abs(pd[valid].astype(np.float64)-gd[valid])
    def mm(depth, alpha):
        encoded = np.full(depth.shape, 65535, np.uint16)
        active = alpha > 0
        if not (np.isfinite(depth[active]).all() and (depth[active] > 0).all() and (depth[active] < 65.534).all()):
            raise ValueError("Actual finite native depth required on every covered pixel")
        encoded[active] = np.rint(depth[active]*1000).clip(0, 65534).astype(np.uint16)
        return encoded
    depth = dict(compared_pixels=int(valid.sum()), unpaired_covered_depth_pixels=int((covered & ~valid).sum()),
        changed_float32_bits=int(((bits(pd) != bits(gd)) & covered).sum()),
        maximum_absolute_metres=float(raw_depth.max()) if valid.any() else 0.,
        changed_encoded_millimetre_bits=int((mm(pd, pa) != mm(gd, ga)).sum()))
    equal = (alpha["changed_float32_bits"] == team["changed_float32_bits"] == depth["changed_float32_bits"] == 0
             and depth["unpaired_covered_depth_pixels"] == depth["changed_encoded_millimetre_bits"] == 0)
    return dict(alpha=alpha, team=team, depth=depth, raw_and_encoded_fields_exact=equal)


def nearest_color(low, geometry, width, height, native, np):
    lo, _ = native.field_canvas(low, width//2, height//2, np)
    high, _ = native.field_canvas(geometry, width, height, np)
    straight = np.divide(lo[:, :, :3], lo[:, :, 3:4], out=np.zeros_like(lo[:, :, :3]), where=lo[:, :, 3:4] > 0)
    straight = np.repeat(np.repeat(straight, 2, axis=0), 2, axis=1)
    x, y = geometry["origin"]
    h, w = geometry["rgba"].shape[:2]
    rgba = geometry["rgba"].copy()
    rgba[:, :, :3] = straight[y:y+h, x:x+w] * rgba[:, :, 3:4]
    support = np.repeat(np.repeat(lo[:, :, 3] > 0, 2, axis=0), 2, axis=1)
    missing = (high[:, :, 3] > 0) & ~support
    return dict(rgba=rgba, depth=geometry["depth"], team=geometry["team"], origin=geometry["origin"]), int(missing.sum())


class HybridComparison:
    def __init__(self, capture, np, out, native, sampling_scope, error_stats, copy_mask, remove_material, encode):
        self.cap, self.np, self.out, self.native = capture, np, Path(out), native
        self.sampling_scope, self.error_stats = sampling_scope, error_stats
        self.copy_mask, self.remove_material, self.encode = copy_mask, remove_material, encode

    def run(self):
        cap, np, native = self.cap, self.np, self.native
        camera = sampling = None
        rows, fields, aliases, errors, equality, comparisons, packets = [], {}, [], [], {}, {}, []
        routes, support, recipe_equal, recipe_comparison = {}, {}, {}, {}
        try:
            sampling, camera = self.sampling_scope(cap.s), native.PixelScale(cap)
            base = cap.cases[CASE]
            for role in ROLES:
                key = "fast_hybrid_role_" + role
                if key in cap.cases or not any(base["groups"][name] == role for name in base["objects"]):
                    raise ValueError("Exactly the original three role contexts are required")
                cap.cases[key] = dict(base, role=role)
                aliases.append(key)

            def render(arm, role, key):
                sampling.assert_unchanged()
                if sampling.read() != sampling.saved:
                    raise RuntimeError("Original fixed64 sampling changed")
                if (any(light.hide_render for light in cap.source_lights)
                        or any(not light.hide_render for group in cap.tile_lights.values() for light in group)):
                    raise RuntimeError("Original global lights active and duplicate tile lights hidden required")
                began = time.monotonic()
                packet, info, (rgba, depth, team) = cap.render(key, 0, whole=role == "whole")
                seconds = time.monotonic()-began
                sampling.assert_unchanged()
                camera._assert_physical_unchanged()
                cap.assert_render_isolation()
                record = dict(rgba=rgba, depth=depth, team=team, origin=tuple(info["origin"]))
                fields[arm, role] = record
                name = arm + "_" + role
                np.savez_compressed(self.out/(name + ".npz"), **record)
                if (arm == "pbr2x" or arm.startswith("geometry_")) and role != "whole":
                    (self.out/(name + ".cly")).write_bytes(packet)
                    packets.append(name + ".cly")
                timing_stage = ("first_cold_pbr_call" if not rows else
                    "first_geometry_material_call" if arm.startswith("geometry_") and role == "core" else
                    "subsequent_direct_call_same_material_family")
                rows.append(dict(arm=arm, role=role, native_info=info,
                    render_and_fields_seconds=seconds, warm_sequence_index=len(rows),
                    timing_stage=timing_stage,
                    timing_scope="Separate first PBR/new-geometry shader calls; no guaranteed GPU-cache or tiled timing equivalence",
                    actual_sampling=sampling.read(), camera=cap.cam.info()))

            for scale in (2, 1):
                camera.set(scale)
                for role, key in zip(("whole", *ROLES), (CASE, *aliases)):
                    render("pbr" + str(scale) + "x", role, key)
            camera.set(2)
            width, height = cap.cam.W, cap.cam.H
            full = {}
            for scale in (1, 2):
                factor = 2//scale
                full["whole"+str(scale)] = native.native_grid(native.field_canvas(
                    fields["pbr"+str(scale)+"x", "whole"], width//factor, height//factor, np)[0], scale, np)
                body, _ = native.compose([fields["pbr"+str(scale)+"x", role] for role in ROLES],
                                           width//factor, height//factor, np)
                full["composed"+str(scale)] = native.native_grid(body, scale, np)
            for recipe in RECIPES:
                arm = "geometry_" + recipe.lower() + "2x"
                with DerivedEmissionScope(cap, self.copy_mask, self.remove_material,
                                          emission_sampling=recipe) as emission:
                    routes[recipe] = emission.routes
                    for role, key in zip(ROLES, aliases):
                        render(arm, role, key)
                hybrids, equality[recipe], support[recipe] = [], {}, {}
                for role in ROLES:
                    equality[recipe][role] = field_equality(fields["pbr2x", role], fields[arm, role], np)
                    record, support[recipe][role] = nearest_color(fields["pbr1x", role], fields[arm, role],
                                                                  width, height, native, np)
                    hybrids.append(record)
                    prefix = "hybrid_" + recipe.lower() + "2x_" + role
                    np.savez_compressed(self.out/(prefix + ".npz"), **record)
                    packet, info = self.encode(record["rgba"], record["depth"], record["team"], record["origin"])
                    if info["scale"] != 2:
                        raise RuntimeError("Original CLY1 encoder must retain scale2")
                    (self.out/(prefix + ".cly")).write_bytes(packet)
                    packets.append(prefix + ".cly")
                recipe_equal[recipe] = all(row["raw_and_encoded_fields_exact"] for row in equality[recipe].values())
                composed, alphas = native.compose(hybrids, width, height, np)
                composed = native.native_grid(composed, 2, np)
                alphas = np.stack([native.native_grid(alpha, 2, np) for alpha in alphas])
                full["hybrid_" + recipe.lower()] = composed
                comparisons[recipe] = {}
                for reference in ("whole1", "whole2", "composed2"):
                    target = full[reference]
                    covered = (target[:, :, 3] > 0) | (composed[:, :, 3] > 0)
                    opaque = (target[:, :, 3] >= 254.5/255) & (composed[:, :, 3] >= 254.5/255)
                    delta = composed[:, :, :3]-target[:, :, :3]
                    comparisons[recipe][reference] = dict(native.contact_metrics(target, composed, alphas, np),
                        rgb_occupied=self.error_stats(delta, covered, np), rgb_opaque=self.error_stats(delta, opaque, np))
            recipe_comparison = {role: field_equality(fields["geometry_auto2x", role],
                                   fields["geometry_none2x", role], np) for role in ROLES}
            np.savez_compressed(self.out/"native_comparisons.npz", **full)
        except Exception as error:
            errors.append(repr(error))
            (self.out/"FAILED.log").write_text(traceback.format_exc(), encoding="utf-8")
        finally:
            for label, scope in (("sampling", sampling), ("camera", camera)):
                if scope is not None:
                    try:
                        scope.restore()
                    except Exception as error:
                        errors.append(label + " restore: " + repr(error))
            for key in aliases:
                cap.cases.pop(key)
        result = dict(renders=rows, geometry_field_equality=equality, comparisons=comparisons,
            geometry_fields_exact=len(recipe_equal) == 2 and all(recipe_equal.values()),
            geometry_recipe_fields_exact=recipe_equal, auto_vs_none_field_equality=recipe_comparison,
            emission_material_routes=routes, unsupported_2x_color_samples=support, partial_packets=packets,
            field_gate="Exact native raw/half/mm equality; nonzero differences remain failures, no relaxed tolerance",
            repeated_pbr_depth_bound_measured=False,
            errors=errors, complete=len(rows) == 14 and len(comparisons) == 2
                                    and all(len(value) == 3 for value in comparisons.values()) and not errors)
        result["recipe_timings"] = {recipe: [row["render_and_fields_seconds"] for row in rows
            if row["arm"] == "geometry_" + recipe.lower() + "2x"] for recipe in RECIPES}
        try:
            result["source_guard"] = cap.verify()
        except Exception as error:
            result["source_guard_error"] = repr(error)
            result["complete"] = False
        return result


def main():
    parser = argparse.ArgumentParser()
    for name in ("start-token", "out", "scratch"):
        parser.add_argument("--"+name, required=True, type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    sys.path.insert(0, str(HERE))
    from material_probe import await_start
    await_start(args.start_token)
    import bpy
    import numpy as np
    from selective import SelectiveCapture
    import native_scale_probe as native
    from adaptive_probe import SamplingScope, error_stats
    from native_mask import copy_mask
    from layer_packet import encode
    out, scratch = args.out.resolve(), args.scratch.resolve()
    work, scratch_root = (ROOT/"_work").resolve(), (ROOT/"_work/cataphract-full-variants-20261028").resolve()
    if (out == work or not out.is_relative_to(work) or scratch == scratch_root
            or not scratch.is_relative_to(scratch_root) or out == scratch
            or out.is_relative_to(scratch) or scratch.is_relative_to(out)):
        raise ValueError("Separate owned numeric output and native scratch required")
    if scratch.exists() and any(scratch.iterdir()):
        raise ValueError("Retain existing scratch and choose a fresh owned directory")
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("Retain existing evidence and choose fresh output")
    began = time.monotonic()
    item = next(x for x in json.loads((ROOT/"art/cataphract/production/full_variants_20261028/inputs.json")
                .read_text(encoding="utf-8"))["actions"] if x["action"] == "lance_walk")
    cap = SelectiveCapture(item, scratch, selected=[CASE])
    cap.snapshot(item["frames"][96])
    cap.assert_render_isolation()
    result = HybridComparison(cap, np, out, native, SamplingScope, error_stats, copy_mask,
                              lambda material: bpy.data.materials.remove(material), encode).run()
    result.update(schema="cat-fast-hybrid-native-fields/2", action="lance_walk", phase=96, facing=0,
        source_frame=item["frames"][96], case=CASE, total_seconds=time.monotonic()-began,
        complete_bank=False, quality_equivalence_verified=False, promoted=False,
        reference1_scope="Fresh native1x wholeactor at accepted first-test pixel density; not accepted first-test byte comparison",
        limits=["One pose/facing/context; no animation/all-variant, shadow, bank or installation qualification",
            "Emission Alpha/AOV equality is measured, not presumed from closure conversion",
            "Only helper-created emission becomes constant white; AUTO/NONE material sampling measured separately",
            "Any nonexact raw native depth remains a failed equality gate; no repeated-PBR noise bound is inferred",
            "Existing original scale2 CLY1 encoder only; partial diagnostic packets are not a bank",
            "Cold and warm direct timings do not prove tiled/full-export performance"])
    (out/"COMPARISON.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    if not result["complete"]:
        raise RuntimeError("Hybrid experiment incomplete; inspect preserved evidence")
    print(json.dumps(dict(comparison=str(out/"COMPARISON.json"), seconds=result["total_seconds"])), flush=True)


if __name__ == "__main__":
    main()
