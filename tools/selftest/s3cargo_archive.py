"""S3 retained cargo (harness 0.1.35): offline readback of the Workshop record in the two run-folder saves.

The decoder is Codex's reviewed reader for APIShared #170's Workshop archive member, copied unchanged in behaviour
from shcde-framework-plan/.local/autonomous-20261130/workshop-cargo-native-checkpoint-readback-20261203-2/checkpoints.py
(sha256 c38d68efc3d783f3c23d06f0e2d6bd9cb5aca1a1b9f519b85d41c3e9d35e7e70, written for draft 81f3959). The record
format files (WeaponProductionSave.cs, WeaponProductionCargoCheckpoint.cs) are byte-identical between 81f3959 and the
RC head d331c2f (git diff 81f3959 d331c2f, checked 2026-12-04).

What is new here is the run-folder mode the runner calls after the game exits:

    py -3 -I tools/selftest/s3cargo_archive.py run <run folder>

It reads <run>/s3-cargo.json (written by ScenarioS3Cargo), checks both saves' SHA-256 against it and requires:
  checkpoint (between the terminal removal and the first credit): a reader-3 record naming the exact carrier
             (slot, global id, home slot, home global id, phase Cargo) with custody issued by player 1,
             home_removed=True and quarantined=False;
  final      (after the full credit): the carrier's slot is in neither the worker rows nor the custody trailer.
The catalogue digests are reported, not compared: the harness has no independent expected value for them.
Exit 0 = PASS, 1 = FAIL (a refusal names the first violated requirement), 2 = cannot check (inputs missing).
One JSON object goes to stdout either way.
"""
from dataclasses import asdict, dataclass
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import sys
import zipfile
import zlib


MEMBER = "_SE_ModData_APIShared_WeaponProduction.msgpack"
MAX_RECORD = 8 * 1024 * 1024
MAX_ENTRY = 1024 * 1024
MAX_BUILDINGS, MAX_WORKERS = 3999, 9999
HEADER_WIDTH, BUILDING_WIDTH, WORKER_WIDTH = 76, 16, 20
PHASE_CARGO = 2


class InvalidCheckpoint(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise InvalidCheckpoint(reason)


@dataclass(frozen=True)
class Worker:
    slot: int
    gid: int
    home_slot: int
    home_gid: int
    option_index: int
    phase: int


@dataclass(frozen=True)
class Custody:
    issuing_player: int
    home_removed: bool
    quarantined: bool


@dataclass
class WorkshopRecord:
    version: int
    reader: int
    catalogue: str | None
    workers: dict
    custody: dict


def decode_envelope(record):
    require(32 <= len(record) <= MAX_RECORD, "invalid Workshop envelope length")
    magic, writer_env, oldest_env, header, reserved, version, reader, count, size, crc = \
        struct.unpack_from("<4sHHHHiiiiI", record)
    require(magic == b"APSV" and (writer_env, oldest_env, header, reserved) == (1, 1, 32, 0),
            "unsupported Workshop envelope")
    require(1 <= reader <= version <= 3 and 0 <= count <= 16384 and size == len(record) - header,
            "invalid Workshop envelope version or dimensions")
    expected = zlib.crc32(record[32:], zlib.crc32(record[:28]))
    require(expected == crc, "Workshop envelope checksum failed")
    position = header
    entries = {}
    for _ in range(count):
        require(len(record) - position >= 2, "truncated Workshop envelope entry")
        name_size = struct.unpack_from("<H", record, position)[0]
        position += 2
        require(1 <= name_size <= 1024 and len(record) - position >= name_size + 4,
                "invalid Workshop envelope entry name width")
        name = record[position:position + name_size].decode("utf-8")
        position += name_size
        require(name.strip() and len(name.encode("utf-16-le")) <= 512 and name not in entries,
                "invalid or duplicate Workshop envelope entry")
        data_size = struct.unpack_from("<i", record, position)[0]
        position += 4
        require(0 <= data_size <= MAX_ENTRY and len(record) - position >= data_size,
                "invalid Workshop envelope entry length")
        entries[name] = record[position:position + data_size]
        position += data_size
    require(position == len(record), "trailing Workshop envelope bytes")
    return version, reader, entries.get("workshops")


def row_slots(payload, start, count, width, highest):
    previous = 0
    for index in range(count):
        offset = start + index * width
        slot, gid = struct.unpack_from("<HI", payload, offset)
        require(previous < slot <= highest and gid != 0, "unordered or invalid Workshop identity")
        previous = slot
        yield offset, slot, gid


def decode_workshop(record):
    version, reader, payload = decode_envelope(record)
    if payload is None:
        return WorkshopRecord(version, reader, None, {}, {})
    require(len(payload) >= HEADER_WIDTH and payload[:4] in (b"WPW1", b"WPW2"),
            "unknown or truncated Workshop payload")
    trailer_expected = payload[:4] == b"WPW2"
    catalogue = payload[4:68].decode("ascii")
    require(bool(re.fullmatch(r"[A-F0-9]{64}", catalogue)), "invalid Workshop catalogue digest")
    buildings, worker_count = struct.unpack_from("<ii", payload, 68)
    require(0 <= buildings <= MAX_BUILDINGS and 0 <= worker_count <= MAX_WORKERS, "invalid Workshop row counts")
    worker_start = HEADER_WIDTH + BUILDING_WIDTH * buildings
    worker_end = worker_start + WORKER_WIDTH * worker_count
    require(worker_end <= len(payload), "truncated Workshop rows")
    for _ in row_slots(payload, HEADER_WIDTH, buildings, BUILDING_WIDTH, MAX_BUILDINGS):
        pass
    workers = {}
    for offset, slot, gid in row_slots(payload, worker_start, worker_count, WORKER_WIDTH, MAX_WORKERS):
        home_slot, home_gid, option = struct.unpack_from("<HIB", payload, offset + 6)
        phase = payload[offset + 19] >> 1
        require(1 <= home_slot <= MAX_BUILDINGS and home_gid != 0 and option != 0 and phase <= 2,
                "invalid saved Workshop worker")
        workers[slot] = Worker(slot, gid, home_slot, home_gid, option, phase)
    if not trailer_expected:
        require(worker_end == len(payload), "unexpected bytes after legacy Workshop rows")
        return WorkshopRecord(version, reader, catalogue, workers, {})
    require((version, reader) == (3, 3) and len(payload) - worker_end >= 2,
            "Workshop cargo requires a complete reader-3 envelope")
    count = struct.unpack_from("<H", payload, worker_end)[0]
    require(1 <= count <= worker_count and len(payload) - worker_end == 2 + 3 * count,
            "invalid Workshop custody trailer length")
    custody = {}
    previous = 0
    for index in range(count):
        slot, flags = struct.unpack_from("<HB", payload, worker_end + 2 + 3 * index)
        issuing_player = flags & 0x0F
        require(slot > previous and slot in workers and workers[slot].phase == 2
                and flags & 0xC0 == 0 and 1 <= issuing_player <= 8,
                "invalid custody flags or mismatched saved carrier")
        custody[slot] = Custody(issuing_player, bool(flags & 0x10), bool(flags & 0x20))
        previous = slot
    return WorkshopRecord(version, reader, catalogue, workers, custody)


def read_checkpoint(path, expected_sha):
    require(bool(re.fullmatch(r"[0-9a-f]{64}", expected_sha or "")), "checkpoint SHA-256 pin must be lowercase hex")
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
        require(digest == expected_sha, f"{path.name}: archive SHA-256 differs from the run manifest")
        stream.seek(0)
        with zipfile.ZipFile(stream) as archive:
            members = [member for member in archive.infolist() if member.filename.casefold() == MEMBER.casefold()]
            require(len(members) == 1 and members[0].filename == MEMBER, f"{path.name}: no unique exact Workshop archive member")
            member = members[0]
            require(32 <= member.file_size <= MAX_RECORD and not member.flag_bits & 1,
                    f"{path.name}: unsupported Workshop archive member")
            with archive.open(member) as payload:
                record = payload.read(MAX_RECORD + 1)
                require(len(record) == member.file_size, f"{path.name}: truncated Workshop archive member")
        stream.seek(0)
        require(hashlib.file_digest(stream, "sha256").hexdigest() == digest, f"{path.name}: changed during readback")
    return decode_workshop(record)


def summarize(checkpoint):
    return {"recordVersion": checkpoint.version, "minimumReader": checkpoint.reader,
            "catalogue": checkpoint.catalogue, "workerRows": len(checkpoint.workers),
            "custodyRows": len(checkpoint.custody)}


def verify_run_pair(before, after, slot, gid, home_slot, home_gid, player):
    """The run-folder requirements (module docstring). Returns the evidence object or raises InvalidCheckpoint."""
    require((before.version, before.reader) == (3, 3) and before.catalogue is not None,
            "checkpoint save lacks a reader-3 Workshop payload")
    worker = before.workers.get(slot)
    require(worker is not None, f"checkpoint save has no worker row for slot {slot}")
    require((worker.gid, worker.home_slot, worker.home_gid, worker.phase) == (gid, home_slot, home_gid, PHASE_CARGO),
            f"checkpoint worker row {asdict(worker)} is not the carrier {slot}/{gid} of home {home_slot}/{home_gid} in phase Cargo")
    custody = before.custody.get(slot)
    require(custody == Custody(player, home_removed=True, quarantined=False),
            f"checkpoint custody {asdict(custody) if custody else None} is not player {player}, home removed, not quarantined")
    require(slot not in after.workers and slot not in after.custody, f"final save still has a row for slot {slot}")
    return {"checkpoint": summarize(before), "final": summarize(after), "worker": asdict(worker), "custody": asdict(custody),
            "slotAbsentInFinal": True, "proofScope": "offline Workshop archive rows only"}


def check_run(run):
    run = Path(run)
    manifest_path = run / "s3-cargo.json"
    if not manifest_path.is_file():
        return 2, {"status": "SKIP", "reason": "no s3-cargo.json in the run folder (the cargo stages did not reach a save)"}
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not manifest.get("checkpoint") or not manifest.get("final"):
        return 2, {"status": "SKIP", "reason": "the run manifest names " + ("no checkpoint save" if not manifest.get("checkpoint") else "no final save")}
    saves = run / "s3-saves"
    try:
        before = read_checkpoint(saves / manifest["checkpoint"], manifest["checkpoint_sha256"])
        after = read_checkpoint(saves / manifest["final"], manifest["final_sha256"])
        evidence = verify_run_pair(before, after, int(manifest["worker_slot"]), int(manifest["worker_global"]),
                                   int(manifest["home_slot"]), int(manifest["home_global"]), int(manifest["issuing_player"]))
    except (InvalidCheckpoint, OSError, UnicodeError, zipfile.BadZipFile, KeyError, ValueError, struct.error) as error:
        return 1, {"status": "FAIL", "reason": f"{type(error).__name__}: {error}"}
    return 0, {"status": "PASS", **evidence}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="mode", required=True)
    inspect = commands.add_parser("inspect")
    inspect.add_argument("save", type=Path)
    inspect.add_argument("sha256")
    runp = commands.add_parser("run")
    runp.add_argument("run", type=Path)
    args = parser.parse_args()
    if args.mode == "inspect":
        try:
            print(json.dumps(summarize(read_checkpoint(args.save, args.sha256)), indent=2))
            return 0
        except (InvalidCheckpoint, OSError, UnicodeError, zipfile.BadZipFile) as error:
            print(json.dumps({"status": "FAIL", "reason": str(error)}))
            return 1
    code, result = check_run(args.run)
    print(json.dumps(result, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
