"""Compile both actual DDS readers against captured official encoder headers.

Only 128/148-byte prefixes and file lengths are read. Full payload hashes are
references to the partial conversion map, not recomputed by this header control.
The partial map and these checks do not establish final package quality acceptance.
"""
import argparse
import base64
import hashlib
import json
import struct
import subprocess
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_inputs(source):
    return {str(path.relative_to(source)).replace("\\", "/"): sha(path)
            for path in sorted(source.rglob("*")) if path.is_file()}


def run(command, log, expected=0):
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace")
    log.write_text(result.stdout + result.stderr, encoding="utf-8")
    if result.returncode != expected:
        raise RuntimeError(f"Exit {result.returncode}: {command}; see {log}")


def prefix_record(art, mapped, captured):
    relative = Path(mapped["target"])
    if relative.is_absolute() or ".." in relative.parts or relative.suffix.lower() != ".dds":
        raise RuntimeError("Invalid mapped DDS path.")
    path = (art / relative).resolve()
    path.relative_to(art)
    before = path.stat()
    with path.open("rb") as stream:
        prefix = stream.read(128)
        if len(prefix) != 128:
            raise RuntimeError(f"Truncated captured DDS header: {path}")
        if prefix[84:88] == b"DX10":
            prefix += stream.read(20)
            if len(prefix) != 148:
                raise RuntimeError(f"Truncated captured DX10 header: {path}")
    after = path.stat()
    identity = (before.st_size, before.st_mtime_ns)
    if identity != (after.st_size, after.st_mtime_ns):
        raise RuntimeError(f"DDS changed while reading prefix: {path}")
    header_sha = hashlib.sha256(prefix).hexdigest()
    if identity != (captured["bytes"], captured["mtimeNs"]) or header_sha != captured["headerSHA256"]:
        raise RuntimeError(f"Captured census identity changed: {path}")
    if mapped["newSHA256"] != captured["mappedPayloadFileSHA256NotRecomputed"]:
        raise RuntimeError(f"Census payload identity differs from partial map: {path}")
    depth, dimension, arrays = struct.unpack_from("<I", prefix, 24)[0], None, None
    if len(prefix) == 148:
        dimension = struct.unpack_from("<I", prefix, 132)[0]
        arrays = struct.unpack_from("<I", prefix, 140)[0]
    if depth != 1:
        raise RuntimeError(f"Actual encoder depth-one regression corpus changed: {path}")
    return {"path": mapped["target"], "full_path": str(path), "file_length": before.st_size,
            "mtime_ns": before.st_mtime_ns, "prefix_base64": base64.b64encode(prefix).decode("ascii"),
            "prefix_sha256": header_sha, "mapped_full_file_sha256_not_recomputed": mapped["newSHA256"],
            "width": mapped["dds"]["width"], "height": mapped["dds"]["height"],
            "depth": depth, "dimension": dimension, "array_size": arrays}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--original-header", required=True, type=Path)
    parser.add_argument("--candidate-root", required=True, type=Path)
    parser.add_argument("--census", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    source, original, candidate, census_path, out = [value.resolve() for value in
        (args.source, args.original_header, args.candidate_root, args.census, args.out)]
    if Path(__file__).resolve() != source / "tests/depth_header_checks.py":
        raise RuntimeError("Run the exact runner from the declared source inventory.")
    if out.exists():
        raise RuntimeError("Use a fresh isolated output directory.")
    out.mkdir(parents=True)
    inputs = source_inputs(source)
    original_sha, census_sha = sha(original), sha(census_path)
    original_bytes = original.read_bytes()
    corrected = source / "DdsHeader.cs"
    # The regression changes this predicate and comments only; no other guard is
    # relaxed by accepting the unused two-dimensional depth convention.
    normalized_original = b"\n".join(line.split(b"//", 1)[0].strip() for line in original_bytes.splitlines()
                                    if line.split(b"//", 1)[0].strip())
    normalized_corrected = b"\n".join(line.split(b"//", 1)[0].strip() for line in corrected.read_bytes().splitlines()
                                     if line.split(b"//", 1)[0].strip())
    if normalized_original.count(b"U32(data, 24) != 0") != 1 or normalized_corrected != normalized_original.replace(b"U32(data, 24) != 0", b"U32(data, 24) > 1"):
        raise RuntimeError("Reader correction exceeds the one authorized predicate.")
    census = json.loads(census_path.read_text(encoding="utf-8-sig"))
    if census["schema"] != "troop_dds_canonical_header_census/1" or census["headers"] != 983:
        raise RuntimeError("Unexpected canonical header census.")
    mapping_path = candidate / "mapping-partial.json"
    mapping_sha = sha(mapping_path)
    if mapping_sha != census["mapSHA256Before"] or mapping_sha != census["mapSHA256After"]:
        raise RuntimeError("Partial map differs from captured census.")
    mapping = json.loads(mapping_path.read_text(encoding="utf-8-sig"))
    captured = {record["target"]: record for record in census["records"]}
    if len(captured) != 983 or len(mapping["files"]) != 983 or {item["target"] for item in mapping["files"]} != set(captured):
        raise RuntimeError("Captured/map DDS coverage differs.")
    art = (candidate / "art").resolve()
    headers = [prefix_record(art, item, captured[item["target"]]) for item in mapping["files"]]
    inventory_path = out / "captured-headers.json"
    inventory_path.write_text(json.dumps({"schema": "troop_dds_depth_header_inputs/1", "headers": headers}, indent=2) + "\n", encoding="utf-8")
    inventory_sha = sha(inventory_path)
    runs = []
    for name, header, red in [("original-red", original, True), ("corrected-green", corrected, False)]:
        work = out / name
        work.mkdir()
        run(["dotnet", "build", str(source / "tests/DepthHeaderChecks.csproj"), "-c", "Release", "--nologo",
             f"-p:TestWork={work}", f"-p:HeaderSource={header}"], work / "build.log")
        dll = work / "bin/DepthHeaderChecks.dll"
        dll_sha = sha(dll)
        report_path = work / "report.json"
        run(["dotnet", str(dll), str(inventory_path), str(report_path), name], work / "checks.log", expected=1 if red else 0)
        report = json.loads(report_path.read_text(encoding="utf-8-sig"))
        if report["expected_red"] != red or report["passed"] == red or report["payload_bytes_read"] != 0:
            raise RuntimeError(f"Unexpected header control outcome: {name}")
        if red and (report["accepted"] != 0 or report["rejected"] != 983 or report["depth_errors"] != 983):
            raise RuntimeError("Original reader did not demonstrate the actual depth regression.")
        if not red and (report["accepted"] != 983 or report["rejected"] != 0 or len(report["negative_controls"]) < 80):
            raise RuntimeError("Corrected reader header/layout checks incomplete.")
        if sha(dll) != dll_sha:
            raise RuntimeError("Compiled header host changed during execution.")
        runs.append({"name": name, "expected_red": red, "passed": report["passed"], "checks": report["checks"],
                     "accepted": report["accepted"], "rejected": report["rejected"],
                     "header_source_sha256": sha(header), "host_dll_sha256": dll_sha,
                     "report": str(report_path.relative_to(out)).replace("\\", "/"), "report_sha256": sha(report_path)})
    after = [prefix_record(art, item, captured[item["target"]]) for item in mapping["files"]]
    if after != headers or source_inputs(source) != inputs or sha(original) != original_sha or sha(census_path) != census_sha or sha(mapping_path) != mapping_sha or sha(inventory_path) != inventory_sha:
        raise RuntimeError("Source, census, mapping or captured header identities changed during checks.")
    receipt = {"schema": "troop_dds_depth_header_checks/1", "passed": True, "runs": runs,
               "source_inputs": inputs, "source_and_header_identities_stable": True,
               "original_header_source": {"path": str(original), "sha256": original_sha},
               "corrected_header_source_sha256": sha(corrected),
               "canonical_census": {"path": str(census_path), "sha256": census_sha, "headers": 983},
               "partial_mapping": {"path": str(mapping_path), "sha256": mapping_sha, "complete": mapping["complete"]},
               "captured_header_inventory": {"path": inventory_path.name, "sha256": inventory_sha},
               "payload_bytes_read": 0, "header_bytes_per_corpus_visit": sum(len(base64.b64decode(item["prefix_base64"])) for item in headers),
               "full_payload_hashes_recomputed": False, "header_and_payload_bytes_rewritten": False,
               "final_package_or_pixel_quality_acceptance": False,
               "boundary": "Actual compiled header methods with declared TextureFormat enum; no Unity/SE/Pfim/game execution"}
    (out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": True, "runs": runs, "receipt": str(out / "receipt.json")}, indent=2))


if __name__ == "__main__":
    main()
