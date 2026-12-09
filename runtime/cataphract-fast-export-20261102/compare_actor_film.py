"""Compare the same closed Cataphract film without decoding an entire bank."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from native_packet_read import decode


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
            or value["input_files_before"] != value["input_files_after"]):
        raise ValueError("Complete and input-preserving 11-view actor film required")
    by_view = {(row["case"], row["face"]): row for row in value["packets"]}
    if len(value["packets"]) != 11 or len(by_view) != 11:
        raise ValueError("Film packet coverage differs")
    return value, by_view, sha256(report).hexdigest()


def compare_actor_film(baseline, candidate):
    baseline, candidate = baseline.resolve(), candidate.resolve()
    if baseline == candidate:
        raise ValueError("Use distinct actor runs")
    old, old_packets, old_sha = read_film(baseline)
    new, new_packets, new_sha = read_film(candidate)
    shared = ("first_plan", "input_files_before", "render_policy", "original_plan_sha256")
    if old_packets.keys() != new_packets.keys() or any(old[key] != new[key] for key in shared):
        raise ValueError("Actor source, camera plan, settings, or views differ")
    decoded = []
    for view in sorted(old_packets):
        left, right = checked_packet(baseline, old_packets[view]), checked_packet(candidate, new_packets[view])
        decoded.append(dict(case=view[0], facing=view[1], header_exact=left[0] == right[0],
                            fields_exact=left[1] == right[1]))
    raw = {name: old["raw_hdr"]["fields"][name]["sha256"] == new["raw_hdr"]["fields"][name]["sha256"]
           for name in ("rgba", "aid", "weight", "team")}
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
    args = parser.parse_args()
    result = compare_actor_film(args.baseline, args.candidate)
    print(json.dumps(result, indent=2))
    return 0 if result["exact_packets"] and all(result["raw_film_field_hashes_equal"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
