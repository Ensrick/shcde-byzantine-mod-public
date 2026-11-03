"""Exact loader metadata controls through named native Image/Main boundaries.

Actual image_state, FrozenPoseLoader._restore_images and _Owner execute. The
public setters, native incoming-reference map and deletion user accounting below
are simulated; no Blender, append, image decoding or rendering is performed.
"""
import copy
import json
from types import SimpleNamespace as NS
import unittest

import frozen_pose as frozen
from frozen_shader_fields import image_state
from test_frozen_pose import ID, Registry, native_adapter


class MutableImage(ID):
    """Typed packed Image; filepath assignment trips a reload-policy violation."""
    def __init__(self, name, payload):
        self._fake = False
        self._filepath = "C:/native_append/" + name + ".png"
        self.writes = []
        self.ignore_path = self.ignore_fake = False
        super().__init__(name, bl_rna=NS(identifier="Image"), source="FILE", type="IMAGE",
            alpha_mode="STRAIGHT", colorspace_settings=NS(name="sRGB"), is_dirty=False,
            is_multiview=False, is_stereo_3d=False, use_multiview=False,
            use_half_precision=False, use_view_as_render=False)
        self.packed_file = ID(name + " encoded payload", size=len(payload), data=payload)
        self.packed_files = [NS(packed_file=self.packed_file,
            filepath="//packed/" + name + ".png", view=0, tile_number=1001)]
        self.writes.clear()

    @property
    def use_fake_user(self):
        return self._fake

    @use_fake_user.setter
    def use_fake_user(self, value):
        self.writes.append(("fake", value))
        if not self.ignore_fake:
            self.users += int(value) - int(self._fake)
            self._fake = value

    @property
    def filepath(self):
        return self._filepath

    @filepath.setter
    def filepath(self, value):
        raise AssertionError("Reload-triggering public filepath setter was used")

    @property
    def filepath_raw(self):
        return self._filepath

    @filepath_raw.setter
    def filepath_raw(self, value):
        self.writes.append(("raw", value))
        if not self.ignore_path:
            self._filepath = value

    @property
    def pixels(self):
        raise AssertionError("Decoded image pixels were acquired")

    @property
    def size(self):
        raise AssertionError("Decoded image dimensions were acquired")


class ReferenceRegistry(Registry):
    """Deletion boundary updates only declared incoming users, like native IDs."""
    def remove(self, value, *, do_unlink):
        if do_unlink is not False:
            raise AssertionError("Unqualified recursive native deletion")
        for target, owners in self.data.references.items():
            if value in owners:
                owners.remove(value)
                target.users -= 1
        self.data.references.pop(value, None)
        super().remove(value, do_unlink=do_unlink)


class MetadataBoundary:
    def __init__(self, *, restore=True):
        self.bpy = native_adapter()
        self.bpy.types = NS(Image=MutableImage)
        data = self.bpy.data
        for kind in frozen.KINDS:
            setattr(data, kind, ReferenceRegistry(kind, data))
        self.protected = MutableImage("protected_original", b"original encoded bytes")
        self.protected.use_fake_user = True
        self.protected.writes.clear()
        data.images.append(self.protected)
        self.original = self.source_state()
        self.owner = frozen._Owner(self.bpy)
        self.roots = [self.owner.add(kind, data.add(kind))
            for kind in ("materials", "worlds", "lights")]
        self.images = [MutableImage("new_" + str(index), b"encoded image " + bytes([index]))
            for index in range(2)]
        for image in self.images:
            data.images.append(image)
            data.references[image] = set(self.roots)
            image.users = len(self.roots)
        wanted = {}
        for image in self.images:
            row = image_state(image, bpy=self.bpy)
            if restore:
                row.update(fake=True, filepath="//original/" + image.name + ".png")
            wanted[image.name] = row
        self.expected = dict(case_fields={key:dict(images=copy.deepcopy(wanted)) for key in ("A", "B")})
        self.expected_before = copy.deepcopy(self.expected)
        self.loader = object.__new__(frozen.FrozenPoseLoader)
        self.loader.bpy, self.loader.owner, self.loader.expected = self.bpy, self.owner, self.expected
        self.candidates = {image.as_pointer():image for image in self.images}

    def source_state(self):
        return dict(pointer=self.protected.as_pointer(), uid=self.protected.session_uid,
            users=self.protected.users, metadata=image_state(self.protected, bpy=self.bpy))

    def run(self):
        return self.loader._restore_images(self.candidates)

    def unchanged(self, test):
        test.assertEqual(self.expected, self.expected_before)
        test.assertEqual(self.source_state(), self.original)
        test.assertEqual(self.protected.writes, [])


class Tests(unittest.TestCase):
    def test_exact_relative_path_and_fake_restore_then_actual_owner_cleans_with_source_unchanged(self):
        boundary = MetadataBoundary()
        before = [image_state(image, bpy=boundary.bpy) for image in boundary.images]
        receipts = boundary.run()
        self.assertEqual(len(receipts), 2)
        self.assertEqual(set(boundary.owner.owned["images"]), set(boundary.candidates))
        for image, row, old in zip(boundary.images, receipts, before):
            wanted = boundary.expected["case_fields"]["A"]["images"][image.name]
            self.assertEqual(image_state(image, bpy=boundary.bpy), wanted)
            self.assertEqual(row["before"], old)
            self.assertEqual(row["after"], wanted)
            self.assertEqual((row["name"], row["pointer"], row["session_uid"]),
                (image.name, image.as_pointer(), image.session_uid))
            self.assertEqual((row["before_users"], row["after_users"]), (3, 4))
            self.assertTrue(row["changed"])
            self.assertEqual(image.writes, [("raw", wanted["filepath"]), ("fake", True)])
            self.assertTrue(boundary.owner.image_fake[image.as_pointer()])
        boundary.owner.preflight()
        result = boundary.owner.close()
        self.assertTrue(result["complete"] and result["all_main_ids_users_and_incoming_exact"])
        self.assertEqual(list(boundary.bpy.data.images), [boundary.protected])
        self.assertEqual([image.users for image in boundary.images], [0, 0])
        boundary.unchanged(self)
        json.dumps(receipts, allow_nan=False)

    def test_already_exact_default_images_and_empty_population_need_no_setters(self):
        boundary = MetadataBoundary(restore=False)
        receipts = boundary.run()
        self.assertEqual(len(receipts), 2)
        self.assertTrue(all(not row["changed"] and row["before"] == row["after"] for row in receipts))
        self.assertEqual([image.writes for image in boundary.images], [[], []])
        self.assertTrue(all(flag is False for flag in boundary.owner.image_fake.values()))
        boundary.owner.close()
        boundary.unchanged(self)
        empty = MetadataBoundary()
        empty.loader.expected = dict(case_fields=dict(A=dict(images={}), B=dict(images={})))
        self.assertEqual(empty.loader._restore_images({}), [])

    def test_all_images_are_preflighted_before_any_setter_for_protected_foreign_or_changed_fields(self):
        for fault in ("protected", "missing_main", "foreign", "extra", "library", "payload",
                "metadata", "unknown_name", "case_disagreement"):
            with self.subTest(fault=fault):
                boundary = MetadataBoundary()
                image = boundary.images[-1]
                if fault == "protected": boundary.owner.before["images"][image.as_pointer()] = image
                if fault == "missing_main": boundary.bpy.data.images.remove(image, do_unlink=False)
                if fault == "foreign": boundary.bpy.data.references[image].add(boundary.protected)
                if fault == "extra": image.use_extra_user = True
                if fault == "library": image.library = ID("foreign_library")
                if fault == "payload": image.packed_file.data = b"different bytes!"
                if fault == "metadata": image.colorspace_settings.name = "Linear"
                if fault == "unknown_name": image.name = "unknown_native_name"
                if fault == "case_disagreement":
                    boundary.expected["case_fields"]["B"]["images"][image.name]["alpha_mode"] = "PREMUL"
                expected_before_call = copy.deepcopy(boundary.expected)
                with self.assertRaises(RuntimeError): boundary.run()
                self.assertEqual([image.writes for image in boundary.images], [[], []])
                self.assertEqual(boundary.expected, expected_before_call)
                self.assertEqual(boundary.source_state(), boundary.original)
                self.assertEqual(boundary.protected.writes, [])

    def test_ignored_setter_readback_failure_keeps_all_images_owned_at_current_flags_for_cleanup(self):
        for fault in ("path", "fake"):
            with self.subTest(fault=fault):
                boundary = MetadataBoundary()
                image = boundary.images[-1]
                if fault == "path": image.ignore_path = True
                else: image.ignore_fake = True
                with self.assertRaises(RuntimeError): boundary.run()
                self.assertEqual(set(boundary.owner.owned["images"]), set(boundary.candidates))
                for current in boundary.images:
                    self.assertEqual(boundary.owner.image_fake[current.as_pointer()], current.use_fake_user)
                boundary.unchanged(self)
                boundary.owner.preflight()
                result = boundary.owner.close()
                self.assertTrue(result["complete"])
                self.assertEqual(list(boundary.bpy.data.images), [boundary.protected])
                boundary.unchanged(self)


if __name__ == "__main__":
    unittest.main()
