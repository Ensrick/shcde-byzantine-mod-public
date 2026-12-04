"""Offline tests of tools/selftest/s3cargo_archive.py (harness 0.1.35) on synthetic saves.

The encoder below writes the record layout the reader decodes (APSV envelope, WPW2 payload, custody trailer) inside a
zip member named like the game's ModSaveData entry. Run: py -3 -I tools/selftest/test_s3cargo_archive.py
"""
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
import zipfile
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s3cargo_archive as a  # noqa: E402

CATALOGUE = "AB" * 32
PASSED = FAILED = 0


def t(name, ok, detail=""):
    global PASSED, FAILED
    if ok:
        PASSED += 1
    else:
        FAILED += 1
    print(f"{'PASS' if ok else 'FAIL'} {name}{'' if ok else ': ' + str(detail)}")


def envelope(payload, version=3, reader=3):
    entries = b""
    count = 0
    if payload is not None:
        name = b"workshops"
        entries = struct.pack("<H", len(name)) + name + struct.pack("<i", len(payload)) + payload
        count = 1
    head = struct.pack("<4sHHHHiiii", b"APSV", 1, 1, 32, 0, version, reader, count, len(entries))
    crc = zlib.crc32(entries, zlib.crc32(head))
    return head + struct.pack("<I", crc) + entries


def payload(workers, custody):
    body = (b"WPW2" if custody else b"WPW1") + CATALOGUE.encode("ascii") + struct.pack("<ii", 1, len(workers))
    body += struct.pack("<HI", 7, 7007) + b"\0" * 10                       # one building row
    for slot, gid, home_slot, home_gid, option, phase in workers:
        row = struct.pack("<HIHIB", slot, gid, home_slot, home_gid, option) + b"\0" * 6
        body += row + bytes([phase << 1])
    if custody:
        body += struct.pack("<H", len(custody))
        for slot, player, removed, quarantined in custody:
            body += struct.pack("<HB", slot, player | (0x10 if removed else 0) | (0x20 if quarantined else 0))
    return body


def write_save(path, record):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("gamestate.bin", b"x" * 10)
        if record is not None:
            z.writestr(a.MEMBER, record)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make_run(root, before_record, after_record, **override):
    run = Path(root)
    (run / "s3-saves").mkdir(parents=True, exist_ok=True)
    sb = write_save(run / "s3-saves" / "s3-cargo-checkpoint.sav", before_record)
    sa = write_save(run / "s3-saves" / "s3-cargo-final.sav", after_record)
    manifest = {"worker_slot": 41, "worker_global": 9041, "home_slot": 12, "home_global": 3012, "issuing_player": 1,
                "checkpoint": "s3-cargo-checkpoint.sav", "checkpoint_sha256": sb,
                "final": "s3-cargo-final.sav", "final_sha256": sa}
    manifest.update(override)
    (run / "s3-cargo.json").write_text(json.dumps(manifest), encoding="utf-8")
    return run


CARRIER = (41, 9041, 12, 3012, 1, 2)
GOOD_BEFORE = envelope(payload([CARRIER], [(41, 1, True, False)]))
GOOD_AFTER = envelope(None, version=2, reader=2)
OTHER_AFTER = envelope(payload([(55, 9055, 13, 3013, 1, 0)], []), version=2, reader=2)


def run_case(before, after, **override):
    with tempfile.TemporaryDirectory() as d:
        return a.check_run(make_run(d, before, after, **override))


code, r = run_case(GOOD_BEFORE, GOOD_AFTER)
t("checkpoint names the carrier with home-removed custody, final has no payload: PASS", code == 0 and r["status"] == "PASS", r)
code, r = run_case(GOOD_BEFORE, OTHER_AFTER)
t("final with another worker's row and no trailer still PASS", code == 0, r)
code, r = run_case(GOOD_BEFORE, GOOD_BEFORE)
t("final still holding the carrier's row FAILS", code == 1 and "still has a row" in r["reason"], r)
code, r = run_case(envelope(payload([CARRIER], [(41, 1, False, False)])), GOOD_AFTER)
t("custody without home_removed FAILS", code == 1 and "custody" in r["reason"], r)
code, r = run_case(envelope(payload([CARRIER], [(41, 1, True, True)])), GOOD_AFTER)
t("quarantined custody FAILS", code == 1 and "custody" in r["reason"], r)
code, r = run_case(envelope(payload([CARRIER], [(41, 2, True, False)])), GOOD_AFTER)
t("custody issued by another player FAILS", code == 1, r)
code, r = run_case(envelope(payload([(41, 9999, 12, 3012, 1, 2)], [(41, 1, True, False)])), GOOD_AFTER)
t("worker row with another global id FAILS", code == 1 and "not the carrier" in r["reason"], r)
code, r = run_case(envelope(payload([(41, 9041, 12, 3012, 1, 1)], [])), GOOD_AFTER)
t("worker row not in phase Cargo FAILS (legacy WPW1 payload)", code == 1 and "phase Cargo" in r["reason"], r)
code, r = run_case(envelope(None), GOOD_AFTER)
t("checkpoint without Workshop payload FAILS", code == 1 and "reader-3" in r["reason"], r)
code, r = run_case(None, GOOD_AFTER)
t("checkpoint without the archive member FAILS", code == 1 and "no unique exact Workshop archive member" in r["reason"], r)
code, r = run_case(GOOD_BEFORE, GOOD_AFTER, checkpoint_sha256="0" * 64)
t("checkpoint digest differing from the manifest FAILS", code == 1 and "SHA-256 differs" in r["reason"], r)
bad = bytearray(GOOD_BEFORE)
bad[-1] ^= 1
code, r = run_case(bytes(bad), GOOD_AFTER)
t("corrupted envelope (checksum) FAILS", code == 1 and "checksum" in r["reason"], r)
code, r = run_case(GOOD_BEFORE, GOOD_AFTER, final=None)
t("no final save in the manifest is SKIP (exit 2)", code == 2 and r["status"] == "SKIP", r)
with tempfile.TemporaryDirectory() as d:
    code, r = a.check_run(d)
t("no manifest is SKIP (exit 2)", code == 2 and "s3-cargo.json" in r["reason"], r)

print(f"test_s3cargo_archive: {PASSED} PASS, {FAILED} FAIL")
sys.exit(1 if FAILED else 0)
