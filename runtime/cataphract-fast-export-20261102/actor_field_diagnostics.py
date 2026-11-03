"""Bounded incident evidence for one head-armor mesh, never a render policy.

The injected existing fields reader owns its temporary native-read allocations.
The limit here bounds retained immutable numeric history BEFORE copying it.
Identical fields share one bytes-backed array across variants and captures.
"""
import hashlib
import json


TARGET = "Cataphract_R9_Joined_Poll_Face_Armor"
MAX_BYTES = 8 * 1024**2
MAX_CAPTURES = 6
MAX_FIELDS = 64
MAX_RECEIPT_BYTES = 2 * 1024**2


def need(value, message):
    if not value:
        raise RuntimeError(message)


def classification(name):
    if name.startswith("uv:"):
        return "uv_layer"
    if name.startswith("attr:CAT_Native_Coord_"):
        return "generated_object_coordinate"
    return "other_attribute"


class ActorFieldHistory:
    """Read-only target/source and two original-material singleton histories.

    capture(label, cap, records) reads cap.clones[TARGET] and its two singleton
    descriptors through fields_fn(mesh). compare(current, prior) measures both
    history and current source-to-variant fields. A fresh-reference capture uses
    another label and the fresh owner's records before that owner is closed.
    """

    def __init__(self, np, fields_fn, max_bytes=MAX_BYTES):
        need(type(max_bytes) is int and 0 < max_bytes <= MAX_BYTES,
             "Incident history requires at most8MiB retained numeric bytes")
        need(callable(fields_fn), "Existing read-only fields function required")
        self.np, self.fields_fn, self.max_bytes = np, fields_fn, max_bytes
        self._captures, self._blobs = {}, {}
        self.retained_bytes = 0

    def _copy_field(self, values):
        # bytes is immutable: callers cannot re-enable ndarray write access.
        return self.np.frombuffer(values.tobytes(), values.dtype).reshape(values.shape)

    def _field_inputs(self, mesh):
        fields = self.fields_fn(mesh)
        need(type(fields) is dict and 0 < len(fields) <= MAX_FIELDS,
             "Bounded nonempty incident UV/attribute fields required")
        result = {}
        for name, field in fields.items():
            need(type(name) is str and 0 < len(name) <= 256
                 and name.startswith(("uv:", "attr:"))
                 and type(field) is tuple and len(field) == 3,
                 "Named incident UV/attribute field required")
            domain, kind, values = field
            need(domain in ("POINT", "EDGE", "FACE", "CORNER")
                 and type(kind) is str and 0 < len(kind) <= 32
                 and isinstance(values, self.np.ndarray)
                 and values.ndim == 2 and 1 <= values.shape[1] <= 4
                 and values.dtype.kind in "biuf" and values.dtype.itemsize <= 8
                 and values.flags.c_contiguous,
                 "Primitive contiguous incident numeric field required")
            digest = hashlib.sha256(values).hexdigest()
            key = (values.dtype.str, values.shape, digest)
            result[name] = dict(domain=domain, kind=kind, key=key, values=values)
        return result

    def capture(self, label, cap, records):
        need(type(label) is str and 0 < len(label) <= 64
             and label not in self._captures and len(self._captures) < MAX_CAPTURES,
             "Unique bounded incident capture label required")
        need(TARGET in cap.clones, "Incident target source snapshot is missing")
        variants = {}
        for descriptor, record in records.items():
            assignments = record.logical_assignments
            if not any(name == TARGET for name, _ in assignments):
                continue
            need(len(assignments) == 1 and assignments[0][0] == TARGET,
                 "Incident target must remain a singleton descriptor")
            materials = assignments[0][1]
            need(type(materials) is tuple and 0 < len(materials) <= 64
                 and all(type(value) is int and 0 <= value < 2**64 for value in materials)
                 and materials not in variants and type(descriptor) is str and len(descriptor) <= 128,
                 "Distinct original-material incident variants required")
            variants[materials] = (descriptor, record.prototype.data)
        need(len(variants) == 2, "Exactly two incident material singleton variants required")
        rows = {("source", ()): dict(descriptor=None,
            fields=self._field_inputs(cap.clones[TARGET].data))}
        for materials, (descriptor, mesh) in sorted(variants.items()):
            rows[("variant", materials)] = dict(descriptor=descriptor, fields=self._field_inputs(mesh))

        # Inspect ALL requested fields before making ANY retained copies. Hash
        # collisions refuse instead of silently aliasing different raw payloads.
        pending = {}
        for row in rows.values():
            for field in row["fields"].values():
                key, values = field["key"], field["values"]
                existing = self._blobs.get(key, pending.get(key))
                if existing is not None:
                    need(self.np.array_equal(existing.view(self.np.uint8), values.view(self.np.uint8)),
                         "Incident numeric content hash collision")
                else:
                    pending[key] = values
        added = sum(values.nbytes for values in pending.values())
        need(self.retained_bytes + added <= self.max_bytes,
             "Incident retained numeric history exceeds pre-copy budget")
        copied = {key: self._copy_field(values) for key, values in pending.items()}
        for row in rows.values():
            for field in row["fields"].values():
                field["values"] = self._blobs[field["key"]] if field["key"] in self._blobs else copied[field["key"]]
        self._blobs.update(copied)
        self.retained_bytes += added
        self._captures[label] = rows
        return self._bounded(self._capture_receipt(label))

    def _metadata(self, name, field):
        dtype, shape, digest = field["key"]
        return dict(domain=field["domain"], kind=field["kind"], dtype=dtype,
            shape=list(shape), sha256=digest, bytes=field["values"].nbytes,
            classification=classification(name))

    def _capture_receipt(self, label):
        rows = []
        for (role, materials), row in self._captures[label].items():
            rows.append(dict(role=role, materials=list(materials), descriptor=row["descriptor"],
                fields={name: self._metadata(name, field) for name, field in sorted(row["fields"].items())}))
        return dict(label=label, rows=rows)

    @staticmethod
    def _bounded(value):
        raw = json.dumps(value, allow_nan=False, separators=(",", ":"))
        need(len(raw.encode("utf-8")) <= MAX_RECEIPT_BYTES, "Incident receipt exceeds2MiB")
        return json.loads(raw)

    def receipt(self):
        return self._bounded(dict(schema="cat-actor-field-history/1", target=TARGET,
            retained_numeric_bytes=self.retained_bytes, maximum_retained_bytes=self.max_bytes,
            captures=[self._capture_receipt(label) for label in self._captures],
            quality_equivalence_verified=False, promoted=False,
            limits=["Only the incident target and two singleton material variants",
                "Budget bounds retained copies, not fields_fn temporary native reads",
                "Raw equality and differences are evidence; no tolerance or pixel-quality verdict"]))

    def _array_diff(self, current, prior):
        np = self.np
        a, b = current["values"], prior["values"]
        layout = (current["domain"], current["kind"], a.dtype, a.shape)
        other = (prior["domain"], prior["kind"], b.dtype, b.shape)
        if layout != other:
            return dict(layout_equal=False, exact=False)
        aa, bb = a.reshape(-1), b.reshape(-1)
        byte_changes = aa.view(np.uint8).reshape(-1, a.dtype.itemsize) != bb.view(np.uint8).reshape(-1, b.dtype.itemsize)
        indices = np.flatnonzero(byte_changes.any(1))
        result = dict(layout_equal=True, exact=len(indices) == 0,
            changed_bytes=int(np.count_nonzero(byte_changes)), changed_values=int(len(indices)), examples=[])
        finite = np.isfinite(aa) & np.isfinite(bb)
        result["nonfinite_pairs"] = int(np.count_nonzero(~finite))
        if a.dtype.kind in "biu":
            # Python integers avoid signed/unsigned64 overflow and float rounding.
            result["maximum_absolute_error"] = max((abs(int(aa[i])-int(bb[i])) for i in indices), default=0)
        else:
            with np.errstate(over="ignore", invalid="ignore"):
                delta = np.abs(aa[finite].astype(np.float64)-bb[finite].astype(np.float64))
            maximum = float(delta.max()) if delta.size else 0.
            result["maximum_absolute_error"] = maximum if np.isfinite(maximum) else repr(maximum)
        if a.dtype.kind == "f" and a.dtype.itemsize == 4:
            av, bv = aa.astype(np.float32, copy=False).view(np.uint32), bb.astype(np.float32, copy=False).view(np.uint32)
            def ordered(bits):
                return np.where(bits & np.uint32(0x80000000), ~bits, bits | np.uint32(0x80000000)).astype(np.int64)
            ulp = np.abs(ordered(av)-ordered(bv))
            result["maximum_ulp"] = int(ulp[finite].max()) if finite.any() else None
            result["ulp_order"] = "Monotonic float32 bit-code order; -0 and +0 are adjacent distinct codes"
        for index in indices[:8]:
            row = dict(flat_index=int(index), index=[int(v) for v in np.unravel_index(int(index), a.shape)],
                current_value=repr(aa[index].item()), prior_value=repr(bb[index].item()),
                current_bytes_hex=aa.view(np.uint8).reshape(-1, a.dtype.itemsize)[index].tobytes().hex(),
                prior_bytes_hex=bb.view(np.uint8).reshape(-1, b.dtype.itemsize)[index].tobytes().hex())
            if a.dtype.kind == "f" and a.dtype.itemsize == 4:
                row["ordered_code_distance"] = int(ulp[index]) if finite[index] else None
            result["examples"].append(row)
        return result

    def _row_diff(self, current, prior):
        result = {}
        for name in sorted(current["fields"].keys() | prior["fields"].keys()):
            a, b = current["fields"].get(name), prior["fields"].get(name)
            value = dict(classification=classification(name), current_present=a is not None, prior_present=b is not None)
            if a is not None and b is not None:
                value.update(self._array_diff(a, b))
            else:
                value["exact"] = False
            value["current"] = self._metadata(name, a) if a is not None else None
            value["prior"] = self._metadata(name, b) if b is not None else None
            result[name] = value
        common = [value for value in result.values() if value["current_present"] and value["prior_present"]]
        return dict(all_fields_exact=all(value["exact"] for value in result.values()),
            common_fields_exact=bool(common) and all(value["exact"] for value in common), fields=result)

    def compare(self, current_label, prior_label):
        need(current_label in self._captures and prior_label in self._captures,
             "Captured incident labels required")
        current, prior = self._captures[current_label], self._captures[prior_label]
        need(set(current) == set(prior), "Incident original-material variant identities changed")
        history, against_source = [], []
        for key, row in current.items():
            role, materials = key
            history.append(dict(role=role, materials=list(materials), **self._row_diff(row, prior[key])))
            if role == "variant":
                against_source.append(dict(materials=list(materials), **self._row_diff(row, current[("source", ())])))
        return self._bounded(dict(current_label=current_label, prior_label=prior_label,
            history=history, current_variants_vs_source=against_source,
            quality_equivalence_verified=False, promoted=False))
