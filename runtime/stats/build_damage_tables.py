"""Read-only Tweaker matrix extraction for exact Byzantine unit proposals.

The generated JSON is a review artifact, not a CrusaderDETweaker CSV and not a
runtime configuration. It deliberately never writes into the game directory.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path


SCHEMA = "byzantine.damage_tables/1"
POLICY_SCHEMA = "byzantine.damage_policy/1"
SPEARMAN = "CHIMP_TYPE_SPEARMAN"
PIKEMAN = "CHIMP_TYPE_PIKEMAN"
ARROW = "Arrow"
BOLT = "Bolt"
THIS_DIR = Path(__file__).resolve().parent
POLICY = THIS_DIR / "data" / "damage_policy_v1.json"
OUTPUT = THIS_DIR / "data" / "byzantine_damage_tables_v1.json"


def melee_plan(unit: dict, defender_names: list[str]) -> tuple[dict, dict | None, set[str], dict]:
    """Keep target-specific proposals as ratios to the live donor column."""
    default = unit.get("meleeGivenDefaultRatio") or {"numerator": 1, "denominator": 1}
    armored = unit.get("meleeGivenArmoredRatio")
    armored_defenders = unit.get("meleeGivenArmoredDefenders") or []
    overrides = unit.get("meleeGivenOverrides") or {}
    for name, ratio in (("default", default), ("armored", armored)):
        if ratio is None:
            continue
        if not isinstance(ratio, dict) or set(ratio) != {"numerator", "denominator"} or \
                any(type(ratio[key]) is not int or ratio[key] <= 0
                    for key in ("numerator", "denominator")):
            raise ValueError(f"Invalid melee {name} ratio for {unit['identity']}")
    if armored is None and armored_defenders:
        raise ValueError(f"Armored defenders lack a ratio for {unit['identity']}")
    if len(armored_defenders) != len(set(armored_defenders)) or \
            set(armored_defenders) - set(defender_names):
        raise ValueError(f"Unknown/duplicate armored melee defender for {unit['identity']}")
    if set(overrides) - set(defender_names) or \
            any(type(value) is not int or value <= 0 for value in overrides.values()):
        raise ValueError(f"Invalid melee override for {unit['identity']}")
    return default, armored, set(armored_defenders), overrides


def proposed_melee_damage(reference: int, defender: str, plan: tuple) -> int:
    default, armored, armored_defenders, overrides = plan
    if defender in overrides:
        return overrides[defender]
    ratio = armored if defender in armored_defenders else default
    return max(1, (reference * ratio["numerator"] + ratio["denominator"] // 2)
               // ratio["denominator"])


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def policy_sha256(policy: dict) -> str:
    """Hash policy meaning, independent of Git's Windows newline conversion."""
    normalized = json.dumps(policy, sort_keys=True, separators=(",", ":"),
                            ensure_ascii=False).encode("utf-8")
    return sha256(normalized)


def read_matrix(path: Path) -> tuple[dict, bytes]:
    raw = path.read_bytes()
    decoded = raw.decode("utf-8-sig")
    rows = []
    for row in csv.reader(io.StringIO(decoded, newline=""), strict=True):
        if not row or not any(cell.strip() for cell in row):
            continue
        if row[0].lstrip().startswith("#"):
            continue
        rows.append([cell.strip() for cell in row])
    if len(rows) < 2 or rows[0][0]:
        raise ValueError(f"{path.name}: expected a blank top-left header and data rows")
    columns = rows[0][1:]
    if not columns or any(not col for col in columns) or len(columns) != len(set(columns)):
        raise ValueError(f"{path.name}: missing or duplicate attacker/projectile header")
    values = {}
    for row in rows[1:]:
        if len(row) != len(columns) + 1:
            raise ValueError(f"{path.name}: {row[0]!r} has {len(row)-1} cells, expected {len(columns)}")
        defender = row[0]
        if not defender or defender in values:
            raise ValueError(f"{path.name}: missing or duplicate defender {defender!r}")
        try:
            cells = {col: int(value) for col, value in zip(columns, row[1:])}
        except ValueError as error:
            raise ValueError(f"{path.name}: non-integer damage for {defender}") from error
        if any(value < 0 for value in cells.values()):
            raise ValueError(f"{path.name}: negative or missing damage for {defender}")
        values[defender] = cells
    return {"columns": columns, "values": values}, raw


def read_policy(path: Path) -> tuple[dict, bytes]:
    raw = path.read_bytes()
    policy = json.loads(raw)
    if policy.get("schema") != POLICY_SCHEMA or not isinstance(policy.get("units"), list):
        raise ValueError("Unsupported damage policy schema")
    identities = [unit.get("identity") for unit in policy["units"]]
    if not identities or any(not isinstance(key, str) or not key.startswith("byzantine:")
                             for key in identities) or len(identities) != len(set(identities)):
        raise ValueError("Missing, non-Byzantine, or duplicate identity in damage policy")
    for unit in policy["units"]:
        if not unit.get("carrier", "").startswith("CHIMP_TYPE_"):
            raise ValueError(f"Invalid carrier for {unit['identity']}")
        if unit.get("status") == "pending_balance":
            if any(unit.get(key) is not None for key in (
                    "health", "meleeGivenReferenceAttacker", "rangedGivenReferenceProjectile",
                    "meleeGivenDefaultRatio", "meleeGivenArmoredRatio",
                    "meleeGivenArmoredDefenders", "meleeGivenOverrides",
                    "rangedGivenOverrides", "rangedCadenceTarget", "meleeTakenReferenceDefender",
                    "rangedTakenReferenceDefender", "rangedOverrides",
                    "fireTakenReferenceDefender", "fireOverrides")):
                raise ValueError(f"Pending identity has active numeric policy: {unit['identity']}")
        elif unit.get("status") == "first_qa_proposal":
            if not isinstance(unit.get("health"), int) or unit["health"] <= 0:
                raise ValueError(f"Invalid health for {unit['identity']}")
        else:
            raise ValueError(f"Unknown policy status for {unit['identity']}")
    return policy, raw


def build(melee_path: Path, ranged_path: Path, fire_path: Path,
          policy_path: Path = POLICY) -> dict:
    melee, melee_bytes = read_matrix(melee_path)
    ranged, ranged_bytes = read_matrix(ranged_path)
    fire, fire_bytes = read_matrix(fire_path)
    policy, _ = read_policy(policy_path)
    defender_names = list(melee["values"])
    if set(defender_names) != set(ranged["values"]) or \
            set(defender_names) != set(fire["values"]):
        raise ValueError("Melee, ranged, and unit-fire matrices have different defender coverage")
    if fire["columns"] != ["Fire"]:
        raise ValueError("Unit-fire matrix must have exactly one Fire column")
    units = []
    for unit in policy["units"]:
        identity = unit["identity"]
        if any(unit["carrier"] not in matrix["values"] for matrix in (melee, ranged, fire)):
            raise ValueError(f"Carrier lacks complete matrix rows for {identity}")
        stock_projectile = unit.get("stockRangedProjectile")
        if stock_projectile is not None and stock_projectile not in ranged["columns"]:
            raise ValueError(f"Unknown stock ranged projectile for {identity}")
        carrier = unit["carrier"]
        baseline = {
            "carrier": carrier,
            "meleeGiven": None if carrier not in melee["columns"] else [
                {"defender": defender, "damage": melee["values"][defender][carrier]}
                for defender in defender_names
            ],
            "meleeTaken": [
                {"attacker": attacker, "damage": melee["values"][carrier][attacker]}
                for attacker in melee["columns"]
            ],
            "rangedGiven": None if stock_projectile is None else [
                {"defender": defender, "damage": ranged["values"][defender][stock_projectile]}
                for defender in defender_names
            ],
            "rangedTaken": [
                {"projectile": projectile, "damage": ranged["values"][carrier][projectile]}
                for projectile in ranged["columns"]
            ],
            "fireTaken": [
                {"source": source, "damage": fire["values"][carrier][source]}
                for source in fire["columns"]
            ],
        }
        if unit["status"] == "pending_balance":
            units.append({"identity": identity, "carrier": unit["carrier"],
                          "status": "pending_balance", "stockBaseline": baseline,
                          "proposal": None})
            continue
        attacker_ref = unit["meleeGivenReferenceAttacker"]
        melee_ref = unit["meleeTakenReferenceDefender"]
        ranged_ref = unit["rangedTakenReferenceDefender"]
        fire_ref = unit["fireTakenReferenceDefender"]
        if attacker_ref not in melee["columns"] or \
                any(ref not in melee["values"] for ref in (melee_ref, ranged_ref, fire_ref)):
            raise ValueError(f"Missing melee reference for {identity}")
        melee_ratios = melee_plan(unit, defender_names)
        if ranged_ref not in ranged["values"] or fire_ref not in fire["values"]:
            raise ValueError(f"Missing ranged/fire reference for {identity}")
        ranged_overrides = unit["rangedOverrides"] or {}
        if set(ranged_overrides) - set(ranged["columns"]):
            raise ValueError(f"Unknown ranged override for {identity}")
        outgoing_projectile = unit.get("rangedGivenReferenceProjectile")
        outgoing_overrides = unit.get("rangedGivenOverrides")
        cadence = unit.get("rangedCadenceTarget")
        if outgoing_projectile is None:
            if outgoing_overrides is not None or cadence is not None:
                raise ValueError(f"Ranged outgoing data without a projectile for {identity}")
        elif outgoing_projectile not in ranged["columns"]:
            raise ValueError(f"Unknown outgoing projectile for {identity}")
        if outgoing_overrides is not None and set(outgoing_overrides) - set(defender_names):
            raise ValueError(f"Unknown ranged defender override for {identity}")
        if any(not isinstance(value, int) or value <= 0
               for value in (outgoing_overrides or {}).values()):
            raise ValueError(f"Invalid ranged outgoing damage for {identity}")
        if cadence is not None and (
                not isinstance(cadence, dict) or
                cadence.get("mode") != "interval_multiplier" or
                not isinstance(cadence.get("relativeTo"), str) or
                not cadence["relativeTo"].startswith("CHIMP_TYPE_") or
                not isinstance(cadence.get("value"), (float, int)) or
                cadence["value"] <= 0):
            raise ValueError(f"Invalid ranged cadence target for {identity}")
        fire_overrides = unit["fireOverrides"]
        if fire_overrides is not None and set(fire_overrides) - set(fire["columns"]):
            raise ValueError(f"Unknown fire override for {identity}")
        if any(not isinstance(value, int) or value <= 0 for value in
               list(ranged_overrides.values()) + list((fire_overrides or {}).values())):
            raise ValueError(f"Invalid override damage for {identity}")
        units.append({
            "identity": identity,
            "carrier": unit["carrier"],
            "status": "first_qa_proposal",
            "stockBaseline": baseline,
            "proposal": {
                "health": unit["health"],
                "damageGiven": {
                    "kind": "melee",
                    "onlyWhenAttackerIdentityIs": identity,
                    "referenceAttackerColumn": attacker_ref,
                    "defaultRatio": melee_ratios[0],
                    "armoredRatio": melee_ratios[1],
                    "armoredDefenders": sorted(melee_ratios[2]),
                    "perDefender": [
                        {"defender": defender,
                         "damage": melee["values"][defender][attacker_ref],
                         "proposedDamage": proposed_melee_damage(
                             melee["values"][defender][attacker_ref], defender, melee_ratios)}
                        for defender in defender_names
                    ],
                },
                "rangedDamageGiven": None if outgoing_projectile is None else {
                    "onlyWhenAttackerIdentityIs": identity,
                    "referenceProjectileColumn": outgoing_projectile,
                    "perDefender": [
                        {"defender": defender,
                         "carrierDamage": ranged["values"][defender][outgoing_projectile],
                         "proposedDamage": (outgoing_overrides or {}).get(
                             defender, ranged["values"][defender][outgoing_projectile])}
                        for defender in defender_names
                    ],
                },
                "rangedCadenceTarget": cadence,
                "damageTaken": {
                    "melee": {
                        "onlyWhenDefenderIdentityIs": identity,
                        "referenceDefenderRow": melee_ref,
                        "perAttacker": [
                            {"attacker": attacker, "damage": melee["values"][melee_ref][attacker]}
                            for attacker in melee["columns"]
                        ],
                    },
                    "ranged": {
                        "onlyWhenDefenderIdentityIs": identity,
                        "referenceDefenderRow": ranged_ref,
                        "perProjectile": [
                            {"projectile": projectile,
                             "carrierDamage": ranged["values"][ranged_ref][projectile],
                             "proposedDamage": ranged_overrides.get(
                                 projectile, ranged["values"][ranged_ref][projectile])}
                            for projectile in ranged["columns"]
                        ],
                    },
                    "fire": {
                        "onlyWhenDefenderIdentityIs": identity,
                        "referenceDefenderRow": fire_ref,
                        "status": "pending_balance" if fire_overrides is None else "first_qa_proposal",
                        "perSource": [
                            {"source": source, "carrierDamage": fire["values"][fire_ref][source],
                             "proposedDamage": None if fire_overrides is None else
                                fire_overrides.get(source, fire["values"][fire_ref][source])}
                            for source in fire["columns"]
                        ],
                    },
                },
            },
        })
    table = {
        "schema": SCHEMA,
        "status": "source-only first QA proposal; not installed",
        "matrixOrientation": "rows=defenders; columns=melee attackers, projectile types, or fire sources",
        "source": {
            "policyFile": policy_path.name,
            "policySha256": policy_sha256(policy),
            "meleeFile": melee_path.name,
            "meleeSha256": sha256(melee_bytes),
            "rangedFile": ranged_path.name,
            "rangedSha256": sha256(ranged_bytes),
            "fireFile": fire_path.name,
            "fireSha256": sha256(fire_bytes),
            "defenderCount": len(defender_names),
            "meleeAttackerCount": len(melee["columns"]),
            "projectileCount": len(ranged["columns"]),
            "fireSourceCount": len(fire["columns"]),
        },
        "units": units,
    }
    validate(table, policy, melee, ranged, fire)
    if sha256(melee_path.read_bytes()) != table["source"]["meleeSha256"]:
        raise ValueError("Melee source changed during extraction")
    if sha256(ranged_path.read_bytes()) != table["source"]["rangedSha256"]:
        raise ValueError("Ranged source changed during extraction")
    if sha256(fire_path.read_bytes()) != table["source"]["fireSha256"]:
        raise ValueError("Unit-fire source changed during extraction")
    if policy_sha256(read_policy(policy_path)[0]) != table["source"]["policySha256"]:
        raise ValueError("Policy changed during extraction")
    return table


def validate(table: dict, policy: dict, melee: dict, ranged: dict, fire: dict) -> None:
    """Reject partial coverage, mismatched references, or carrier-wide selectors."""
    if table.get("schema") != SCHEMA:
        raise ValueError("Wrong table schema")
    units = table.get("units", [])
    if len(units) != len(policy["units"]) or \
            [unit.get("identity") for unit in units] != \
            [unit["identity"] for unit in policy["units"]]:
        raise ValueError("Unit identity coverage/order differs from policy")
    for item, rule in zip(units, policy["units"]):
        identity = rule["identity"]
        if item.get("carrier") != rule["carrier"] or item.get("status") != rule["status"]:
            raise ValueError(f"Wrong carrier or status for {identity}")
        carrier = rule["carrier"]
        stock_projectile = rule.get("stockRangedProjectile")
        expected_baseline = {
            "carrier": carrier,
            "meleeGiven": None if carrier not in melee["columns"] else [
                {"defender": defender, "damage": melee["values"][defender][carrier]}
                for defender in melee["values"]
            ],
            "meleeTaken": [
                {"attacker": attacker, "damage": melee["values"][carrier][attacker]}
                for attacker in melee["columns"]
            ],
            "rangedGiven": None if stock_projectile is None else [
                {"defender": defender, "damage": ranged["values"][defender][stock_projectile]}
                for defender in melee["values"]
            ],
            "rangedTaken": [
                {"projectile": projectile, "damage": ranged["values"][carrier][projectile]}
                for projectile in ranged["columns"]
            ],
            "fireTaken": [
                {"source": source, "damage": fire["values"][carrier][source]}
                for source in fire["columns"]
            ],
        }
        if item.get("stockBaseline") != expected_baseline:
            raise ValueError(f"Stock baseline differs from source matrices: {identity}")
        if rule["status"] == "pending_balance":
            if item.get("proposal") is not None:
                raise ValueError(f"Pending unit has numeric proposal: {identity}")
            continue
        p = item["proposal"]
        given = p["damageGiven"]
        taken = p["damageTaken"]
        if p["health"] != rule["health"]:
            raise ValueError(f"Wrong proposed health for {identity}")
        if p.get("rangedCadenceTarget") != rule.get("rangedCadenceTarget"):
            raise ValueError(f"Wrong ranged cadence target for {identity}")
        outbound = p.get("rangedDamageGiven")
        outgoing_projectile = rule.get("rangedGivenReferenceProjectile")
        if outgoing_projectile is None:
            if outbound is not None:
                raise ValueError(f"Unexpected ranged outgoing damage: {identity}")
        else:
            if outbound is None or outbound.get("onlyWhenAttackerIdentityIs") != identity or \
                    outbound.get("referenceProjectileColumn") != outgoing_projectile:
                raise ValueError(f"Ranged outgoing is not exact-attacker gated: {identity}")
            ranged_given = outbound.get("perDefender", [])
            if len(ranged_given) != len(melee["values"]) or \
                    {e["defender"] for e in ranged_given} != set(melee["values"]):
                raise ValueError(f"Ranged outgoing lacks full defender coverage: {identity}")
            for entry in ranged_given:
                defender = entry["defender"]
                baseline = ranged["values"][defender][outgoing_projectile]
                expected = (rule.get("rangedGivenOverrides") or {}).get(defender, baseline)
                if entry["carrierDamage"] != baseline or entry["proposedDamage"] != expected:
                    raise ValueError(f"Ranged outgoing mismatch vs {defender}: {identity}")
        if given.get("onlyWhenAttackerIdentityIs") != identity:
            raise ValueError(f"Outgoing melee is not exact-attacker gated: {identity}")
        if any(taken[kind].get("onlyWhenDefenderIdentityIs") != identity
               for kind in ("melee", "ranged", "fire")):
            raise ValueError(f"Incoming damage is not exact-defender gated: {identity}")
        if given.get("referenceAttackerColumn") != rule["meleeGivenReferenceAttacker"] or \
                taken["melee"].get("referenceDefenderRow") != rule["meleeTakenReferenceDefender"] or \
                taken["ranged"].get("referenceDefenderRow") != rule["rangedTakenReferenceDefender"] or \
                taken["fire"].get("referenceDefenderRow") != rule["fireTakenReferenceDefender"]:
            raise ValueError(f"Native reference row or column changed: {identity}")
        melee_ratios = melee_plan(rule, list(melee["values"]))
        if given.get("defaultRatio") != melee_ratios[0] or \
                given.get("armoredRatio") != melee_ratios[1] or \
                given.get("armoredDefenders") != sorted(melee_ratios[2]):
            raise ValueError(f"Melee scaling plan changed: {identity}")
        outgoing = given["perDefender"]
        incoming = taken["melee"]["perAttacker"]
        projectiles = taken["ranged"]["perProjectile"]
        fires = taken["fire"]["perSource"]
        if len(outgoing) != len(melee["values"]) or \
                {e["defender"] for e in outgoing} != set(melee["values"]):
            raise ValueError(f"Outgoing melee lacks full defender coverage: {identity}")
        if len(incoming) != len(melee["columns"]) or \
                {e["attacker"] for e in incoming} != set(melee["columns"]):
            raise ValueError(f"Incoming melee lacks full attacker coverage: {identity}")
        if len(projectiles) != len(ranged["columns"]) or \
                {e["projectile"] for e in projectiles} != set(ranged["columns"]):
            raise ValueError(f"Incoming ranged lacks full projectile coverage: {identity}")
        if len(fires) != len(fire["columns"]) or \
                {e["source"] for e in fires} != set(fire["columns"]):
            raise ValueError(f"Incoming fire lacks full source coverage: {identity}")
        for entry in outgoing:
            defender = entry["defender"]
            reference = melee["values"][defender][rule["meleeGivenReferenceAttacker"]]
            if entry["damage"] != reference or \
                    entry.get("proposedDamage") != proposed_melee_damage(
                        reference, defender, melee_ratios):
                raise ValueError(f"Outgoing melee mismatch vs {defender}: {identity}")
        for entry in incoming:
            attacker = entry["attacker"]
            if entry["damage"] != melee["values"][rule["meleeTakenReferenceDefender"]][attacker]:
                raise ValueError(f"Incoming melee mismatch vs {attacker}: {identity}")
        for entry in projectiles:
            projectile = entry["projectile"]
            baseline = ranged["values"][rule["rangedTakenReferenceDefender"]][projectile]
            expected = (rule["rangedOverrides"] or {}).get(projectile, baseline)
            if entry["carrierDamage"] != baseline or entry["proposedDamage"] != expected:
                raise ValueError(f"Incoming ranged mismatch for {projectile}: {identity}")
        for entry in fires:
            source = entry["source"]
            baseline = fire["values"][rule["fireTakenReferenceDefender"]][source]
            overrides = rule["fireOverrides"]
            expected = None if overrides is None else overrides.get(source, baseline)
            if entry["carrierDamage"] != baseline or entry["proposedDamage"] != expected:
                raise ValueError(f"Incoming fire mismatch for {source}: {identity}")
        expected_fire_status = "pending_balance" if rule["fireOverrides"] is None else "first_qa_proposal"
        if taken["fire"].get("status") != expected_fire_status:
            raise ValueError(f"Incoming fire status mismatch: {identity}")


def render(table: dict) -> bytes:
    return (json.dumps(table, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--melee", type=Path, required=True, help="read-only Tweaker MeleeDamage CSV")
    parser.add_argument("--ranged", type=Path, required=True, help="read-only Tweaker RangedDamage CSV")
    parser.add_argument("--fire", type=Path, required=True, help="read-only Tweaker UnitFireDamage CSV")
    parser.add_argument("--policy", type=Path, default=POLICY, help="versioned policy JSON")
    parser.add_argument("--out", type=Path, default=OUTPUT,
                        help="output JSON; must be within runtime/stats")
    parser.add_argument("--check", action="store_true", help="verify output is current; make no writes")
    args = parser.parse_args()
    destination = args.out.resolve()
    if not destination.is_relative_to(THIS_DIR) or destination.suffix.lower() != ".json":
        parser.error("output must be a JSON file within runtime/stats (never in game config)")
    sources = (args.melee.resolve(), args.ranged.resolve(), args.fire.resolve(), args.policy.resolve())
    if len(set(sources)) != len(sources) or destination in sources:
        parser.error("source and output paths must be distinct")
    table = build(args.melee, args.ranged, args.fire, args.policy)
    output = render(table)
    if args.check:
        try:
            current = json.loads(destination.read_text(encoding="utf-8-sig"))
        except (FileNotFoundError, UnicodeError, json.JSONDecodeError):
            current = None
        if current != table:
            raise SystemExit(f"stale or missing table: {destination}")
        print(f"Verified {destination}: {table['source']['defenderCount']} defenders, "
              f"{table['source']['meleeAttackerCount']} melee attackers, "
              f"{table['source']['projectileCount']} projectiles, "
              f"{table['source']['fireSourceCount']} fire source; no files changed")
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(output)
    print(f"Wrote source-only proposal: {destination}")


if __name__ == "__main__":
    main()
