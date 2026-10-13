"""Draft pure-helper controls. Not executed during source preparation."""
import copy
import hashlib
import tempfile
import unittest
import zipfile
from pathlib import Path

import corpus_repair as repair


H = "1" * 64
J = "2" * 64
K = "3" * 64
CONFIGS = [{"mode": 4, "rotation": 0, "indexSelector": 0},
           {"mode": 4, "rotation": 1, "indexSelector": 0},
           {"mode": 5, "rotation": 0, "indexSelector": 0}]


def block(pixel):
    return bytes(pixel * 16)


def metadata_fixture():
    rows, aliases = [], []
    for number in (0, 1):
        source, target = f"art/{number}.png", f"art/{number}.dds"
        rows.append({"source": source, "target": target, "oldSHA256": H, "newSHA256": J,
                     "role": "mask", "logicalWidth": 5, "logicalHeight": 5,
                     "width": 8, "height": 8, "format": "BC3_UNORM", "payloadBytes": 64})
        aliases.append({"source": source, "target": target, "oldSHA256": H, "currentDDS_SHA256": J,
                        "logicalDimensions": [5, 5], "physicalDimensions": [8, 8],
                        "pairedOriginalColour": f"colour/{number}.png",
                        "pairedOriginalColourSHA256": H if number == 0 else K,
                        "pairedAlphaPlaneSHA256": None,
                        "frameContext": {"kind": "atlas", "bank": f"art/{number}", "page": 0,
                                         "table": f"art/{number}/frames.tsv",
                                         "tableSHA256": H, "pageRowsSHA256": J,
                                         "rectanglesSHA256": K, "rowCount": 1, "uniqueRectangleCount": 1}})
    census = {"schema": repair.CENSUS_SCHEMA, "diagnosticOnly": True,
              "candidateModified": False, "additionalPixelDecoding": False,
              "sourceAndMetadataIdentitiesUnchanged": True,
              "inputs": {"metadata.tsv": H, "mapping-partial.json": J},
              "cohorts": [{"sourcePNG_SHA256": H, "aliasCount": 2, "aliases": aliases}]}
    mapping = {"schema": repair.MAPPING_SCHEMA, "complete": False, "files": rows}
    return census, mapping


class PlanControls(unittest.TestCase):
    def plan(self, census, mapping):
        return repair.build_plan(census, mapping, CONFIGS, {"cohorts": H, "mapping": J})

    def test_one_job_keeps_every_distinct_original_context(self):
        census, mapping = metadata_fixture()
        plan = self.plan(census, mapping)
        self.assertEqual(plan["counts"]["failed_source_jobs"], 1)
        self.assertEqual(len(plan["jobs"][0]["aliases"]), 2)
        self.assertTrue(plan["jobs"][0]["joint_original_alpha_contexts_required"])
        self.assertFalse(plan["executionApproved"])
        self.assertNotIn("passed", plan)

    def test_source_sha_cannot_publish_divergent_bytes(self):
        census, mapping = metadata_fixture()
        mapping["files"][1]["newSHA256"] = K
        with self.assertRaisesRegex(ValueError, "divergent current DDS"):
            self.plan(census, mapping)

    def test_new_alias_cannot_silently_escape_context_gates(self):
        census, mapping = metadata_fixture()
        extra = dict(mapping["files"][0], source="extra.png", target="extra.dds")
        mapping["files"].append(extra)
        with self.assertRaisesRegex(ValueError, "missing complete"):
            self.plan(census, mapping)

    def test_metadata_cannot_establish_alpha_equivalence(self):
        census, mapping = metadata_fixture()
        census["cohorts"][0]["aliases"][0]["pairedAlphaPlaneSHA256"] = H
        with self.assertRaisesRegex(ValueError, "pixel-derived"):
            self.plan(census, mapping)

    def test_census_must_bind_the_current_mapping(self):
        census, mapping = metadata_fixture()
        census["inputs"]["mapping-partial.json"] = K
        with self.assertRaisesRegex(ValueError, "not bound by census"):
            self.plan(census, mapping)

    def test_unreviewed_budget_and_mixed_roles_rejected(self):
        with self.assertRaises(ValueError):
            repair.validate_budget(CONFIGS[:2])
        with self.assertRaises(ValueError):
            repair.validate_budget([CONFIGS[0]] * 3)
        census, mapping = metadata_fixture()
        mapping["files"][1]["role"] = "colour"
        with self.assertRaisesRegex(ValueError, "semantic contract"):
            self.plan(census, mapping)

    def test_header_padding_math_is_not_file_size(self):
        census, mapping = metadata_fixture()
        mapping["files"][0]["payloadBytes"] = 64 + 148
        with self.assertRaisesRegex(ValueError, "payload size"):
            self.plan(census, mapping)


class SelectionControls(unittest.TestCase):
    def test_colour_prefers_preserved_class_over_lower_sse(self):
        original = block([100, 100, 100, 128])
        flipped = block([100, 100, 100, 127])
        preserved = block([103, 103, 103, 128])
        self.assertLess(repair.colour_score(original, flipped)["black_white_sse_numerator"],
                        repair.colour_score(original, preserved)["black_white_sse_numerator"])
        candidates = [{"payload_hex": "00" * 16, "recipe_order": 0, "decoded_rgba": flipped},
                      {"payload_hex": "01" * 16, "recipe_order": 1, "decoded_rgba": preserved}]
        self.assertEqual(repair.choose_candidate("colour", original, candidates)["candidate"]["recipe_order"], 1)

    def test_mask_original_context_union_changes_choice(self):
        original = block([0, 0, 0, 255])
        first, second = bytearray(original), bytearray(original)
        first[0], second[4] = 10, 20
        candidates = [{"payload_hex": "00" * 16, "recipe_order": 0, "decoded_rgba": first},
                      {"payload_hex": "01" * 16, "recipe_order": 1, "decoded_rgba": second}]
        a, b = [255] + [0] * 15, [0, 255] + [0] * 14
        one = repair.choose_candidate("mask", original, candidates, [a], "sse")
        joint = repair.choose_candidate("mask", original, candidates, [a, b], "sse")
        self.assertEqual(one["candidate"]["recipe_order"], 1)
        self.assertEqual(joint["candidate"]["recipe_order"], 0)
        self.assertFalse(joint["complete_frame_proof"])

    def test_mask_missing_context_or_policy_rejected(self):
        candidate = {"payload_hex": "00" * 16, "recipe_order": 0, "decoded_rgba": block([0, 0, 0, 0])}
        with self.assertRaises(ValueError):
            repair.choose_candidate("mask", candidate["decoded_rgba"], [candidate], [], "sse")
        with self.assertRaises(ValueError):
            repair.choose_candidate("mask", candidate["decoded_rgba"], [candidate], [[255] * 16])

    def test_raw_alpha_hard_hole_cannot_win_sse(self):
        original = block([0, 0, 0, 255])
        bad = {"payload_hex": "00" * 16, "recipe_order": 0, "decoded_rgba": block([0, 0, 0, 159])}
        self.assertIsNone(repair.choose_candidate("colour", original, [bad]))

    def test_native_bottom_left_and_nonaligned_coordinates(self):
        self.assertEqual(repair.rect_block_offsets([3, 3, 2, 2], 5, 5), [148, 164, 180, 196])
        self.assertEqual(repair.rect_block_offsets([0, 4, 1, 1], 5, 5), [180])
        with self.assertRaises(ValueError):
            repair.rect_block_offsets([4, 4, 2, 2], 5, 5)

    def test_replacement_sorted_offsets_and_exact_old_bytes(self):
        original = bytes(148) + bytes(range(32))
        payload = bytes([9] * 16)
        row = {"native_byte_offset": 148,
               "old_block_sha256": hashlib.sha256(original[148:164]).hexdigest(),
               "payload_hex": payload.hex(), "payload_sha256": hashlib.sha256(payload).hexdigest(),
               "original_native_rgba_sha256": H, "producer_kind": "owned_mode4_5"}
        self.assertFalse(repair.validate_replacements(original, [row])["assembled"])
        with self.assertRaises(ValueError):
            repair.validate_replacements(original, [row, row])
        with self.assertRaises(ValueError):
            repair.validate_replacements(original, [dict(row, old_block_sha256=H)])


class PortableEvidenceControls(unittest.TestCase):
    def test_single_lossless_member_and_payload_sha_required(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "archive.zip"
            data = b"bounded-control-not-a-real-dds"
            with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("payload.dds", data)
            result = repair.verify_single_member_archive(path, repair.file_sha(path),
                                                         hashlib.sha256(data).hexdigest(), len(data))
            self.assertFalse(result["extracted"])
            with self.assertRaises(ValueError):
                repair.verify_single_member_archive(path, repair.file_sha(path), H, len(data))
            with zipfile.ZipFile(path, "a") as archive:
                archive.writestr("extra.dds", data)
            with self.assertRaisesRegex(ValueError, "exactly one"):
                repair.verify_single_member_archive(path, repair.file_sha(path), H, len(data))

    def test_unsafe_member_name_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "archive.zip"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("../payload.dds", b"x")
            with self.assertRaises(ValueError):
                repair.verify_single_member_archive(path, repair.file_sha(path), hashlib.sha256(b"x").hexdigest(), 1)

    def test_cache_needs_measured_alpha_and_all_gate_identities(self):
        identity = {"source_sha256": H, "role": "mask", "original_alpha_plane_sha256": H,
                    "encoder_identity": {"binary_sha256": H, "gpu": "bound", "driver": "bound", "flags": ["bound"]},
                    "codec_sha256": H, "quality_source_sha256": H, "gate_settings_sha256": H,
                    "mask_channels_source_sha256": H, "official_variants": [{"alpha_weight": 1, "dds_sha256": H}],
                    "dependency_inventory_sha256": H, "budget": {"starts": 1}, "selection_policy": "sse",
                    "alias_contexts": [{"source": "art/source.png", "target": "art/target.dds", "role": "mask",
                                        "kind": "atlas", "table_sha256": H, "rectangles_sha256": H, "page_rows_sha256": H,
                                        "paired_original_colour_sha256": H, "paired_original_alpha_plane_sha256": H}]}
        old = repair.context_cache_key(identity)
        changed = copy.deepcopy(identity)
        changed["alias_contexts"][0]["paired_original_alpha_plane_sha256"] = J
        self.assertNotEqual(old, repair.context_cache_key(changed))
        changed = dict(identity, gate_settings_sha256=J)
        self.assertNotEqual(old, repair.context_cache_key(changed))
        changed = copy.deepcopy(identity)
        changed["alias_contexts"][0]["paired_original_alpha_plane_sha256"] = None
        with self.assertRaises(ValueError):
            repair.context_cache_key(changed)

    def test_duplicate_json_key_and_nonfinite_value_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "metadata.json"
            for data in (b'{"x":1,"x":2}', b'{"x":NaN}'):
                path.write_bytes(data)
                with self.assertRaises(ValueError):
                    repair.read_json(path, hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    unittest.main()
