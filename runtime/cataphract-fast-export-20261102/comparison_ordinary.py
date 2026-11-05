"""Default-OFF ordinary-versus-exact diagnostic overlay; no process authority.

Only composition_quality_probe's explicitly authorized diagnostic mode uses
this overlay. Source pins, Job/resources, tools and gates remain with that worker.
The fixed left is ordinary045009 and both arms use the same48 old shadows.
"""
from dataclasses import replace
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
FAST = ROOT/"runtime/cataphract-fast-export-20261102"
sys.path.insert(0, str(FAST))
import composition_quality_probe as q

q.need(Path(q.__file__).resolve() == FAST/"composition_quality_probe.py", "Wrong quality helper")
OFF = q.WORK/"actor_phase_20261105T045009Z/numeric/CATALOGUE_PHASE.json"
OFF_SUPERVISION = OFF.parent.parent/"SUPERVISION.json"
OFF_SHA = "9310be888a175de97a71c57770fea35d79162bfdc073aea4a61b1852df6f6837"
OFF_SUPERVISION_SHA = "df65025f78579b9e482aaef38e5e57786b546eae6878d1cf6e71c746ca2ce998"
OFF_SOURCE = "401b5f35e05ed7805d43d3fd801ec1d82dd58891"
OFF_WORKER = "4de66b9be04d6273dd105da9901b4bc5ead546aedbdc42adb2f6da50842dff2e"


def validate_finite_variant(on, argv):
    preserve = on.get("preserve_geometry_cohorts_requested", False)
    enabled = on.get("preserve_geometry_cohorts_enabled", False)
    q.need(type(preserve) is bool and type(enabled) is bool and enabled is preserve
        and argv.count("--preserve-geometry-cohorts") == int(preserve), "Explicit geometry mode/argv agreement required")
    expected = 237 if preserve else 188
    films = on.get("films", [])
    report = on.get("exact_tile_materials_report", {})
    q.need(on.get("exact_tile_materials_requested") is True and on.get("exact_tile_materials_enabled") is True
        and type(on.get("exact_material_film_proofs")) is int and on["exact_material_film_proofs"] == 24
        and len(films) == 24 and type(report.get("requested_derived_materials")) is int
        and report["requested_derived_materials"] == 145, "Only complete145-material interner variants permitted")
    for field, limit in (("derived_material_ids", 145), ("mesh_palette_cohorts", expected)):
        counts = [f.get(field) for f in films]
        q.need(all(type(n) is int and 0 < n <= limit for n in counts)
            and counts == sorted(counts) and counts[-1] == limit, "Finite material/geometry cohort counts differ")
    return dict(preserve_geometry_cohorts_requested=preserve, derived_materials=145, mesh_palette_cohorts=expected)


def replace_left_colors(overlay, rows, root, checkpoint):
    domain = {k for k in overlay.left if not k[1].startswith("shadow_")}
    shadows = {k: v for k, v in overlay.left.items() if k not in domain}
    pairs = [(r["face"], r["case"]) for r in rows]
    q.need(len(domain) == 592 and len(shadows) == 48 and len(pairs) == len(set(pairs)) == 592
        and set(pairs) == domain and set(overlay.left) == set(overlay.right), "Exact592+48 domain required")
    for row in rows:
        checkpoint(); key = row["face"], row["case"]
        path = q.checked_packet(root, row)
        overlay.files[str(path)] = (row["bytes"], row["sha256"])
        overlay.left[key] = (path, dict(overlay.left[key][1], bytes=row["bytes"], sha256=row["sha256"]))
    q.need(all(overlay.left[k] == overlay.right[k] == v for k, v in shadows.items()),
           "Identical shadow file/row identities required")
class OrdinaryAgainstExact(q.PacketOverlay):
    def __init__(self, candidate_recipe):
        q.need(type(candidate_recipe) is q.QualityCaseRecipe and candidate_recipe.full_color,
               "Existing immutable full-color recipe metadata required")
        # The immutable HOLD-approved recipe pins each candidate independently;
        # unchanged Recipe.validate binds its receipt, worker and supervision.
        q.need(q.quality_case_recipe.hexadecimal(candidate_recipe.source_ref, 40)
            and q.quality_case_recipe.hexadecimal(candidate_recipe.worker_sha256, 64), "Exact recipe source/worker identities required")
        q.need(candidate_recipe.fresh_path != OFF, "Separate candidate required")
        super().__init__(providers=dict(q.PROVIDERS), recipe=candidate_recipe)
        self.providers.update(ordinary=(OFF, OFF_SHA), ordinary_supervision=(OFF_SUPERVISION, OFF_SUPERVISION_SHA))
        self.diagnostic = dict(diagnostic_only=True, promotable=False, historical_acceptance=False,
            ordinary_receipt=str(OFF), ordinary_sha256=OFF_SHA,
            candidate=candidate_recipe.identity, color_packets_per_arm=592,
            identical_reused_shadows_per_arm=48, packet_pairs=640, compositions=13248,
            source_assets_original_materials_and_production_consumer_modified=False)

    def load(self, checkpoint=lambda: None):
        # Preserve all fixed historical domain/shadow and candidate validators.
        # Extra ordinary providers are SHA/size-pinned by this unchanged load.
        super().load(checkpoint)
        off = q.read_json(OFF)
        off_supervision = q.read_json(OFF_SUPERVISION)
        on = q.read_json(self.recipe.fresh_path, limit=2*q.MAX_REPORT_BYTES)
        domain = {key for key in self.left if not key[1].startswith("shadow_")}
        # Pure validator reuse, not from_hold(), renew(), or approval fabrication.
        off_case = replace(self.recipe, fresh_path=OFF, fresh_sha256=OFF_SHA,
            supervision_path=OFF_SUPERVISION, supervision_sha256=OFF_SUPERVISION_SHA,
            source_ref=OFF_SOURCE, worker_sha256=OFF_WORKER)
        off_case.validate(off, off_supervision, domain, q.FRESH)
        q.need(off.get("exact_tile_materials_requested") is False
               and off.get("exact_tile_materials_enabled") is False, "Closed OFF case required")
        q.need(on.get("exact_tile_materials_requested") is True
               and on.get("exact_tile_materials_enabled") is True
               and type(on.get("exact_material_film_proofs")) is int
               and on["exact_material_film_proofs"] == 24, "Actual ON activation/24 proofs required")
        q.need(off["input_files_before"] == on["input_files_before"]
               and off["original_plan_sha256"] == on["original_plan_sha256"], "Same sealed inputs/layout required")
        for value in (off, on):
            q.need(all(value.get(k) is False for k in
                ("installed", "production_csharp_manifest", "original_actor_reconstructed")),
                "Diagnostic protection flags required")
            shadow = value.get("companion_shadow_reference", {})
            q.need(Path(shadow.get("file", "")).resolve() == self.providers["bank"][0].resolve()
                and shadow.get("sha256") == self.providers["bank"][1]
                and type(shadow.get("required_later")) is int and shadow["required_later"] == 48
                and shadow.get("copied_or_rendered") is False, "Same closed shadow companion required")
        reports = [on.get("exact_tile_materials_initial", {}), on.get("exact_tile_materials_report", {})]
        for film in on["films"]:
            proof = film.get("exact_material_records", {}).get("proof", {})
            q.need(proof.get("complete") is True and type(proof.get("checked_materials")) is int
                and proof["checked_materials"] == 412 and type(proof.get("original_ids_reassigned")) is int
                and proof["original_ids_reassigned"] == 0, "Original canonical IDs/records proof required")
            report = film.get("exact_tile_materials", {}); reports.append(report)
            q.need(type(film.get("derived_material_ids")) is int
                and film["derived_material_ids"] == report.get("requested_derived_materials"), "Derived cache contract changed")
        q.need(all(r.get("enabled") is True and r.get("complete_field_equality") is True
            and type(r.get("source_materials")) is int and r["source_materials"] == 412
            and type(r.get("original_ids_reassigned")) is int and r["original_ids_reassigned"] == 0
            for r in reports), "All material registry contracts required")
        argv = q.read_json(self.recipe.supervision_path)["argv"]
        q.need(argv.count("--exact-tile-materials") == 1
               and "--exact-tile-materials" not in off_supervision["argv"], "Actual supervised ON/OFF flags required")
        self.diagnostic["finite_variant"] = validate_finite_variant(on, argv)
        replace_left_colors(self, off["packets"], OFF.parent, checkpoint)
        self.bookend(checkpoint)
        return self

class DiagnosticRun(q.QualityRun):
    def run(self):
        result = super().run()
        result.update(diagnostic=self.overlay.diagnostic, promotable=False,
            quality_equivalence_verified=False, complete_fresh_phase=False, complete_bank=False,
            historical_quality_verified=False, installed=False)
        return result


if __name__ == "__main__":
    raise SystemExit("Only the authorized composition_quality_probe diagnostic mode may use this library.")
