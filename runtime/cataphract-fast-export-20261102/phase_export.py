"""One full native phase; caller owns capture/client/writers and checkpoints.

Import and construct after the supervising START gate. This composes existing
pool fields, codec queue, native shadow projection/client and canonical spool;
it neither closes caller resources nor publishes an external progress record.
"""
from collections.abc import Mapping
import hashlib
from pathlib import Path
import struct
import threading
from types import ModuleType
import uuid

from native_packet import encode
from packet_pipeline import PacketEncodePipeline
from phase_spool import PhaseSpool, WORK

HERE = Path(__file__).resolve().parent
PROJECTION = HERE.parent/"cataphract-export-speed-20261029/shadow_union.py"


class PhaseExporter:
    def __init__(self, capture, writers, shadow_client, spool_directory, *, compression_level=1,
                 after_snapshot=None, check=None, encoder=None, production_handoff=None):
        from hybrid_batch import inventory_cases
        from assembly_probe import shadow_catalog
        if type(compression_level) is not int or compression_level not in (1, 3, 6):
            raise ValueError("Explicit lossless compression level1,3 or6 required")
        if after_snapshot is not None and not callable(after_snapshot):
            raise TypeError("Optional owned after-snapshot callback must be callable")
        if check is not None and not callable(check):
            raise TypeError("Optional cooperative safe-boundary check must be callable")
        if encoder is not None and not callable(encoder):
            raise TypeError("Optional explicit packet encoder must be callable")
        render_keys = tuple(inventory_cases())
        extra, shadows = shadow_catalog()
        if (len(render_keys) != 74 or len(set(render_keys)) != 74 or len(shadows) != 6
                or set(render_keys) & set(shadows) or len(extra) != 4):
            raise RuntimeError("Exact original74 render and six shadow banks required")
        if (not isinstance(writers, Mapping) or set(writers) != set(render_keys) | set(shadows)
                or len(writers) != 80 or len({id(writer) for writer in writers.values()}) != 80):
            raise ValueError("Exactly80 distinct native bank writers required")
        if (set(capture.cases) != set(render_keys) | set(extra)
                or tuple(capture.render_keys) != render_keys or set(capture.base_cases) != set(render_keys)
                or set(capture.entry_views.values()) != {(key,face) for key in render_keys for face in range(8)}
                or len(capture.entry_views) != 592 or any(key not in capture.cases for key in shadows.values())):
            raise RuntimeError("Capture inventory differs from exact native catalog and shadow aliases")
        if not all(callable(method) for method in (capture.snapshot, capture.stream_fields, shadow_client.render)):
            raise TypeError("Explicit native snapshot, raw stream and shadow client required")
        source = PROJECTION.read_bytes()
        projection = ModuleType("cat_phase_export_projection")
        projection.__file__ = str(PROJECTION)
        exec(compile(source, str(PROJECTION), "exec"), projection.__dict__)
        if tuple(shadows.values()) != projection.NATIVE_CASES:
            raise RuntimeError("Original six-case shadow membership order changed")
        directory = Path(spool_directory).resolve()
        if directory == WORK or not directory.is_relative_to(WORK):
            raise ValueError("Explicit owned project _work spool directory required")
        self.capture, self.writers, self.shadow_client = capture, dict(writers), shadow_client
        self.render_keys, self.shadows = render_keys, tuple(shadows.items())
        self.magic = {key:b"CLY1" for key in render_keys} | {key:b"CSH1" for key in shadows}
        self.directory, self.level, self._project = directory, compression_level, projection.project_groups
        self.projection_sha256 = hashlib.sha256(source).hexdigest()
        self._owner, self._busy, self.last_spool_path = threading.get_ident(), False, None
        self.after_snapshot = after_snapshot
        self.check = check
        self.encoder = encoder
        self.production_handoff = production_handoff

    def export_phase(self, export_phase, source_frame):
        if threading.get_ident() != self._owner or self._busy:
            raise RuntimeError("Phase export belongs to its constructing thread and cannot re-enter")
        if (type(export_phase) is not int or not 0 <= export_phase <= 0xffffffff//8
                or type(source_frame) is not int or not 0 <= source_frame <= 0x7fffffff):
            raise ValueError("Bounded integer export phase and native source frame required")
        self._busy = True
        spool = None
        trace = self.production_handoff if (export_phase, source_frame) == (2, 2) else None
        try:
            path = self.directory/("phase_"+str(export_phase).zfill(6)+"_"+uuid.uuid4().hex+".spool")
            # Existing writer prefix counts are checked before file creation or snapshot.
            spool = PhaseSpool(self.writers, export_phase, path, self.magic)
            self.last_spool_path = spool.path
            with spool:
                self.capture.snapshot(source_frame)
                if type(self.capture.phase) is not int or self.capture.phase != source_frame:
                    raise RuntimeError("Native snapshot source frame mismatch")
                if self.after_snapshot is not None:
                    self.after_snapshot()
                seen, shadow_stats = set(), []
                trace_options = {} if trace is None else dict(observe_copied=trace.queue_copy)
                with PacketEncodePipeline(encoder=encode if self.encoder is None else self.encoder, sink=spool.accept, compression_level=self.level,
                        max_workers=2, max_pending=8, max_owned_input_bytes=32*1024**2, **trace_options) as queue:
                    def consume(identity, rgba, depth, team, origin, metadata):
                        if (type(identity) is not tuple or len(identity) != 3
                                or type(identity[0]) is not str or identity[0] not in self.render_keys
                                or type(identity[1]) is not int or identity[1] != source_frame
                                or type(identity[2]) is not int or not 0 <= identity[2] < 8
                                or (identity[0],identity[2]) in seen or type(metadata) is not dict
                                or metadata.get("phase") != source_frame or metadata.get("case") != identity[0]
                                or metadata.get("facing") != identity[2] or metadata.get("scale") != 2
                                or metadata.get("representation") != "pbr2x" or tuple(metadata.get("origin", ())) != origin):
                            raise RuntimeError("Raw view identity, source frame or metadata mismatch")
                        seen.add((identity[0],identity[2]))
                        key = (identity[0],export_phase,identity[2])
                        if trace is not None:
                            trace.callback(key, (rgba, depth, team), origin)
                        queue.submit(key, rgba, depth, team, origin)
                    stream_options = {} if trace is None else dict(field_observer=trace.native_film)
                    fields = self.capture.stream_fields(consume, mode="pbr2x", **stream_options)
                    if trace is not None:
                        trace.verify_complete_stream()
                    if seen != {(key,face) for key in self.render_keys for face in range(8)} or fields["views"] != 592:
                        raise RuntimeError("Complete native592-view field coverage required")
                    # Existing pool reports are primitive and bounded by the
                    # already-validated full592-view stream. No new clocks or IO.
                    names = ("views", "mode", "pool_stage_seconds", "synchronous_encode_seconds", "sink_callback_seconds")
                    timing = None
                    if all(name in fields for name in (*names, "batches")):
                        timing = {name:fields[name] for name in names}
                        timing["batches"] = [{name:batch[name] for name in ("arm", "width", "height", "entries",
                            "render_seconds", "read_and_crop_seconds", "transport", "render_includes_field_readback")}
                            for batch in fields["batches"]]
                    for face in range(8):
                        if self.check is not None: self.check("before_shadow")
                        width, height, groups, stats = self._project(self.capture, face)
                        canvas = self.capture.native_cfg["canvas"]
                        if (width,height) != (canvas["width"],canvas["height"]):
                            raise RuntimeError("Native shadow projection canvas changed")
                        packets = self.shadow_client.render(groups, width, height)
                        if self.check is not None: self.check("after_shadow")
                        if (type(packets) is not tuple or len(packets) != 6 or any(type(packet) is not bytes
                                or packet[:8] != struct.pack("<4s2H", b"CSH1", width, height) for packet in packets)):
                            raise RuntimeError("Shadow client must return exact six native CSH1 packets")
                        for (key,_), packet in zip(self.shadows, packets):
                            spool.accept((key,export_phase,face), packet)
                        shadow_stats.append(dict(face=face, **stats))
                        del groups, packets, packet
                stats = queue.stats  # Joined before any native writer mutation.
                if (not stats["closed"] or stats["failed"] or stats["written"] != 592
                        or stats["pending"] or stats["owned_input_bytes"]
                        or stats["peak_pending"] > 8 or stats["peak_owned_input_bytes"] > 32*1024**2):
                    raise RuntimeError("Native field queue did not drain within its fixed bounds")
                if self.check is not None: self.check("before_spool_finish")
                receipt = spool.finish()  # No cooperative polling during canonical writer replay.
                receipt.update(source_frame=source_frame, compression_level=self.level,
                    render_packets=592, shadow_packets=48, queue=stats, shadow_geometry=shadow_stats,
                    projection_sha256=self.projection_sha256, caller_resources_closed=False)
                if timing is not None: receipt["stream_timings"] = timing
                if trace is not None:
                    trace.phase_complete = True
                return receipt
        except BaseException as error:
            if spool is not None and not spool.finished and hasattr(error, "add_note"):
                error.add_note("Uncheckpointed phase spool preserved: "+str(spool.path))
            raise
        finally:
            self._busy = False
