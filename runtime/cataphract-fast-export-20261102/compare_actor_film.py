"""Compare the same closed Cataphract film without decoding an entire bank."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import zipfile

from native_packet_read import decode

FIELDS = {"rgba": 4, "aid": 1, "weight": 1, "team": 1}
MAX_HDR_FILE_BYTES = 29 * 2**20


def checked_packet(root, row):
    path = (root / row["file"]).resolve()
    size = row["bytes"]
    if not path.is_relative_to(root) or type(size) is not int or not 16 <= size <= 256 * 1024:
        raise ValueError("Unexpected Cataphract film packet path or extent")
    with path.open("rb") as stream:
        packet = stream.read(size + 1)
    if len(packet) != size or sha256(packet).hexdigest() != row["sha256"]:
        raise ValueError("Cataphract film packet identity changed")
    return decode(packet)


def read_film(root):
    path = root / "CATALOGUE_SLICE.json"
    with path.open("rb") as stream:
        report = stream.read(2 * 2**20 + 1)
    if len(report) > 2 * 2**20:
        raise ValueError("Film receipt exceeds its worker limit")
    value = json.loads(report)
    if (value["complete"] is not True or value["complete_bank"] is not False
            or value["phase"] != 96 or value["render_calls"] != 1 or value["expected_views"] != 11
            or not value["native_sampling"]["verified"] or value["errors"] or value["cleanup_errors"]
            or value["input_files_before"] != value["input_files_after"]
            or any(value[key]["complete"] is not True or value[key]["remaining_owned_ids"] != 0
                   for key in ("pool_cleanup", "source_cleanup"))):
        raise ValueError("Complete and input-preserving 11-view actor film required")
    by_view = {(row["case"], row["face"]): row for row in value["packets"]}
    if len(value["packets"]) != 11 or len(by_view) != 11:
        raise ValueError("Film packet coverage differs")
    return value, by_view, sha256(report).hexdigest()


def checked_hdr(root, report):
    """Validate each stored NPY header before hashing its actual pixel bytes."""
    from numpy.lib import format as npy

    recorded = report["raw_hdr"]
    width, height = (report["first_plan"][key] for key in ("width", "height"))
    if (recorded["file"] != "FILM0_HDR.npz" or set(recorded["fields"]) != FIELDS.keys()
            or recorded["top_down"] is not True or recorded["unquantized"] is not True
            or type(width) is not int or type(height) is not int or not 0 < width * height <= 2**20
            or width <= 0 or height <= 0):
        raise ValueError("Unexpected native HDR film archive or dimensions")
    file = root / recorded["file"]
    result = {}
    with file.open("rb") as stream:
        file_bytes = os.fstat(stream.fileno()).st_size
        if (not 0 < file_bytes <= MAX_HDR_FILE_BYTES or file_bytes != recorded["bytes"]
                or sha256_file(stream) != recorded["sha256"]):
            raise ValueError("HDR film archive identity changed")
        with zipfile.ZipFile(stream) as archive:
            members = archive.infolist()
            if (len(members) != len(FIELDS) or {entry.filename for entry in members} !=
                    {name + ".npy" for name in FIELDS}):
                raise ValueError("HDR film archive must contain the four original fields")
            for entry in members:
                name = entry.filename[:-4]
                channels = FIELDS[name]
                rows = recorded["fields"][name]
                shape = (height, width, channels) if channels > 1 else (height, width)
                size = width * height * channels * 4
                if (entry.compress_type != zipfile.ZIP_STORED or not size < entry.file_size <= size + 4096
                        or rows["bytes"] != size or rows["shape"] != list(shape) or rows["dtype"] != "<f4"):
                    raise ValueError("HDR field gets a different extent, shape or type")
                with archive.open(entry) as field:
                    version = npy.read_magic(field)
                    if version != (1, 0):
                        raise ValueError("The original stored NPY format is required")
                    actual_shape, fortran, dtype = npy.read_array_header_1_0(field, max_header_size=4096)
                    if actual_shape != shape or fortran or dtype.str != "<f4" or entry.file_size != field.tell() + size:
                        raise ValueError("HDR field header differs from its declared raster")
                    result[name] = sha256_file(field)
                    if result[name] != rows["sha256"]:
                        raise ValueError("Actual HDR field bytes differ from the worker receipt")
    return result


def sha256_file(stream):
    digest = sha256()
    for chunk in iter(lambda: stream.read(2**20), b""):
        digest.update(chunk)
    return digest.hexdigest()


def matched_read_policies(uncached, cached):
    for mode, receipt in (("uncached", uncached), ("cached", cached)):
        guard = receipt["canonical_verification"]
        if (receipt.get("film_payload_verification") != mode or guard["calls"] != 6
                or guard["guards_skipped"] != 0 or len(guard["rows"]) != 6
                or any(row["ordinal"] != i or row["complete"] is not True
                       for i, row in enumerate(guard["rows"], 1))):
            raise ValueError("Each arm must attest its expected policy and six complete source checks")
    if (uncached["source_ref"] != cached["source_ref"]
            or uncached["source_files"] != cached["source_files"]
            or uncached["gpu_selection"] != cached["gpu_selection"]):
        raise ValueError("Matched film arms must use the same committed sources and device")


def compare_actor_film(baseline, candidate, *, matched_payload_policies=False):
    baseline, candidate = baseline.resolve(), candidate.resolve()
    if baseline == candidate:
        raise ValueError("Use distinct actor runs")
    old, old_packets, old_sha = read_film(baseline)
    new, new_packets, new_sha = read_film(candidate)
    if matched_payload_policies:
        matched_read_policies(old, new)
    shared = ("first_plan", "input_files_before", "render_policy", "original_plan_sha256")
    if old_packets.keys() != new_packets.keys() or any(old[key] != new[key] for key in shared):
        raise ValueError("Actor source, camera plan, settings, or views differ")
    decoded = []
    for view in sorted(old_packets):
        left, right = checked_packet(baseline, old_packets[view]), checked_packet(candidate, new_packets[view])
        decoded.append(dict(case=view[0], facing=view[1], header_exact=left[0] == right[0],
                            fields_exact=left[1] == right[1]))
    old_hdr, new_hdr = checked_hdr(baseline, old), checked_hdr(candidate, new)
    raw = {name: old_hdr[name] == new_hdr[name] for name in FIELDS}
    return dict(baseline_sha256=old_sha, candidate_sha256=new_sha,
                exact_packets=all(row["header_exact"] and row["fields_exact"] for row in decoded),
                packets=decoded, raw_film_field_hashes_equal=raw,
                baseline_canonical_seconds=old["canonical_verification"]["seconds"],
                candidate_canonical_seconds=new["canonical_verification"]["seconds"],
                bank_credit=False, installation_credit=False)


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--matched-payload-policies", action="store_true",
                        help="Require the uncached arm followed by the cached arm of the same source")
    args = parser.parse_args()
    result = compare_actor_film(args.baseline, args.candidate,
                                matched_payload_policies=args.matched_payload_policies)
    print(json.dumps(result, indent=2))
    return 0 if result["exact_packets"] and all(result["raw_film_field_hashes_equal"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
