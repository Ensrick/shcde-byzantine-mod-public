"""Asset-free three-case canonical catalogue serialization/reload API fixture.

Root launches this committed CPU-only fixture through the capped supervisor.
It performs no rendering, source-actor loading, game changes or art promotion.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
MAX_JOB_BYTES = 2 * 2**30
MAX_FILE_BYTES = 16 * 2**20
MAX_RECEIPT_BYTES = 2 * 2**20
ORDER = ("A", "B", "C", "B", "A")


def need(value, message):
    if not value:
        raise RuntimeError(message)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
        allow_nan=False).encode("utf-8")).hexdigest()


def publish(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False) + "\n").encode("utf-8")
    need(len(raw) <= MAX_RECEIPT_BYTES, "Catalogue API receipt exceeds2MiB")
    temporary = path.with_suffix(path.suffix + ".pending")
    with temporary.open("wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def file_pin(path):
    need(path.is_file() and 0 < path.stat().st_size <= MAX_FILE_BYTES,
        "Catalogue fixture native file exceeds16MiB or is missing")
    return dict(bytes=path.stat().st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def make_source(bpy, np, cycles, out):
    # This is the existing frozen-pose fixture's owner pattern: the Eevee class
    # supplies only the qualified self-RLayers/extra-Scene-user cleanup. Its
    # render/build methods are deliberately not called.
    from cycles_callback_probe import Fixture
    from eevee_api_probe import EeveeAPIFixture
    from frozen_pose_probe import create_source_texture

    class Source(EeveeAPIFixture):
        def build(self):
            Fixture.build(self)
            self.camera.location = (0., 0., 3.)
            self.synthetic_texture = create_source_texture(self)
            roots = [self.material]
            for index in range(1, 4):
                material = self.own("materials", self.material.copy())
                material.name = "CAT_Catalogue_Source_Material_" + str(index)
                material.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .2 + index * .1
                material["catalogue_fixture_role"] = "unbound" if index == 3 else "case"
                roots.append(material)
            # The PNG exists ONLY under the otherwise-unbound material. A
            # scanner that follows current object bindings must miss both
            # roots, so this tests the catalogue's explicit union inventory.
            tree = roots[3].node_tree
            uv = tree.nodes.new("ShaderNodeUVMap")
            uv.uv_map = "UVMap"
            image = tree.nodes.new("ShaderNodeTexImage")
            image.image = self.texture_image
            image.interpolation = "Closest"
            tree.links.new(uv.outputs["UV"], image.inputs["Vector"])
            tree.links.new(image.outputs["Color"], tree.nodes["Principled BSDF"].inputs["Base Color"])
            first = next(ob for ob in self.owned["objects"] if ob.type == "MESH")
            first.name = "CAT_Catalogue_Source_A"
            self.mesh_objects = [first]
            for index in (1, 2):
                mesh = self.own("meshes", first.data.copy())
                mesh.name = "CAT_Catalogue_Source_Mesh_" + str(index)
                mesh.materials.clear()
                mesh.materials.append(roots[index])
                ob = self.own("objects", bpy.data.objects.new("CAT_Catalogue_Source_" + "ABC"[index], mesh))
                self.scene.collection.objects.link(ob)
                ob.location = (.25 * index, -.1 * index, .05 * index)
                self.mesh_objects.append(ob)
            # Preserve a real source DATA/effective-OBJECT discrepancy. The
            # builder may canonicalize its private copy, never this original.
            first.data.materials[0] = roots[1]
            first.material_slots[0].link = "OBJECT"
            first.material_slots[0].material = roots[0]
            self.material_roots = tuple(roots)
            self.extra_material = roots[3]
            self.scene.use_nodes = True
            self.scene.render.use_compositing = True
            self.scene.node_tree.nodes.clear()
            with bpy.context.temp_override(scene=self.scene, view_layer=self.scene.view_layers[0]):
                self.render_layer = self.scene.node_tree.nodes.new("CompositorNodeRLayers")
                self.render_layer.scene = self.scene
                self.render_layer.layer = self.scene.view_layers[0].name
                bpy.context.view_layer.update()

    return Source(bpy, np, cycles, out)


def run_fixture(bpy, np, cycles, out, stage, *, memory_limit_bytes=None):
    import frozen_pose as native
    import frozen_catalogue as api
    from frozen_pose_probe import native_state, cycles_registration, texture_file_state

    result = dict(schema="cat-frozen-catalogue-api/1", complete=False, errors=[], cleanup_errors=[],
        stage="entry", source_assets_loaded=False, synthetic_fixture_image=True,
        scene_resource_budget_enabled=memory_limit_bytes is not None,
        render_attempts=0, quality_equivalence_verified=False, complete_bank=False, installed=False,
        case_order=list(ORDER), coverage="Three disjoint synthetic objects, four material roots, one packed PNG")
    source = builder = loader = None
    before = native_state(bpy)
    result["factory_before_sha256"] = digest(before)
    result["cycles_before"] = cycles_registration(bpy, cycles)
    started = time.monotonic()

    def at(name):
        need(time.monotonic() - started <= 120, "Finite catalogue API fixture exceeded120s")
        result["stage"] = name
        stage(name)
        publish(out / "CATALOGUE_API.json", result)

    def closed(scope, name):
        receipt = scope.close()
        if receipt is None:
            receipt = scope.result.get("cleanup", {})
        need(receipt.get("complete") is True and receipt.get("remaining_owned_ids", 0) == 0,
            name + " cleanup did not close")
        result[name] = receipt

    try:
        at("catalogue.before_source")
        source = make_source(bpy, np, cycles, out)
        source.build()
        expected_sources = {key: ob.name for key, ob in zip("ABC", source.mesh_objects)}
        original = api.catalogue_fields(bpy, np, source.scene, source.material_roots)
        source_main = native_state(bpy)
        result["source_union_before_sha256"] = digest(original)
        result["source_main_before_sha256"] = digest(source_main)
        texture_before = texture_file_state(source.texture_path)
        cases = tuple(native.FrozenCase(key, (native.FrozenBinding(ob, (material,), key != "B"),))
            for key, ob, material in zip("ABC", source.mesh_objects, source.material_roots))
        spec = api.CatalogueSpec(source.scene, tuple(source.mesh_objects), cases,
            lights=tuple(source.lights), extra_materials=(source.extra_material,), name="CAT_Catalogue_API")
        at("catalogue.before_builder")
        memory_budget = None
        if memory_limit_bytes is not None:
            need(type(memory_limit_bytes) is int and 0 < memory_limit_bytes <= MAX_JOB_BYTES,
                "Explicit scene budget requires the unchanged native fixture hard Job limit")
            memory_budget = api.SceneMemoryBudget.from_sample(
                expected_job_limit_bytes=memory_limit_bytes, sample=stage.sample())
        builder = api.CatalogueBuilder(bpy, np, spec)
        result["builder_build"] = builder.build()
        extra_name = builder.materials[source.extra_material.as_pointer()].name
        native_path = out / "FROZEN_CATALOGUE.blend"
        at("catalogue.before_write")
        if memory_budget is None:
            manifest = builder.write(native_path)
        else:
            def retain_estimate(estimate):
                # The writer invokes this before admission. The actual estimate
                # remains durable even if the unchanged hard Job guard refuses.
                publish(out / "SCENE_RESOURCE_ESTIMATE.json", estimate)
                result["scene_resource_estimate_sha256"] = digest(estimate)
            manifest = builder.write(native_path, memory_budget=memory_budget,
                estimate_callback=retain_estimate)
        need("case_fields" not in manifest and set(manifest["cases"]) == set("ABC")
            and len(manifest["fields"]["materials"]) == 4 and len(manifest["fields"]["images"]) == 1,
            "Expected one union witness, three cases, four material roots and one image")
        need(file_pin(native_path) == manifest["file"], "Actual native catalogue differs from writer pin")
        need(all(extra_name not in row["materials"] for rows in manifest["cases"].values() for row in rows),
            "Fourth material must be retained without binding it to a case")
        publish(out / "CATALOGUE_INPUT.json", manifest)
        result["input"] = dict(file=manifest["file"], catalogue_sha256=manifest["catalogue_sha256"],
            union_sha256=digest(manifest["fields"]), cases=sorted(manifest["cases"]),
            material_roots=4, image_roots=1, otherwise_unbound_material=extra_name)
        at("catalogue.before_builder_close")
        closed(builder, "builder_cleanup")
        builder = None
        need(native_state(bpy) == source_main, "Builder changed original source Main IDs/users/incoming edges")
        need(api.catalogue_fields(bpy, np, source.scene, source.material_roots) == original,
            "Builder changed original geometry, UVs, materials, images or scene policy")
        need(texture_file_state(source.texture_path) == texture_before, "Builder changed synthetic source PNG bytes")
        result["source_main_and_union_exact"] = True
        closed(source, "source_cleanup")
        source = None
        need(native_state(bpy) == before, "Source owner did not restore factory Main/context")
        result["source_factory_exact"] = True
        at("catalogue.before_loader")
        loader = api.CatalogueLoader(bpy, np, native_path, manifest)
        loader.load()
        result["loader_initial_verify"] = loader.verify()
        need(extra_name in loader.materials, "Explicit otherwise-unbound material root was not loaded")
        canonical = api.catalogue_fields(bpy, np, loader.scene, loader.materials)
        need(canonical == manifest["fields"], "Loaded union witness differs from immutable producer")
        looked_up = []
        prototypes = set()
        for key in ORDER:
            rows = loader.bindings(key)
            need(type(rows) is tuple and len(rows) == 1, "Each fixture case must have one immutable binding")
            row = rows[0]
            encoded = manifest["cases"][key][0]
            need(row.source_alias == expected_sources[key] and row.prototype.type == "MESH"
                and row.prototype.name == encoded["object"] and type(row.materials) is tuple
                and [m.name if m else None for m in row.materials] == encoded["materials"]
                and row.visible_camera is encoded["visible_camera"], "Loaded native binding differs from sealed table")
            need(loader.materials[extra_name] not in row.materials, "Unbound root entered a case binding")
            prototypes.add(row.prototype.as_pointer())
            need(api.catalogue_fields(bpy, np, loader.scene, loader.materials) == canonical,
                "Case table lookup mutated canonical native scene")
            looked_up.append(dict(case=key, source=row.source_alias, prototype=row.prototype.name,
                materials=encoded["materials"], visible_camera=row.visible_camera,
                canonical_sha256=digest(canonical)))
        need(len(prototypes) == 3, "Fixture cases must reference three distinct prototype objects")
        result["case_lookups"] = looked_up
        try:
            loader.activate("A")
        except RuntimeError:
            result["native_case_activation_refused"] = True
        else:
            raise RuntimeError("Canonical catalogue unexpectedly allowed scene activation")
        try:
            loader.bindings("missing")
        except RuntimeError:
            result["unknown_case_refused"] = True
        else:
            raise RuntimeError("Canonical catalogue unexpectedly returned an unknown case")
        result["loader_final_verify"] = loader.verify()
        need(file_pin(native_path) == manifest["file"], "Lookup/load changed immutable native input")
        at("catalogue.before_loader_close")
        closed(loader, "loader_cleanup")
        loader = None
        need(native_state(bpy) == before, "Loader did not restore original factory Main/context/users")
        result["loader_factory_exact"] = True
        need(texture_file_state(out / "SYNTHETIC_TEXTURE.png") == texture_before,
            "Final synthetic source PNG bytes differ")
        result["cycles_after"] = cycles_registration(bpy, cycles)
        need(result["cycles_after"] == result["cycles_before"], "Stock Cycles registration/context changed")
        result["complete"] = True
    except BaseException as error:
        result["errors"].append(dict(stage=result["stage"], error=repr(error), traceback=traceback.format_exc()[-16384:]))
        if hasattr(error, "diagnostic"):
            diagnostic = json.dumps(error.diagnostic, allow_nan=False)
            if len(diagnostic.encode()) <= 64 * 1024:
                result["failure_diagnostic"] = json.loads(diagnostic)
    finally:
        # Preserve foreign/unclassified IDs on any ownership refusal. A failed
        # builder may still borrow source images, so do not close that source.
        if builder is not None:
            try:
                closed(builder, "builder_cleanup")
                builder = None
            except BaseException as error:
                result["cleanup_errors"].append(dict(operation="builder_cleanup", error=repr(error)))
        if source is not None and builder is None:
            try:
                closed(source, "source_cleanup")
                source = None
            except BaseException as error:
                result["cleanup_errors"].append(dict(operation="source_cleanup", error=repr(error)))
        elif source is not None:
            result["source_cleanup_deferred"] = "Builder ownership/borrowed image cleanup remains unresolved"
        if loader is not None:
            try:
                closed(loader, "loader_cleanup")
                loader = None
            except BaseException as error:
                result["cleanup_errors"].append(dict(operation="loader_cleanup", error=repr(error)))
        result["total_seconds"] = time.monotonic() - started
        result["complete"] = bool(result["complete"] and not result["errors"] and not result["cleanup_errors"])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("start-token", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--source-ref", required=True)
    parser.add_argument("--scene-resource-budget", action="store_true",
        help="Opt in to v2 scene-memory admission; serialized native-file cap and Job remain unchanged.")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    from hybrid_batch_probe import pin_sources, current_memory_sampler, StageLog
    from assembly_probe import await_budget
    helpers = ("frozen_catalogue_probe.py", "frozen_catalogue.py", "frozen_pose.py", "frozen_shader_fields.py",
        "frozen_pose_probe.py", "cycles_readback_probe.py", "cycles_callback_probe.py", "cycles_readback.py",
        "eevee_api_probe.py", "hybrid_batch_probe.py", "assembly_probe.py", "material_probe.py",
        "variant_materials.py", "native_node_groups.py", "buffers.py")
    pins = pin_sources(args.source_ref, paths=[HERE / name for name in helpers])
    budget = await_budget(args.start_token)
    need(type(budget) is int and 0 < budget <= MAX_JOB_BYTES, "Catalogue API fixture requires at most2GiB hard Job")
    sample, startup = current_memory_sampler()
    need(sample()["job_limit_bytes"] == budget, "Actual native Job differs from START")
    out, work = args.out.resolve(), (ROOT / "_work/cataphract-fast-export-20261102").resolve()
    need(out != work and out.is_relative_to(work), "Owned numeric output required")
    out.mkdir(parents=True, exist_ok=True)
    need(not any(out.iterdir()), "Preserve previous catalogue API evidence")
    import bpy
    import numpy as np
    import cycles
    from cycles_readback import official_signature
    need(bpy.app.background and bpy.app.version == (4, 4, 0) and bpy.app.build_hash == b"05377985c527",
        "Pinned background Blender4.4.0/05377985c527 required")
    official = official_signature(bpy, cycles)
    stages = StageLog(out / "stages.jsonl", sample, max_rows=96)
    result = run_fixture(bpy, np, cycles, out, stages,
        memory_limit_bytes=budget if args.scene_resource_budget else None)
    try:
        loaded = [Path(module.__file__).resolve() for module in tuple(sys.modules.values())
            if isinstance(getattr(module, "__file__", None), str)
            and Path(module.__file__).resolve().is_relative_to(ROOT)
            and Path(module.__file__).suffix == ".py"]
        pins.update(pin_sources(args.source_ref, paths=loaded))
        need(pin_sources(args.source_ref, paths=[ROOT / name for name in pins]) == pins,
            "Executed catalogue source bookend changed")
        actual = sum(p.stat().st_size for p in out.iterdir() if p.is_file())
        need(actual <= MAX_FILE_BYTES + MAX_RECEIPT_BYTES, "Catalogue API output exceeded finite file budget")
    except BaseException as error:
        result["errors"].append(dict(stage="source_output_bookend", error=repr(error)))
        result["complete"] = False
    result.update(source_ref=args.source_ref, source_files=pins, hard_job_bytes=budget,
        memory_startup=startup, official_cycles=official, stage_memory=stages.summary())
    stages.close()
    publish(out / "CATALOGUE_API.json", result)
    need(result["complete"], "Catalogue API fixture incomplete; exact evidence preserved")


if __name__ == "__main__":
    main()
