"""Repair saved Cataphract fields against its authenticated same-frame reference.

This is the data-only two-phase recovery path. It leaves both banks intact and
writes new comparison packets. It requires the exact retained checkpoint and
frozen reference recipes. A frame without that reference has no repair path.
"""
import hashlib
from pathlib import Path
import zlib

import numpy as np

from actual_phase_quality import ActualPhaseOneCase, ActualPhaseOverlay
from composition_quality_probe import publish
from native_packet_read import decode
from retained_phase1_checkpoint import RetainedPhaseOneCheckpoint

DTYPE = np.dtype([("fields", "<u2", (5,)), ("depth", "<u2")])
MAX_PACKET_BYTES = 256 * 1024
# Three independently checked copies of one facing, including wide facings.
MAX_FACING_BYTES = 16 * 1024**2
RETAINED_FOLDER = "_work/cataphract-full-variants-20261028/fast_pilot_banks/ordinary_resident2_20261201_admission_retry_1"


def _repair_color(reference, retained):
    """Keep all retained beauty words and restore reference depth/TEAM words."""
    reference_header, reference_raw = decode(reference)
    retained_header, retained_raw = decode(retained)
    if reference_header != retained_header:
        raise ValueError("Reference and retained packet crop differ")
    original = np.frombuffer(reference_raw, DTYPE)
    recovered = np.frombuffer(retained_raw, DTYPE).copy()
    reference_fields, fields = original["fields"], recovered["fields"]
    values = fields.view("<f2")
    reference_values = reference_fields.view("<f2")
    if (not np.array_equal(reference_fields[:, 3], fields[:, 3])
            or not np.isfinite(values).all() or not np.isfinite(reference_values).all()
            or np.any(values < 0) or np.any(reference_values < 0)):
        raise ValueError("Reference requires exact alpha and finite nonnegative fields")
    if (np.any(values[:, :3] > 64) or np.any(reference_values[:, :3] > 64)
            or np.any(values[:, 3].astype(np.float32) > np.float32(1.001))
            or np.any(values[:, 4] > values[:, 3])
            or np.any(reference_values[:, 4] > reference_values[:, 3])):
        raise ValueError("Color, alpha or TEAM is outside the packet contract")
    covered = values[:, 3] > 0
    depth, reference_depth = recovered["depth"], original["depth"]
    if (np.any(depth[covered] == 65535) or np.any(reference_depth[covered] == 65535)
            or np.any(depth[~covered] != reference_depth[~covered])):
        raise ValueError("Reference differs in covered/empty depth validity")
    depth_delta = np.abs(depth.astype(np.int32) - reference_depth.astype(np.int32))
    team_delta = np.abs(fields[:, 4].astype(np.int32) - reference_fields[:, 4].astype(np.int32))
    if np.any(depth_delta > 1) or np.any(team_delta > 1) or np.any(team_delta[~covered]):
        raise ValueError("Difference exceeds one depth millimeter or one TEAM half-word step")
    changes = dict(depth=int(np.count_nonzero(depth_delta)), team=int(np.count_nonzero(team_delta)))
    if not any(changes.values()):
        return retained, changes
    depth[:] = reference_depth
    fields[:, 4] = reference_fields[:, 4]
    compressor = zlib.compressobj(1, zlib.DEFLATED, -15)
    packet = retained_header + compressor.compress(memoryview(recovered).cast("B")) + compressor.flush()
    header, raw = decode(packet)
    if header != retained_header or raw != recovered.tobytes() or len(packet) > MAX_PACKET_BYTES:
        raise ValueError("Corrected packet fails readback")
    return packet, changes


def prepare_facing(case_path, phase, facing, output):
    """Extract one facing's actual comparison data and exact repair receipt."""
    if type(phase) is not int or phase not in (0, 1) or type(facing) is not int or not 0 <= facing < 8:
        raise ValueError("Only actual retained frames 0/1 and facings 0–7 are supported")
    case = ActualPhaseOneCase.read(case_path)
    return RetainedFieldRepair(case).prepare_facing(phase, facing, output)


class RetainedFieldRepair:
    """Reuse a single authenticated read-only bank session across facings."""
    def __init__(self, case):
        if case.bank_root != Path(__file__).resolve().parents[2] / RETAINED_FOLDER:
            raise ValueError("Exact retained source bank is required")
        self.case = case
        self.overlay = ActualPhaseOverlay(case, np, checkpoint_api=RetainedPhaseOneCheckpoint).load()

    def prepare_facing(self, phase, facing, output):
        if type(phase) is not int or phase not in (0, 1) or type(facing) is not int or not 0 <= facing < 8:
            raise ValueError("Only actual retained frames 0/1 and facings 0–7 are supported")
        return _extract_facing(self.case, self.overlay, phase, facing, output)


def _extract_facing(case, overlay, phase, facing, output):
    output = Path(output).resolve()
    output.mkdir(exist_ok=False)
    labels = ("reference", "baseline", "repaired")
    rows = {label: [] for label in labels}
    for label in labels:
        (output / label).mkdir()
    # The frozen comparator validates all manifest identities before calling a
    # specific facing. Indexes authenticate all declared records. Only the
    # selected facing is materialized and can be read by this diagnostic.
    corrections = []
    copied_bytes = 0
    for face in range(8):
        for name in overlay.keys:
            file_name = f"f{face}_{name}.packet"
            entries = []
            for folder in overlay.sources:
                index = folder / (name + ".idx.partial")
                with index.open("rb") as stream:
                    stream.seek((phase * 8 + face) * 44)
                    column = stream.read(44)
                if len(column) != 44:
                    raise ValueError("Retained index row truncated")
                size = int.from_bytes(column[8:12], "little")
                if not 8 <= size <= MAX_PACKET_BYTES:
                    raise ValueError("Retained packet extent exceeds diagnostic bound")
                entries.append(dict(action="lance_walk", phase=phase, face=face, part=name,
                                    file=file_name, bytes=size, sha256=column[12:].hex()))
            reference_entry, retained_entry = entries
            repaired_entry = dict(retained_entry)
            if face == facing:
                packets = [overlay.reader.packet(folder / (name + ".bin.partial"),
                           folder / (name + ".idx.partial"), phase * 8 + face, closed=False)
                           for folder in overlay.sources]
                if any(hashlib.sha256(value).hexdigest() != entry["sha256"]
                       for value, entry in zip(packets, entries)):
                    raise ValueError("Retained packet SHA differs from manifest")
                reference, retained = packets
                if name.startswith("shadow_"):
                    if reference != retained or not retained.startswith(b"CSH1"):
                        raise ValueError("Retained projected shadow bytes differ")
                    repaired = retained
                else:
                    repaired, changes = _repair_color(reference, retained)
                    if any(changes.values()):
                        corrections.append(dict(part=name, before=retained_entry["sha256"],
                            after=hashlib.sha256(repaired).hexdigest(), reference=reference_entry["sha256"], **changes))
                repaired_entry.update(bytes=len(repaired), sha256=hashlib.sha256(repaired).hexdigest())
                for label, packet in zip(labels, (reference, retained, repaired)):
                    copied_bytes += len(packet)
                    if copied_bytes > MAX_FACING_BYTES:
                        raise ValueError("One-facing packet scratch bound exceeded")
                    with (output / label / file_name).open("xb") as stream:
                        stream.write(packet)
            for label, entry in zip(labels, (reference_entry, retained_entry, repaired_entry)):
                rows[label].append(entry)
    overlay.bookend()
    for label in labels:
        if len(rows[label]) != 640:
            raise ValueError("Full packet identity domain required")
        publish(output / (label + ".json"), dict(schema="cat-low-memory-packets/1", synthetic=False,
            directory=str(output / label), scenarios=[dict(action="lance_walk", phases=[phase],
            width=384, height=384, groundY=240)], packets=rows[label]))
    receipt = dict(schema="cat-reference-constrained-field-repair/1", phase=phase, facing=facing,
        source=case.source_ref, checkpoint_sha256=case.latest_pin["sha256"], corrections=corrections,
        copied_bytes=copied_bytes, covered_facings=[facing], production_release=False, quality_verified=False)
    publish(output / "REPAIR.json", receipt)
    return receipt
