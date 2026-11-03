"""Named helper/ownership boundaries only; actual native API remains unverified."""
import ast
import argparse
from contextlib import nullcontext
import hashlib
import inspect
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np

import frozen_pose_probe as probe
from frozen_pose import FrozenBinding, FrozenCase, sequencer_contract


class Editor:
    """Named non-ID SequenceEditor boundary with independent RNA identities."""
    serial = 8000
    def __init__(self):
        Editor.serial += 1; self.pointer = Editor.serial; self.strips = []
    def as_pointer(self): return self.pointer


def fixture_scene(name, **fields):
    return NS(name=name, collection=object(), node_tree=object(), sequence_editor=None,
        render=NS(use_sequencer=False), **fields)


class BorrowID:
    """Named native ID/tree/node identity boundary; no Blender users inferred."""
    def __init__(self, name, pointer, **fields):
        self.name, self.pointer, self.session_uid = name, pointer, pointer + 1000
        self.__dict__.update(fields)
    def as_pointer(self): return self.pointer


class BorrowImage(BorrowID):
    """Named public fake-user/path RNA setter and encoded packed-file boundary."""
    def __init__(self):
        super().__init__("synthetic image", 101, users=2, use_extra_user=False, library=None,
            bl_rna=NS(identifier="Image"), source="FILE", type="IMAGE", alpha_mode="STRAIGHT",
            colorspace_settings=NS(name="sRGB"), is_dirty=False, is_multiview=False,
            is_stereo_3d=False, use_multiview=False, use_half_precision=False, use_view_as_render=False)
        self._fake = False; self._filepath = "C:/synthetic/SYNTHETIC_TEXTURE.png"
        self.flag_writes = []; self.path_writes = []; self.failed_release = False
        self.packed_file = BorrowID("encoded packed file", 151, size=len(probe.SYNTHETIC_PNG), data=probe.SYNTHETIC_PNG)
        self.packed_files = [NS(packed_file=self.packed_file, filepath=self.filepath, view=0, tile_number=1001)]
    @property
    def use_fake_user(self): return self._fake
    @use_fake_user.setter
    def use_fake_user(self, value):
        self.flag_writes.append(value)
        if not (self.failed_release and not value): self.users += int(value) - int(self._fake)
        self._fake = value
    @property
    def filepath(self): return self._filepath
    @filepath.setter
    def filepath(self, value): raise AssertionError("Reload-triggering filepath setter used")
    @property
    def filepath_raw(self): return self._filepath
    @filepath_raw.setter
    def filepath_raw(self, value): self.path_writes.append(value); self._filepath = value


class ImageBorrowBoundary:
    """Two declared source and two copied material/node image borrowers."""
    def __init__(self):
        self.calls = []
        self.image = BorrowImage()
        def material(name, pointer):
            tree = BorrowID(name + " tree", pointer + 10)
            node = BorrowID(name + " texture", pointer + 20, type="TEX_IMAGE",
                image=self.image, id_data=tree)
            tree.nodes = [node]
            return BorrowID(name, pointer, node_tree=tree)
        self.source_materials = (material("material_A", 201), material("material_B", 301))
        self.copied_materials = (material("copied_A", 401), material("copied_B", 501))
        self.incoming = set(self.source_materials)
        def user_map(*, subset):
            self.calls.append(subset)
            if subset != {self.image}: raise AssertionError("Image-only native owner query required")
            return {self.image: set(self.incoming)}
        self.source = NS(texture_image=self.image, material_pair=self.source_materials,
            bpy=NS(data=NS(user_map=user_map, images=[self.image]), types=NS(Image=BorrowImage)),
            image_metadata_enabled=False, owned=dict(images=[self.image]), before=dict(images={}))
        from frozen_shader_fields import image_state
        self.source.synthetic_texture = dict(image=image_state(self.image, bpy=self.source.bpy))
        self.builder = NS(materials=dict(zip((mat.as_pointer() for mat in self.source_materials),
            self.copied_materials)), owner=NS(owned=dict(materials={mat.as_pointer(): mat
                for mat in self.copied_materials})))
    def activate(self):
        self.image.users = 4 + int(self.image.use_fake_user); self.incoming.update(self.copied_materials)
    def close(self):
        self.image.users = 2 + int(self.image.use_fake_user); self.incoming = set(self.source_materials)
    def witness(self):
        from frozen_shader_fields import image_state
        return dict(fields=dict(images=[dict(pointer=self.image.as_pointer(), users=self.image.users,
            payload="unchanged encoded PNG")]), texture=image_state(self.image, bpy=self.source.bpy))


class ResponseCompositorBoundary:
    """Public compositor slots/AOV labels only; existing installer is a boundary."""
    def __init__(self, folder):
        self.events = []; self.links = []; self.outputs = []; self.wrapper_views = False
        boundary = self
        self.serial = 20000
        def native(name, **fields):
            self.serial += 1
            return BorrowID(name, self.serial, **fields)
        class Sockets(dict):
            def __iter__(self): return iter(self.values())
            def __getitem__(self, key):
                return list(self.values())[key] if isinstance(key, int) else super().__getitem__(key)
        class Slots(list):
            def __init__(self, node): super().__init__(); self.node = node
            def clear(self): super().clear(); self.node.inputs.clear()
            def new(self, name):
                socket = native(name, identifier=name, type="RGBA", node=self.node, links=[])
                self.node.inputs[name] = socket
                self.append(NS(path=name, use_node_format=True))
                return socket  # Actual native new() returns a socket, not SlotFile.
        class Nodes(list):
            def new(self, kind):
                if kind != "CompositorNodeOutputFile": raise AssertionError("Unknown compositor constructor " + kind)
                node = native("File Output " + str(len(boundary.outputs)), type="OUTPUT_FILE",
                    bl_idname="CompositorNodeOutputFile", inputs=Sockets(), format=NS(), mute=False, base_path="")
                node.file_slots = Slots(node); node.file_slots.new("Image")
                self.append(node); boundary.outputs.append(node)
                return node
        def link(left, right):
            origin, socket = left.node, left
            if self.wrapper_views:
                origin = BorrowID(origin.name, origin.as_pointer(), type=origin.type, bl_idname=origin.bl_idname)
                socket = BorrowID(left.name, left.as_pointer(), identifier=left.identifier, type=left.type, node=origin)
            value = NS(from_node=origin, from_socket=socket, to_node=right.node, to_socket=right)
            self.links.append(value); right.links.append(value); return value
        nodes = Nodes()
        self.layer = native("Render Layers", type="R_LAYERS", bl_idname="CompositorNodeRLayers", outputs=Sockets())
        for name in ("Image", "Depth", "CAT_NATIVE_Z", "CAT_NATIVE_TEAM", "CAT_NATIVE_WEIGHT",
                "DiffCol", "DiffDir", "DiffInd", "GlossCol", "GlossDir", "GlossInd", "CAT_FAST_BASE_COLOR"):
            self.layer.outputs[name] = native(name, identifier=name, type="RGBA", node=self.layer)
        nodes.append(self.layer)
        class AOVs(list):
            def get(self, name): return next((aov for aov in self if aov.name == name), None)
        aovs = AOVs(NS(name="CAT_API_" + suffix, type="VALUE") for suffix in ("Z", "TEAM", "WEIGHT"))
        self.view = NS(name="fixture view", aovs=aovs, update=lambda:self.events.append("view.update"),
            update_render_passes=lambda:self.events.append("view.update_render_passes"))
        self.scene = NS(view_layers=[self.view], node_tree=NS(nodes=nodes, links=NS(new=link)),
            render=NS(resolution_x=32, resolution_y=32, resolution_percentage=100))
        self.layer.scene = self.scene
        def material(name, pointer):
            writers = [NS(type="OUTPUT_AOV", aov_name="CAT_API_" + suffix)
                for suffix in ("Z", "TEAM", "WEIGHT")]
            return NS(name=name, as_pointer=lambda:pointer, node_tree=NS(nodes=writers))
        self.materials = (material("source_A", 101), material("source_B", 102))
        self.source = NS(scene=self.scene, render_layer=self.layer, material_pair=self.materials,
            out=Path(folder), bpy=NS(context=NS(view_layer=self.view,
                temp_override=lambda **kw:nullcontext())))
        self.descriptions = {mat.name:dict(base_color_aov_supported=True, signature=dict(boundary=mat.name))
            for mat in self.materials}
    def install_observations(self, capture, bpy):
        self.events.append("existing.install_observations")
        if bpy is not self.source.bpy or capture.s is not self.scene:
            raise AssertionError("Installer did not receive exact fixture scene/API")
        if tuple(capture.materials.values()) != self.materials:
            raise AssertionError("Installer did not receive only the two existing source materials")
        output = self.scene.node_tree.nodes.new("CompositorNodeOutputFile")
        output.format.file_format, output.format.color_mode = "OPEN_EXR", "RGBA"
        output.format.color_depth, output.format.exr_codec = "32", "ZIP"
        output.file_slots.clear()
        for name, socket in zip(("diffuse_color", "diffuse_direct", "diffuse_indirect", "glossy_color",
                "glossy_direct", "glossy_indirect", "albedo", "coverage"),
                ("DiffCol", "DiffDir", "DiffInd", "GlossCol", "GlossDir", "GlossInd",
                 "CAT_FAST_BASE_COLOR", "CAT_NATIVE_WEIGHT")):
            target = output.file_slots.new(name)
            self.scene.node_tree.links.new(self.layer.outputs[socket], output.inputs[target.name])
        return output, self.descriptions


class Harness:
    def __init__(self, fault=None):
        self.fault = fault; self.live = set(); self.events = []; self.source = None
        self.failure_error = None; self.factory_marker = "original"
        self.bpy = NS(app=NS(background=True, version=(4, 4, 0), build_hash=b"05377985c527"))

    def snapshot(self, bpy):
        result = dict(live=sorted(self.live))
        if self.fault == "factory_change": result["factory_marker"] = self.factory_marker
        return result
    def inputs(self, source):
        result = dict(marker=source.marker, sequencer=sequencer_contract(source.scene), **source.borrow.witness())
        if self.fault == "first_read_materialization" and source.marker == "untouched":
            source.marker = "materialized"
        return result
    def layer(self, scene): return dict(name=scene.name)
    def rows(self):
        # Named native object/slot readback boundary: inactive slots retain
        # DATA until first activation; no Blender mutation is inferred here.
        return {obj.name:dict(object=1100 + index, mesh=1200 + index,
            slots=[["DATA", self.source.material_pair[index].as_pointer()]],
            visible_camera=False, hide_render=True) for index, obj in enumerate(self.spec.objects)}
    def activate_rows(self, scene, key):
        case = next(case for case in self.spec.cases if case.key == key)
        active = {binding.source.name:binding for binding in case.bindings}
        was_b = "B" in scene.visited
        for name, row in scene.binding_rows.items():
            binding = active.get(name)
            row["hide_render"] = binding is None
            row["visible_camera"] = binding is not None and binding.visible_camera
            if binding is not None:
                row["slots"] = [["OBJECT", mat.as_pointer() if mat else 0] for mat in binding.materials]
            if key == "B" and binding is not None and self.fault == "disjoint_hide": row["hide_render"] = True
            if key == "B" and binding is not None and self.fault == "disjoint_camera": row["visible_camera"] = False
            if key == "A" and scene.primed and was_b and binding is not None and self.fault == "disjoint_material_return":
                row["slots"][0][1] = 9999
        scene.case = key; scene.visited.add(key)
    def bindings(self, scene): return probe.primitive(scene.binding_rows)

    def make_source(self, *args, image_metadata=False):
        harness = self
        out = Path(args[3])
        class Source:
            marker = "untouched"
            scene = fixture_scene("source")
            mesh_objects = (NS(name="source_DATA"), NS(name="source_OBJECT")); material_pair = (NS(name="material_A"), NS(name="material_B")); coordinates = (object(),); lights = (object(),)
            hidden_material = NS(name="material_dormant")
            hidden_construction = dict(object="source_DATA", link="DATA", slot=0, hidden_material="material_dormant")
            result = {}
            def build(self):
                harness.events.append("source.build"); harness.live.add("source")
                self.scene.sequence_editor = Editor()
                path = out / "SYNTHETIC_TEXTURE.png"; path.write_bytes(probe.SYNTHETIC_PNG)
                if harness.fault != "early_png_unknown":
                    self.synthetic_texture = dict(file=probe.texture_file_state(path),
                        image=probe.primitive(self.borrow.source.synthetic_texture["image"]))
                    if image_metadata: probe.configure_source_image_metadata(self)
                if harness.fault in ("early_png_known", "early_png_unknown", "early_png_tamper", "early_png_delete"):
                    if harness.fault == "early_png_tamper": path.write_bytes(probe.SYNTHETIC_PNG[:-1] + b"!")
                    if harness.fault == "early_png_delete": path.unlink()
                    raise RuntimeError("controlled early source build failure")
                if harness.fault == "response_wrong_socket":
                    import aov_probe
                    boundary = harness.response_boundary = ResponseCompositorBoundary(out)
                    boundary.layer.outputs["DiffCol"].name = "Diffuse Color Display"
                    def installer(capture, bpy):
                        output, descriptions = boundary.install_observations(capture, bpy)
                        socket = boundary.layer.outputs["DiffCol"]
                        output.inputs["diffuse_color"].links[0].from_socket = BorrowID(socket.name,
                            socket.as_pointer() + 10000, identifier=socket.identifier, type=socket.type)
                        return output, descriptions
                    with patch.object(aov_probe, "install_observations", installer):
                        try: probe.install_response_passes(boundary.source)
                        except BaseException as error:
                            harness.failure_error = error
                            raise
            def close(self):
                harness.events.append("source.close")
                if "builder" in harness.live: raise RuntimeError("foreign builder owner")
                release = probe.release_source_image_metadata(self) if self.image_metadata_enabled else None
                harness.live.discard("source"); self.result = dict(cleanup=dict(complete=True))
                if release is not None: self.result["cleanup"]["synthetic_image_fake_user_release"] = release
        self.source = Source(); self.source.borrow = ImageBorrowBoundary()
        self.source.texture_image = self.source.borrow.image
        self.source.material_pair = self.source.borrow.source_materials
        self.source.bpy = self.source.borrow.source.bpy
        self.source.image_metadata_enabled = False
        self.source.owned = self.source.borrow.source.owned; self.source.before = self.source.borrow.source.before
        return self.source

    def api(self):
        harness = self
        class Builder:
            def __init__(self, bpy, np, spec):
                self.spec = spec; self.scene = fixture_scene("builder", case="A")
                harness.spec = spec
                self.scene.binding_rows = harness.rows(); self.scene.visited = set(); self.scene.primed = False
                self.materials = harness.source.borrow.builder.materials
                self.owner = harness.source.borrow.builder.owner
                harness.live.add("builder")
            def build(self):
                harness.events.append("builder.build")
                harness.source.borrow.activate()
                source_before = sequencer_contract(self.spec.scene)
                copied_before = sequencer_contract(fixture_scene("independent copied editor"))
                copied_before.update(present=True, pointer=Editor().as_pointer(), collection="strips", strip_count=0)
                if harness.fault == "alias": self.scene.collection = self.spec.scene.collection
                if harness.fault == "source": harness.source.marker = "changed"
                if harness.fault == "sequencer_source": self.spec.scene.sequence_editor = None
                if harness.fault == "sequencer_copy": self.scene.sequence_editor = Editor()
                if harness.fault == "sequencer_alias": copied_before["pointer"] = source_before["pointer"]
                original = harness.source.material_pair[0].name
                hidden = harness.source.hidden_material.name
                if harness.fault == "dormant": hidden = "unknown dormant material"
                self.activate("A")
                return dict(complete=True, canonicalization=[dict(object="frozen_DATA", slot=0, original_link="DATA",
                    original_hidden_object_material=hidden, original_data_material=original,
                    original_effective_material=original, canonical_effective_material=original)],
                    sequencer_canonicalization=dict(source_before=source_before, copied_before=copied_before,
                        copied_after=sequencer_contract(self.scene), source_after=sequencer_contract(self.spec.scene),
                        source_unchanged=sequencer_contract(self.spec.scene) == source_before))
            def activate(self, key):
                harness.events.append("builder.activate:" + key); harness.activate_rows(self.scene, key)
            def write(self, path):
                harness.events.append("builder.write")
                if harness.fault == "write": raise OSError("write failed")
                # Named native writer boundary: its successful output is
                # primed across the finite union, including hidden slots.
                for row in self.scene.binding_rows.values(): row["slots"][0][0] = "OBJECT"
                self.scene.primed = True
                path.write_bytes(b"controlled native writer boundary")
                result = dict(schema="cat-frozen-pose-input/1", scene_name=self.scene.name, active_case="A",
                    cases={case.key:[dict(object=binding.source.name, materials=[mat.name for mat in binding.materials],
                        visible_camera=binding.visible_camera) for binding in case.bindings] for case in harness.spec.cases},
                    case_fields=dict(A=dict(case="A"), B=dict(case="B")),
                    material_names=["material_A", "material_B"],
                    file=dict(bytes=path.stat().st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
                if harness.fault == "write_receipt": result["file"]["sha256"] = "0" * 64
                return result
            def close(self):
                harness.events.append("builder.close")
                if harness.fault == "builder_cleanup": raise RuntimeError("builder cleanup failed")
                harness.source.borrow.close()
                if harness.fault == "image_cleanup_users": harness.source.texture_image.users = 3
                if harness.fault == "postcleanup_source": harness.source.marker = "changed during builder cleanup"
                harness.live.discard("builder"); return dict(complete=True, remaining_owned_ids=0)
        class Loader:
            def __init__(self, bpy, np, path, expected):
                harness.events.append("loader.construct")
                if harness.live: raise AssertionError("Load did not start in clean factory")
                self.scene = fixture_scene("loader", case="A")
                self.scene.binding_rows = harness.rows(); self.scene.visited = set(); self.scene.primed = True
                for row in self.scene.binding_rows.values(): row["slots"][0][0] = "OBJECT"
                harness.activate_rows(self.scene, "A")
                self.expected = expected
            def load(self):
                harness.events.append("loader.load"); harness.live.add("loader")
                if harness.fault == "receipt_alias":
                    class FakeMaterial: pass
                    self.expected["material_names"][0] = FakeMaterial()
                if harness.fault == "load_witness": self.fail_with_witness()
                if harness.fault == "sequencer_loaded": self.scene.sequence_editor = Editor()
                return self.scene
            def activate(self, key): harness.activate_rows(self.scene, key)
            def fail_with_witness(self):
                error = RuntimeError("controlled exact native mismatch")
                error.diagnostic = dict(stage="frozen_native_roundtrip", case="A",
                    difference=dict(difference_count=1, records=[dict(path=["rows", 0, "value"],
                        before="expected", after="actual")]))
                error.witness = dict(expected=dict(rows=[dict(value="expected")]),
                                     actual=dict(rows=[dict(value="actual")]))
                harness.failure_error = error
                raise error
            def verify(self):
                harness.events.append("loader.verify:" + self.scene.case)
                if harness.fault == "verify": raise RuntimeError("reload fields differ")
                if harness.fault == "verify_witness": self.fail_with_witness()
                if harness.fault == "loader_B" and self.scene.case == "B": return dict(complete=False)
                return dict(complete=True)
            def close(self):
                harness.events.append("loader.close"); harness.live.discard("loader")
                if harness.fault == "texture_deleted": (harness.out/"SYNTHETIC_TEXTURE.png").unlink()
                if harness.failure_error is not None:
                    harness.failure_error.witness["expected"]["rows"][0]["value"] = "mutated during cleanup"
                    harness.failure_error.witness["actual"]["rows"].append(dict(value="late cleanup row"))
                    harness.failure_error.diagnostic["difference"]["records"][0]["after"] = "mutated during cleanup"
                if harness.fault == "factory_change": harness.factory_marker = "changed after loader"
                return dict(complete=True, remaining_owned_ids=0)
        return NS(FrozenBinding=FrozenBinding, FrozenCase=FrozenCase,
            FrozenPoseSpec=lambda scene, objects, cases, **kw: NS(scene=scene, objects=objects, cases=cases, **kw),
            FrozenPoseBuilder=Builder, FrozenPoseLoader=Loader, sequencer_contract=sequencer_contract,
            scene_fields=lambda bpy, np, scene:dict(case="wrong_B" if harness.fault == "builder_B"
                and scene.case == "B" else scene.case))

    def run(self, out, *, disjoint_cases=False, image_metadata=False):
        self.out=Path(out)
        def groups(source):
            self.events.append("groups:" + source.marker)
            return dict(marker=source.marker)
        with patch.object(probe, "custom_group_state", groups):
            return probe.run_fixture(self.bpy, np, None, out, lambda *args, **kwargs: None,
                api=self.api(), make_source=self.make_source, factory_snapshot=self.snapshot,
                input_snapshot=self.inputs, read_bindings=self.bindings, check_layer=self.layer,
                disjoint_cases=disjoint_cases, **({"image_metadata":True} if image_metadata else {}))


class Tests(unittest.TestCase):
    def test_optional_image_metadata_uses_raw_filepath_and_exact_fake_user_borrow_bookends(self):
        boundary = ImageBorrowBoundary(); source = boundary.source
        file_receipt = dict(file="SYNTHETIC_TEXTURE.png", bytes=len(probe.SYNTHETIC_PNG), sha256=probe.SYNTHETIC_PNG_SHA)
        source.synthetic_texture["file"] = file_receipt.copy()
        before = probe.primitive(source.synthetic_texture["image"])
        construction = probe.configure_source_image_metadata(source)
        expected = dict(before, filepath="//SYNTHETIC_TEXTURE.png", fake=True)
        self.assertEqual(construction, dict(complete=True, image=expected))
        self.assertEqual(source.synthetic_texture, dict(file=file_receipt, image=expected))
        self.assertEqual(boundary.image.path_writes, ["//SYNTHETIC_TEXTURE.png"])
        self.assertEqual(boundary.image.flag_writes, [True]); self.assertTrue(source.image_metadata_enabled)
        first = probe.image_borrow_state(source); boundary.activate()
        active = probe.image_borrow_state(source, boundary.builder); boundary.close()
        last = probe.image_borrow_state(source)
        self.assertEqual((first["image"]["users"], active["image"]["users"], last["image"]["users"]), (3, 5, 3))
        self.assertEqual(first, last)
        release = probe.release_source_image_metadata(source)
        self.assertEqual(release["before"], expected); self.assertEqual(release["after"], dict(expected, fake=False))
        self.assertEqual(release["after_users"], 2); self.assertEqual(boundary.image.flag_writes, [True, False])
        self.assertEqual(source.synthetic_texture["image"], expected)  # Original witness is retained.
        with tempfile.TemporaryDirectory() as folder:
            harness = Harness(); result = harness.run(folder, disjoint_cases=True, image_metadata=True)
        self.assertTrue(result["complete"], result); self.assertIs(result["image_metadata"], True)
        self.assertEqual([result[key]["image"]["users"] for key in ("source_image_borrow_before",
            "source_image_borrow_after_build", "source_image_borrow_after_cleanup")], [3, 5, 3])
        self.assertEqual(result["source_inputs_after_builder_cleanup"], result["source_inputs_before"])
        self.assertEqual(result["source_inputs_before"]["texture"]["filepath"], "//SYNTHETIC_TEXTURE.png")
        self.assertTrue(result["source_inputs_before"]["texture"]["fake"])
        self.assertEqual(result["source_cleanup"]["synthetic_image_fake_user_release"]["after_users"], 2)
        self.assertTrue(result["source_inputs_exact"] and result["final_factory_exact"])

    def test_image_fake_release_refuses_foreign_protected_changed_payload_and_readback_before_other_mutation(self):
        for fault in ("protected", "unowned", "missing_main", "uid", "foreign_reader", "builder_borrow",
                "metadata", "payload", "mode", "readback"):
            with self.subTest(fault=fault):
                boundary = ImageBorrowBoundary(); source = boundary.source
                probe.configure_source_image_metadata(source)
                if fault == "protected": source.before["images"][boundary.image.as_pointer()] = boundary.image
                if fault == "unowned": source.owned["images"].clear()
                if fault == "missing_main": source.bpy.data.images.clear()
                if fault == "uid":
                    other = BorrowImage(); other.session_uid += 1; source.bpy.data.images[:] = [other]
                if fault == "foreign_reader": boundary.incoming.add(BorrowID("foreign reader", 901))
                if fault == "builder_borrow": boundary.activate()
                if fault == "metadata": boundary.image.colorspace_settings.name = "Linear"
                if fault == "payload": boundary.image.packed_file.data = probe.SYNTHETIC_PNG[:-1] + b"!"
                if fault == "mode": source.image_metadata_enabled = False
                if fault == "readback": boundary.image.failed_release = True
                with self.assertRaises(RuntimeError): probe.release_source_image_metadata(source)
                self.assertEqual(boundary.image.flag_writes, [True, False] if fault == "readback" else [True])
                self.assertEqual(boundary.image.path_writes, ["//SYNTHETIC_TEXTURE.png"])
                if fault != "readback": self.assertTrue(boundary.image.use_fake_user)

    def test_actual_source_close_releases_only_qualified_fake_before_inherited_guard_then_records_receipt(self):
        for borrowed in (False, True):
            with self.subTest(borrowed=borrowed):
                boundary = ImageBorrowBoundary(); probe.configure_source_image_metadata(boundary.source)
                events = []
                class Base:
                    def __init__(self, *args): self.result = {}
                    def close(self):
                        events.append("inherited fakeFalse guard")
                        self.asserted = not self.texture_image.use_fake_user and self.texture_image.users == 2
                        if not self.asserted: raise RuntimeError("inherited fakeFalse-only guard failed")
                        self.result["cleanup"] = dict(complete=True)
                modules = {"eevee_api_probe": NS(EeveeAPIFixture=Base), "cycles_callback_probe": NS(Fixture=object),
                    "cycles_readback_probe": NS(ReadbackFixture=NS(pre_close_guard=lambda owner: None))}
                with patch.dict(sys.modules, modules): source = probe.source_owner(None, None, None, None, image_metadata=True)
                source.__dict__.update(boundary.source.__dict__)
                if borrowed:
                    boundary.activate()
                    with self.assertRaises(RuntimeError): source.close()
                    self.assertEqual(events, []); self.assertEqual(boundary.image.flag_writes, [True])
                else:
                    source.close()
                    self.assertEqual(events, ["inherited fakeFalse guard"])
                    self.assertTrue(source.result["cleanup"]["synthetic_image_fake_user_release"]["complete"])
                    self.assertEqual(boundary.image.flag_writes, [True, False])

    def test_default_cases_preserve_both_mesh_bindings_and_material_swap(self):
        harness = Harness()
        with tempfile.TemporaryDirectory() as folder:
            result = harness.run(folder)
            milestone = json.loads((Path(folder) / "API_MILESTONE.json").read_text())
        first, second = harness.source.mesh_objects; a, b = harness.source.material_pair
        self.assertEqual(harness.spec.objects, (first, second))
        self.assertEqual(harness.spec.cases, (FrozenCase("A", (FrozenBinding(first, (a,)), FrozenBinding(second, (b,)))),
            FrozenCase("B", (FrozenBinding(first, (b,)), FrozenBinding(second, (a,))))))
        self.assertFalse(result["disjoint_cases"])
        self.assertEqual(result["declared_case_membership"], dict(A=[first.name, second.name], B=[first.name, second.name]))
        self.assertEqual(milestone["declared_case_membership"], result["declared_case_membership"])
        self.assertIs(milestone["disjoint_cases"], False)
        self.assertTrue(result["complete"] and result["builder_B_fields_exact"])
        self.assertTrue(result["B_load_verification"]["complete"] and result["final_load_verification"]["complete"])
        self.assertEqual(result["source_inputs_after_builder_cleanup"], result["source_inputs_before"])
        self.assertTrue(result["source_inputs_exact"] and result["final_factory_exact"])
        self.assertLess(harness.events.index("builder.activate:B"), harness.events.index("builder.write"))

    def test_old_disjoint_fixture_refuses_before_writer_current_writes_before_B_and_proves_postwrite_masks(self):
        historical = subprocess.check_output(["git", "show",
            "e3a2d12a2be07519742fe07e5814e5274d4a233d:runtime/cataphract-fast-export-20261102/frozen_pose_probe.py"],
            cwd=probe.ROOT, text=True)
        function = next(node for node in ast.parse(historical).body if isinstance(node, ast.FunctionDef)
            and node.name == "run_fixture")
        scope = dict(probe.__dict__)
        exec(compile(ast.Module(body=[function], type_ignores=[]), "failede3a2_fixture", "exec"), scope)
        scope["custom_group_state"] = lambda source: probe.custom_group_state(source)
        current = probe.run_fixture
        for old in (True, False):
            with self.subTest(old=old), tempfile.TemporaryDirectory() as folder:
                harness = Harness()
                with patch.object(probe, "run_fixture", scope["run_fixture"] if old else current):
                    result = harness.run(folder, disjoint_cases=True)
                self.assertEqual(harness.live, set()); self.assertTrue(result["final_factory_exact"])
                if old:
                    self.assertFalse(result["complete"])
                    self.assertEqual(result["errors"], ["RuntimeError('Builder actual A/B/A binding transition failed')"])
                    self.assertNotIn("builder.write", harness.events)
                    self.assertFalse((Path(folder) / "FROZEN_API.blend").exists())
                else:
                    self.assertTrue(result["complete"], result)
                    self.assertLess(harness.events.index("builder.write"), harness.events.index("builder.activate:B"))
                    first = result["builder_first_A_bindings"]
                    post_a, post_b = result["builder_postwrite_A_bindings"], result["builder_postwrite_B_bindings"]
                    self.assertEqual(first["source_OBJECT"]["slots"][0][0], "DATA")
                    self.assertEqual(post_a["source_OBJECT"]["slots"][0][0], "OBJECT")
                    self.assertTrue(first["source_OBJECT"]["hide_render"] and post_a["source_OBJECT"]["hide_render"])
                    self.assertEqual(result["disjoint_visibility"], dict(complete=True,
                        visible_objects=dict(A=["source_DATA"], B=["source_OBJECT"])))
                    self.assertEqual(set(post_a), {"source_DATA", "source_OBJECT"})
                    self.assertFalse(post_a["source_DATA"]["hide_render"])
                    self.assertTrue(post_a["source_DATA"]["visible_camera"])
                    self.assertFalse(post_b["source_OBJECT"]["hide_render"])
                    self.assertTrue(post_b["source_OBJECT"]["visible_camera"])
                    self.assertTrue(result["builder_B_fields_exact"] and result["B_load_verification"]["complete"]
                        and result["final_load_verification"]["complete"])
                    self.assertEqual(result["source_inputs_after_builder_cleanup"], result["source_inputs_before"])

    def test_disjoint_cases_preserve_union_source_borrow_guards_B_checks_and_full_cleanup(self):
        for fault in (None, "source", "builder_B", "loader_B", "postcleanup_source",
                "disjoint_hide", "disjoint_camera", "disjoint_material_return"):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as folder:
                harness = Harness(fault); result = harness.run(folder, disjoint_cases=True)
                milestone = json.loads((Path(folder) / "API_MILESTONE.json").read_text())
            first, second = harness.source.mesh_objects; a, b = harness.source.material_pair
            self.assertEqual(harness.spec.objects, (first, second))
            self.assertEqual(harness.spec.cases, (FrozenCase("A", (FrozenBinding(first, (a,)),)),
                FrozenCase("B", (FrozenBinding(second, (b,)),))))
            self.assertIs(result["disjoint_cases"], True)
            self.assertEqual(result["declared_case_membership"], dict(A=[first.name], B=[second.name]))
            self.assertIs(milestone["disjoint_cases"], True)
            self.assertEqual(milestone["declared_case_membership"], result["declared_case_membership"])
            self.assertEqual(result["source_image_borrow_before"]["image"]["users"], 2)
            self.assertEqual(result["source_image_borrow_after_build"]["image"]["users"], 4)
            self.assertEqual(harness.live, set()); self.assertTrue(result["final_factory_exact"])
            self.assertFalse(result["quality_equivalence_verified"] or result["promoted"])
            if fault is None:
                self.assertTrue(result["complete"], result)
                self.assertTrue(result["builder_B_fields_exact"] and result["B_load_verification"]["complete"]
                    and result["final_load_verification"]["complete"])
                self.assertEqual(result["source_inputs_after_builder_cleanup"], result["source_inputs_before"])
                self.assertEqual(result["source_image_borrow_after_cleanup"], result["source_image_borrow_before"])
                self.assertTrue(result["source_inputs_exact"])
                self.assertTrue(result["dormant_object_material_witness"]["copied_observation"])
            else:
                self.assertFalse(result["complete"]); self.assertTrue(result["errors"])
                if fault in ("source", "builder_B", "postcleanup_source",
                        "disjoint_hide", "disjoint_camera", "disjoint_material_return"):
                    self.assertNotIn("loader.construct", harness.events)
                if fault in ("disjoint_hide", "disjoint_camera"):
                    self.assertIn("Disjoint native visibility/camera bindings differ", result["errors"][0])
                if fault == "disjoint_material_return":
                    self.assertIn("Builder postwrite disjoint A/B/A binding transition failed", result["errors"][0])

    def test_native_pointer_link_identity_old_wrapper_guard_red_current_green_and_wrong_pointer_diagnostic(self):
        import aov_probe
        historical = subprocess.check_output(["git", "show",
            "8d213fea697b2dcbf19a615b0630a7cb27ec948b:runtime/cataphract-fast-export-20261102/frozen_pose_probe.py"],
            cwd=probe.ROOT, text=True)
        function = next(node for node in ast.parse(historical).body if isinstance(node, ast.FunctionDef)
            and node.name == "install_response_passes")
        scope = dict(probe.__dict__)
        exec(compile(ast.Module(body=[function], type_ignores=[]), "failed8d213fea", "exec"), scope)
        for old in (True, False):
            with self.subTest(old=old), tempfile.TemporaryDirectory() as folder:
                boundary = ResponseCompositorBoundary(folder); boundary.wrapper_views = True
                if not old: boundary.layer.outputs["DiffCol"].name = "Diffuse Color Display"
                with patch.object(aov_probe, "install_observations", boundary.install_observations):
                    if old:
                        with self.assertRaisesRegex(RuntimeError, "Tiny13-output link order differs"):
                            scope["install_response_passes"](boundary.source)
                    else:
                        receipt = probe.install_response_passes(boundary.source)
                        self.assertTrue(receipt["complete"]); self.assertEqual(receipt["output_count"], 13)
                link = boundary.outputs[0].inputs[0].links[0]
                self.assertIsNot(link.from_node, boundary.layer)
                self.assertIs(type(link.from_node), type(boundary.layer))
                self.assertEqual(link.from_node.as_pointer(), boundary.layer.as_pointer())
                self.assertIsNot(link.from_socket, boundary.layer.outputs["Image"])
                self.assertEqual(link.from_socket.as_pointer(), boundary.layer.outputs["Image"].as_pointer())
        harness = Harness("response_wrong_socket")
        with tempfile.TemporaryDirectory() as folder:
            result = harness.run(folder)
            self.assertFalse((Path(folder) / "FROZEN_API.blend").exists())
            self.assertEqual((Path(folder) / "SYNTHETIC_TEXTURE.png").read_bytes(), probe.SYNTHETIC_PNG)
        self.assertFalse(result["complete"])
        self.assertEqual(result["errors"], ["RuntimeError('Tiny13-output link order differs')"])
        self.assertEqual(result["cleanup_errors"], [])
        diagnostic = result["failure_diagnostic"]
        self.assertEqual(diagnostic["stage"], "tiny_response_link_guard")
        expected = next(row for row in diagnostic["expected"] if row["lookup"] == "DiffCol")
        actual = next(row for row in diagnostic["inputs"] if row["socket"]["name"] == "diffuse_color")
        socket = harness.response_boundary.layer.outputs["DiffCol"]
        self.assertEqual(expected["socket"]["pointer"], socket.as_pointer())
        self.assertEqual((expected["socket"]["name"], expected["socket"]["identifier"]),
            ("Diffuse Color Display", "DiffCol"))
        self.assertEqual(actual["link_count"], 1)
        self.assertEqual(actual["links"][0]["from_socket"]["name"], expected["socket"]["name"])
        self.assertEqual(actual["links"][0]["from_socket"]["identifier"], expected["socket"]["identifier"])
        self.assertNotEqual(actual["links"][0]["from_socket"]["pointer"], expected["socket"]["pointer"])
        self.assertEqual(actual["links"][0]["from_node"]["pointer"], harness.response_boundary.layer.as_pointer())
        self.assertEqual([row["path"] for row in diagnostic["file_slots"]],
            ["diffuse_color", "diffuse_direct", "diffuse_indirect", "glossy_color", "glossy_direct",
                "glossy_indirect", "albedo", "coverage"])
        self.assertIn(expected["socket"], diagnostic["layer_outputs"])
        self.assertLessEqual(len(json.dumps(diagnostic).encode()), 64 * 1024)
        exact = json.dumps(diagnostic, sort_keys=True)
        socket.name = "mutated after observation"
        harness.failure_error.diagnostic["expected"][0]["lookup"] = "late cleanup mutation"
        self.assertEqual(json.dumps(diagnostic, sort_keys=True), exact)
        self.assertIn("Tiny13-output link order differs", result["failure_traceback"]["text"])
        self.assertEqual(harness.events, ["source.build", "source.close"])
        self.assertEqual(harness.live, set()); self.assertTrue(result["source_cleanup"]["complete"])
        self.assertTrue(result["final_factory_exact"])
        self.assertEqual(result["synthetic_texture_creation_baseline"], result["synthetic_texture_file_after"])
        self.assertFalse(result["quality_equivalence_verified"] or result["promoted"])

    def test_response_diagnostic_bounds_refuse_and_observation_failure_preserves_primary_link_error(self):
        import aov_probe
        for fault in ("inputs", "slots", "outputs", "bytes"):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as folder:
                boundary = ResponseCompositorBoundary(folder)
                with patch.object(aov_probe, "install_observations", boundary.install_observations):
                    probe.install_response_passes(boundary.source)
                output = boundary.outputs[-1]
                if fault == "inputs":
                    for index in range(33): output.file_slots.new("extra" + str(index))
                if fault == "slots": output.file_slots.extend([NS(path="extra", use_node_format=True)] * 33)
                if fault == "outputs":
                    for index in range(65): boundary.layer.outputs["extra" + str(index)] = NS(name="extra")
                if fault == "bytes": boundary.layer.outputs["DiffCol"].name = "x" * (64 * 1024)
                with self.assertRaisesRegex(RuntimeError, "bound|64KiB"):
                    probe.response_link_diagnostic(output, boundary.layer, ("DiffCol",))
        with tempfile.TemporaryDirectory() as folder:
            boundary = ResponseCompositorBoundary(folder)
            boundary.layer.outputs["DiffCol"].name = "x" * (64 * 1024)
            def wrong_pointer(capture, bpy):
                output, descriptions = boundary.install_observations(capture, bpy)
                output.inputs["diffuse_color"].links[0].from_socket = boundary.layer.outputs["GlossCol"]
                return output, descriptions
            with patch.object(aov_probe, "install_observations", wrong_pointer), \
                    self.assertRaises(RuntimeError) as caught:
                probe.install_response_passes(boundary.source)
            self.assertIs(type(caught.exception), RuntimeError)
            self.assertEqual(caught.exception.args, ("Tiny13-output link order differs",))
            self.assertEqual(caught.exception.diagnostic["stage"], "tiny_response_link_guard")
            self.assertIn("64KiB", caught.exception.diagnostic["diagnostic_error"])
            self.assertLessEqual(len(json.dumps(caught.exception.diagnostic).encode()), 64 * 1024)

    def test_early_source_failure_uses_known_png_creation_baseline_or_explicit_unknown_and_rejects_tamper(self):
        for fault in ("early_png_known", "early_png_unknown", "early_png_tamper", "early_png_delete"):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as folder:
                harness = Harness(fault); result = harness.run(folder)
                path = Path(folder) / "SYNTHETIC_TEXTURE.png"
                raw = path.read_bytes() if path.exists() else None
                self.assertFalse((Path(folder) / "FROZEN_API.blend").exists())
            self.assertFalse(result["complete"])
            self.assertEqual(result["errors"], ["RuntimeError('controlled early source build failure')"])
            self.assertNotIn("synthetic_texture_file_before", result)
            self.assertTrue(result["source_cleanup"]["complete"] and result["final_factory_exact"])
            self.assertEqual(harness.events, ["source.build", "source.close"])
            if fault == "early_png_delete":
                self.assertIsNone(raw)
                self.assertEqual(result["cleanup_errors"], ["synthetic PNG: RuntimeError('Bounded synthetic PNG required')"])
                self.assertNotIn("synthetic_texture_bookend", result)
                self.assertNotIn("source_inputs_before", result)
            elif fault == "early_png_tamper":
                self.assertNotEqual(raw, probe.SYNTHETIC_PNG)
                self.assertEqual(result["cleanup_errors"],
                    ["synthetic PNG: RuntimeError('Synthetic PNG source bytes changed')"])
                self.assertNotIn("synthetic_texture_bookend", result)
            else:
                self.assertEqual(raw, probe.SYNTHETIC_PNG); self.assertEqual(result["cleanup_errors"], [])
                self.assertEqual(result["synthetic_texture_bookend"], dict(
                    baseline_observed=fault == "early_png_known",
                    unchanged_from_baseline=True if fault == "early_png_known" else None,
                    declared_bytes_exact=True))
                if fault == "early_png_known":
                    self.assertEqual(result["synthetic_texture_creation_baseline"], result["synthetic_texture_file_after"])
                else: self.assertNotIn("synthetic_texture_creation_baseline", result)

    def test_optional_response_uses_existing_installer_exact_thirteen_slot_links_formats_and_crop(self):
        import aov_probe
        with tempfile.TemporaryDirectory() as folder:
            boundary = ResponseCompositorBoundary(folder)
            material_trees = tuple(mat.node_tree for mat in boundary.materials)
            writer_lists = tuple(tuple(mat.node_tree.nodes) for mat in boundary.materials)
            with patch.object(aov_probe, "install_observations", boundary.install_observations):
                receipt = probe.install_response_passes(boundary.source)
            self.assertEqual(boundary.events.count("existing.install_observations"), 1)
            self.assertEqual([node.type for node in boundary.scene.node_tree.nodes],
                ["R_LAYERS", "OUTPUT_FILE", "OUTPUT_FILE", "OUTPUT_FILE"])
            self.assertIs(boundary.scene.node_tree.nodes[0], boundary.layer)
            expected_sockets = [["Image"], ["Depth", "CAT_NATIVE_Z", "CAT_NATIVE_TEAM", "CAT_NATIVE_WEIGHT"],
                ["DiffCol", "DiffDir", "DiffInd", "GlossCol", "GlossDir", "GlossInd",
                    "CAT_FAST_BASE_COLOR", "CAT_NATIVE_WEIGHT"]]
            expected_slots = [["rgba"], ["z", "zaid", "team", "weight"],
                ["diffuse_color", "diffuse_direct", "diffuse_indirect", "glossy_color", "glossy_direct",
                    "glossy_indirect", "albedo", "coverage"]]
            self.assertEqual([row["sockets"] for row in receipt["outputs"]], expected_sockets)
            self.assertEqual([row["color_mode"] for row in receipt["outputs"]], ["RGBA", "BW", "RGBA"])
            for node, slots, sockets in zip(boundary.outputs, expected_slots, expected_sockets):
                self.assertEqual((node.format.file_format, node.format.color_depth, node.format.exr_codec),
                    ("OPEN_EXR", "32", "ZIP"))
                self.assertFalse(node.mute)
                self.assertEqual([slot.path for slot in node.file_slots], slots)
                self.assertTrue(all(slot.use_node_format for slot in node.file_slots))
                self.assertEqual([socket.links[0].from_socket.name for socket in node.inputs], sockets)
                self.assertTrue(all(socket.links[0].from_node is boundary.layer for socket in node.inputs))
            self.assertEqual(receipt["output_count"], 13); self.assertTrue(receipt["complete"])
            self.assertEqual(receipt["installer"], "aov_probe.install_observations")
            self.assertEqual(receipt["materials"], boundary.descriptions)
            self.assertEqual(receipt["crop"], dict(width=32, height=32, canvas=[32, 32], origin=[0, 0],
                actual_native_border=dict(use_border=True, use_crop_to_border=True,
                    border_min_x=0., border_max_x=1., border_min_y=0., border_max_y=1.)))
            self.assertEqual([aov.name for aov in boundary.view.aovs],
                ["CAT_NATIVE_Z", "CAT_NATIVE_TEAM", "CAT_NATIVE_WEIGHT"])
            self.assertEqual(tuple(mat.node_tree for mat in boundary.materials), material_trees)
            self.assertEqual(tuple(tuple(mat.node_tree.nodes) for mat in boundary.materials), writer_lists)
            for mat in boundary.materials:
                self.assertEqual([node.aov_name for node in mat.node_tree.nodes],
                    ["CAT_NATIVE_Z", "CAT_NATIVE_TEAM", "CAT_NATIVE_WEIGHT"])
            boundary.descriptions["source_A"]["signature"]["boundary"] = "later mutation"
            self.assertEqual(receipt["materials"]["source_A"]["signature"]["boundary"], "source_A")

    def test_optional_response_refuses_unknown_layer_alias_writer_socket_link_order_or_film(self):
        import aov_probe
        for fault in ("foreign_layer", "existing_output", "missing_alias", "new_alias", "wrong_writer",
                "missing_socket", "wrong_observation_order", "metadata_false", "foreign_description",
                "observation_format", "observation_mode", "observation_depth", "observation_codec",
                "observation_mute", "wrong_node_pointer", "wrong_socket_pointer", "zero_links", "two_links",
                "film", "percentage"):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as folder:
                boundary = ResponseCompositorBoundary(folder)
                if fault == "foreign_layer": boundary.layer.scene = object()
                if fault == "existing_output": boundary.scene.node_tree.nodes.new("CompositorNodeOutputFile")
                if fault == "missing_alias": boundary.view.aovs.pop()
                if fault == "new_alias": boundary.view.aovs.append(NS(name="CAT_NATIVE_Z", type="VALUE"))
                if fault == "wrong_writer": boundary.materials[0].node_tree.nodes[0].aov_name = "unknown"
                if fault == "missing_socket": boundary.layer.outputs.pop("CAT_NATIVE_TEAM")
                if fault == "film": boundary.scene.render.resolution_x = 64
                if fault == "percentage": boundary.scene.render.resolution_percentage = 50
                def installer(capture, bpy):
                    output, materials = boundary.install_observations(capture, bpy)
                    if fault == "wrong_observation_order":
                        output.inputs["diffuse_color"].links[0].from_socket = boundary.layer.outputs["GlossCol"]
                    if fault == "wrong_node_pointer":
                        output.inputs["diffuse_color"].links[0].from_node = BorrowID(boundary.layer.name,
                            boundary.layer.as_pointer() + 10000, type=boundary.layer.type,
                            bl_idname=boundary.layer.bl_idname)
                    if fault == "wrong_socket_pointer":
                        socket = boundary.layer.outputs["DiffCol"]
                        output.inputs["diffuse_color"].links[0].from_socket = BorrowID(socket.name,
                            socket.as_pointer() + 10000, identifier=socket.identifier, type=socket.type)
                    if fault == "zero_links": output.inputs["diffuse_color"].links.clear()
                    if fault == "two_links":
                        output.inputs["diffuse_color"].links.append(output.inputs["diffuse_color"].links[0])
                    if fault == "metadata_false": materials["source_A"]["base_color_aov_supported"] = False
                    if fault == "foreign_description": materials["foreign"] = materials.pop("source_A")
                    if fault == "observation_format": output.format.file_format = "PNG"
                    if fault == "observation_mode": output.format.color_mode = "BW"
                    if fault == "observation_depth": output.format.color_depth = "16"
                    if fault == "observation_codec": output.format.exr_codec = "NONE"
                    if fault == "observation_mute": output.mute = True
                    return output, materials
                with patch.object(aov_probe, "install_observations", installer), self.assertRaises(RuntimeError):
                    probe.install_response_passes(boundary.source)
                if fault in ("film", "percentage"):
                    self.assertEqual(boundary.outputs, []); self.assertEqual(boundary.events, [])
                    self.assertEqual([aov.name for aov in boundary.view.aovs],
                        ["CAT_API_Z", "CAT_API_TEAM", "CAT_API_WEIGHT"])

    def test_response_flag_defaults_false_and_only_opt_in_installs_before_first_source_witness(self):
        self.assertIs(inspect.signature(probe.source_owner).parameters["response_passes"].default, False)
        self.assertIs(inspect.signature(probe.source_owner).parameters["image_metadata"].default, False)
        self.assertIs(inspect.signature(probe.run_fixture).parameters["response_passes"].default, False)
        self.assertIs(inspect.signature(probe.run_fixture).parameters["disjoint_cases"].default, False)
        self.assertIs(inspect.signature(probe.run_fixture).parameters["image_metadata"].default, False)
        tree = ast.parse(Path(probe.__file__).read_text())
        factory = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "source_owner")
        build = next(node for node in ast.walk(factory) if isinstance(node, ast.FunctionDef) and node.name == "build")
        branch = next(node for node in build.body if isinstance(node, ast.If)
            and any(isinstance(call, ast.Call) and ast.unparse(call.func) == "install_response_passes"
                for call in ast.walk(node)))
        for enabled in (False, True):
            calls = []; source = NS()
            def install(owner): calls.append(owner); return dict(complete=True, output_count=13)
            exec(compile(ast.Module(body=[branch], type_ignores=[]), probe.__file__, "exec"),
                dict(response_passes=enabled, self=source, install_response_passes=install))
            self.assertEqual(calls, [source] if enabled else [])
            self.assertEqual(hasattr(source, "response_contract"), enabled)
        run = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "run_fixture")
        source_build = next(node for node in ast.walk(run) if isinstance(node, ast.Call)
            and ast.unparse(node.func) == "source.build")
        snapshot = min(node.lineno for node in ast.walk(run) if isinstance(node, ast.Call)
            and ast.unparse(node.func) == "input_snapshot")
        self.assertLess(source_build.lineno, snapshot)
        main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main")
        end = next(index for index, node in enumerate(main.body) if isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id == "args" for target in node.targets))
        for flags in ([], ["--response-passes"], ["--disjoint-cases"], ["--image-metadata"],
                ["--response-passes", "--disjoint-cases", "--image-metadata"]):
            argv = ["probe", "--", "--source-ref", "a" * 40, "--out", "owned-out", "--start-token", "START", *flags]
            scope = dict(argparse=argparse, Path=Path, sys=sys)
            with patch.object(sys, "argv", argv):
                exec(compile(ast.Module(body=main.body[:end + 1], type_ignores=[]), probe.__file__, "exec"), scope)
            self.assertIs(scope["args"].response_passes, "--response-passes" in flags)
            self.assertIs(scope["args"].disjoint_cases, "--disjoint-cases" in flags)
            self.assertIs(scope["args"].image_metadata, "--image-metadata" in flags)

    def test_exact_live_image_borrow_retains_raw_users_old_full_guard_red_current_green(self):
        boundary = ImageBorrowBoundary()
        before = boundary.witness(); before_borrow = probe.image_borrow_state(boundary.source)
        boundary.activate()
        current = boundary.witness(); current_borrow = probe.image_borrow_state(boundary.source, boundary.builder)
        originals = json.dumps([before, current, before_borrow, current_borrow], sort_keys=True)
        historical = subprocess.check_output(["git", "show",
            "58bec7c018590e03ef2bb6f53db0f2b64b9f8eca:runtime/cataphract-fast-export-20261102/frozen_pose_probe.py"],
            cwd=probe.ROOT, text=True)
        tree = ast.parse(historical)
        guard = next(node for node in ast.walk(tree) if isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Call) and any(isinstance(arg, ast.Constant)
                and arg.value == "Frozen build changed source IDs/fields/users" for arg in node.value.args))
        with self.assertRaisesRegex(RuntimeError, "Frozen build changed source IDs/fields/users"):
            exec(compile(ast.Module(body=[guard], type_ignores=[]), "failed58bec_guard", "exec"),
                dict(need=probe.need, result=dict(source_inputs_after_build=current), original=before))
        receipt = probe.require_active_source(before, current, before_borrow, current_borrow)
        self.assertEqual(receipt, dict(complete=True, raw_user_delta_retained=True, source_users=2,
            active_users=4, exact_owned_texture_references=2, all_other_source_fields_exact=True))
        self.assertEqual(before["fields"]["images"][0]["users"], 2)
        self.assertEqual(current["fields"]["images"][0]["users"], 4)
        self.assertEqual(len(current_borrow["source_refs"]), 2)
        self.assertEqual(len(current_borrow["copy_refs"]), 2)
        self.assertEqual({row["pointer"] for row in current_borrow["incoming"]}, {201, 301, 401, 501})
        self.assertEqual(current_borrow["source_refs"], before_borrow["source_refs"])
        self.assertEqual(boundary.calls, [{boundary.image}, {boundary.image}])
        self.assertEqual(json.dumps([before, current, before_borrow, current_borrow], sort_keys=True), originals)
        boundary.image.users = 99; boundary.copied_materials[0].name = "later mutation"
        self.assertEqual(current_borrow["image"]["users"], 4)
        self.assertNotIn("later mutation", json.dumps(current_borrow))

    def test_image_borrow_rejects_wrong_references_counts_flags_and_foreign_readers(self):
        faults = ("wrong_image", "wrong_type", "wrong_tree_owner", "duplicate_copied_material",
            "aliased_tree", "aliased_node", "unowned_copy", "wrong_key", "foreign_reader_same_users",
            "foreign_reader_same_delta", "wrong_users", "fake", "extra", "library", "incoming_bound")
        for fault in faults:
            with self.subTest(fault=fault):
                boundary = ImageBorrowBoundary(); boundary.activate()
                source, builder = boundary.source, boundary.builder
                first_copy = boundary.copied_materials[0]
                node = first_copy.node_tree.nodes[0]
                foreign = BorrowID("foreign material reader", 901)
                if fault == "wrong_image": node.image = object()
                if fault == "wrong_type": node.type = "GROUP"
                if fault == "wrong_tree_owner": node.id_data = source.material_pair[0].node_tree
                if fault == "duplicate_copied_material":
                    builder.materials[source.material_pair[1].as_pointer()] = first_copy
                    boundary.incoming.discard(boundary.copied_materials[1])
                if fault == "aliased_tree": first_copy.node_tree.pointer = source.material_pair[0].node_tree.as_pointer()
                if fault == "aliased_node": node.pointer = source.material_pair[0].node_tree.nodes[0].as_pointer()
                if fault == "unowned_copy": builder.owner.owned["materials"].pop(first_copy.as_pointer())
                if fault == "wrong_key": builder.materials[999] = builder.materials.pop(201)
                if fault in ("foreign_reader_same_users", "foreign_reader_same_delta"):
                    boundary.incoming.discard(boundary.copied_materials[1]); boundary.incoming.add(foreign)
                    if fault == "foreign_reader_same_delta":
                        builder.materials[301] = foreign
                        foreign.node_tree = boundary.copied_materials[1].node_tree
                if fault == "wrong_users": boundary.image.users = 3
                if fault == "fake": boundary.image.use_fake_user = True
                if fault == "extra": boundary.image.use_extra_user = True
                if fault == "library": boundary.image.library = BorrowID("foreign library", 902)
                if fault == "incoming_bound":
                    boundary.incoming.update(BorrowID("outsider" + str(i), 2000 + i) for i in range(17))
                with self.assertRaises(RuntimeError): probe.image_borrow_state(source, builder)
                self.assertEqual(boundary.image.users, 3 if fault == "wrong_users" else 5 if fault == "fake" else 4)

    def test_active_source_comparison_refuses_other_payload_and_identity_changes_without_mutation(self):
        for fault in ("payload", "other_image", "unknown_field", "source_node", "image_uid", "owner_uid", "users"):
            with self.subTest(fault=fault):
                boundary = ImageBorrowBoundary()
                before = boundary.witness(); before_borrow = probe.image_borrow_state(boundary.source)
                boundary.activate()
                current = boundary.witness(); active = probe.image_borrow_state(boundary.source, boundary.builder)
                if fault == "payload": current["texture"]["sha256"] = "0" * 64
                if fault == "other_image": current["fields"]["images"].append(dict(pointer=999, users=2))
                if fault == "unknown_field": current["unexpected"] = None
                if fault == "source_node": active["source_refs"][0]["node"] += 1
                if fault == "image_uid": active["image"]["session_uid"] += 1
                if fault == "owner_uid": active["incoming"][0]["session_uid"] += 1
                if fault == "users": active["image"]["users"] += 1
                exact = json.dumps([before, current, before_borrow, active], sort_keys=True)
                with self.assertRaises(RuntimeError): probe.require_active_source(before, current, before_borrow, active)
                self.assertEqual(json.dumps([before, current, before_borrow, active], sort_keys=True), exact)

    def test_active_source_raw_bookends_return_to_strict_original_after_builder_close(self):
        for fault in (None, "image_cleanup_users", "postcleanup_source"):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as folder:
                harness = Harness(fault); result = harness.run(folder)
            self.assertEqual(result["source_inputs_before"]["fields"]["images"][0]["users"], 2)
            for suffix in ("build", "write"):
                self.assertEqual(result["source_inputs_after_" + suffix]["fields"]["images"][0]["users"], 4)
                self.assertTrue(result["source_active_" + suffix]["complete"])
                self.assertEqual(result["source_image_borrow_after_" + suffix]["image"]["users"], 4)
            self.assertEqual(result["source_observation"]["build_difference"]["difference_count"], 1)
            self.assertTrue(result["final_factory_exact"])
            self.assertEqual(harness.live, set())
            if fault is None:
                self.assertTrue(result["complete"], result)
                self.assertEqual(result["source_inputs_after_builder_cleanup"], result["source_inputs_before"])
                self.assertEqual(result["source_image_borrow_after_cleanup"], result["source_image_borrow_before"])
            elif fault == "image_cleanup_users":
                self.assertFalse(result["complete"])
                self.assertTrue(any("exact declared borrowers" in error for error in result["errors"]))
                self.assertEqual(result["source_inputs_after_builder_cleanup"]["fields"]["images"][0]["users"], 3)
                self.assertNotIn("loader.construct", harness.events)
            else:
                self.assertFalse(result["complete"])
                self.assertEqual(result["source_image_borrow_after_cleanup"], result["source_image_borrow_before"])
                self.assertIn("Builder cleanup changed source IDs/fields/users", result["errors"][0])
                self.assertEqual(result["source_inputs_after_builder_cleanup"]["marker"], "changed during builder cleanup")
                self.assertNotIn("loader.construct", harness.events)

    def test_fixed_texture_uses_owned_file_load_pack_without_decoded_image_access(self):
        class Image:
            source = "FILE"; type = "IMAGE"; library = None; use_fake_user = False
            def __init__(self, path, events): self.path=path; self.events=events; self.name="before pack"
            @property
            def pixels(self): raise AssertionError("Decoded pixels were acquired")
            @property
            def size(self): raise AssertionError("Decoded image dimensions were acquired")
            def pack(self): self.events.append("pack"); self.raw=self.path.read_bytes()
        for corrupt_packed in (False, True):
            with self.subTest(corrupt_packed=corrupt_packed), tempfile.TemporaryDirectory() as folder:
                events=[];owned=[];owner=NS(out=Path(folder))
                def load(path, *, check_existing):
                    events.append(("load", Path(path).name, check_existing))
                    return Image(Path(path), events)
                def own(kind, image): events.append(("own",kind)); owned.append(image); return image
                owner.bpy=NS(data=NS(images=NS(load=load))); owner.own=own
                def image_state(image, *, bpy):
                    self.assertIs(bpy,owner.bpy); events.append("packed metadata")
                    return dict(bytes=len(image.raw),sha256="0"*64 if corrupt_packed
                        else hashlib.sha256(image.raw).hexdigest())
                with patch("frozen_shader_fields.image_state",image_state):
                    if corrupt_packed:
                        with self.assertRaisesRegex(RuntimeError,"packed synthetic texture differs"):
                            probe.create_source_texture(owner)
                    else:
                        receipt=probe.create_source_texture(owner)
                        self.assertEqual(receipt["file"],probe.texture_file_state(owner.texture_path))
                        self.assertEqual(receipt["image"]["sha256"],probe.SYNTHETIC_PNG_SHA)
                        before=list(events)
                        with self.assertRaises(FileExistsError):probe.create_source_texture(owner)
                        self.assertEqual(events,before)
                self.assertEqual(owner.texture_path.read_bytes(),probe.SYNTHETIC_PNG)
                self.assertEqual(events,[("load","SYNTHETIC_TEXTURE.png",False),("own","images"),"pack","packed metadata"])
                self.assertEqual(owned,[owner.texture_image])
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"corrupt.png";raw=probe.SYNTHETIC_PNG[:-1]+b"!";path.write_bytes(raw)
            with self.assertRaisesRegex(RuntimeError,"source bytes changed"):probe.texture_file_state(path)
            self.assertEqual(path.read_bytes(),raw)

    def test_source_color_sentinels_create_distinct_typed_corner_layers_and_selectors(self):
        from frozen_shader_fields import color_attribute_bindings
        class Data:
            def foreach_set(self, field, values):
                if field!="color":raise AssertionError(field)
                self.values=np.array(values,copy=True).reshape(4,4)
        class Colors(list):
            active_color_index=-1;render_color_index=-1
            @property
            def active_color_name(self):return self[self.active_color_index].name if self.active_color_index>=0 else ""
            @property
            def default_color_name(self):return self[self.render_color_index].name if self.render_color_index>=0 else ""
            def new(self, *, name, type, domain):
                layer=NS(name=name,data_type=type,domain=domain,data=Data());self.append(layer);return layer
        mesh=NS(bl_rna=NS(identifier="Mesh"),as_pointer=lambda:4321,loops=range(4),color_attributes=Colors())
        probe.source_color_sentinels((mesh,),np)
        colors=mesh.color_attributes;before=color_attribute_bindings(mesh)
        self.assertEqual([(layer.data_type,layer.domain) for layer in colors],[("FLOAT_COLOR","CORNER")]*2)
        for layer,rgba in zip(colors,((.8,.12,.04,1.),(.04,.2,.8,1.))):
            expected=np.tile(np.asarray(rgba,np.float32),(4,1))
            self.assertEqual(layer.data.values.dtype,np.float32)
            self.assertEqual(layer.data.values.tobytes(),expected.tobytes())
        self.assertEqual((before["active_color_name"],before["default_color_name"]),
            ("CAT_Fixture_Active","CAT_Fixture_Default"))
        colors.render_color_index=1
        self.assertNotEqual(color_attribute_bindings(mesh),before)
        with self.assertRaisesRegex(RuntimeError,"begin without color layers"):probe.source_color_sentinels((mesh,),np)
        self.assertEqual(len(colors),2)

    def test_actual_builder_and_loader_B_field_checks_run_and_refuse_mismatch(self):
        for fault in (None,"builder_B","loader_B","texture_deleted"):
            with self.subTest(fault=fault),tempfile.TemporaryDirectory() as folder:
                harness=Harness(fault);result=harness.run(folder)
                if fault=="texture_deleted":self.assertFalse((Path(folder)/"SYNTHETIC_TEXTURE.png").exists())
                else:
                    self.assertEqual((Path(folder)/"SYNTHETIC_TEXTURE.png").read_bytes(),probe.SYNTHETIC_PNG)
                    self.assertEqual(result["synthetic_texture_file_before"],result["synthetic_texture_file_after"])
            self.assertEqual(harness.live,set())
            if fault is None:
                self.assertTrue(result["complete"],result)
                self.assertTrue(result["builder_B_fields_exact"])
                self.assertTrue(result["B_load_verification"]["complete"])
                self.assertIn("loader.verify:B",harness.events)
            elif fault=="texture_deleted":
                self.assertFalse(result["complete"])
                self.assertTrue(any("synthetic PNG" in error for error in result["cleanup_errors"]))
                self.assertIn("loader.verify:B",harness.events)
            else:
                self.assertFalse(result["complete"])
                self.assertIn("B fields",result["errors"][0])
                if fault=="builder_B":self.assertNotIn("loader.construct",harness.events)
                else:self.assertIn("loader.verify:B",harness.events)

    def test_source_constructs_only_an_empty_disabled_editor_after_existing_native_fixture_build(self):
        scene = fixture_scene("owned source")
        scene.render.use_sequencer = True
        events = []
        def create():
            events.append("create owned editor")
            scene.sequence_editor = Editor()
            return scene.sequence_editor
        scene.sequence_editor_create = create
        receipt = probe.create_source_sequencer(scene)
        self.assertEqual(events, ["create owned editor"])
        self.assertEqual(receipt, sequencer_contract(scene))
        self.assertEqual(receipt["pointer"], scene.sequence_editor.as_pointer())
        self.assertTrue(receipt["present"] and receipt["admissible"])
        self.assertEqual(receipt["strip_count"], 0)
        self.assertFalse(receipt["use_sequencer"])
        with self.assertRaisesRegex(RuntimeError, "begin absent"):
            probe.create_source_sequencer(scene)
        self.assertEqual(events, ["create owned editor"])
        scene.sequence_editor = None
        def create_nonempty():
            value = create(); value.strips.append("controlled nonempty strip"); return value
        scene.sequence_editor_create = create_nonempty
        with self.assertRaisesRegex(RuntimeError, "empty and disabled"):
            probe.create_source_sequencer(scene)
        self.assertEqual(scene.sequence_editor.strips, ["controlled nonempty strip"])
        tree = ast.parse(Path(probe.__file__).read_text())
        factory = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "source_owner")
        source = next(node for node in factory.body if isinstance(node, ast.ClassDef))
        build = next(node for node in source.body if isinstance(node, ast.FunctionDef) and node.name == "build")
        self.assertEqual(ast.unparse(build.body[0]), "Fixture.build(self)")
        self.assertEqual(ast.unparse(build.body[1]), "self.sequencer_construction = create_source_sequencer(self.scene)")

    def test_empty_source_editor_identity_survives_build_write_cleanup_and_loaded_scene_has_none(self):
        harness = Harness()
        with tempfile.TemporaryDirectory() as folder: result = harness.run(folder)
        self.assertTrue(result["complete"], result)
        before = result["source_sequencer_before"]
        self.assertTrue(before["present"] and before["admissible"])
        self.assertEqual(before["strip_count"], 0); self.assertFalse(before["use_sequencer"])
        witness = result["sequencer_canonicalization"]
        self.assertEqual(witness["source_before"], before)
        self.assertEqual(witness["source_after"], before)
        self.assertTrue(witness["source_unchanged"])
        self.assertNotEqual(witness["copied_before"]["pointer"], before["pointer"])
        self.assertTrue(witness["copied_before"]["present"])
        self.assertFalse(witness["copied_after"]["present"])
        self.assertEqual(result["source_sequencer_after_build"], before)
        for label in ("source_inputs_before", "source_inputs_after_build", "source_inputs_after_write",
                      "source_inputs_after_builder_cleanup"):
            self.assertEqual(result[label]["sequencer"], before)
        self.assertFalse(result["loaded_sequencer"]["present"])
        self.assertFalse(result["loaded_sequencer"]["use_sequencer"])
        self.assertEqual(result["phase_order"], ["source_built", "source_closed_before_load",
            "loaded_in_clean_factory", "loader_closed"])

    def test_changed_source_aliased_or_uncleared_copied_or_loaded_editor_is_not_accepted(self):
        for fault in ("sequencer_source", "sequencer_alias", "sequencer_copy", "sequencer_loaded"):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as folder:
                harness = Harness(fault); result = harness.run(folder)
            self.assertFalse(result["complete"])
            self.assertTrue(result["errors"])
            self.assertFalse(result["quality_equivalence_verified"] or result["promoted"])
            self.assertEqual(harness.live, set())
            if fault == "sequencer_loaded":
                self.assertTrue(result["loaded_sequencer"]["present"])
                self.assertIn("unexpectedly retains", result["errors"][0])
                self.assertIn("builder.write", harness.events)
            else:
                self.assertIn("editor copy/clear", result["errors"][0])
                self.assertNotIn("builder.write", harness.events)
                self.assertNotIn("loader.construct", harness.events)

    def test_source_difference_preserves_missing_null_paths_detachment_and_bounds(self):
        before = dict(light=dict(custom={}), world=dict(custom=dict(cycles=None)), rows=[1])
        after = dict(light=dict(custom=dict(cycles={})), world=dict(custom={}), rows=[1, None])
        result = probe.source_difference(before, after)
        self.assertEqual(result["difference_count"], 3)
        self.assertFalse(result["truncated"])
        rows = {tuple(row["path"]): row for row in result["records"]}
        added = rows[("light", "custom", "cycles")]
        self.assertEqual((added["before_exists"], added["after_exists"], added["before"], added["after"]),
                         (False, True, None, {}))
        removed_null = rows[("world", "custom", "cycles")]
        self.assertEqual((removed_null["before_exists"], removed_null["after_exists"],
                          removed_null["before"], removed_null["after"]), (True, False, None, None))
        self.assertEqual(rows[("rows", 1)]["after"], None)
        after["light"]["custom"]["cycles"]["late"] = "mutated"
        self.assertEqual(added["after"], {})
        many = probe.source_difference({}, {str(i): "x" * 3000 for i in range(200)})
        self.assertEqual(many["difference_count"], 200)
        self.assertTrue(many["truncated"])
        self.assertLess(len(many["records"]), 200)
        self.assertLessEqual(len(json.dumps(many).encode("utf-8")), 64 * 1024)
        self.assertEqual(many["records"][0]["after"]["sha256"],
                         hashlib.sha256(json.dumps("x" * 3000).encode("utf-8")).hexdigest())

    def test_custom_group_observer_uses_stored_properties_without_lazy_rna_getters(self):
        reads = []
        class StoredID:
            def __init__(self, name, pointer, groups):
                self.name, self.pointer, self.groups = name, pointer, groups
                self.session_uid, self.users = pointer + 100, 2
                self.use_fake_user, self.use_extra_user = False, True
            def as_pointer(self): return self.pointer
            def keys(self): reads.append((self.name, "keys")); return self.groups.keys()
            def __getitem__(self, key): reads.append((self.name, key)); return self.groups[key]
            @property
            def cycles(self): raise AssertionError("Observer accessed lazy cycles RNA")
            @property
            def cycles_visibility(self): raise AssertionError("Observer accessed lazy visibility RNA")
        light = StoredID("light", 1, {})
        world = StoredID("world", 2, dict(cycles={}, cycles_visibility=dict(camera=True)))
        incoming = StoredID("source owner", 3, {})
        calls = []
        def user_map(*, subset):
            calls.append(subset)
            return {light: {incoming}, world: set()}
        source = NS(lights=[NS(data=light)], scene=NS(world=world),
                    bpy=NS(data=NS(user_map=user_map)))
        result = probe.custom_group_state(source)
        self.assertEqual(calls, [{light, world}])
        self.assertNotIn(("light", "cycles"), reads)
        self.assertEqual(result["light.cycles"]["present"], False)
        self.assertEqual(result["world.cycles"]["value"], {})
        self.assertEqual(result["world.cycles_visibility"]["value"], dict(camera=True))
        self.assertEqual({key: result["light.cycles"][key]
                          for key in ("pointer", "session_uid", "users", "fake", "extra", "incoming")},
                         dict(pointer=1, session_uid=101, users=2, fake=False, extra=True,
                              incoming=[["StoredID", "source owner", 3]]))
        world.groups["cycles_visibility"]["camera"] = False
        self.assertEqual(result["world.cycles_visibility"]["value"], dict(camera=True))
        self.assertLessEqual(len(json.dumps(result).encode("utf-8")), 64 * 1024)

    def test_first_read_materialization_is_observed_but_original_source_guard_still_fails(self):
        harness = Harness("first_read_materialization")
        native_traceback = probe.bounded_traceback
        def trace():
            harness.events.append("failure.traceback")
            return native_traceback()
        with tempfile.TemporaryDirectory() as out, patch.object(probe, "bounded_traceback", trace):
            result = harness.run(out)
        self.assertFalse(result["complete"])
        self.assertTrue(any("Frozen build changed source" in error for error in result["errors"]))
        before = ImageBorrowBoundary().witness()
        active = ImageBorrowBoundary(); active.activate()
        self.assertEqual(result["source_inputs_before"], dict(marker="untouched", sequencer=result["source_sequencer_before"], **before))
        self.assertEqual(result["source_inputs_after_build"], dict(marker="materialized", sequencer=result["source_sequencer_before"], **active.witness()))
        observed = result["source_observation"]
        self.assertEqual(observed["groups"], dict(before_first=dict(marker="untouched"),
            after_first=dict(marker="materialized"), after_repeat=dict(marker="materialized"),
            after_build=dict(marker="materialized")))
        self.assertEqual(observed["repeat_difference"]["difference_count"], 1)
        self.assertEqual(observed["build_difference"]["difference_count"], 2)
        self.assertEqual(observed["repeat_witness_sha256"], hashlib.sha256(
            json.dumps(dict(marker="materialized", sequencer=result["source_sequencer_before"], **before),
                sort_keys=True, allow_nan=False).encode("utf-8")).hexdigest())
        self.assertNotIn("source_inputs_repeat", result)
        self.assertNotIn("builder.write", harness.events)
        self.assertNotIn("loader.construct", harness.events)
        self.assertLess(harness.events.index("failure.traceback"), harness.events.index("builder.close"))
        self.assertLess(harness.events.index("builder.close"), harness.events.index("source.close"))
        self.assertIn("Frozen build changed source", result["failure_traceback"]["text"])
        self.assertEqual(harness.source.marker, "materialized")  # No source restoration.
        self.assertEqual(harness.live, set())
        self.assertTrue(result["final_factory_exact"])

    def test_failure_traceback_is_bounded_without_losing_primary_failure_tail(self):
        try:
            raise RuntimeError("x" * 20000 + " exact primary tail")
        except RuntimeError:
            result = probe.bounded_traceback()
        self.assertTrue(result["truncated"])
        self.assertGreater(result["original_bytes"], 16 * 1024)
        self.assertLessEqual(len(result["text"].encode("utf-8")), 16 * 1024)
        self.assertIn("exact primary tail", result["text"])

    def test_actual_orchestration_closes_source_before_second_clean_loader_stage(self):
        harness = Harness()
        with tempfile.TemporaryDirectory() as out: result = harness.run(out)
        self.assertTrue(result["complete"], result)
        self.assertLess(harness.events.index("builder.close"), harness.events.index("source.close"))
        self.assertLess(harness.events.index("source.close"), harness.events.index("loader.construct"))
        self.assertEqual(result["phase_order"], ["source_built", "source_closed_before_load", "loaded_in_clean_factory", "loader_closed"])
        self.assertTrue(result["source_inputs_exact"] and result["final_factory_exact"])
        self.assertFalse(result["quality_equivalence_verified"] or result["promoted"])
        self.assertEqual(result["render_attempts"], 0)

    def test_receipt_alias_serialization_failure_keeps_durable_closed_lifecycle_milestone(self):
        harness = Harness("receipt_alias"); checkpoints = []
        original_publish = probe.publish
        def publish(path, row):
            original_publish(path, row)
            checkpoints.append(json.loads(path.read_text()))
        with tempfile.TemporaryDirectory() as folder, patch.object(probe, "publish", publish):
            out = Path(folder)
            with self.assertRaisesRegex(TypeError, "FakeMaterial"):
                harness.run(out)
            durable = json.loads((out / "API_MILESTONE.json").read_text())
            self.assertEqual(durable, checkpoints[-1])
            self.assertTrue((out / "FROZEN_API.blend").is_file())
        self.assertEqual([row["label"] for row in checkpoints],
            ["source_closed_before_load", "loader_loaded", "fixture_closed_before_serialization"])
        self.assertEqual(checkpoints[0]["receipt_material_name_types"], ["str", "str"])
        self.assertTrue(checkpoints[0]["receipt_material_names_are_strings"])
        self.assertEqual(checkpoints[1]["receipt_material_name_types"], ["FakeMaterial", "str"])
        self.assertEqual(durable["receipt_material_name_types"], ["FakeMaterial", "str"])
        self.assertFalse(durable["receipt_material_names_are_strings"])
        self.assertEqual(durable["phase_order"], ["source_built", "source_closed_before_load",
            "loaded_in_clean_factory", "loader_closed"])
        self.assertEqual(durable["errors"], [])
        self.assertEqual(durable["cleanup_errors"], [])
        for key in ("source_main_before_own_cleanup_exact", "source_inputs_exact", "source_factory_exact",
                    "loader_factory_exact", "final_factory_exact"):
            self.assertIs(durable[key], True)
        for key in ("builder_cleanup", "source_cleanup", "loader_cleanup"):
            self.assertIs(durable[key]["complete"], True)
        self.assertEqual(durable["render_attempts"], 0)
        self.assertFalse(durable["quality_equivalence_verified"] or durable["promoted"])
        self.assertEqual(harness.live, set())
        self.assertEqual(harness.events[-1], "loader.close")

    def test_actual_outer_entry_catch_retains_traceback_and_durable_milestone_path(self):
        tree = ast.parse(Path(probe.__file__).read_text())
        main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main")
        branch = next(node for node in main.body if isinstance(node, ast.Try) and any(
            isinstance(call, ast.Call) and ast.unparse(call.func) == "run_fixture"
            for statement in node.body for call in ast.walk(statement)))
        def failed_fixture(*args, **kwargs):
            self.assertEqual(kwargs, dict(response_passes=False, disjoint_cases=False, image_metadata=False))
            raise TypeError("Object of type FakeMaterial is not JSON serializable")
        scope = dict(run_fixture=failed_fixture, bpy=None, np=None, cycles=None, out=None, stages=None,
                     bounded_traceback=probe.bounded_traceback,
                     args=NS(response_passes=False, disjoint_cases=False, image_metadata=False))
        exec(compile(ast.Module(body=[branch], type_ignores=[]), probe.__file__, "exec"), scope)
        result = scope["result"]
        self.assertFalse(result["complete"])
        self.assertTrue(result["source_ownership_unverified"])
        self.assertEqual(result["errors"], ["fixture entry: TypeError('Object of type FakeMaterial is not JSON serializable')"])
        self.assertEqual(result["cleanup_errors"], [])
        self.assertEqual(result["durable_milestone"], "API_MILESTONE.json")
        self.assertIn("FakeMaterial", result["failure_traceback"]["text"])
        self.assertFalse(result["failure_traceback"]["truncated"])
        self.assertFalse(result["quality_equivalence_verified"] or result["promoted"])
        self.assertEqual(result["render_attempts"], 0)

    def test_loader_failure_witness_and_diagnostic_are_detached_before_cleanup(self):
        for fault in ("load_witness", "verify_witness"):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as out:
                harness = Harness(fault); result = harness.run(out)
                self.assertFalse(result["complete"])
                self.assertEqual(result["errors"], ["RuntimeError('controlled exact native mismatch')"])
                self.assertEqual(result["cleanup_errors"], [])
                self.assertEqual(result["roundtrip_witness"], dict(
                    expected=dict(rows=[dict(value="expected")]),
                    actual=dict(rows=[dict(value="actual")])))
                self.assertEqual(result["failure_diagnostic"], dict(stage="frozen_native_roundtrip", case="A",
                    difference=dict(difference_count=1, records=[dict(path=["rows", 0, "value"],
                        before="expected", after="actual")])))
                self.assertEqual(harness.failure_error.witness["expected"]["rows"][0]["value"],
                                 "mutated during cleanup")
                self.assertEqual(len(harness.failure_error.witness["actual"]["rows"]), 2)
                self.assertEqual(harness.failure_error.diagnostic["difference"]["records"][0]["after"],
                                 "mutated during cleanup")
                self.assertTrue(result["loader_cleanup"]["complete"])
                self.assertTrue(result["final_factory_exact"])
                self.assertEqual(result["factory_before"], result["factory_after"])
                self.assertEqual(result["factory_difference"]["difference_count"], 0)
                self.assertIn("controlled exact native mismatch", result["failure_traceback"]["text"])
                milestone = json.loads((Path(out) / "API_MILESTONE.json").read_text())
                for key in ("failure_diagnostic", "factory_difference", "failure_traceback"):
                    self.assertEqual(milestone[key], result[key])
                self.assertEqual(harness.live, set())

    def test_factory_mismatch_keeps_exact_paired_snapshots_and_difference_after_complete_owned_cleanup(self):
        harness = Harness("factory_change")
        with tempfile.TemporaryDirectory() as out:
            result = harness.run(out)
            milestone = json.loads((Path(out) / "API_MILESTONE.json").read_text())
        self.assertFalse(result["complete"])
        self.assertEqual(result["errors"], ["RuntimeError('Loader stage did not restore factory Main/users/context')"])
        self.assertEqual(result["cleanup_errors"],
            ["factory: RuntimeError('Final factory Main/users/incoming/context differs')"])
        self.assertTrue(result["loader_cleanup"]["complete"])
        self.assertEqual(result["loader_cleanup"]["remaining_owned_ids"], 0)
        self.assertEqual(result["factory_before"], dict(live=[], factory_marker="original"))
        self.assertEqual(result["factory_after"], dict(live=[], factory_marker="changed after loader"))
        difference = result["factory_difference"]
        self.assertEqual(difference["difference_count"], 1)
        self.assertFalse(difference["truncated"])
        self.assertEqual(difference["records"], [dict(path=["factory_marker"], before_exists=True,
            after_exists=True, before="original", after="changed after loader")])
        self.assertFalse(result["final_factory_exact"])
        self.assertNotIn("loader_factory_exact", result)
        self.assertTrue(result["source_factory_exact"])
        self.assertEqual(milestone["factory_difference"], difference)
        self.assertEqual(milestone["failure_traceback"], result["failure_traceback"])
        self.assertEqual(milestone["errors"], result["errors"])
        self.assertEqual(milestone["cleanup_errors"], result["cleanup_errors"])
        self.assertEqual(harness.live, set())

    def test_historical_half_mib_receipt_refuses_paired_report_current_publication_preserves_evidence(self):
        historical = subprocess.check_output(["git", "show",
            "400321:runtime/cataphract-fast-export-20261102/frozen_pose_probe.py"],
            cwd=probe.ROOT, text=True)
        tree = ast.parse(historical)
        function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "primitive")
        scope = dict(json=json, need=probe.need)
        exec(compile(ast.Module(body=[function], type_ignores=[]), "historical400321", "exec"), scope)
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder); result = Harness("verify_witness").run(out)
            result["roundtrip_witness"]["expected"]["large_exact_field"] = "a" * 280000
            result["roundtrip_witness"]["actual"]["large_exact_field"] = "b" * 280000
            compact = json.dumps(result, allow_nan=False).encode("utf-8")
            self.assertGreater(len(compact), 512 * 1024)
            self.assertLess(len(compact), probe.MAX_RECEIPT_BYTES)
            with self.assertRaisesRegex(RuntimeError, "Bounded frozen API receipt"):
                scope["primitive"](result)
            path = out / "PAIRED_FAILURE.json"
            probe.publish(path, result)
            self.assertLessEqual(path.stat().st_size, probe.MAX_RECEIPT_BYTES)
            reloaded = json.loads(path.read_text())
            self.assertEqual(reloaded, result)
            self.assertEqual(reloaded["errors"], ["RuntimeError('controlled exact native mismatch')"])
            self.assertEqual(reloaded["failure_diagnostic"]["difference"]["difference_count"], 1)
            self.assertTrue(reloaded["loader_cleanup"]["complete"])
            self.assertTrue(reloaded["final_factory_exact"])

    def test_actual_published_byte_overflow_preserves_existing_file_before_pending_or_replace(self):
        result = dict(rows=[[0]] * 110000)
        self.assertLess(len(json.dumps(result).encode("utf-8")), probe.MAX_RECEIPT_BYTES)
        self.assertGreater(len((json.dumps(result, indent=2) + "\n").encode("utf-8")),
                           probe.MAX_RECEIPT_BYTES)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "PRESERVED.json"; original = b"existing exact evidence\n"
            path.write_bytes(original)
            with self.assertRaises(RuntimeError): probe.publish(path, result)
            self.assertEqual(path.read_bytes(), original)
            self.assertFalse(path.with_suffix(".pending").exists())

    def test_alias_source_mutation_write_or_reload_failure_never_report_complete(self):
        for fault in ("alias", "source", "dormant", "write", "write_receipt", "verify"):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as out:
                harness = Harness(fault); result = harness.run(out)
                self.assertFalse(result["complete"]); self.assertTrue(result["errors"])
                self.assertEqual(harness.live, set())
                self.assertTrue(result["final_factory_exact"])

    def test_failed_builder_cleanup_retains_primary_failure_and_source_foreign_guard(self):
        harness = Harness("builder_cleanup")
        with tempfile.TemporaryDirectory() as out: result = harness.run(out)
        self.assertFalse(result["complete"])
        self.assertIn("builder cleanup failed", result["errors"][0])
        self.assertTrue(any("foreign builder owner" in error for error in result["cleanup_errors"]))
        self.assertFalse(result["final_factory_exact"])
        self.assertNotIn("loader.construct", harness.events)

    def test_receipt_is_detached_and_nonfinite_refuses(self):
        value = dict(rows=[dict(number=1)])
        copied = probe.primitive(value); value["rows"][0]["number"] = 2
        self.assertEqual(copied["rows"][0]["number"], 1)
        with self.assertRaises(ValueError): probe.primitive(dict(value=float("nan")))
        with self.assertRaises(RuntimeError): probe.primitive(dict(value="x" * (probe.MAX_RECEIPT_BYTES + 1)))

    def test_native_imports_follow_committed_start_and_actual_job_gate(self):
        tree = ast.parse(Path(probe.__file__).read_text())
        self.assertFalse(any(isinstance(node, ast.Import) and any(v.name in ("bpy", "numpy", "cycles", "frozen_pose") for v in node.names) for node in tree.body))
        main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main")
        lines = {name: min(node.lineno for node in ast.walk(main) if isinstance(node, ast.Call) and ast.unparse(node.func) == name) for name in ("pin_sources", "await_start", "current_memory_sampler")}
        imported = min(node.lineno for node in main.body if isinstance(node, ast.Import) and node.names[0].name == "bpy")
        self.assertLess(lines["pin_sources"], lines["await_start"])
        self.assertLess(lines["await_start"], lines["current_memory_sampler"])
        self.assertLess(lines["current_memory_sampler"], imported)
        signature=next(node for node in ast.walk(main) if isinstance(node,ast.Call)
            and ast.unparse(node.func)=="official_signature")
        run=next(node for node in ast.walk(main) if isinstance(node,ast.Call)
            and ast.unparse(node.func)=="run_fixture")
        self.assertLess(imported,signature.lineno)
        self.assertLess(signature.lineno,run.lineno)

    def test_source_coordinate_release_uses_complete_guard_before_only_owned_edges(self):
        for fault in (None, "foreign", "coordinate"):
            with self.subTest(fault=fault):
                events = []; tree = object(); coord = object()
                class Base:
                    def __init__(self, *args): self.owned = {}; self.result = {}
                    def close(self): events.append("existing_eevee_close")
                class Node:
                    id_data = tree
                    def __init__(self): self.value = coord if fault != "coordinate" else object()
                    @property
                    def object(self): return self.value
                    @object.setter
                    def object(self, value): events.append("clear"); self.value = value
                node = Node(); material = NS(as_pointer=lambda: 10, node_tree=tree)
                def preflight(owner):
                    events.append("whole_main_preflight")
                    if fault == "foreign": raise RuntimeError("foreign user")
                modules = {"eevee_api_probe": NS(EeveeAPIFixture=Base),
                    "cycles_callback_probe": NS(Fixture=object),
                    "cycles_readback_probe": NS(ReadbackFixture=NS(pre_close_guard=preflight))}
                with patch.dict(sys.modules, modules):
                    owner = probe.source_owner(None, None, None, None)
                    owner.owned = dict(materials=[material]); owner.coordinates = (coord,)
                    owner.coordinate_nodes = [(material, node)]
                    if fault:
                        with self.assertRaises(RuntimeError): owner.close()
                        self.assertEqual(events, ["whole_main_preflight"])
                    else:
                        # Receipt uses pointer metadata, like the named native
                        # Object boundary. Identity comparisons still use `is`.
                        pointer_coord = NS(as_pointer=lambda: 20)
                        owner.coordinates = (pointer_coord,); node.value = pointer_coord
                        node.as_pointer = lambda: 30
                        owner.close()
                        self.assertEqual(events, ["whole_main_preflight", "clear", "existing_eevee_close"])
                        self.assertIsNone(node.object)

    def test_budget_and_actual_job_mismatch_refuse_before_native_or_output(self):
        for budget, actual, response, disjoint, metadata in ((probe.MAX_JOB_BYTES + 1, None, False, False, False),
                (probe.MAX_JOB_BYTES, probe.MAX_JOB_BYTES - 1, False, False, False),
                (probe.MAX_JOB_BYTES + 1, None, True, False, False),
                (probe.MAX_JOB_BYTES + 1, None, False, True, False), (probe.MAX_JOB_BYTES + 1, None, False, False, True)):
            with self.subTest(budget=budget, response=response, disjoint=disjoint, metadata=metadata), tempfile.TemporaryDirectory() as folder:
                root = Path(folder); token = root / "START"; out = root / "out"
                token.write_text(json.dumps(dict(jobCommitLimitBytes=budget)))
                argv = ["probe", "--", "--source-ref", "a" * 40, "--out", str(out), "--start-token", str(token)]
                if response: argv.append("--response-passes")
                if disjoint: argv.append("--disjoint-cases")
                if metadata: argv.append("--image-metadata")
                events=[];pinned=[]
                def pin(*args,**kw): events.append("pins");pinned.extend(Path(p).name for p in kw["paths"]);return {}
                worker = NS(pin_sources=pin, source_paths=lambda: [],
                    current_memory_sampler=lambda: (lambda: dict(job_limit_bytes=actual), {}),
                    StageLog=lambda *args: self.fail("StageLog allocated before Job guard"))
                modules = {"hybrid_batch_probe": worker, "material_probe": NS(await_start=lambda path: events.append("START")),
                    "execution_inputs": NS(ExecutionInputs=lambda *args: None)}
                with patch.dict(sys.modules, modules), patch.object(sys, "argv", argv), self.assertRaises(RuntimeError):
                    probe.main()
                self.assertFalse(out.exists())
                self.assertEqual(events,["pins","START"])
                self.assertTrue({"variant_field_probe.py","variant_materials.py","native_node_groups.py",
                    "frozen_shader_fields.py"}<=set(pinned))
                self.assertEqual({"aov_probe.py", "transfer.py"} & set(pinned),
                    {"aov_probe.py", "transfer.py"} if response else set())

    def test_source_witness_reads_raw_mesh_normals_policy_and_dormant_owner_without_slot_flips(self):
        class ID:
            def __init__(self, pointer, name, **fields): self.pointer=pointer; self.name=name; self.__dict__.update(fields)
            def as_pointer(self): return self.pointer
        material = ID(1, "active", node_tree=ID(2, "tree", nodes=[NS(name="shader",marker="original_shader")]))
        hidden = ID(3, "dormant", users=1)
        mesh = ID(4, "mesh", materials=[material], use_auto_texspace=False,
            texspace_location=(0, 0, 0), texspace_size=(1, 1, 1), uv="original_uv", normals="original_normals",
            color_selector="original_selector")
        coord = ID(5, "coordinate")
        class Slot:
            material = None
            @property
            def link(self): return "DATA"
            @link.setter
            def link(self, value): raise AssertionError("Source witness flipped protected slot")
        slot = Slot(); slot.material=material
        first = ID(6, "first", data=mesh, material_slots=[slot])
        second = ID(7, "second", data=mesh, material_slots=[slot])
        camera = ID(8, "camera", data=ID(9, "camera_data", marker="original_camera"))
        light = ID(10, "light", data=ID(11, "light_data", marker="original_light"))
        scene = NS(world=ID(12, "world", marker="original_world"), marker="original_policy",
            sequence_editor=Editor(), render=NS(use_sequencer=False))
        node = ID(13, "node", object=coord)
        owner = NS(owned=dict(objects=[first, second]), hidden_material=hidden, hidden_construction=dict(link="DATA"),
            bpy=NS(data=NS(user_map=lambda **kw:{hidden:{first}})), np=np, mesh_objects=(first, second),
            coordinates=(coord,), camera=camera, lights=(light,), scene=scene, coordinate_nodes=[(material,node)],
            material_pair=(material,),texture_image=NS(marker="original_packed_image"),texture_path=Path("owned_texture.png"))
        calls=[]
        def read_mesh(data, received):
            self.assertIs(received,np); calls.append("mesh")
            return dict(uv=data.uv, decoded_normals=data.normals, raw_custom_fields="known")
        helpers=NS(_mesh=read_mesh, _policy=lambda s:dict(marker=s.marker),
            _data_state=lambda data:dict(marker=data.marker), _object_state=lambda ob,np:dict(name=ob.name),
            sequencer_contract=sequencer_contract)
        shaders=NS(node_fields=lambda value,**kwargs:dict(marker=value.marker),
            color_attribute_bindings=lambda value:dict(marker=value.color_selector),
            image_state=lambda value:dict(marker=value.marker))
        with patch.dict(sys.modules,{"frozen_pose":helpers,"cycles_callback_probe":NS(source_state=lambda rows:dict(original="unchanged")),
                "frozen_shader_fields":shaders}),patch.object(probe,"texture_file_state",return_value=dict(owned_file="unchanged")):
            first_receipt=probe.source_state(owner)
            mesh.uv="changed_uv"; mesh.normals="changed_normals"; hidden.users=2; scene.marker="changed_policy"
            mesh.color_selector="changed_selector";material.node_tree.nodes[0].marker="changed_shader"
            owner.texture_image.marker="changed_packed_image"
            changed=probe.source_state(owner)
        self.assertEqual(calls,["mesh"]*4)
        self.assertEqual(first_receipt["raw_meshes"]["first"]["uv"],"original_uv")
        self.assertEqual(first_receipt["raw_meshes"]["first"]["decoded_normals"],"original_normals")
        self.assertEqual(changed["raw_meshes"]["first"]["uv"],"changed_uv")
        self.assertNotEqual(first_receipt["policy"],changed["policy"])
        self.assertEqual(first_receipt["dormant_object_material"]["users"],1)
        self.assertEqual(changed["dormant_object_material"]["users"],2)
        self.assertEqual(first_receipt["dormant_object_material"]["incoming"],[["ID","first",6]])
        self.assertEqual(first_receipt["sequencer"], sequencer_contract(scene))
        self.assertTrue(first_receipt["sequencer"]["present"])
        for field in ("color_bindings","shader_storage","texture"):self.assertNotEqual(first_receipt[field],changed[field])
        self.assertEqual(first_receipt["texture_file"],changed["texture_file"])

    def test_source_native_matrix_update_runs_inside_its_owned_scene_layer_override(self):
        tree=ast.parse(Path(probe.__file__).read_text())
        factory=next(node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name=="source_owner")
        source=next(node for node in factory.body if isinstance(node,ast.ClassDef))
        build=next(node for node in source.body if isinstance(node,ast.FunctionDef) and node.name=="build")
        updates=[node for node in ast.walk(build) if isinstance(node,ast.Call)
            and ast.unparse(node.func)=="bpy.context.view_layer.update"]
        self.assertEqual(len(updates),1)
        override=next(node for node in build.body if isinstance(node,ast.With)
            and "bpy.context.temp_override" in ast.unparse(node.items[0].context_expr))
        self.assertIn(updates[0],list(ast.walk(override)))
        self.assertIn("scene=self.scene",ast.unparse(override.items[0].context_expr))
        self.assertIn("view_layer=self.scene.view_layers[0]",ast.unparse(override.items[0].context_expr))


if __name__ == "__main__": unittest.main()
