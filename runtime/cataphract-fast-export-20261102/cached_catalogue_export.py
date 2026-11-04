"""Opt-in exact packet reuse over the unchanged staged native PBR2x arm.

This packet-only API never claims cached half/depth words are raw float32
render fields. Default pool streams and fresh benchmarking are unchanged.
No native imports, IDs or render work occur at module import.
"""
import copy
import os
import struct
import threading

from compact_packet_keys import CompactPacketKeys, actual_render_state, _receipt_runtime, valid_sha


def need(value, message):
    if not value: raise RuntimeError(message)


class _CompleteBatchHit(Exception):
    def __init__(self, session, packets):
        self.session, self.packets = session, packets


def packet_info(packet, *, case, face, phase, origin, hit):
    magic, w, h, x, y, scale, flags = struct.unpack("<4s6H", packet[:16])
    need(magic == b"CLY1" and scale == 2 and flags == 0, "Verified CLY1 packet required")
    return dict(case=case, facing=face, phase=phase, x=x, y=y, width=w, height=h,
        scale=scale, bytes=len(packet), origin=list(origin), representation="pbr2x",
        cache_hit=hit, raw_fields_available=False, quality_equivalence_verified=False)


class PacketCacheSession:
    """One immutable phase96 pool, with publication deferred past native close."""
    def __init__(self, cap, store, pending, *, renderer_semantics, encoder_semantics,
                 max_batch_bytes=64*2**20):
        need(cap.phase == 96 and cap.input.source_frame == 96 and not cap._closed
            and pending.store is store and valid_sha(renderer_semantics) and valid_sha(encoder_semantics)
            and type(max_batch_bytes) is int and 0 < max_batch_bytes <= 64*2**20,
            "Explicit bounded phase96 cache adapter required")
        self.cap, self.store, self.pending = cap, store, pending
        self.keys = CompactPacketKeys(cap.input)
        self.renderer, self.encoder = renderer_semantics, encoder_semantics
        self.maximum = max_batch_bytes
        self.owner = (os.getpid(), threading.get_ident())
        self.backend = self.current = None
        self.busy = self.failed = False
        self.completed_streams = 0
        self.bookend = None
        self.hits = self.misses = self.hit_packets = self.rendered_packets = 0

    def guard(self):
        need(self.owner == (os.getpid(), threading.get_ident()) and not self.failed,
            "Packet cache session belongs to one healthy process/thread")
        need(not self.cap._closed and not self.cap.input.closed and self.cap.phase == 96,
            "Cache session cannot cross its immutable native pose/lifetime")

    def bind_backend(self, backend):
        self.guard()
        need(self.backend is None and backend.cap is self.cap, "One exact cache readback backend required")
        self.backend = backend

    def begin_stream(self):
        self.guard()
        need(not self.busy and self.current is None and self.backend is self.cap.render_backend,
            "Nonreentrant stream with its exact active cache backend required")
        self.busy = True

    def begin_batch(self, plan, boxes, active):
        self.guard()
        need(self.busy and self.current is None and len(plan.placements) <= self.cap.max_contexts,
            "One bounded complete native batch required")
        self.current = dict(plan=plan, boxes=boxes, active=active, keys=None)

    def lookup_staged(self, backend, arm, extent):
        """Called by the native backend AFTER _render_arm's complete staging."""
        self.guard()
        need(self.busy and self.current is not None and backend is self.backend
            and self.cap.render_backend is backend and arm == "pbr2x",
            "Cache lookup requires the exact staged PBR2x backend")
        c, cap = self.current, self.cap
        plan, boxes = c["plan"], c["boxes"]
        need(extent == (plan.width, plan.height) and c["keys"] is None,
            "Actual cache film differs or was looked up twice")
        entries = []
        for entry, px, py in plan.placements:
            case, face = cap.entry_views[entry]
            slot = c["active"][entry]
            offsets = {ob.pass_index for ob in cap._slots[slot]["objects"]}
            need(len(offsets) == 1, "One actually staged depth/axis offset per context required")
            offset = next(iter(offsets))
            entries.append(dict(case=case, facing=face, placement=[px, py, *boxes[entry][2:]],
                view_axis_offset=float(offset), depth_offset=float(offset), slot=slot))
        native = _receipt_runtime()
        projection = {}
        for key in self.keys.frame["camera"]:
            value = getattr(cap.cam, key)
            if key in ("R", "U", "D", "C"):
                need(getattr(value, "shape", None) == (3,) and value.dtype.str == "<f8",
                    "Exact float64 ProjectionCamera basis vectors required")
                value = value.tolist()  # Native primitive accepts Python scalars, not np.float64.
            projection[key] = native.primitive(value)
        state = actual_render_state(cap.input)
        film = dict(extent=list(extent), camera=projection,
            crop={entry: list(boxes[entry]) for entry, _, _ in plan.placements},
            sampler=copy.deepcopy(self.keys.sampler), render_state=state)
        c["keys"] = self.keys.color_batch(entries, film=film,
            renderer_semantics=self.renderer, encoder_semantics=self.encoder)
        packets, missing, total = {}, False, 0
        for identity, key in c["keys"].items():
            packet = self.store.read(key)  # Corruption is a refusal, never a miss.
            if packet is None: missing = True
            else:
                total += len(packet)
                need(total <= self.maximum, "Cached native batch exceeds owned packet-memory admission")
                packets[identity] = packet
        if not missing:
            self.hits += 1; self.hit_packets += len(packets)
            cap.stage("packet_cache_hit", packets=len(packets), actual_render_skipped=True)
            raise _CompleteBatchHit(self, packets)
        self.misses += 1  # A partial hit still renders the COMPLETE original batch.
        cap.stage("packet_cache_miss", packets=len(c["keys"]), complete_batch_render=True)

    def stage_miss(self, case, face, packet):
        self.guard()
        need(self.current is not None and self.current["keys"] is not None,
            "Rendered packet lacks its actual staged dependency key")
        self.pending.add(self.current["keys"][(case, face)], packet)
        self.rendered_packets += 1

    def end_batch(self):
        self.current = None

    def end_stream(self, success):
        self.current, self.busy = None, False
        if not success:
            self.failed = True
            return
        try:
            self.bookend = self.keys.bookend()
            self.completed_streams += 1
        except BaseException:
            self.failed = True
            raise

    def publish_closed(self, *, pool_cleanup, source_cleanup, producer_ref):
        """Native owner receipts must already exist; there are no native writes."""
        need(self.owner == (os.getpid(), threading.get_ident()) and not self.failed and not self.busy
            and self.current is None and self.completed_streams > 0 and self.bookend["complete"] is True
            and self.backend is not None and self.backend.closed and self.backend.record["complete"] is True
            and self.cap.render_backend is None and self.cap._closed and self.cap.input.closed
            and pool_cleanup.get("complete") is True and pool_cleanup.get("remaining_owned_ids") == 0
            and source_cleanup.get("complete") is True and source_cleanup.get("remaining_owned_ids") == 0,
            "Complete source/input/backend/pool/native-owner closure required before cache publication")
        evidence = dict(schema="cat-pending-packet-closure/1", complete=True,
            inputs_verified=True, source_verified=True, backend_closed=True,
            pool_closed=True, ownership_closed=True, producer_ref=producer_ref)
        return self.pending.publish(evidence)


class CacheReadbackMixin:
    def __init__(self, cap, mode, pre_close, *, packet_cache):
        need(type(packet_cache) is PacketCacheSession and packet_cache.cap is cap,
            "Exact opt-in packet cache session required")
        super().__init__(cap, mode, pre_close)
        self.packet_cache = packet_cache
        packet_cache.bind_backend(self)

    def render(self, arm, extent):
        self.validate(arm)
        self.packet_cache.lookup_staged(self, arm, extent)
        return super().render(arm, extent)


class CachedPacketStreamMixin:
    def stream_cached_packets(self, consume, cache, *, plan_indices=None):
        """Emit (case, face, exact CLY bytes, metadata); raw fields are unavailable."""
        need(type(cache) is PacketCacheSession and cache.cap is self and callable(consume)
            and (plan_indices is None or type(plan_indices) is tuple and plan_indices
                and all(type(i) is int and i >= 0 for i in plan_indices)
                and len(set(plan_indices)) == len(plan_indices)), "Explicit opt-in packet-only stream required")
        cache.begin_stream()
        camera = saved_layout = None
        saved_mute, success = self.fields.mute, False
        primary = None
        reports, count = [], 0
        try:
            self.restore_single()
            camera = self._pool_module.PixelScale(self)
            camera.set(2)
            boxes = self._boxes(list(self.entry_views))
            plans = self._pool_module.plan_batches(boxes, width=self.tile_width,
                max_pixels=self.max_pixels, max_entries=self.max_contexts)
            chosen = tuple(enumerate(plans))
            if plan_indices is not None:
                need(all(i < len(plans) for i in plan_indices), "Original complete-plan index required")
                chosen = tuple((i, plans[i]) for i in plan_indices)
            need(all(plan.pixels <= self.max_pixels and 1 <= len(plan.placements) <= self.max_contexts
                for _, plan in chosen), "Unchanged native complete-batch bounds required")
            saved_layout = self._field_layout()
            for index, plan in chosen:
                group = [entry for entry, _, _ in plan.placements]
                self._stage_pool(group)
                active = {entry: slot for slot, entry in enumerate(group)}
                cache.begin_batch(plan, boxes, active)
                geometry = None
                source = packet = info = None
                try:
                    try:
                        geometry, report = self._render_arm(plan, boxes, "pbr2x", active)
                    except _CompleteBatchHit as hit:
                        need(hit.session is cache, "Refuse a foreign cached-batch control signal")
                        report = dict(arm="pbr2x", width=plan.width, height=plan.height,
                            entries=len(group), render_seconds=0., transport="exact_cached_CLY1",
                            raw_fields_available=False, cache_hit=True)
                        try:
                            for entry in group:
                                case, face = self.entry_views[entry]
                                packet = hit.packets[(case, face)]
                                consume(case, face, packet, packet_info(packet, case=case, face=face,
                                    phase=self.phase, origin=boxes[entry][:2], hit=True))
                                packet = None
                                count += 1
                        finally:
                            hit.packets.clear()  # Also release the exception traceback's shared dictionary.
                    else:
                        report.update(cache_hit=False, raw_fields_available=False)
                        for entry in group:
                            case, face = self.entry_views[entry]
                            source = geometry[entry]
                            packet, info = self.encode(source["rgba"], source["depth"], source["team"], source["origin"])
                            need(info["scale"] == 2, "Maintained native encoder must retain scale2")
                            cache.stage_miss(case, face, packet)
                            consume(case, face, packet, packet_info(packet, case=case, face=face,
                                phase=self.phase, origin=source["origin"], hit=False))
                            source = packet = info = None
                            count += 1
                    reports.append(dict(report, original_plan=index))
                finally:
                    if geometry is not None: geometry.clear()
                    source = packet = info = None
                    cache.end_batch()
                    for slot in self._slots:
                        for ob in slot["objects"]: ob.hide_render = True
                        for light in slot["lights"]: light.hide_render = True
                self.stage("after_pool_release", released_rasters=True, persistent_slots=True, **self.stats())
            success = True
            return dict(views=count, mode="pbr2x", batches=reports, cache_hits=cache.hits,
                cache_misses=cache.misses, fresh_unit_qualified=False, **self.stats())
        except BaseException as error:
            primary = error
            raise
        finally:
            cleanup_errors = []
            try:
                for mesh, colors, _ in self.tile_geometry.values():
                    for index, material in enumerate(colors): mesh.materials[index] = material
                if saved_layout is not None: self._field_layout(saved_layout)
                self.fields.mute = saved_mute
                self.restore_single()
                if camera is not None: camera.restore()
            except BaseException as error:
                success = False
                cleanup_errors.append(error)
            try: cache.end_stream(success)
            except BaseException as error: cleanup_errors.append(error)
            if cleanup_errors:
                if primary is not None:
                    raise BaseExceptionGroup("Cached packet stream and cleanup failed", [primary, *cleanup_errors])
                if len(cleanup_errors) == 1: raise cleanup_errors[0]
                raise BaseExceptionGroup("Cached packet stream cleanup failed", cleanup_errors)


def cached_capture_class(*, resident=False, pool_module=None, resident_mixin=None):
    from catalogue_pool import capture_class
    base = capture_class(resident=resident, pool_module=pool_module, resident_mixin=resident_mixin)
    return type("OptInCached"+base.__name__, (CachedPacketStreamMixin, base), {})


def cached_backend_class(base=None):
    if base is None:
        from pool_readback import DirectPoolReadback as base
    return type("OptInCached"+base.__name__, (CacheReadbackMixin, base), {})
