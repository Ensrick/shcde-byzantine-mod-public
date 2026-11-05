"""Materialize only retained lance_walk96 packets; no rendering/comparison.

The bank remains partial. A complete 640-record reference manifest describes
this one stored phase, not a fresh capture, candidate, or quality/speed result.
"""
import argparse
import ctypes
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PILOT = ROOT / "runtime/cataphract-low-memory-pilot-20261029"
FROZEN = ROOT / "art/cataphract/production/full_variants_20261028"
CONFIG = ROOT / "art/cataphract/review/sprite_pilot_r96/sprite_config.json"
EXCEPTIONS = ROOT / "art/cataphract/review/variant_fit_finish_r114/shield_exception_receipt_C.json"
CORE = "826179ba507e59334417179da7214797dd2d8a75"
POLICY_REF = "e9210c0c928fecb132ffac1bead78d7116cf19d7"
COMPARATOR_REF = "50f4023709dc20fdbf05a8651b33ff02056feecf"
PRODUCTION_REF = "b3b3269eddacc85091784d0eda7616125e156d7b"
DLL_SHA = "6d64b96ecfd58b6e46ba0ecb18df580b78fa0f1a57a76d3048f403351949c562"
POLICY_SHA = "9de1f68c4306a93e17fef15f769e96b54cb6b1aadd63b856be833282065a1e30"
RECIPE_SHA = "f2c3d3617a10d5819e476078a1378b09c8dcca92d5a8f3bf1dd1e92aecaced89"
PROGRESS_SHA = "86725d04f8a3c7e908c831d9c96139f815c6ebe97e2cfb2e4b1414258a766bd1"
ENCODED_LIMIT = 32 * 2**20
ALLOCATED_LIMIT = 64 * 2**20
JSON_LIMIT = 2 * 2**20
RESERVE = 100 * 2**30
NAME = re.compile(r"[A-Za-z0-9_]{1,99}\Z")


def need(value, message):
    if not value:
        raise ValueError(message)


def read_json(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            need(key not in result, "Duplicate JSON property: " + key)
            result[key] = value
        return result
    path = Path(path)
    need(0 < path.stat().st_size <= JSON_LIMIT, "Bounded JSON required: " + str(path))
    with path.open("rb") as stream:
        raw = stream.read(JSON_LIMIT + 1)
    need(0 < len(raw) <= JSON_LIMIT, "Bounded JSON required: " + str(path))
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)


def load_reference():
    need(sys.flags.optimize == 0, "Existing authoritative reader requires Python assertions enabled")
    spec = importlib.util.spec_from_file_location("cat_retained_bank_reference", PILOT / "reference.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def committed(path, source):
    path = Path(path).resolve()
    need(path.is_relative_to(ROOT), "Source escapes repository")
    raw = subprocess.check_output(["git", "-C", str(ROOT), "show", source + ":" + path.relative_to(ROOT).as_posix()])
    need(path.read_bytes().replace(b"\r\n", b"\n") == raw,
         "Source differs from committed bytes: " + str(path))
    return hashlib.sha256(raw).hexdigest()


def parts(catalog, exceptions):
    """Derive original case names from its frozen catalog/exception receipt."""
    need(catalog["styles"] == ["lamellar", "scale"] and
         catalog["finishes"] == ["steel", "fire_gilded"], "Original core domain changed")
    coats = [row["key"] for row in catalog["coats"]]
    need(coats == ["Bay", "Black", "IronGrey", "Chestnut", "Palomino", "White"], "Original coat domain changed")
    shields = catalog["shields"]
    need(len(shields) == 23 and [row["index"] for row in shields] == list(range(23)) and
         len({row["key"] for row in shields}) == 23, "Original shield identities changed")
    yellow = {row["key"] for row in exceptions["rows"] if row["color"] == "Yellow"}
    need(len(yellow) == 14 and yellow <= {row["key"] for row in shields}, "Original Yellow domain changed")
    result = [f"core_{style}_{finish}{suffix}" for style in catalog["styles"]
              for finish in catalog["finishes"] for suffix in ("", "_black")]
    result += ["horse_" + key for key in coats]
    for row in shields:
        key = f'shield_{row["index"]:02d}'
        result += [key, key + "_black"] + ([key + "_yellow"] if row["key"] in yellow else [])
    result += [f"shadow_{style}_{shape}" for style in catalog["styles"]
               for shape in ("almond_kite", "sentinel_round", "long_kite")]
    need(len(result) == len(set(result)) == 80 and all(NAME.fullmatch(key) for key in result), "Exact safe80-part domain required")
    return tuple(sorted(result))


def output_path(value):
    path = Path(value).resolve()
    work = (ROOT / "_work").resolve()
    need(path.drive.casefold() == "c:" and path.is_relative_to(work) and path != work,
         "Output must be a new owned C: repository work directory")
    need(not path.exists() and path.parent.is_dir(), "Output must not exist and its owned parent must exist")
    return path


def allocation_unit(path):
    """Use actual C: allocation units; refuse an unmeasured filesystem."""
    need(sys.platform == "win32", "Windows allocation evidence required")
    sectors, size, free, total = (ctypes.c_ulong() for _ in range(4))
    ok = ctypes.windll.kernel32.GetDiskFreeSpaceW(str(Path(path).anchor), ctypes.byref(sectors),
        ctypes.byref(size), ctypes.byref(free), ctypes.byref(total))
    need(ok and sectors.value > 0 and size.value > 0, "Cannot measure output allocation unit")
    return sectors.value * size.value


def encoded_json(value):
    raw = (json.dumps(value, indent=2, allow_nan=False) + "\n").encode("utf-8")
    need(len(raw) <= JSON_LIMIT, "Reference metadata exceeds2MiB")
    return raw


class FrozenBankReference:
    def __init__(self, bank, policy, out, source_ref):
        self.bank, self.policy = Path(bank).resolve(), Path(policy).resolve()
        self.out, self.source_ref = Path(out), source_ref
        self.ref = load_reference()

    def source_proof(self):
        need(re.fullmatch(r"[0-9a-f]{40}", self.source_ref) is not None, "Exact committed source reference required")
        sources = [HERE / "bank_reference.py", HERE / "test_bank_reference.py", PILOT / "reference.py"]
        for path in sources:
            committed(path, self.source_ref)
        for name in ("Program.cs", "Comparator.csproj", "README.md", "test_comparator.py"):
            path = PILOT / "comparison" / name
            committed(path, COMPARATOR_REF); sources.append(path)
        for name in ("NativeLayer.cs", "NativeAssets.cs", "AppearanceState.cs"):
            path = ROOT / "runtime/cataphract-test/full-variants-v1" / name
            committed(path, PRODUCTION_REF); sources.append(path)
        dll = PILOT / "comparison/bin/Release/net9.0/Comparator.dll"
        need(self.ref.sha(dll) == DLL_SHA, "Qualified maintained comparator binary changed")
        sources.append(dll)
        for path in (CONFIG, EXCEPTIONS):
            committed(path, CORE); sources.append(path)
        recipe = read_json(self.bank / "recipe.json")
        self.ref.frozen_sources(recipe)
        sources += [FROZEN / name for name in recipe["recipe_sha256"]]
        sources.append(FROZEN / "inputs.json")
        return sources

    def streams(self):
        keys = parts(read_json(FROZEN / "inputs.json"), read_json(EXCEPTIONS))
        data_files, index_files = list(self.bank.glob("*.bin.partial")), list(self.bank.glob("*.idx.partial"))
        need(len(data_files) == len(index_files) == 80, "Exact all80 data/index stream names required")
        data = {path.name[:-12]: path for path in data_files}
        indexes = {path.name[:-12]: path for path in index_files}
        need(set(data) == set(indexes) == set(keys), "Exact all80 data/index stream names required")
        paths = []
        for key in keys:
            need(data[key].resolve().parent == self.bank and indexes[key].resolve().parent == self.bank and
                 indexes[key].stat().st_size == 103 * 8 * 44, "Original index extent/path changed")
            paths += [data[key], indexes[key]]
        return keys, data, indexes, paths

    def plan(self):
        folder, ref = self.bank, self.ref
        need(folder.name == "lance_walk" and not (folder / "receipt.json").exists(), "Only retained partial lance_walk bank supported")
        recipe_path, progress_path = folder / "recipe.json", folder / "progress.json"
        recipe, progress, policy = (read_json(path) for path in (recipe_path, progress_path, self.policy))
        need(ref.sha(recipe_path) == RECIPE_SHA and ref.sha(progress_path) == PROGRESS_SHA and
             ref.sha(self.policy) == POLICY_SHA, "Original recipe/progress/phase96 policy pin changed")
        catalog = read_json(FROZEN / "inputs.json")
        action = next(row for row in catalog["actions"] if row["action"] == "lance_walk")
        need(recipe["producer_commit"] == CORE and recipe["action"] == action and
             progress["producer_commit"] == CORE and progress["action"] == "lance_walk" and
             progress["complete"] is False and progress["phases_done"] == 103 and progress["phases_total"] == 128,
             "Original partial-bank metadata changed")
        need(policy["schema"] == "cat-low-memory-action-attempt/1" and policy["core"] == CORE and
             policy["source_ref"] == POLICY_REF and policy["action"] == "lance_walk" and
             policy["phase_begin"] == 96 and policy["phase_end"] == 97 and
             policy["implementation"] == "frozen-all-tiles-clean-cache-v1" and
             policy["loop_order"] == "phase-then-face-then-group" and
             policy["per_stream_slot"] == "phase*8+face", "Exact phase96 execution policy required")
        need(ref.pin(recipe_path) == policy["frozen_recipe"], "Policy recipe reference differs")
        policy_sources = []
        need(len(policy["source_files"]) == 8, "Original policy source proof incomplete")
        for name, digest in policy["source_files"].items():
            path = ROOT / name
            need(path.resolve().is_relative_to(ROOT) and path.suffix == ".py", "Invalid policy source path")
            raw = subprocess.check_output(["git", "-C", str(ROOT), "show", POLICY_REF + ":" + name])
            need(hashlib.sha256(raw).hexdigest() == digest, "Original policy committed source changed")
            policy_sources.append(dict(path=name, commit=POLICY_REF, sha256=digest))
        qualification = Path(policy["native_qualification"]["path"])
        need(ref.pin(qualification) == policy["native_qualification"], "Historical policy qualification reference changed")
        keys, data, indexes, stream_paths = self.streams()
        paths = [recipe_path, progress_path, self.policy, qualification] + stream_paths
        rows, total = [], 0
        for face in range(8):
            for key in keys:
                value = ref.packet(data[key], indexes[key], 96 * 8 + face, closed=False)
                magic = b"CSH1" if key.startswith("shadow_") else b"CLY1"
                need(value[:4] == magic, "Component/shadow packet magic differs: " + key)
                total += len(value)
                need(total <= ENCODED_LIMIT, "Encoded reference exceeds32MiB")
                name = f"lance_walk_p96_f{face}_{key}" + (".csh" if magic == b"CSH1" else ".cly")
                rows.append(dict(action="lance_walk", phase=96, face=face, part=key, file=name,
                    bytes=len(value), sha256=hashlib.sha256(value).hexdigest()))
        need(len(rows) == 640 and len({r["file"].casefold() for r in rows}) == 640, "Exact640 distinct packet identities required")
        canvas = read_json(CONFIG)["canvas"]
        need(canvas["width"] == canvas["height"] == 384 and canvas["pivot_px"] == [192, 144], "Original canvas changed")
        return dict(rows=rows, total=total, keys=keys, paths=paths, data=data, indexes=indexes,
                    policy_sources=policy_sources)

    def run(self):
        started = time.perf_counter()
        out = output_path(self.out)
        need(self.bank == (ROOT / "_work/cataphract-full-variants-20261028/bank_measured_pilot_1/lance_walk").resolve(),
             "Only the preserved original lance_walk bank is supported")
        need(self.ref.sha(self.policy) == POLICY_SHA, "Original phase96 policy pin changed")
        sources = self.source_proof()
        # Hash every original bank/data/index and provenance file before reading
        # selected packets. Never open a writer/resume API on the bank.
        _, _, _, bank_paths = self.streams()
        paths = sources + bank_paths + [self.bank / "recipe.json", self.bank / "progress.json", self.policy]
        policy = read_json(self.policy)
        paths.append(Path(policy["native_qualification"]["path"]))
        paths = sorted(set(path.resolve() for path in paths))
        before = [self.ref.pin(path) for path in paths]
        plan = self.plan()
        need(set(p.resolve() for p in plan["paths"]) <= set(paths), "Unpinned plan dependency")
        unit = allocation_unit(out.parent)
        # Includes two bounded metadata files, directory allocation and each
        # packet rounded independently to the measured filesystem cluster.
        rounded = lambda n: ((n + unit - 1) // unit) * unit
        allocated = sum(rounded(row["bytes"]) for row in plan["rows"]) + 2 * rounded(JSON_LIMIT) + 4 * unit
        need(allocated <= ALLOCATED_LIMIT, "Predicted allocated reference exceeds64MiB")
        need(shutil.disk_usage(out.parent).free >= RESERVE + ALLOCATED_LIMIT, "C:100GiB working reserve required")
        out.mkdir()
        for row in plan["rows"]:
            key = row["part"]
            value = self.ref.packet(plan["data"][key], plan["indexes"][key], 768 + row["face"], closed=False)
            need(len(value) == row["bytes"] and hashlib.sha256(value).hexdigest() == row["sha256"], "Packet changed since preflight")
            with (out / row["file"]).open("xb") as stream:
                stream.write(value)
        after = [self.ref.pin(path) for path in paths]
        need(after == before, "Original source/artifact/recipe/policy/index bytes changed during extraction")
        for row in plan["rows"]:
            actual = self.ref.pin(out / row["file"])
            need(actual["bytes"] == row["bytes"] and actual["sha256"] == row["sha256"], "Extracted output checksum mismatch")
        need(set(path.resolve() for path in self.source_proof()) == set(path.resolve() for path in sources),
             "Committed source proof dependency set changed")
        manifest = dict(schema="cat-low-memory-packets/1", directory=str(out), synthetic=False,
            scenarios=[dict(action="lance_walk", phases=[96], width=384, height=384, groundY=240)],
            packets=plan["rows"], core=CORE, source_ref=self.source_ref,
            provenance=dict(kind="original-retained-bank-reference-only", bank=str(self.bank), bank_partial=True,
                bank_phases_done=103, selected_phase=96, slot_rule="phase*8+face", source_policy=str(self.policy),
                reference_packets=640, freshly_rendered_packets=0, candidate_packets=0,
                quality_qualified=False, performance_qualified=False,
                limits="Stored half RGBA/team and u16-mm depth plus six real shadows. No new render, same-film/RNG/lobe proof, candidate comparison or full-bank qualification."))
        receipt = dict(schema="cat-frozen-bank-reference/1", complete=True, source_ref=self.source_ref,
            packet_count=640, encoded_bytes=plan["total"], allocation_unit_bytes=unit,
            predicted_allocated_upper_bytes=allocated, encoded_limit_bytes=ENCODED_LIMIT,
            allocated_limit_bytes=ALLOCATED_LIMIT, before=before, after=after, inputs_exact=True,
            policy_committed_sources=plan["policy_sources"], native_or_comparator_executions=0,
            bank_written=False, elapsed_seconds=time.perf_counter() - started,
            manifest_sha256=hashlib.sha256(encoded_json(manifest)).hexdigest())
        # A failed/partial extraction has no manifest or successful receipt.
        manifest_raw, receipt_raw = encoded_json(manifest), encoded_json(receipt)
        with (out / "manifest.json").open("xb") as stream:
            stream.write(manifest_raw)
        need(self.ref.sha(out / "manifest.json") == receipt["manifest_sha256"], "Published manifest checksum mismatch")
        with (out / "REFERENCE_RECEIPT.json").open("xb") as stream:
            stream.write(receipt_raw)
        return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bank", required=True, type=Path, help="Original partial lance_walk directory")
    parser.add_argument("--policy", required=True, type=Path, help="Retained e921 phase96 POLICY_PROGRESS.json")
    parser.add_argument("--out", required=True, type=Path, help="New owned C: repository _work directory")
    parser.add_argument("--source-ref", required=True)
    args = parser.parse_args()
    result = FrozenBankReference(args.bank, args.policy, args.out, args.source_ref).run()
    print(json.dumps({key: result[key] for key in ("complete", "packet_count", "encoded_bytes", "predicted_allocated_upper_bytes", "elapsed_seconds")}))


if __name__ == "__main__":
    main()
