"""Draft, metadata-only corpus repair planner and bounded pure selection helpers.

This module does not encode, assemble, extract, publish or mutate a DDS. Its plan
is not a quality receipt. Execution/integration require separate reviewed code.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import stat
import zipfile
from collections import defaultdict
from pathlib import Path, PurePosixPath


SCHEMA = "troop_dds_corpus_repair_plan/1"
CENSUS_SCHEMA = "troop_dds_repair_generalization_metadata_census/1"
MAPPING_SCHEMA = "troop_dds_conversion/1"
COHORTS_SHA = "bb302e1e7b39fd74c09fdb31b136e04da993d7f712a6b6c5243df2b4bf8c9693"
CONTRACTS = {
    "codec": "e78316766594da52ed9b393b234e15fdb96494936541b1cb107801930fa6850f",
    "quality_source": "325b16559ba9a57d33f0f078b1391afbe42e03c28a5742ee888d3def029fa492",
    "gate_settings": "5e218c49d970e7aee298c7443ffbb0bbec5ebc7d56e5224353a72634db6843c3",
    "mask_channels_source": "102f366f88627ef72260ef2644f53e3f5de347a8f4fa7be6cbf9af490903e1f3",
    "official_encoder": "563d9eca9882207438fe9bf39a03802c987692360da86f1aacab361f40ba904c",
}
OFFICIAL_ALPHA_WEIGHTS = [1, 4, 8, 16, 32, 64]
ROLES = {"colour", "mask", "white-companion"}
SHA_RE = re.compile(r"[0-9a-f]{64}\Z")
FINAL_GATES = [
    "all original frame rows in every alias metadata table",
    "original straight-alpha black and white matte gates",
    "original paired-colour-alpha weighted mask R/G gates in every context",
    "supplementary mask B/A and raw original mask-alpha gates",
    "standing selector, page registry and white-companion pair gates",
    "unchanged physical/logical dimensions, coordinates, names, pivots and PPU",
    "independent complete actual DDS software decode and exact block proof",
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(value):
    require(isinstance(value, str) and SHA_RE.fullmatch(value), "invalid SHA256")
    return value


def relative(value):
    require(isinstance(value, str) and value and "\\" not in value and ":" not in value,
            "path must be a portable relative path")
    require(not value.startswith("/") and all(p not in ("", ".", "..") for p in value.split("/")),
            "unsafe relative path")
    require(str(PurePosixPath(value)) == value, "noncanonical relative path")
    return value


def integer(value, minimum=0):
    require(type(value) is int and value >= minimum, "invalid integer")
    return value


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def file_sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def read_json(path, expected_sha):
    data = Path(path).read_bytes()
    require(hashlib.sha256(data).hexdigest() == sha(expected_sha), "input SHA mismatch")
    return json.loads(data, object_pairs_hook=_unique_object,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError("nonfinite JSON")))


def validate_budget(first_configurations):
    require(isinstance(first_configurations, list) and len(first_configurations) == 3,
            "exactly three explicitly reviewed first-stage configurations required")
    normalized = []
    for config in first_configurations:
        require(set(config) == {"mode", "rotation", "indexSelector"}, "unexpected configuration fields")
        mode, rotation, selector = config["mode"], config["rotation"], config["indexSelector"]
        require(type(mode) is int and mode in (4, 5), "owned codec mode must be 4 or 5")
        require(type(rotation) is int and rotation in range(4), "invalid rotation")
        require(type(selector) is int and selector in (0, 1) and (mode == 4 or selector == 0),
                "invalid index selector")
        normalized.append(dict(config))
    require(len({canonical(c) for c in normalized}) == 3, "duplicate configuration")
    return {"configurations": normalized, "starts": 1, "iterations": 1,
            "escalation_requires_separate_explicit_budget": True,
            "suggested_escalation_evidence": {"starts": 6, "iterations": 8},
            "calibration_blocks": 32, "stage_wall_seconds_cap": 300,
            "first_stage_block_cap": 8192, "cap_exceeded_result": "RETAIN_RED_AND_CHECKPOINT"}


def build_plan(census, mapping, first_configurations, input_bindings):
    """Expand failed source identities to ALL mapped aliases; metadata only."""
    require(census.get("schema") == CENSUS_SCHEMA and census.get("diagnosticOnly") is True,
            "expected diagnostic metadata census")
    require(census.get("candidateModified") is False and census.get("additionalPixelDecoding") is False
            and census.get("sourceAndMetadataIdentitiesUnchanged") is True,
            "census boundary changed")
    require(mapping.get("schema") == MAPPING_SCHEMA and type(mapping.get("complete")) is bool,
            "expected explicitly complete/incomplete conversion mapping")
    for value in input_bindings.values():
        sha(value)
    require({"cohorts", "mapping"} <= set(input_bindings), "missing input binding")
    for path, digest in census["inputs"].items():
        relative(path)
        sha(digest)
    declared_maps = [digest for path, digest in census["inputs"].items()
                     if PurePosixPath(path).name in ("mapping.json", "mapping-partial.json")]
    require(declared_maps == [input_bindings["mapping"]], "mapping not bound by census")
    budget = validate_budget(first_configurations)
    groups = defaultdict(list)
    targets, sources = set(), set()
    for row in mapping["files"]:
        source, target = relative(row["source"]), relative(row["target"])
        require(source not in sources and target not in targets, "duplicate source or target path")
        sources.add(source)
        targets.add(target)
        source_sha, encoded_sha = sha(row["oldSHA256"]), sha(row["newSHA256"])
        require(row["role"] in ROLES, "unknown role")
        lw, lh = integer(row["logicalWidth"], 1), integer(row["logicalHeight"], 1)
        pw, ph = integer(row["width"], 1), integer(row["height"], 1)
        require((pw, ph) == ((lw + 3) // 4 * 4, (lh + 3) // 4 * 4), "unexpected format padding")
        require(row["format"] in ("BC7_UNORM", "BC3_UNORM"), "unsupported draft format")
        require(row["payloadBytes"] == (pw // 4) * (ph // 4) * 16, "incorrect compressed payload size")
        groups[source_sha].append(row)
    for rows in groups.values():
        require(len({r["newSHA256"] for r in rows}) == 1,
                "same original source SHA has divergent current DDS bytes")
        require(len({(r["logicalWidth"], r["logicalHeight"], r["width"], r["height"], r["format"]) for r in rows}) == 1,
                "same source SHA has divergent dimensions or format")
        roles = {r["role"] for r in rows}
        require(not ("mask" in roles and roles & {"colour", "white-companion"}),
                "mixed colour/mask source needs a separately reviewed semantic contract")
    failed = {}
    contexts = {}
    for cohort in census["cohorts"]:
        source_sha = sha(cohort["sourcePNG_SHA256"])
        require(source_sha in groups and source_sha not in failed, "unknown or duplicate failed source cohort")
        failed[source_sha] = cohort
        require(cohort["aliasCount"] == len(cohort["aliases"]), "incorrect alias count")
        for alias in cohort["aliases"]:
            path = relative(alias["source"])
            require(path not in contexts and sha(alias["oldSHA256"]) == source_sha,
                    "duplicate context or context source mismatch")
            context = alias["frameContext"]
            require(context.get("kind") in ("atlas", "standing"), "unknown frame context")
            relative(context["bank"])
            relative(context["table"])
            for key in ("tableSHA256", "pageRowsSHA256", "rectanglesSHA256"):
                sha(context[key])
            integer(context["rowCount"], 1)
            integer(context["uniqueRectangleCount"], 1)
            if context["kind"] == "atlas":
                integer(context["page"])
            else:
                for key in ("pageRegistrySHA256", "selectorRegistrySHA256", "companionRegistrySHA256"):
                    sha(context[key])
                registry = context["pageRegistryRow"]
                require(len(registry) == 5 and registry[0] == context["bank"], "incomplete standing page registry")
                relative(registry[1])
                relative(registry[3])
                sha(registry[2])
                sha(registry[4])
                require(context["selectorRows"] and context["companionRows"], "missing standing selector/white contexts")
            require(alias.get("pairedAlphaPlaneSHA256") is None,
                    "metadata census cannot claim pixel-derived alpha identity")
            contexts[path] = alias
    jobs = []
    for source_sha, cohort in failed.items():
        rows = sorted(groups[source_sha], key=lambda r: r["target"])
        roles = sorted({r["role"] for r in rows})
        role = "mask" if "mask" in roles else "colour"
        aliases = []
        for row in rows:
            require(row["source"] in contexts, "mapped alias missing complete original frame/pair context")
            context = contexts[row["source"]]
            require(context["target"] == row["target"] and context["currentDDS_SHA256"] == row["newSHA256"],
                    "alias current DDS identity mismatch")
            require(context["logicalDimensions"] == [row["logicalWidth"], row["logicalHeight"]]
                    and context["physicalDimensions"] == [row["width"], row["height"]], "alias dimensions mismatch")
            if role == "mask":
                relative(context["pairedOriginalColour"])
                sha(context["pairedOriginalColourSHA256"])
            aliases.append({"role": row["role"], "context": context})
        paired = sorted({a["context"]["pairedOriginalColourSHA256"] for a in aliases if role == "mask"})
        jobs.append({"source_sha256": source_sha, "role": role, "alias_roles": roles,
                     "current_dds_sha256": rows[0]["newSHA256"], "aliases": aliases,
                     "paired_original_colour_sha256": paired,
                     "joint_original_alpha_contexts_required": len(paired) > 1,
                     "original_alpha_equivalence": "UNMEASURED_REQUIRES_EXACT_PIXEL_PROOF",
                     "physical_dimensions": [rows[0]["width"], rows[0]["height"]],
                     "one_shared_output_sha256_required": True,
                     "producer_proof_schema": ("troop_dds_owned_block_repair_proof/1" if role == "mask"
                                               else "troop_dds_colour_repair/1"),
                     "selection_policy": ("explicit_mask_policy_required" if role == "mask"
                                           else "hard_eligible_class_preserving_min_black_white_sse"),
                     "fit_context_policy": "original contexts individually; union candidates then jointly score",
                     "final_gates": FINAL_GATES})
    jobs.sort(key=lambda j: (j["role"] == "mask", j["source_sha256"]))
    return {"schema": SCHEMA, "status": "DRAFT_PLAN_NOT_EXECUTED", "executionApproved": False,
            "diagnosticOnly": True, "mappingComplete": mapping["complete"], "inputs": input_bindings,
            "census_declared_input_sha256": census["inputs"],
            "required_contract_sha256": CONTRACTS, "contracts_verified_by_this_plan": False,
            "counts": {"mapped_paths": len(sources), "source_sha_groups": len(groups),
                       "failed_source_jobs": len(jobs), "affected_alias_paths": sum(len(j["aliases"]) for j in jobs)},
            "source_output_invariant": "one exact output DDS SHA per original source SHA across every alias role",
            "official_alpha_weights": OFFICIAL_ALPHA_WEIGHTS, "first_stage_budget": budget,
            "resource_policy": {"parallel_pages": 1, "parallel_encoders": 1,
                                "decoded_official_variants_retained": 1, "paired_alpha_contexts_retained": 1,
                                "estimated_working_budget_bytes": 1024 ** 3, "budget_is_measured": False},
            "unaffected_source_groups": sorted(set(groups) - set(failed)), "jobs": jobs,
            "publication": "NOT_IMPLEMENTED; actual producer proofs and finalization must be independently reviewed"}


def rgba_block(value):
    require(isinstance(value, (bytes, bytearray, list, tuple)) and len(value) == 64, "expected sixteen RGBA pixels")
    require(all(type(x) is int and 0 <= x <= 255 for x in value), "invalid channel byte")
    return tuple(tuple(value[i:i + 4]) for i in range(0, 64, 4))


def hard_alpha(original, decoded):
    differences = [abs(a[3] - b[3]) for a, b in zip(original, decoded)]
    result = {"alpha_max": max(differences),
              "clear_raised": sum(a[3] == 0 and b[3] > 64 for a, b in zip(original, decoded)),
              "opaque_erased": sum(a[3] >= 224 and b[3] < 160 for a, b in zip(original, decoded)),
              "classification_changes": sum((a[3] >= 128) != (b[3] >= 128) for a, b in zip(original, decoded))}
    result["hard_eligible"] = result["alpha_max"] <= 64 and not result["clear_raised"] and not result["opaque_erased"]
    return result


def colour_score(original_rgba, decoded_rgba):
    """Exact integer black/white SSE; common 255**2 divisor is omitted."""
    original, decoded = rgba_block(original_rgba), rgba_block(decoded_rgba)
    alpha = hard_alpha(original, decoded)
    errors = []
    for a, b in zip(original, decoded):
        for background in (0, 255):
            errors.extend((b[c] * b[3] + background * (255 - b[3]))
                          - (a[c] * a[3] + background * (255 - a[3])) for c in range(3))
    matte_max = max(abs(e) for e in errors)
    return {**alpha, "black_white_sse_numerator": sum(e * e for e in errors),
            "matte_max_numerator": matte_max,
            "hard_eligible": alpha["hard_eligible"] and matte_max <= 128 * 255,
            "complete_frame_proof": False}


def mask_score(original_rgba, decoded_rgba, original_colour_alpha_contexts):
    """All original contexts separately; never replace them with max/mean alpha."""
    original, decoded = rgba_block(original_rgba), rgba_block(decoded_rgba)
    require(original_colour_alpha_contexts, "mask scoring requires original paired-alpha contexts")
    scores = []
    for context in original_colour_alpha_contexts:
        require(len(context) == 16 and all(type(a) is int and 0 <= a <= 255 for a in context),
                "invalid original paired-alpha context")
        errors = [abs(a[c] - b[c]) * weight for a, b, weight in zip(original, decoded, context) for c in (0, 1)]
        scores.append({"sse_numerator": sum(e * e for e in errors),
                       "tail_count": sum(e > 24 * 255 for e in errors), "max_numerator": max(errors)})
    alpha = hard_alpha(original, decoded)
    return {**alpha, "contexts": scores, "joint_sse_numerator": sum(s["sse_numerator"] for s in scores),
            "max_context_tail_count": max(s["tail_count"] for s in scores),
            "joint_tail_count": sum(s["tail_count"] for s in scores), "complete_frame_proof": False}


def choose_candidate(role, original_rgba, candidates, original_colour_alpha_contexts=None, mask_policy=None):
    """Select decoded block options only. This does not call a fitter or codec."""
    require(role in ("colour", "mask"), "unknown fitting role")
    require(role != "mask" or mask_policy in ("sse", "tail_then_sse"), "explicit mask ranking policy required")
    ranked = []
    for candidate in candidates:
        payload = candidate["payload_hex"]
        require(isinstance(payload, str) and re.fullmatch(r"[0-9a-f]{32}", payload), "expected intact sixteen-byte block")
        order = integer(candidate["recipe_order"])
        score = (colour_score(original_rgba, candidate["decoded_rgba"]) if role == "colour" else
                 mask_score(original_rgba, candidate["decoded_rgba"], original_colour_alpha_contexts))
        if not score["hard_eligible"]:
            continue
        if role == "colour":
            key = (score["classification_changes"] != 0, score["black_white_sse_numerator"])
        elif mask_policy == "tail_then_sse":
            key = (score["max_context_tail_count"], score["joint_tail_count"], score["joint_sse_numerator"])
        else:
            key = (score["joint_sse_numerator"],)
        ranked.append((key + (order, payload), candidate, score))
    if not ranked:
        return None
    _, candidate, score = min(ranked, key=lambda r: r[0])
    return {"candidate": candidate, "local_score": score, "complete_frame_proof": False}


def rect_block_offsets(rect, logical_width, logical_height):
    """Unchanged bottom-left native coordinates, including nonaligned frames."""
    require(len(rect) == 4, "expected x,y,width,height")
    x, y, w, h = [integer(v, 1 if i >= 2 else 0) for i, v in enumerate(rect)]
    lw, lh = integer(logical_width, 1), integer(logical_height, 1)
    require(x + w <= lw and y + h <= lh, "rectangle outside logical source")
    columns = (lw + 3) // 4
    return [148 + 16 * (by * columns + bx)
            for by in range(y // 4, (y + h - 1) // 4 + 1)
            for bx in range(x // 4, (x + w - 1) // 4 + 1)]


def validate_replacements(original_dds, rows):
    """Validate a sorted replacement plan against bytes; never apply it."""
    require(isinstance(original_dds, bytes) and len(original_dds) >= 164
            and (len(original_dds) - 148) % 16 == 0, "expected DX10 sixteen-byte-block DDS")
    previous = 147
    for row in rows:
        offset = integer(row["native_byte_offset"], 148)
        require(offset > previous and (offset - 148) % 16 == 0 and offset + 16 <= len(original_dds),
                "unsorted, duplicate or invalid replacement offset")
        require(hashlib.sha256(original_dds[offset:offset + 16]).hexdigest() == sha(row["old_block_sha256"]),
                "original block binding mismatch")
        require(re.fullmatch(r"[0-9a-f]{32}", row["payload_hex"]), "invalid replacement payload")
        require(hashlib.sha256(bytes.fromhex(row["payload_hex"])).hexdigest() == sha(row["payload_sha256"]),
                "replacement payload binding mismatch")
        sha(row["original_native_rgba_sha256"])
        require(row["producer_kind"] in ("official_same_offset", "owned_mode4_5"), "unknown producer kind")
        previous = offset
    return {"validated_replacement_count": len(rows), "assembled": False, "complete_frame_proof": False}


def verify_single_member_archive(path, archive_sha256, payload_sha256, payload_bytes):
    """Verify lossless payload.dds archive without extracting to disk."""
    expected_size = integer(payload_bytes, 1)
    require(expected_size <= 128 * 1024 * 1024, "archive member exceeds bounded page budget")
    require(file_sha(path) == sha(archive_sha256), "archive SHA mismatch")
    digest = hashlib.sha256()
    returned = 0
    with zipfile.ZipFile(path) as archive:
        entries = archive.infolist()
        require(len(entries) == 1, "exactly one archive member required")
        info = entries[0]
        mode = info.external_attr >> 16
        require(info.filename == "payload.dds" and not info.is_dir() and not info.flag_bits & 1,
                "unsafe or encrypted archive member")
        require(not stat.S_ISLNK(mode) and (stat.S_IFMT(mode) in (0, stat.S_IFREG)), "nonregular archive member")
        require(info.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                and info.file_size == expected_size, "archive encoding or size mismatch")
        with archive.open(info) as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                returned += len(block)
                require(returned <= expected_size, "archive expanded beyond declared page")
                digest.update(block)
    require(returned == expected_size and digest.hexdigest() == sha(payload_sha256), "archive payload mismatch")
    require(file_sha(path) == archive_sha256, "archive changed while reading")
    return {"container": "zip", "archive_sha256": archive_sha256, "member": "payload.dds",
            "payload_sha256": payload_sha256, "payload_bytes": returned, "extracted": False}


def context_cache_key(identity):
    """Memoize expensive options, never final gates; reject unmeasured alpha."""
    required = {"source_sha256", "role", "alias_contexts", "original_alpha_plane_sha256",
                "encoder_identity", "codec_sha256", "quality_source_sha256", "gate_settings_sha256",
                "mask_channels_source_sha256", "official_variants", "dependency_inventory_sha256",
                "budget", "selection_policy"}
    require(required <= set(identity), "incomplete cache identity")
    for key in ("source_sha256", "original_alpha_plane_sha256", "codec_sha256", "quality_source_sha256",
                "gate_settings_sha256", "mask_channels_source_sha256", "dependency_inventory_sha256"):
        sha(identity[key])
    require(identity["role"] in ("colour", "mask") and identity["alias_contexts"], "missing cache contexts")
    encoder = identity["encoder_identity"]
    sha(encoder["binary_sha256"])
    require(all(isinstance(encoder[k], str) and encoder[k] for k in ("gpu", "driver"))
            and isinstance(encoder["flags"], list) and encoder["flags"], "incomplete encoder cache identity")
    variants = identity["official_variants"]
    require(isinstance(variants, list) and 1 <= len(variants) <= 6, "missing official output identity")
    weights = []
    for variant in variants:
        weight = integer(variant["alpha_weight"], 1)
        require(weight in OFFICIAL_ALPHA_WEIGHTS, "unapproved official alpha weight")
        weights.append(weight)
        sha(variant["dds_sha256"])
    require(len(set(weights)) == len(weights), "duplicate official option identity")
    for context in identity["alias_contexts"]:
        relative(context["source"])
        relative(context["target"])
        require(context["role"] in ROLES, "missing alias role")
        for key in ("table_sha256", "rectangles_sha256", "page_rows_sha256"):
            sha(context[key])
        if context.get("kind") == "standing":
            for key in ("page_registry_sha256", "selector_registry_sha256", "companion_registry_sha256"):
                sha(context[key])
        else:
            require(context.get("kind") == "atlas", "missing alias context kind")
        if identity["role"] == "mask":
            sha(context["paired_original_colour_sha256"])
            sha(context["paired_original_alpha_plane_sha256"])
    return hashlib.sha256(b"troop_dds_block_options_cache/1\0" + canonical(identity)).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cohorts", required=True)
    parser.add_argument("--cohorts-sha256", default=COHORTS_SHA)
    parser.add_argument("--mapping", required=True)
    parser.add_argument("--mapping-sha256", required=True)
    parser.add_argument("--first-configurations", required=True, help="JSON three-configuration list; explicitly reviewed")
    parser.add_argument("--first-configurations-sha256", required=True)
    args = parser.parse_args()
    bindings = {"cohorts": args.cohorts_sha256, "mapping": args.mapping_sha256,
                "first_configurations": args.first_configurations_sha256}
    plan = build_plan(read_json(args.cohorts, args.cohorts_sha256), read_json(args.mapping, args.mapping_sha256),
                      read_json(args.first_configurations, args.first_configurations_sha256), bindings)
    # stdout only; there is deliberately no destination, executor or publication command.
    print(json.dumps(plan, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
