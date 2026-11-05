"""Immutable metadata for exactly two finite phase96 comparison cases.

This pure file reader grants no process authority. Production must first and
again before C# entry validate canonical HOLD/WorkEnvelope authority. Recipes
cannot select tools, baselines, thresholds, budgets or execution arguments.
"""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import stat

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT/"_work/cataphract-fast-export-20261102"
IDS = frozenset(("slice11-phase96", "phase592-phase96"))
KEYS = frozenset(("schema", "recipeId", "freshReceipt", "freshReceiptSha256",
    "supervisionSha256", "sourceRef", "workerSha256"))
PLAN_SHA = "57f59c866306a7b86c97c0adb6400894abaadda3621c61b055dacb6ecb11a7c4"
MAX_RECIPE_BYTES = 32768


def need(value, message):
    if not value: raise ValueError(message)


def hexadecimal(value, length):
    return type(value) is str and re.fullmatch("[0-9a-f]{"+str(length)+"}", value) is not None


def no_reparse(path):
    for item in (path, *path.parents):
        if item.exists():
            info = item.lstat()
            need(not stat.S_ISLNK(info.st_mode) and not getattr(info, "st_file_attributes", 0) & 0x400,
                "Recipe/input reparse boundary forbidden")


def bounded_bytes(path):
    no_reparse(path)
    with path.open("rb") as stream: raw = stream.read(MAX_RECIPE_BYTES+1)
    need(0 < len(raw) <= MAX_RECIPE_BYTES, "Bounded recipe extent required")
    return raw


def unique(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "Duplicate recipe JSON field")
        result[key] = value
    return result


@dataclass(frozen=True)
class QualityCaseRecipe:
    recipe_id: str
    recipe_sha256: str
    recipe_path: Path
    fresh_path: Path
    fresh_sha256: str
    supervision_path: Path
    supervision_sha256: str
    source_ref: str
    worker_sha256: str

    @classmethod
    def from_hold(cls, hold, *, work=WORK):
        need(type(hold) is dict and hold.get("schema") == "cat-export-resource-safety-hold/1"
            and hold.get("active") is False, "Canonical released HOLD required for recipe")
        authority = hold.get("qualityCase")
        need(type(authority) is dict and set(authority) == {"recipeId", "sha256"}
            and type(authority["recipeId"]) is str and authority["recipeId"] in IDS
            and hexadecimal(authority["sha256"], 64), "Exact reviewed recipe ID/SHA authority required")
        case, digest = authority["recipeId"], authority["sha256"]
        path = work/"quality_recipes"/(case+"-"+digest+".json")
        raw = bounded_bytes(path)
        need(hashlib.sha256(raw).hexdigest() == digest, "Approved recipe bytes changed")
        value = json.loads(raw, object_pairs_hook=unique,
            parse_constant=lambda value: (_ for _ in ()).throw(ValueError("Nonfinite recipe JSON")))
        need(type(value) is dict and set(value) == KEYS and value["schema"] == "cat-quality-case-recipe/1"
            and value["recipeId"] == case and hexadecimal(value["freshReceiptSha256"], 64)
            and hexadecimal(value["supervisionSha256"], 64) and hexadecimal(value["sourceRef"], 40)
            and hexadecimal(value["workerSha256"], 64), "Strict fixed-case recipe fields required")
        prefix, filename = ("actor_phase", "CATALOGUE_PHASE.json") if case == "phase592-phase96" else ("actor_slice", "CATALOGUE_SLICE.json")
        relative = value["freshReceipt"]
        need(type(relative) is str and re.fullmatch(prefix+r"_\d{8}T\d{6}Z/numeric/"+re.escape(filename), relative),
            "Trusted same-run relative case receipt path required")
        fresh = work/relative; supervision = fresh.parent.parent/"SUPERVISION.json"
        for source in (fresh, supervision):
            no_reparse(source)
            need(source.resolve().is_relative_to(work.resolve()) and source.is_file(), "Existing trusted case receipt required")
        return cls(case, digest, path.resolve(), fresh.resolve(), value["freshReceiptSha256"], supervision.resolve(),
            value["supervisionSha256"], value["sourceRef"], value["workerSha256"])

    @property
    def full_color(self): return self.recipe_id == "phase592-phase96"

    @property
    def count(self): return 592 if self.full_color else 11

    @property
    def identity(self):
        return dict(recipeId=self.recipe_id, sha256=self.recipe_sha256, file=str(self.recipe_path),
            sourceRef=self.source_ref, workerSha256=self.worker_sha256)

    @property
    def coverage(self):
        return dict(fresh_color_packets=self.count, reused_color_packets=592-self.count, reused_shadow_packets=48,
            reused_companions=640-self.count, fresh_faces=list(range(8)) if self.full_color else [0, 7],
            fresh_shadow_packets=0, total_packet_pairs=640, total_compositions=13248,
            fresh_influenced_compositions=13248 if self.full_color else 2346,
            companion_only_compositions=0 if self.full_color else 10902)

    def providers(self, fixed):
        return dict(fixed, fresh=(self.fresh_path, self.fresh_sha256),
            supervision=(self.supervision_path, self.supervision_sha256))

    def bookend(self):
        need(hashlib.sha256(bounded_bytes(self.recipe_path)).hexdigest() == self.recipe_sha256,
            "Immutable approved recipe bookend changed")

    def renew(self, hold):
        need(type(hold) is dict and hold.get("schema") == "cat-export-resource-safety-hold/1" and hold.get("active") is False
            and hold.get("qualityCase") == {"recipeId": self.recipe_id, "sha256": self.recipe_sha256},
            "Approved recipe authority revoked/switched")
        self.bookend()

    def validate(self, fresh, supervision, color_domain, slice_pairs):
        phase = self.full_color; renders = 24 if phase else 1
        indices = list(range(24)) if phase else [0]
        need(fresh.get("schema") == ("cat-catalogue-original-phase/1" if phase else "cat-catalogue-single-film/1")
            and fresh.get("complete") is True and fresh.get("experiment_complete") is True
            and fresh.get("errors") == fresh.get("cleanup_errors") == []
            and fresh.get("complete_phase") is False and fresh.get("complete_bank") is False
            and fresh.get("quality_equivalence_verified") is False and type(fresh.get("phase")) is int
            and fresh["phase"] == 96 and fresh.get("selected_plan_indices") == indices
            and all(type(i) is int for i in fresh["selected_plan_indices"])
            and type(fresh.get("render_calls")) is int and fresh["render_calls"] == renders
            and type(fresh.get("expected_views")) is int and fresh["expected_views"] == self.count
            and fresh.get("original_plan_sha256") == PLAN_SHA, "Exact successful case schema/layout/render scope required")
        need(fresh.get("source_ref") == self.source_ref, "Fresh case source reference differs from recipe")
        worker = "runtime/cataphract-fast-export-20261102/"+("catalogue_phase_probe.py" if phase else "catalogue_slice_probe.py")
        own = fresh.get("source_files", {}).get(worker, {})
        need(own.get("sha256") == self.worker_sha256, "Fresh case worker source identity differs")
        argv = supervision.get("argv", [])
        flags = ("--source-ref", "--python", "--out", "--start-token")
        need(type(argv) is list and all(type(value) is str for value in argv)
            and all(argv.count(flag) == 1 and argv.index(flag)+1 < len(argv) for flag in flags),
            "Unique qualified Supervisor worker/source/output/START arguments required")
        need(argv[argv.index("--source-ref")+1] == self.source_ref
            and Path(argv[argv.index("--python")+1]).resolve() == ROOT/worker,
            "Qualified same-worker/source Supervisor arguments required")
        need(Path(argv[argv.index("--out")+1]).resolve() == self.fresh_path.parent
            and Path(argv[argv.index("--start-token")+1]).resolve() == self.supervision_path.parent/"START",
            "Qualified same-run output/START Supervisor arguments required")
        source_rows = [r for r in supervision.get("sources", []) if Path(r.get("path", "")).resolve() == ROOT/worker]
        need(len(source_rows) == 1 and source_rows[0].get("sha256") == self.worker_sha256,
            "Supervisor worker pin differs from recipe")
        need(supervision.get("schema") == "cat-fast-pilot-supervision/1" and type(supervision.get("exitCode")) is int
            and supervision["exitCode"] == 0 and supervision.get("ownedJobCloseCompleted") is True
            and supervision.get("cleanupErrors") == [] and supervision.get("reason") is None
            and supervision.get("error") is None, "Case Supervisor closure required")
        guard = fresh.get("canonical_verification", {})
        need(type(guard.get("calls")) is int and guard["calls"] == 6 and type(guard.get("guards_skipped")) is int
            and guard["guards_skipped"] == 0 and len(guard.get("rows", ())) == 6
            and all(r.get("complete") is True for r in guard["rows"]), "All six completed canonical guards required")
        need(all(fresh.get(k, {}).get("complete") is True for k in ("backend", "pool_cleanup", "source_cleanup", "device_cleanup"))
            and type(fresh["backend"].get("calls")) is int and fresh["backend"]["calls"] == renders
            and fresh["backend"].get("manager_cleanup", {}).get("complete") is True
            and all(type(fresh[k].get("remaining_owned_ids")) is int and fresh[k]["remaining_owned_ids"] == 0
                for k in ("pool_cleanup", "source_cleanup"))
            and fresh["source_cleanup"].get("native_owner", {}).get("all_main_ids_users_and_incoming_exact") is True
            and fresh["source_cleanup"]["native_owner"].get("original_context_exact") is True
            and type(fresh["source_cleanup"]["native_owner"].get("remaining_owned_ids")) is int
            and fresh["source_cleanup"]["native_owner"]["remaining_owned_ids"] == 0,
            "Complete backend/pool/source/device ownership ACKs required")
        need(fresh.get("input_files_before", {}).get("complete") is True
            and fresh["input_files_before"] == fresh.get("input_files_after"), "Exact source input file bookends required")
        rows = fresh.get("packets", [])
        pairs = tuple((r["face"], r["case"]) for r in rows)
        need(len(rows) == self.count and len(set(pairs)) == self.count
            and (set(pairs) == set(color_domain) if phase else pairs == tuple(slice_pairs))
            and all(type(r["face"]) is int and type(r["phase"]) is int and r["phase"] == 96 for r in rows),
            "Exact fresh case color domain required")
        sampling = fresh.get("native_sampling", {})
        need(sampling.get("verified") is True, "Actual qualified native sampling proof required")
        if phase:
            films = fresh.get("films", [])
            need(fresh.get("complete_color_phase") is True and type(fresh.get("fresh_color_packets")) is int
                and fresh["fresh_color_packets"] == 592 and type(fresh.get("fresh_shadow_packets")) is int
                and fresh["fresh_shadow_packets"] == 0 and len(films) == 24
                and [r.get("index") for r in films] == list(range(24))
                and all(type(r.get("index")) is int and r.get("state") == "COMPLETE" for r in films)
                and all(type(r.get("packets")) is int and r["packets"] > 0
                    and r.get("native_job", {}).get("sequence") == r["index"]+1
                    and type(r["native_job"].get("render_calls")) is int and r["native_job"]["render_calls"] == 1
                    and type(r["native_job"].get("finish_calls")) is int and r["native_job"]["finish_calls"] == 1
                    and r["native_job"].get("errors") == [] for r in films)
                and sum(r["packets"] for r in films) == 592
                and sampling.get("render_calls") == 24 and sampling.get("samples_per_film") == 64,
                "Successful exact592-color/24-film phase required; no fallback")
        else: need(sampling.get("samples") == 64, "Original64-sample slice required")
