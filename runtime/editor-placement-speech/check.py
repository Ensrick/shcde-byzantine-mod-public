"""Check the production editor/paid speech entry points without running the game.

The check deliberately follows the two placement hooks and the Hoplite event
subscription rather than merely searching the voice-pack classes. It cannot
prove audible playback; the author must check the installed candidate in game.
"""

import argparse
from pathlib import Path


FAMILIES = (
    "SentinelVoices",
    "VanguardVoices",
    "IconBearerVoices",
    "VarangianVoices",
    "FireSiphonerVoices",
    "CataphractVoices",
)


def section(source: str, start: str, end: str) -> str:
    first = source.index(start)
    last = source.index(end, first + len(start))
    return source[first:last]


def check(root: Path) -> list[str]:
    units = (root / "runtime/units/src/UnitPlacement.cs").read_text(encoding="utf-8")
    rider = (root / "runtime/preview/src/BorderRiderPlacement.cs").read_text(encoding="utf-8")
    hoplite = (root / "runtime/preview/src/HopliteAudioRuntime.cs").read_text(encoding="utf-8")
    paid_units = section(units, "internal unsafe bool TryTagPaidReservation(", "internal unsafe void Install()")
    editor_units = section(units, "subscriptions.Add(UnitR3EventHooks.OnUnitCreate", "subscriptions.Add(UnitR3EventHooks.OnUnitDelete")
    paid_rider = section(rider, "internal unsafe bool TryTagPaidReservation(", "internal unsafe bool IsLocalVoiceIdentity(")
    editor_rider = section(rider, "subscriptions.Add(UnitR3EventHooks.OnUnitCreate", "subscriptions.Add(UnitR3EventHooks.OnUnitDelete")
    failures = []
    for family in FAMILIES:
        paid = f"{family}.QueueRecruitment(unitId, globalId, variant, true);"
        editor = f"{family}.QueueRecruitment(id, global, variant, false);"
        if paid not in paid_units:
            failures.append(f"paid {family} call missing")
        if editor in editor_units or editor in units:
            failures.append(f"editor {family} recruitment call remains")
    if "BorderRiderVoices.QueueRecruitment(log, unitId, globalId, true);" not in paid_rider:
        failures.append("paid Border Rider call missing")
    if "BorderRiderVoices.QueueRecruitment(log, id, global, false);" in editor_rider:
        failures.append("editor Border Rider recruitment call remains")
    if "placement.HoplitePaidReserved += QueuePaidReservationBark;" not in hoplite:
        failures.append("paid Hoplite subscription missing")
    if "placement.HoplitePlaced += QueueEditorPlacementBark;" in hoplite or "QueueEditorPlacementBark" in hoplite:
        failures.append("editor Hoplite recruitment subscription remains")
    if "pendingRecruit.Enqueue((unitId, globalId, true))" not in hoplite:
        failures.append("paid Hoplite queue missing")
    if "pack.MarkerFor(\"Hoplite_Recruit1.wav\")" not in hoplite:
        failures.append("paid Hoplite playback missing")
    return failures


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    problems = check(args.root)
    if problems:
        for problem in problems:
            print("FAIL", problem)
        raise SystemExit(1)
    print("PASS: eight editor placement routes silent; eight paid recruitment routes retained")
