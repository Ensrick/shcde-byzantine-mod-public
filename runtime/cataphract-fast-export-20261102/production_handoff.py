"""Detached coverage observations at the exact production frame-2 handoff."""
from hashlib import sha256

import numpy as np

from phase2_coverage import ACTION, EXTENT, FACING, FRAME, GROUP, FilmCoverage


def field_digest(array):
    buffer = memoryview(array).cast("B") if array.flags.c_contiguous else array.tobytes(order="C")
    return sha256(buffer).hexdigest()


class ProductionHandoff:
    def __init__(self):
        self.film = None
        self.rows = {}
        self.first_difference = None
        self.phase_complete = False

    def native_film(self, plan_index, plan, boxes, fields):
        if plan_index != 8 * GROUP + FACING:
            return
        if self.film is not None:
            raise RuntimeError("Duplicate native production target film")
        origins, sizes, positions = {}, {}, {}
        cases = []
        for entry, x, y in plan.placements:
            case, separator, face = entry.rpartition("__face_")
            if not separator or face != str(FACING):
                raise ValueError("Original production target facing required")
            cases.append(case)
            sizes[case] = boxes[entry]
            origins[case] = tuple(boxes[entry][:2])
            positions[case] = (x, y)
        observer = FilmCoverage(cases, (plan.width, plan.height), sizes, positions, np)
        observer.observe(fields)
        self.film = observer.record
        self.rows = {
            row["case"]: dict(origin=list(origins[row["case"]]), nativeAlphaSha256=row["floatSha256"]["alpha"],
                              nativePositiveAlpha=row["positive"]["alpha"])
            for row in self.film["tiles"]
        }

    def callback(self, key, arrays, origin):
        case, frame, face = key
        if frame != FRAME or face != FACING or case not in self.rows:
            return
        row = self.rows[case]
        if "callbackSha256" in row or list(origin) != row["origin"]:
            raise RuntimeError("Production target callback identity or origin changed")
        rgba, _, _ = arrays
        alpha = rgba[:, :, 3]
        row["callbackAlphaSha256"] = field_digest(alpha)
        row["callbackPositiveAlpha"] = int(np.count_nonzero(alpha > 0))
        row["callbackSha256"] = [field_digest(array) for array in arrays]
        if row["callbackAlphaSha256"] != row["nativeAlphaSha256"]:
            self._mismatch(case, "native-to-callback")

    def queue_copy(self, key, arrays):
        case, frame, face = key
        if frame != FRAME or face != FACING or case not in self.rows:
            return
        row = self.rows[case]
        rgba, _, _ = arrays
        row["queuePositiveAlpha"] = int(np.count_nonzero(rgba[:, :, 3] > 0))
        row["queueSha256"] = [field_digest(array) for array in arrays]
        row["queueInputReadonly"] = all(not array.flags.writeable for array in arrays)
        if not row["queueInputReadonly"] or row["queueSha256"] != row.get("callbackSha256"):
            self._mismatch(case, "callback-to-queue-copy")

    def verify_complete_stream(self):
        if len(self.rows) != 14 or any("queueSha256" not in row for row in self.rows.values()):
            raise RuntimeError("Complete production target handoff evidence required")

    def _mismatch(self, case, boundary):
        self.first_difference = dict(case=case, boundary=boundary)
        raise RuntimeError(f"Production coverage handoff changed at {boundary}: {case}")

    def report(self):
        blank_native = [case for case, row in self.rows.items() if row["nativePositiveAlpha"] == 0]
        return dict(schema="cat-production-coverage-handoff/1", action=ACTION,
                    sourceFrame=FRAME, facing=FACING, extent=list(EXTENT),
                    film=self.film, tiles=self.rows, firstDifference=self.first_difference,
                    blankNativeTiles=blank_native, phaseComplete=self.phase_complete,
                    qualityVerified=False, installed=False)
