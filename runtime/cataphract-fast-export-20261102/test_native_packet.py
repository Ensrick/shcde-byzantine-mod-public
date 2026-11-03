"""Portable source/format controls; optional retained native-depth oracle audit."""
import argparse
from fractions import Fraction
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import sys
import unittest
import zipfile
import zlib

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FROZEN = ROOT/"art/cataphract/production/full_variants_20261028/layer_packet.py"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


candidate = load("native_packet_candidate", HERE/"native_packet.py")
original = load("frozen_original_packet", FROZEN)
DTYPE = np.dtype([("fields", "<f2", (5,)), ("depth", "<u2")])


def ideal(value):
    return min(65534, max(0, round(Fraction(float(np.float32(value)))*1000)))


def decoded(packet):
    _, width, height, _, _, _, _ = struct.unpack("<4s6H", packet[:16])
    return np.frombuffer(zlib.decompress(packet[16:], -15), DTYPE).reshape(height, width)


class PacketTests(unittest.TestCase):
    def fields(self, height=3, width=4):
        rgba = np.zeros((height, width, 4), np.float32)
        rgba[:, :, :3] = [.125, .0625, .03125]
        rgba[:, :, 3] = 1
        return rgba, np.full((height, width), 30., np.float32), np.full((height, width), .25, np.float32)

    def test_frozen_encoder_red_and_promoted_encoder_exact_oracle_green(self):
        rgba, depth, team = self.fields(1, 1)
        depth[:] = np.float32(29.6825008392334)
        expected = ideal(depth[0, 0])
        old = int(decoded(original.encode(rgba, depth, team)[0])["depth"][0, 0])
        new = int(decoded(candidate.encode(rgba, depth, team)[0])["depth"][0, 0])
        self.assertEqual(expected, 29683)
        self.assertEqual(old, 29682)  # Observed frozen RED, not an accepted tolerance.
        self.assertNotEqual(old, expected)
        self.assertEqual(new, expected)

    def test_generated_tiny_boundary_fixture_matches_exact_fraction(self):
        values = []
        for base in (.0005, .0625, .1875, 1.0005, 29.5625, 29.6825, 29.6875, 65.5335):
            middle = np.float32(base)
            values.extend((np.nextafter(middle, np.float32(-np.inf)), middle,
                           np.nextafter(middle, np.float32(np.inf))))
        values.extend((np.nextafter(np.float32(0), np.float32(1)), np.float32(65.534), np.float32(-1), np.float32(70)))
        source = np.array(values, np.float32)
        actual = candidate.quantize_depth_mm(source)
        np.testing.assert_array_equal(actual, np.array([ideal(z) for z in source], np.uint16))
        self.assertEqual(candidate.quantize_depth_mm(np.float32(29.6875)), 29688)
        self.assertEqual(candidate.quantize_depth_mm(np.float32(29.5625)), 29562)

    def test_source_is_still_float32_before_scaling(self):
        values = np.array([29.6825008392334, 29.68250274658203], np.float64)
        np.testing.assert_array_equal(candidate.quantize_depth_mm(values), candidate.quantize_depth_mm(values.astype(np.float32)))
        self.assertEqual(candidate.quantize_depth_mm(values).dtype, np.uint16)
        for invalid in (np.nan, np.inf, -np.inf):
            with self.subTest(invalid=invalid), self.assertRaises(AssertionError):
                candidate.quantize_depth_mm(invalid)

    def test_all_other_packet_bits_and_metadata_are_preserved(self):
        rgba, depth, team = self.fields(6, 7)
        rgba[:, :, 3] = 0
        rgba[1:5, 2:6, 3] = .5
        rgba[2, 3, 3] = 0  # Uncovered hole inside the trimmed packet.
        depth[1, 2] = np.float32(29.6825008392334)
        depth[2, 3] = np.nan  # Uncovered source depth stays the65535 sentinel.
        team[:] = np.minimum(team, rgba[:, :, 3])
        before, old_info = original.encode(rgba, depth, team, (11, 17))
        after, new_info = candidate.encode(rgba, depth, team, (11, 17))
        a, b = decoded(before), decoded(after)
        self.assertEqual(before[:16], after[:16])
        np.testing.assert_array_equal(a["fields"].view("<u2"), b["fields"].view("<u2"))
        uncovered = a["fields"][:, :, 3] == 0
        np.testing.assert_array_equal(a["depth"][uncovered], b["depth"][uncovered])
        self.assertTrue(np.all(b["depth"][uncovered] == 65535))
        self.assertEqual(int(np.count_nonzero(a["depth"] != b["depth"])), 1)
        self.assertEqual({k: v for k, v in old_info.items() if k != "bytes"}, {k: v for k, v in new_info.items() if k != "bytes"})
        self.assertEqual(new_info["bytes"], len(after))

    def test_ordinary_codes_leave_complete_compressed_packet_identical(self):
        fields = self.fields()
        self.assertEqual(original.encode(*fields, origin=(5, 7)), candidate.encode(*fields, origin=(5, 7)))

    def test_all_compression_levels_preserve_header_and_complete_pixel_payload(self):
        rgba, depth, team = self.fields(6, 7)
        rgba[0, :, 3] = 0
        rgba[2, 3, 3] = 0
        team[:] = np.minimum(team, rgba[:, :, 3])
        depth[1, 1] = np.float32(29.6825008392334)
        default, _ = candidate.encode(rgba, depth, team, (7, 13))
        explicit, _ = candidate.encode(rgba, depth, team, (7, 13), compression_level=6)
        self.assertEqual(default, explicit)
        for level in (1, 3, 6):
            with self.subTest(level=level):
                packet, info = candidate.encode(rgba, depth, team, (7, 13), compression_level=level)
                self.assertEqual(packet[:16], default[:16])
                self.assertEqual(zlib.decompress(packet[16:], -15), zlib.decompress(default[16:], -15))
                self.assertEqual(info["bytes"], len(packet))
                self.assertEqual(int(decoded(packet)["depth"][0, 1]), 29683)

    def test_invalid_or_unexpected_compression_levels_refuse_before_array_work(self):
        class RefuseArray:
            def __array__(self, *args, **kwargs):
                raise AssertionError("Invalid level reached source-array conversion")
        source = RefuseArray()
        for invalid in (True, False, np.int64(1), 1., 3., "6", None, -1, 0, 2, 4, 5, 7, 9):
            with self.subTest(level=invalid), self.assertRaises(ValueError):
                candidate.encode(source, source, source, compression_level=invalid)
        with self.assertRaises(TypeError):
            candidate.encode(source, source, source, (0, 0), 1)
        with self.assertRaises(TypeError):
            candidate.encode(source, source, source, level=1)

    def test_source_arrays_are_never_mutated(self):
        fields = self.fields()
        fields[1][0, 0] = np.float32(29.6825008392334)
        before = [a.tobytes() for a in fields]
        candidate.encode(*fields)
        self.assertEqual(before, [a.tobytes() for a in fields])

    def test_bad_covered_fields_and_source_bounds_preserve_refusal(self):
        defects = ("negative_rgb", "nan_rgb", "overbright", "high_alpha", "negative_team", "excess_team",
                   "nan_depth", "zero_depth", "high_depth", "empty", "shape", "negative_origin", "outside_origin")
        for defect in defects:
            with self.subTest(defect=defect):
                rgba, depth, team = self.fields()
                origin = (0, 0)
                if defect == "negative_rgb": rgba[0, 0, 0] = -1
                elif defect == "nan_rgb": rgba[0, 0, 0] = np.nan
                elif defect == "overbright": rgba[0, 0, 0] = 65
                elif defect == "high_alpha": rgba[0, 0, 3] = 1.01
                elif defect == "negative_team": team[0, 0] = -.1
                elif defect == "excess_team": team[0, 0] = 1.1
                elif defect == "nan_depth": depth[0, 0] = np.nan
                elif defect == "zero_depth": depth[0, 0] = 0
                elif defect == "high_depth": depth[0, 0] = 66
                elif defect == "empty": rgba[:, :, 3] = 0; team[:] = 0
                elif defect == "shape": depth = depth[:-1]
                elif defect == "negative_origin": origin = (-1, 0)
                elif defect == "outside_origin": origin = (4095, 4095)
                for encoder in (original.encode, candidate.encode):
                    with self.assertRaises(AssertionError):
                        encoder(rgba, depth, team, origin)

    def test_cropped_width_and_area_limits_preserve_refusal(self):
        for height, width in ((1, 2049), (1025, 1025)):
            fields = self.fields(height, width)
            for encoder in (original.encode, candidate.encode):
                with self.assertRaises(AssertionError):
                    encoder(*fields)


def actual_evidence(control_path, expected_f64_receipt=None):
    """Optional read-only corpus gate; never bundle/copy the retained raw corpus."""
    control = json.loads(control_path.read_text())
    assert control["schema"] == "cat-fast-samefilm-control/1" and len(control["phases"]) == 2
    total, changed, rows, expected_packets = 0, 0, [], {}
    if expected_f64_receipt is not None:
        expected = json.loads(expected_f64_receipt.read_text())
        assert expected["schema"] == "cat-depth-f64-rounding-hypothesis/1"
        assert expected["original_CONTROL_sha256"] == hashlib.sha256(control_path.read_bytes()).hexdigest()
        for row in expected["packets"]:
            assert Path(row["file"]).name == row["file"] and row["file"].startswith("f64_")
            path = expected_f64_receipt.parent/row["file"]
            assert 16 <= row["bytes"] <= 8*2**20 and path.stat().st_size == row["bytes"]
            packet = path.read_bytes()
            assert hashlib.sha256(packet).hexdigest() == row["sha256"]
            assert row["file"][4:] not in expected_packets
            expected_packets[row["file"][4:]] = packet
        assert len(expected_packets) == 8
    for phase in control["phases"]:
        assert phase["state_equal"] and len(phase["packets"]) == 4
        for row in phase["packets"]:
            assert Path(row["file"]).name == row["file"]
            path = control_path.parent/Path(row["file"]).with_suffix(".npz")
            with zipfile.ZipFile(path) as archive:
                assert sum(e.file_size for e in archive.infolist()) <= 20*2**20
            with np.load(path, allow_pickle=False, max_header_size=1024) as arrays:
                rgba, depth, team = (arrays[name] for name in ("rgba", "depth", "team"))
                assert rgba.shape == (*depth.shape, 4) and depth.size <= 768*768
                assert team.shape == depth.shape and rgba.dtype == depth.dtype == team.dtype == np.float32
                values = depth[rgba[:, :, 3] > 0]
            expected = np.fromiter((ideal(value) for value in values), np.uint16, count=values.size)
            actual = candidate.quantize_depth_mm(values)
            np.testing.assert_array_equal(actual, expected)
            old = np.rint(values*1000).clip(0, 65534).astype(np.uint16)
            count = int(np.count_nonzero(old != expected))
            total += values.size; changed += count
            yy, xx = np.nonzero(rgba[:, :, 3] > 0)
            origin = (row["info"]["x"]-int(xx.min()), row["info"]["y"]-int(yy.min()))
            default, _ = candidate.encode(rgba, depth, team, origin)
            explicit, _ = candidate.encode(rgba, depth, team, origin, compression_level=6)
            assert default == explicit
            if expected_packets:
                assert default == expected_packets[row["file"]]
            level_bytes = {}
            for level in (1, 3, 6):
                packet, _ = candidate.encode(rgba, depth, team, origin, compression_level=level)
                assert packet[:16] == default[:16]
                assert zlib.decompress(packet[16:], -15) == zlib.decompress(default[16:], -15)
                level_bytes[str(level)] = len(packet)
            rows.append(dict(path=str(path.resolve()), sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                covered_values=int(values.size), old_incorrect_codes=count, compression_level_bytes=level_bytes,
                default6_matches_explicit6=True, default6_matches_saved_f64=bool(expected_packets)))
    return dict(schema="cat-native-packet-actual-fraction-oracle/1", covered_values=int(total), old_incorrect_codes=changed,
        exact_fraction_matches=True, source_sha256=hashlib.sha256((HERE/"native_packet.py").read_bytes()).hexdigest(),
        control_sha256=hashlib.sha256(control_path.read_bytes()).hexdigest(), raw_inputs=rows,
        compression_payloads_identical_all_levels=True, default6_saved_packet_matches=sum(r["default6_matches_saved_f64"] for r in rows),
        limits="Source rounding only. Whole-model physical reference, all components/facings/actions and integration remain unqualified.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--actual-evidence", type=Path)
    parser.add_argument("--evidence-out", type=Path)
    parser.add_argument("--expected-f64-receipt", type=Path)
    args, remaining = parser.parse_known_args()
    tests = unittest.main(argv=[sys.argv[0]]+remaining, exit=False)
    if not tests.result.wasSuccessful():
        raise SystemExit(1)
    if args.actual_evidence:
        proof = actual_evidence(args.actual_evidence.resolve(), args.expected_f64_receipt.resolve() if args.expected_f64_receipt else None)
        if args.evidence_out:
            with args.evidence_out.open("x", encoding="utf-8") as stream:
                json.dump(proof, stream, indent=2, allow_nan=False)
                stream.write("\n")
        print(json.dumps({k: proof[k] for k in ("covered_values", "old_incorrect_codes", "exact_fraction_matches")}))
