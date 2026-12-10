"""Read-only pre-encode observer for the two known frame-one TEAM samples."""
import math
import struct

from native_packet_read import decode
from original_facing_group import OriginalFacingGroupPlanner
from render_catalog import SourceRenderCatalog

SITES = {
    "shield_10_black__face_4": (382, 321),
    "shield_15_black__face_5": (332, 316),
}
FILM_GROUPS = {"shield_10_black__face_4": 1, "shield_15_black__face_5": 2}
FILM_EXTENTS = {"shield_10_black__face_4": (1536, 243),
                "shield_15_black__face_5": (1536, 328)}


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
        depth = np.divide(np.asarray([aid]), np.asarray([weight]))
        if not (np.isfinite(depth[0]) and 0 < depth[0] < 65.534):
            raise ValueError("Observed depth numerator and weight outside the renderer contract")
        expected_depth = int(np.rint(depth * 1000).clip(0, 65534)[0])
        expected_alpha, expected_team = np.asarray(
            [alpha, np.minimum(normalized[0], alpha)], dtype="<f2").view("<u2")
        if stored_alpha != expected_alpha or stored_team != expected_team:
            raise ValueError("Observed TEAM/weight does not reproduce the actual encoded word")
        if stored_depth != expected_depth:
            raise ValueError("Observed depth numerator/weight does not reproduce the actual encoded word")
        return dict(entry=self.entry, source_frame=1, native_xy=[site_x, site_y],
            alpha_bits=_bits(alpha), depth_aid_bits=_bits(aid), weight_bits=_bits(weight),
            raw_team_bits=_bits(raw_team), normalized_team_bits=_bits(normalized[0]),
            normalized_depth_bits=_bits(depth[0]),
            stored_alpha=stored_alpha, stored_team=stored_team, stored_depth_mm=stored_depth)


def select_original_film(schedule, entry):
    """Select the whole original film containing one diagnosed sample."""
    if type(schedule) is not OriginalFacingGroupPlanner or entry not in SITES:
        raise ValueError("Exact original layout and known TEAM site required")
    matching = [film for film in schedule.films
                if any(part == entry for part, _, _ in film.plan.placements)]
    if len(matching) != 1:
        raise ValueError("One unchanged original film containing the site required")
    film = matching[0]
    if ((film.plan.width, film.plan.height) != FILM_EXTENTS[entry] or not 0 < film.plan.pixels <= 2**20
            or len(film.cases) != 30 or film.facing != int(entry[-1])
            or film.group != FILM_GROUPS[entry]):
        raise ValueError("Diagnosed original 30-context film exceeds the one-film scope")
    return film


def capture_one_film(cap, np, entry, *, action, before_sampling):
    """Observe one native film inside an already admitted, owned worker.

    The caller owns the source, native device, renderer and output. This
    returns a detached receipt and one target packet for comparison only.
    """
    if (action != "lance_walk" or type(cap.phase) is not int or cap.phase != 1
            or cap.full_source is not True or cap.plan_policy is not OriginalFacingGroupPlanner
            or type(cap.render_catalog) is not SourceRenderCatalog or not callable(before_sampling)
            or entry not in SITES):
        raise ValueError("Exact lance_walk frame 1 native original-layout role required")
    cycles = cap.s.cycles
    if (cycles.samples != 64 or cycles.seed != 0 or cycles.use_animated_seed
            or cycles.use_adaptive_sampling or cycles.use_denoising):
        raise ValueError("Original 64-sample seed-0 policy required")

    import bpy
    from native_scale_probe import PixelScale
    from original_depth14_control import _restore_current
    from pool_readback import DirectPoolReadback
    from view_batch import plan_batches

    backend = cap.render_backend
    if type(backend) is not DirectPoolReadback or backend.cap is not cap or not backend.entered or backend.closed:
        raise ValueError("Current TEAM observation requires its entered direct readback owner")
    camera = PixelScale(cap)
    saved = None
    muted = cap.fields.mute
    report = dict(cleanup_errors=[])
    try:
        cap.restore_single()
        camera.set(2)
        boxes = cap._boxes(tuple(cap.entry_views))
        schedule = OriginalFacingGroupPlanner(cap.render_keys, cap.entry_views, boxes, plan_batches,
            full_source=True, mode="pbr2x", max_contexts=cap.max_contexts, max_pixels=cap.max_pixels)
        film = select_original_film(schedule, entry)
        observer = PhaseOneTeamObserver(entry, film.plan, boxes, np, action=action, source_frame=cap.phase)
        active = {part: index for index, (part, _, _) in enumerate(film.plan.placements)}
        cap._stage_pool(tuple(active))
        saved = cap._field_layout()
        before_sampling()
        with bpy.context.temp_override(scene=cap.s, view_layer=cap.s.view_layers[0]):
            records, timing = cap._render_arm(film.plan, boxes, "pbr2x", active,
                                             field_observer=observer.observe)
        if (records.keys() != active.keys() or timing["transport"] != "direct"
                or timing["entries"] != len(active)):
            raise ValueError("Current direct film did not return each staged context")
        target = records[entry]
        packet, _ = cap.encode(target["rgba"], target["depth"], target["team"], target["origin"])
        return dict(sample=observer.finish(packet), facing=film.facing, group=film.group,
                    width=film.plan.width, height=film.plan.height, timing=timing,
                    quality_credit=False, bank_credit=False), packet
    finally:
        try:
            try:
                cap._set_pool_visibility()
            finally:
                cap.fields.mute = muted
        finally:
            _restore_current(cap, saved, camera, report)
