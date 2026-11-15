"""PRIVATE, source-only diagnostic proposal. No CLI, Blender import or file output.

The caller owns snapshot/readback lifetime, source/scene guards and resource Job.
Only CaptureBoundary invokes the existing full _stream; synthetic boundaries are
explicitly labelled. No bank, shadow, compositor, quality or timing credit exists.
"""
import functools
import hashlib
import json
from pathlib import Path
import struct
import threading


PARTS = ("core_scale_steel", "shield_01_yellow", "shield_04_yellow", "shield_07")
TAPS = ((436, 316), (437, 316), (436, 317), (437, 317))
GROUPS = ((0, 14), (14, 44), (44, 74))
ROW_CAP = 16
JSON_CAP = 1024 * 1024
TARGET_STATE_CAP = 64 * 1024
PACKET_CAP = 1024 * 1024
PIXEL_CAP = 131072


def need(value, message):
    if not value:
        raise ValueError(message)


def bits32(value):
    return struct.unpack("<I", struct.pack("<f", float(value)))[0]


def bounded_json(value, limit=JSON_CAP):
    # All containers come from fixed 16-row/24-plan/592-job bounds, not consumers.
    result = json.dumps(value, allow_nan=False, separators=(",", ":"), sort_keys=True)
    need(len(result.encode("utf-8")) <= limit, "Witness JSON bound")
    return result


def load_contract(path):
    path = Path(path)
    need(path.is_file() and not path.is_symlink() and path.stat().st_size <= 128 * 1024,
         "Bounded regular private contract required")
    value = json.loads(path.read_bytes())
    need(value["schema"] == "cat-raw-float-witness-contract/1", "Witness contract schema")
    need(len(value["render_keys"]) == 74 and len(set(value["render_keys"])) == 74
         and all(type(key) is str and 0 < len(key) <= 128 for key in value["render_keys"])
         and len(value["films"]) == 24, "Exact frozen source domains")
    return value


def verify_sources(contract):
    for pin in contract["source_pins"]:
        path = Path(pin["path"])
        need(path.is_absolute() and path.is_file() and not path.is_symlink()
             and 0 < pin["bytes"] <= 256 * 1024 and path.stat().st_size == pin["bytes"],
             "Pinned source extent/type")
        need(hashlib.sha256(path.read_bytes()).hexdigest() == pin["sha256"],
             "Pinned witness dependency changed: " + path.name)


class CaptureBoundary:
    """Exact private adapter to an ALREADY snapshotted, readback-owned capture.

    No snapshot, scene setters, persistent-data/seed changes or owner close.
    Original _stream itself qualifies original planner/full-source/catalog types.
    Asset/evaluated-state guards remain with the original supervising caller.
    """
    synthetic = False

    def __init__(self, capture, contract):
        verify_sources(contract)
        self.capture, self.contract = capture, contract
        self._owner = threading.get_ident()
        self._stream = capture._stream
        source = next(pin["path"] for pin in contract["source_pins"]
                      if Path(pin["path"]).name == "hybrid_batch.py")
        need(getattr(self._stream, "__self__", None) is capture
             and Path(self._stream.__func__.__code__.co_filename).resolve() == Path(source).resolve(),
             "Actual existing capture _stream required")
        self._backend, self._policy = capture.render_backend, capture.plan_policy
        self._check()

    @property
    def encoder(self):
        return self.capture.encode

    def _check(self):
        cap = self.capture
        need(threading.get_ident() == self._owner and type(cap.phase) is int and cap.phase == 0
             and cap.full_source is True and cap.max_contexts == 30
             and cap.max_pixels == 2 * 1024 * 1024
             and cap.render_backend is self._backend and self._backend is not None
             and cap.plan_policy is self._policy and self._policy is not None
             and tuple(cap.render_keys) == tuple(self.contract["render_keys"]),
             "Current owned original phase0/readback/planner boundary required")

    def stream(self, consume, raw, preflight):
        self._check()
        result = self._stream(consume, mode="pbr2x", requested=None, encoded=False,
                              plan_indices=None, field_observer=raw, plan_validator=preflight)
        self._check()
        verify_sources(self.contract)
        return result


class RawFloatWitness:
    """Finite one-capture observer; all callbacks except encode run on owner.

    Copies scalar bit patterns only; borrowed raw/normalized arrays never escape.
    Non-target films return before array access. Diagnostic work is per film,
    packet, or one of 16 fixed samples, never a Python per-pixel loop.
    """
    def __init__(self, np, contract, *, label, encoder, encode_function,
                 quantize_function, decode_function, expected_plan_hash=None, film_observer=None):
        need(type(label) is str and 0 < len(label) <= 32, "Bounded capture label")
        need(type(encoder) is functools.partial and encoder.func is encode_function
             and encoder.args == () and encoder.keywords == {"original_facing_groups": True},
             "Exact effective original-mode encoder binding required")
        need(type(encoder.keywords["original_facing_groups"]) is bool,
             "Original-mode flag must be an actual bool")
        need(expected_plan_hash is None or (type(expected_plan_hash) is str
             and len(expected_plan_hash) == 64), "Optional prior plan hash")
        def source_of(function, name):
            expected = next(pin["path"] for pin in contract["source_pins"]
                            if Path(pin["path"]).name == name)
            need(Path(function.__code__.co_filename).resolve() == Path(expected).resolve(),
                 "Actual pinned numeric helper required: " + name)
        source_of(encode_function, "native_packet.py")
        source_of(quantize_function, "native_packet.py")
        source_of(decode_function, "native_packet_read.py")
        need(encode_function.__globals__["quantize_depth_mm"] is quantize_function
             and encode_function.__globals__["np"] is np, "Actual helper/NumPy identity")
        need(film_observer is None or callable(film_observer), "Optional scalar film observer")
        self._film_observer = film_observer
        self._film_ends = []
        self.np, self.contract, self.label = np, contract, label
        self._encode, self._quantize, self._decode = encode_function, quantize_function, decode_function
        self._binding_encoder = encoder
        self._owner, self._closed, self._started = threading.get_ident(), False, False
        self._lock, self._encoded = threading.Lock(), 0
        self._plans, self._fifo, self._sent, self._written, self._raw_index = [], [], 0, 0, 0
        self._rows, self._packets, self._plan_hash = {}, {}, None
        self._expected_plan_hash, self._synthetic = expected_plan_hash, None
        self._keys = tuple(contract["render_keys"])
        need(len(self._keys) == 74 and len(set(self._keys)) == 74
             and len(contract["films"]) == 24, "Exact bounded contract domains")

    def _check(self):
        need(threading.get_ident() == self._owner and self._started and not self._closed,
             "Active one-shot witness owner required")

    def preflight(self, index, plan, boxes):
        self._check()
        need(type(index) is int and index == len(self._plans) and index < 24,
             "Exactly24 plans in original traversal required")
        group, face = divmod(index, 8)
        begin, end = GROUPS[group]
        expected = tuple(key + "__face_" + str(face) for key in self._keys[begin:end])
        film = self.contract["films"][index]
        need((plan.width, plan.height) == (film["width"], film["height"])
             and tuple(entry for entry, _, _ in plan.placements) == expected,
             "Original full-film dimensions/membership/order changed")
        placements = []
        for slot, (entry, px, py) in enumerate(plan.placements):
            box = tuple(boxes[entry])
            need(len(box) == 4 and all(type(v) is int for v in (*box, px, py))
                 and box[0] >= 2 and box[1] >= 2 and box[2] > 0 and box[3] > 0
                 and box[0] + box[2] <= 768 and box[1] + box[3] <= 768
                 and px >= 4 and py >= 4 and px + box[2] <= plan.width - 4
                 and py + box[3] <= plan.height - 4, "Bounded exact placement/crop")
            part = self._keys[begin + slot]
            if face == 2 and part in PARTS:
                need(all(box[0] <= x < box[0] + box[2] and box[1] <= y < box[1] + box[3]
                         for x, y in TAPS), "All four target taps must be in the original crop")
            placements.append((entry, px, py, box, 100.0 * slot))
            self._fifo.append((part, 0, face))
        self._plans.append((plan.width, plan.height, tuple(placements)))
        self._film_ends.append(len(self._fifo))
        if len(self._plans) == 24:
            need(len(self._fifo) == 592 and len(set(self._fifo)) == 592, "Exactly592 jobs")
            self._plan_hash = hashlib.sha256(bounded_json(self._plans).encode()).hexdigest()
            need(self._expected_plan_hash is None or self._plan_hash == self._expected_plan_hash,
                 "Repeat full-plan/box/offset identity changed before staging")

    def scalar_observation(self, through_film=None):
        """Detached diagnostics only; neither queue closure nor capture completion.

        A checkpoint filters out any later raw rows exposed by pipelining. The
        terminal caller may retain all available rows, including incomplete ones.
        No array, packet, queue or exception/traceback object is returned.
        """
        need(threading.get_ident() == self._owner, "Scalar observation owner required")
        need(through_film is None or through_film in (2, 10), "Tapped film boundary only")
        rows, packets = [], {}
        for part in PARTS:
            film = 2 if self._keys.index(part) < GROUPS[0][1] else 10
            if through_film is not None and film > through_film:
                continue
            rows.extend(self._rows[part, tap] for tap in range(4) if (part, tap) in self._rows)
            key = (part, 0, 2)
            if key in self._packets:
                packets["/".join(map(str, key))] = self._packets[key]
        value = dict(schema="cat-raw-float-scalar-witness/1", complete=False,
            synthetic=self._synthetic, label=self.label, through_film=through_film,
            raw_observer_calls=self._raw_index, normalized_submit_calls=self._sent,
            packet_sink_calls=self._written, plan_sha256=self._plan_hash,
            rows=rows, target_packet_sha256=packets, retained_full_fields=False,
            authorizes_completion=False, quality_credit=False, export_phase_committed=False)
        # Reuse the witness's bounded scalar serializer and detach mutable rows.
        return json.loads(bounded_json(value, TARGET_STATE_CAP))

    def _observe_completed_film(self):
        # FIFO sink callbacks run on the owner. Call only AFTER this packet's
        # validation; do not drain the queue or alter asynchronous overlap.
        if self._film_observer is not None:
            for index in (2, 10):
                if self._written == self._film_ends[index]:
                    self._film_observer(index, self.scalar_observation(index))

    def raw(self, index, plan, boxes, fields):
        self._check()
        need(len(self._plans) == 24 and index == self._raw_index and index < 24,
             "All plans preflight before ordered raw observations")
        self._raw_index += 1
        if index not in (2, 10):
            return
        np = self.np
        need(len(fields) == 4 and all(type(v) is np.ndarray and v.dtype == np.float32
             and not v.flags.writeable for v in fields), "Borrowed read-only raw float32 fields")
        rgba, aid, weight, team_sum = fields
        need(rgba.shape == (plan.height, plan.width, 4)
             and all(v.shape == (plan.height, plan.width) for v in fields[1:]),
             "Raw fields must match the actual full-film domain")
        for entry, px, py in plan.placements:
            part = entry.rsplit("__face_", 1)[0]
            if part not in PARTS:
                continue
            left, top, _, _ = boxes[entry]
            for tap, (x, y) in enumerate(TAPS):
                key = part, tap
                need(key not in self._rows and len(self._rows) < ROW_CAP, "16 unique target rows")
                fx, fy = px + x - left, py + y - top
                values = (*rgba[fy, fx], aid[fy, fx], weight[fy, fx], team_sum[fy, fx])
                need(all(np.isfinite(v) for v in values) and values[3] > 0 and values[5] > 0,
                     "Finite covered raw target inputs required")
                self._rows[key] = dict(part=part, tap=tap, native_xy=[x, y], film_xy=[fx, fy],
                    raw_rgba_aid_weight_team_bits=[bits32(v) for v in values])

    def consume(self, identity, rgba, depth, team, origin, metadata, queue):
        self._check()
        need(self._sent < 592 and identity == self._fifo[self._sent]
             and metadata["phase"] == 0 and metadata["case"] == identity[0]
             and metadata["facing"] == identity[2] and metadata["scale"] == 2
             and metadata["representation"] == "pbr2x" and tuple(metadata["origin"]) == tuple(origin),
             "Exact original normalized identity/order required")
        np = self.np
        need(all(type(v) is np.ndarray and v.dtype == np.float32 and not v.flags.writeable
                 for v in (rgba, depth, team)), "Borrowed read-only normalized float32 arrays")
        if identity[2] == 2 and identity[0] in PARTS:
            for tap, (x, y) in enumerate(TAPS):
                row = self._rows[identity[0], tap]
                need("normalized_rgba_depth_team_bits" not in row, "Target normalized once")
                xx, yy = x - origin[0], y - origin[1]
                need(0 <= yy < depth.shape[0] and 0 <= xx < depth.shape[1], "Target crop lookup")
                values = (*rgba[yy, xx], depth[yy, xx], team[yy, xx])
                need(all(np.isfinite(v) for v in values), "Finite normalized target")
                row["normalized_rgba_depth_team_bits"] = [bits32(v) for v in values]
                raw = np.asarray(row["raw_rgba_aid_weight_team_bits"], dtype=np.uint32).view(np.float32)
                ratio = np.divide(raw[4:5], raw[5:6])
                eligible = np.divide(raw[6:7], raw[5:6])
                normalized_team = np.clip(eligible, 0, 1) * raw[3:4]
                need([bits32(v) for v in values[:4]] == row["raw_rgba_aid_weight_team_bits"][:4]
                     and bits32(ratio[0]) == bits32(values[4])
                     and bits32(normalized_team[0]) == bits32(values[5]),
                     "Actual normalization differs from raw float32 point operation")
                sample = np.asarray([values[4]], dtype=np.float32)
                scaled = sample * 1000  # Same expression/type as the pinned original helper.
                need(scaled.dtype == np.float32, "Original-mode scaling must remain float32")
                row["recomputed_float32_scaled_bits"] = bits32(scaled[0])
                row["expected_original_mm"] = int(self._quantize(sample, original_facing_groups=True)[0])
        self._sent += 1  # Backpressure can invoke sink synchronously inside submit.
        queue.submit(identity, rgba, depth, team, origin)

    def encode(self, rgba, depth, team, origin, *, compression_level):
        # Worker callback: only the real encoder, unchanged explicit effective flag.
        # No caller partial's mutable keyword dict is retained or consulted here.
        with self._lock:
            need(not self._closed and self._encoded < 592, "Bounded active encoder calls")
            self._encoded += 1
        return self._encode(rgba, depth, team, origin, compression_level=compression_level,
                            original_facing_groups=True)

    def sink(self, identity, packet, info):
        self._check()
        need(self._written < self._sent and identity == self._fifo[self._written], "Real FIFO sink order")
        self._written += 1
        if identity[2] != 2 or identity[0] not in PARTS:
            self._observe_completed_film()
            return
        need(identity not in self._packets and type(packet) is bytes and 16 <= len(packet) <= PACKET_CAP,
             "Four unique bounded immutable target packets")
        magic, width, height, left, top, scale, flags = struct.unpack("<4s6H", packet[:16])
        need(magic == b"CLY1" and scale == 2 and flags == 0 and 0 < width * height <= PIXEL_CAP,
             "Unchanged CLY1 header and pre-decode scratch bound")
        header, raw = self._decode(packet)  # Existing bounded production reader, not new DEFLATE math.
        need(header == packet[:16] and len(raw) == width * height * 12, "Actual packet extent")
        np = self.np
        for tap, (x, y) in enumerate(TAPS):
            row = self._rows[identity[0], tap]
            need(left <= x < left + width and top <= y < top + height, "Encoded target lookup")
            offset = ((y - top) * width + x - left) * 12
            actual = raw[offset:offset + 12]
            values = np.asarray(row["normalized_rgba_depth_team_bits"], dtype=np.uint32).view(np.float32)
            expected = np.asarray((*values[:4], min(values[5], values[3])), dtype="<f2").tobytes()
            expected += struct.pack("<H", row["expected_original_mm"])
            need(actual == expected, "Actual queued packet words differ from original float32 witness")
            row["encoded_five_half_words_and_mm"] = list(struct.unpack("<6H", actual))
        self._packets[identity] = hashlib.sha256(packet).hexdigest()
        self._observe_completed_film()

    def run(self, boundary, pipeline_type):
        need(threading.get_ident() == self._owner and not self._started and not self._closed,
             "Witness is one shot on its constructing thread")
        self._started, self._synthetic = True, boundary.synthetic
        need(type(self._synthetic) is bool, "Explicit synthetic/native boundary label")
        need(boundary.encoder is self._binding_encoder, "Same original encoder selected by capture boundary")
        if not self._synthetic:
            source = next(pin["path"] for pin in self.contract["source_pins"]
                          if Path(pin["path"]).name == "packet_pipeline.py")
            need(Path(pipeline_type.__init__.__code__.co_filename).resolve() == Path(source).resolve()
                 and Path(pipeline_type._encode_job.__code__.co_filename).resolve() == Path(source).resolve(),
                 "Actual pinned queue implementation required")
        try:
            with pipeline_type(encoder=self.encode, sink=self.sink, compression_level=1,
                    max_workers=2, max_pending=8, max_owned_input_bytes=32 * 1024 * 1024) as queue:
                def consume(identity, rgba, depth, team, origin, metadata):
                    self.consume(identity, rgba, depth, team, origin, metadata, queue)
                result = boundary.stream(consume, self.raw, self.preflight)
                need(result["views"] == 592 and result["mode"] == "pbr2x", "Complete original field stream")
            stats = queue.stats
            need(self._raw_index == 24 and self._sent == self._written == self._encoded == 592
                 and len(self._rows) == 16 and len(self._packets) == 4
                 and stats["closed"] and not stats["failed"] and not stats["pending"]
                 and stats["owned_input_bytes"] == 0, "Complete joined finite witness")
            rows = [self._rows[part, tap] for part in PARTS for tap in range(4)]
            need(all("encoded_five_half_words_and_mm" in row for row in rows), "All16 actual packet samples")
            bounded_json(rows, TARGET_STATE_CAP)
            report = dict(schema="cat-raw-float-witness/1", complete=True, synthetic=self._synthetic,
                label=self.label, native_quality_verified=False, full45minute_qualified=False,
                source_and_scene_guards_owned_by_caller=True, films=24, views=592,
                effective_original_facing_groups=True, encoder_calls=self._encoded,
                plan_sha256=self._plan_hash, rows=rows,
                target_packet_sha256={"/".join(map(str, k)): v for k, v in self._packets.items()},
                retained_full_fields=False, queue=stats)
            bounded_json(report)
            return report
        finally:
            # Pipeline context joins before returning/failing. Scalars only remain.
            self._closed = True
