"""Opt-in exact derived-material interning; canonical source IDs stay separate.

Every field of the sealed material record participates, including node storage,
custom data, names inside graphs, images, coordinates and all shader settings.
A digest selects a bucket only; complete canonical bytes must also agree. This
does not combine shader branches or change the authoritative tile rewrite.
"""
import hashlib
import json

FIELD_KEYS = frozenset(("original_recipe", "settings", "cycles", "custom", "full_tree"))
MAX_MATERIALS = 512
MAX_RECORD_BYTES = 2*2**20
MAX_TOTAL_BYTES = 32*2**20


def need(value, message):
    if not value:
        raise RuntimeError(message)


def sha256_hex(raw):
    return hashlib.sha256(raw).hexdigest()


def record_bytes(value):
    need(type(value) is dict and set(value) == FIELD_KEYS,
        "Exact complete five-field material witness required")
    # The existing sealed snapshot admits plain JSON records. JSON encoding
    # retains distinctions such as bool/int and signed zero that dict equality
    # alone would erase. Native shader storage is already in this witness.
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    need(0 < len(raw) <= MAX_RECORD_BYTES, "Exact material record exceeds2MiB")
    return raw


def pointer(value):
    result = value.as_pointer()
    need(type(result) is int and result > 0, "Live canonical material pointer required")
    return result


class ExactTileMaterials:
    """Resolve equal immutable source records to one derived-copy source.

    No original is reassigned, renamed, copied or removed here. The caller's
    existing source guard must run before this registry is used and at close.
    verify_records supplements that native guard with the registry's exact
    sealed-record and source-identity proof.
    """
    def __init__(self, records, materials, *, digest=sha256_hex):
        need(type(records) is dict and type(materials) is dict
            and 0 < len(records) <= MAX_MATERIALS and set(records) == set(materials)
            and all(type(name) is str and name for name in records) and callable(digest),
            "Bounded complete canonical material records and native roots required")
        self._groups, self._names, self._pointers = [], {}, {}
        buckets, total = {}, 0
        for name in sorted(records):
            source = materials[name]
            p = pointer(source)
            need(p not in self._pointers and source.name == name,
                "Canonical material roots must have unique exact native names/pointers")
            raw = record_bytes(records[name]); total += len(raw)
            need(total <= MAX_TOTAL_BYTES, "Exact material witness inventory exceeds32MiB")
            key = digest(raw)
            need(type(key) is str and len(key) == 64 and all(c in "0123456789abcdef" for c in key),
                "Material digest must be a SHA256-shaped hexadecimal string")
            group = next((index for index in buckets.get(key, ())
                if self._groups[index][0] == raw), None)
            if group is None:
                group = len(self._groups)
                self._groups.append((raw, name, source, key))
                buckets.setdefault(key, []).append(group)
            self._names[name] = (p, source, group)
            self._pointers[p] = name
        self.requests = self.alias_requests = 0
        self._requested_originals, self._requested_groups = set(), set()

    def representative(self, source):
        p = pointer(source)
        name = self._pointers.get(p)
        need(name is not None and self._names[name][1] is source and source.name == name,
            "Unknown, foreign or renamed canonical material root")
        group = self._names[name][2]
        representative = self._groups[group][2]
        self.requests += 1
        self.alias_requests += int(representative is not source)
        self._requested_originals.add(p); self._requested_groups.add(group)
        return representative

    def verify_records(self, records, materials):
        need(type(records) is dict and type(materials) is dict
            and set(records) == set(materials) == set(self._names),
            "Exact material registry names changed")
        for name, (p, source, group) in self._names.items():
            need(materials[name] is source and pointer(source) == p and source.name == name,
                "Canonical material registry native identity changed")
            need(record_bytes(records[name]) == self._groups[group][0],
                "Complete canonical material record changed")
        return dict(complete=True, checked_materials=len(self._names),
            unique_field_records=len(self._groups), original_ids_reassigned=0)

    def report(self):
        return dict(enabled=True, source_materials=len(self._names),
            unique_field_records=len(self._groups),
            aliased_source_materials=len(self._names)-len(self._groups),
            requests=self.requests, alias_requests=self.alias_requests,
            requested_source_materials=len(self._requested_originals),
            requested_derived_materials=len(self._requested_groups),
            saved_derivative_copies=len(self._requested_originals)-len(self._requested_groups),
            original_ids_reassigned=0, complete_field_equality=True,
            quality_equivalence_verified=False)


def census(records, cases):
    """Pure record/cohort counts; never a native memory or rendering estimate."""
    need(type(records) is dict and 0 < len(records) <= MAX_MATERIALS
        and type(cases) is dict and 0 < len(cases) <= 78,
        "Bounded exact material/case inventories required")
    canonical, groups, total = {}, {}, 0
    for name, record in records.items():
        raw = record_bytes(record); total += len(raw)
        need(total <= MAX_TOTAL_BYTES, "Exact material witness inventory exceeds32MiB")
        # Complete bytes are the dictionary key: hash collision is never aliasing.
        canonical[name] = groups.setdefault(raw, len(groups))
    original, interned, contexts = set(), set(), set()
    for rows in cases.values():
        need(type(rows) is list and 0 < len(rows) <= 256, "Bounded case bindings required")
        context = []
        for row in rows:
            need(type(row) is dict and set(row) == {"object", "materials", "visible_camera"}
                and type(row["object"]) is str and type(row["materials"]) is list
                and type(row["visible_camera"]) is bool
                and all(value is None or value in canonical for value in row["materials"]),
                "Exact canonical case material bindings required")
            palette = tuple(canonical[value] if value is not None else None for value in row["materials"])
            original.add((row["object"], tuple(row["materials"])))
            interned.add((row["object"], palette))
            context.append((row["object"], row["visible_camera"], palette))
        contexts.add(tuple(sorted(context)))
    return dict(source_materials=len(records), unique_field_records=len(groups),
        aliased_source_materials=len(records)-len(groups), cases=len(cases),
        original_palette_cohorts=len(original), interned_palette_cohorts=len(interned),
        unique_resolved_contexts=len(contexts), native_memory_measured=False,
        render_speed_measured=False, quality_equivalence_verified=False)
