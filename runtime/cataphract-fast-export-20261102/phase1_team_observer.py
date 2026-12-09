"""Read-only pre-encode observer for the two known frame-one TEAM samples."""
import math
import struct

from native_packet_read import decode

SITES = {
    "shield_10_black__face_4": (382, 321),
    "shield_15_black__face_5": (332, 316),
}


def _bits(value):
    return struct.unpack("<I", struct.pack("<f", float(value)))[0]


class PhaseOneTeamObserver:
    """Pass observe to the existing field_observer seam before normalization.

    Each instance observes one original-layout film for one known site.
    The observations contain detached scalar bits, never borrowed film arrays.
    """

    def __init__(self, entry, plan, boxes, np, *, action, source_frame):
        if action != "lance_walk" or type(source_frame) is not int or source_frame != 1 or entry not in SITES:
            raise ValueError("Exact lance_walk source frame 1 and diagnosed shield site required")
        positions = [(px, py) for part, px, py in plan.placements if part == entry]
        if len(positions) != 1 or not 0 < plan.width * plan.height <= 2**20:
            raise ValueError("One matching entry in the existing bounded film required")
        px, py = positions[0]
        left, top, width, height = boxes[entry]
        x, y = SITES[entry]
        if not (0 <= px and px + width <= plan.width and 0 <= py and py + height <= plan.height
                and left <= x < left + width and top <= y < top + height):
            raise ValueError("Known site outside the exact film placement")
        self.entry = entry
        self.extent = (plan.height, plan.width)
        self.pixel = (py + y - top, px + x - left)
        self.np = np
        self._sample = None

    def observe(self, fields):
        if self._sample is not None:
            raise ValueError("One observation per existing film")
        arrays = (fields.rgba, fields.aid, fields.weight, fields.team)
        shape = (self.extent + (4,), self.extent, self.extent, self.extent)
        if any(array.shape != expected or array.dtype != self.np.float32 or array.flags.writeable
               for array, expected in zip(arrays, shape)):
            raise ValueError("Expected borrowed read-only float32 film fields")
        y, x = self.pixel
        alpha = fields.rgba[y, x, 3]
        aid = fields.aid[y, x]
        weight = fields.weight[y, x]
        raw_team = fields.team[y, x]
        if not (all(math.isfinite(value) for value in (alpha, aid, weight, raw_team))
                and 0 < alpha <= 1.001 and weight > 0):
            raise ValueError("The diagnosed site must be covered and finite")
        self._sample = tuple(float(value) for value in (alpha, aid, weight, raw_team))

    def finish(self, packet):
        """Bind the actual packed TEAM word to its observed original inputs."""
        if self._sample is None or len(packet) > 256 * 1024:
            raise ValueError("Missing film observation or unbounded target packet")
        header, payload = decode(packet)
        _, width, height, x, y, _, _ = struct.unpack("<4s6H", header)
        site_x, site_y = SITES[self.entry]
        if not (x <= site_x < x + width and y <= site_y < y + height):
            raise ValueError("Actual packet does not contain the diagnosed site")
        offset = ((site_y - y) * width + site_x - x) * 12
        stored_alpha, stored_team, stored_depth = struct.unpack_from("<3H", payload, offset + 6)
        np = self.np
        alpha, aid, weight, raw_team = np.asarray(self._sample, dtype=np.float32)
        # Match the existing array arithmetic, including float32 division.
        ratio = np.divide(np.asarray([raw_team]), np.asarray([weight]))
        if not (np.isfinite(ratio[0]) and -.0001 <= ratio[0] <= 1.001):
            raise ValueError("Observed TEAM ratio outside the renderer contract")
        normalized = np.clip(ratio, 0, 1) * alpha
        expected_alpha, expected_team = np.asarray(
            [alpha, np.minimum(normalized[0], alpha)], dtype="<f2").view("<u2")
        if stored_alpha != expected_alpha or stored_team != expected_team or stored_depth == 65535:
            raise ValueError("Observed TEAM/weight does not reproduce the actual encoded word")
        return dict(entry=self.entry, source_frame=1, native_xy=[site_x, site_y],
            alpha_bits=_bits(alpha), depth_aid_bits=_bits(aid), weight_bits=_bits(weight),
            raw_team_bits=_bits(raw_team), normalized_team_bits=_bits(normalized[0]),
            stored_alpha=stored_alpha, stored_team=stored_team, stored_depth_mm=stored_depth)
