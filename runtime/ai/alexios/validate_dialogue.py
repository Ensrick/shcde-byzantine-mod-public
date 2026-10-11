"""Validate the Alexios message inventory and render a copy-friendly voice script.

This never creates lordmeta.json or claims that speech has been recorded.
"""

from __future__ import annotations

import argparse
import json
import re
import struct
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SOURCE = HERE / "dialogue.json"
OUTPUT = HERE / "DIALOGUE_FOR_RECORDING.md"
ENUM = (
    REPO.parent
    / "shcde-script-extender/src/SHCDESE.BepInEx/Interop/Enums/AILordMessageType.cs"
)

EXPECTED_KEYS = [
    "IncomingMessage", "Taunt1", "Taunt2", "Taunt3", "Taunt4",
    "AngrySiegeLost", "AngryCastleDamaged", "Defeat", "NervPreSiege",
    "NervWeak", "VictoryGood", "VictoryHarass", "KillPlayer", "KillNpc",
    "RequestGoods", "ThankGoods", "DieAlly", "CongratsOnKill",
    "BoastOfKill", "AllyNeedHelp", "MerryChristmas", "Unk21", "Unk22",
    "About2Siege", "CantAttack", "WontAttack", "CantHelp", "WontHelp",
    "NotSendingGoods", "SentGoods", "TeamWinning", "TeamLosing",
    "WillSendTroops", "WillAttackEnemy",
    *(f"Nickname{i}" for i in range(1, 9)),
]


def validate(data: dict) -> list[dict]:
    assert data["schemaVersion"] == 1
    assert data["lord"] == "Byzantine_Alexios_I_Komnenos"
    profile = json.loads((HERE.parent / "profiles/alexios.json").read_text(encoding="utf-8"))
    assert profile["registeredLocalName"] == data["lord"]
    assert profile["difficulty"] == "Very Hard"
    assert profile["lordAppearanceKind"] == "Alexios"
    assert {row["unitKey"] for row in profile["targets"]} == {
        "byzantine:hoplite", "byzantine:sentinel", "byzantine:vanguard",
        "byzantine:border_rider", "byzantine:cataphract", "byzantine:varangian",
        "byzantine:icon_bearer", "byzantine:fire_siphoner",
    }
    slots = data["slots"]
    assert len(slots) == len(EXPECTED_KEYS)
    for number, (slot, expected) in enumerate(zip(slots, EXPECTED_KEYS)):
        assert (slot["id"], slot["key"]) == (number, expected), (number, slot)
        if number in (21, 22):
            assert slot["en"] is None and slot["el"] is None
            assert slot["video"] is None
            continue
        assert slot["video"] in ("neutral", "confident", "worried", "angry")
        assert slot["direction"] and slot["en"] and slot["el"]
        assert "\n" not in slot["en"] and "\n" not in slot["el"]
        if number >= 34:
            assert "nickname-use-unverified" in slot["status"]
    for expression in ("neutral", "confident", "worried", "angry"):
        video = HERE / data["videoBase"] / f"alexios_{expression}.webm"
        assert video.is_file(), video
    avatar = HERE / "assets/avatar_candidate.png"
    raw = avatar.read_bytes()
    assert raw[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack(">II", raw[16:24]) == (144, 144)
    assert len(raw) < 80_000
    if ENUM.is_file():
        source = ENUM.read_text(encoding="utf-8-sig")
        mapped = {
            int(index): key
            for key, index in re.findall(r"^\s*(\w+)\s*=\s*(\d+)\s*,?", source, re.M)
        }
        for number, key in enumerate(EXPECTED_KEYS):
            assert mapped.get(number) == key, (number, key, mapped.get(number))
    return slots


def render(data: dict, slots: list[dict]) -> str:
    out = [
        "# Alexios I Komnenos — dialogue for recording",
        "",
        "Draft for author review, not recorded or installed. One take per known",
        "message slot. Standard Modern Greek is the intended spoken language;",
        "the English text is a side-by-side meaning check. Greek wording needs a",
        "native-speaker review before the final voice generation.",
        "",
        f"**Voice:** {data['voiceDirection']}",
        "",
        "The reaction WebMs are silent and separate from speech. They last",
        "four to five seconds; do not time-stretch the delivery to fit until",
        "the game's shorter-video/longer-audio behavior is tested.",
        "",
        "## Mapped message lines",
        "",
    ]
    for slot in slots:
        if slot["id"] in (21, 22) or slot["id"] >= 34:
            continue
        out.extend(
            [
                f"### {slot['id']:02d} · {slot['key']}",
                "",
                f"**Direction:** {slot['direction']} Video: `alexios_{slot['video']}.webm`.",
                "",
                f"**English:** {slot['en']}",
                "",
                f"**Greek:** {slot['el']}",
                "",
            ]
        )
    out.extend(
        [
            "## Unverified slots — do not record yet",
            "",
            "`Unk21` and `Unk22` have no verified trigger in the Script Extender",
            "reference and deliberately have no lines. `Nickname1`–`Nickname8`",
            "are short candidate forms below; their insertion context must be",
            "checked before any recording or `lordmeta.json` mapping.",
            "",
            "| Slot | English candidate | Greek candidate |",
            "| --- | --- | --- |",
        ]
    )
    for slot in slots[34:]:
        out.append(f"| {slot['key']} | {slot['en']} | {slot['el']} |")
    out.extend(
        [
            "",
            "The trigger names and integer positions were checked against the",
            "Script Extender's `AILordMessageType` enum when that checkout was",
            "available. `MerryChristmas` is a mapped seasonal event, not a new",
            "game mechanic. Add per-message audio files only after author and",
            "Greek-language review.",
            "",
        ]
    )
    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true", help="write rendered Markdown")
    parser.add_argument("--check", action="store_true", help="verify rendered Markdown is current")
    args = parser.parse_args()
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    rendered = render(data, validate(data))
    if args.write:
        OUTPUT.write_text(rendered, encoding="utf-8")
    elif args.check:
        assert OUTPUT.read_text(encoding="utf-8") == rendered
    else:
        sys.stdout.write(rendered)
    print(f"Alexios dialogue: {len(data['slots'])} enum slots validated", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
