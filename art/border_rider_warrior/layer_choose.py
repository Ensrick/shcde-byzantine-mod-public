"""Choose his atlas's layer split for the Border Rider in the warrior outfit from layer_split.py's measurements
(system Python, from the repository root, after both modes' measure runs):  py -3 art/border_rider_warrior/layer_choose.py

For each facing and every split (each subset of the 8 movable parts put in the horse layer, 256), over every measured
pose of the gallop, the shot and the melee, counted exactly from the tallied pixel kinds:
- wrongly drawn: the rider layer covers the pixel (a fixed rider part, or a movable part left in the rider layer,
  covers it) and the object in front there is in the horse layer (the horse, the tack, the reins, or a moved part);
- team colour lost: the pixel shows team colour and the object in front is a moved part (his packer keeps the horse
  layer's mask empty).
Per facing two splits: the one with the fewest wrongly drawn pixels among those that lose no team colour
("keep_team_colour", the one used: it needs no change to his packer), and the one with the fewest wrongly drawn pixels
at all ("fewest_errors": it moves team-coloured parts into the horse layer, whose mask his packer keeps empty); ties:
least team colour lost, then fewest parts moved. Writes art/border_rider_warrior/layer_split.json (both splits, and
each facing's numbers for his rule, both splits and every part moved)."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE / "_work" / "layers"
OUT = HERE / "layer_split.json"


def evaluate(kinds, movable, codes):
    """For every subset S (bitmask over movable): (wrongly drawn, of them in front of the reins, team colour lost)."""
    by_code = {v: k for k, v in codes.items()}
    rows = []
    for kind, n in kinds:
        front, rest = kind % 16, kind // 16
        cover, rest = rest % 256, rest // 256
        rows.append((by_code.get(front, ""), cover, rest % 2, rest // 2, n))
    out = {}
    for s in range(1 << len(movable)):
        moved = {m for b, m in enumerate(movable) if s >> b & 1}
        wrong = reins = lost = 0
        for front, cover, fixed, team, n in rows:
            covered = fixed or (cover & ~s) != 0
            in_horse = front in ("horse", "tack", "reins") or front in moved
            if covered and in_horse:
                wrong += n
                reins += n if front == "reins" else 0
            if team and front in moved:
                lost += n
        out[s] = (wrong, reins, lost)
    return out


def main():
    measures = [json.loads((WORK / f"measure_{m}.json").read_text(encoding="utf-8")) for m in ("ride", "shot")]
    movable, codes = measures[0]["movable"], measures[0]["codes"]
    poses = {k: v for m in measures for k, v in m["poses"].items()}
    result = {"method": __doc__.split("\n\n")[1], "poses": poses, "movable": movable, "horse_layer": {},
              "splits": {"keep_team_colour": {}, "fewest_errors": {}}, "facings": {}, "totals": {}}
    totals = {k: [0, 0] for k in ("his_rule", "keep_team_colour", "fewest_errors")}
    for f in range(8):
        kinds = {}
        for m in measures:
            for kind, n in m["kinds"][str(f)]:
                kinds[kind] = kinds.get(kind, 0) + n
        table = evaluate(sorted(kinds.items()), movable, codes)
        best = min(table, key=lambda s: (table[s][0], table[s][2], bin(s).count("1")))
        keep = min((s for s in table if table[s][2] == 0), key=lambda s: (table[s][0], bin(s).count("1")))
        name = lambda s: [m for b, m in enumerate(movable) if s >> b & 1]  # noqa: E731
        numbers = lambda s: {"wrongly_drawn": table[s][0], "of_them_the_reins": table[s][1], "team_colour_lost": table[s][2]}  # noqa: E731
        result["horse_layer"][str(f)] = name(keep)
        result["splits"]["keep_team_colour"][str(f)] = name(keep)
        result["splits"]["fewest_errors"][str(f)] = name(best)
        result["facings"][str(f)] = {"his_rule": numbers(0), "keep_team_colour": {"parts": name(keep), **numbers(keep)},
                                     "fewest_errors": {"parts": name(best), **numbers(best)},
                                     "every_part_moved": numbers((1 << len(movable)) - 1)}
        for k, s in (("his_rule", 0), ("keep_team_colour", keep), ("fewest_errors", best)):
            totals[k][0] += table[s][0]
            totals[k][1] += table[s][2]
        print(f"facing {f}: keeping team colour {name(keep)} -> wrongly drawn {table[keep][0]}; fewest errors "
              f"{name(best)} -> {table[best][0]}, team colour lost {table[best][2]}; his rule {table[0][0]}")
    result["totals"] = {k: {"wrongly_drawn": v[0], "team_colour_lost": v[1]} for k, v in totals.items()}
    print("totals", result["totals"])
    OUT.write_text(json.dumps(result, indent=1), encoding="utf-8")
    print("wrote", OUT)


main()
