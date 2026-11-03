"""Pure exact topology maps for a previously native-joined mesh.

No pose coordinates, normals, attributes, materials or native IDs are cached.
The caller must validate current topology keys and refresh every dynamic field.
"""
from dataclasses import dataclass
import hashlib
import math
from types import MappingProxyType

import numpy as np

MAX_BYTES = 128 * 1024**2
DOMAINS = ("POINT", "EDGE", "FACE", "CORNER")
FIELDS = ("edge_vertices", "loop_vertices", "loop_edges", "face_starts", "face_counts")
I32_MAX = np.iinfo(np.int32).max


def _budget(value):
    if type(value) is not int or not 0 < value <= MAX_BYTES:
        raise ValueError("Explicit array budget must be 1..128MiB")
    return value


def _array(value, name, columns=None):
    if (not isinstance(value, np.ndarray) or value.dtype.kind != "i"
            or value.dtype.itemsize not in (4, 8) or not value.flags.c_contiguous
            or (value.ndim != 1 if columns is None else value.ndim != 2 or value.shape[1] != columns)):
        raise ValueError("Contiguous int32/int64 topology array required: " + name)
    return value


def _inspect(value):
    if type(value) is not dict or set(value) - {*FIELDS, "name", "ordinal", "vertex_count"}:
        raise ValueError("Explicit topology dictionary required")
    count = value.get("vertex_count")
    if type(count) is not int or not 0 <= count <= I32_MAX:
        raise ValueError("Bounded native vertex_count required")
    arrays = {key: _array(value.get(key), key, 2 if key == "edge_vertices" else None) for key in FIELDS}
    if len(arrays["loop_vertices"]) != len(arrays["loop_edges"]) or len(arrays["face_starts"]) != len(arrays["face_counts"]):
        raise ValueError("Topology domain lengths differ")
    counts = dict(zip(DOMAINS, (count, len(arrays["edge_vertices"]), len(arrays["face_starts"]), len(arrays["loop_vertices"]))))
    if any(n > I32_MAX for n in counts.values()):
        raise ValueError("Topology exceeds int32 map indices")
    return arrays, counts


def _check(arrays, counts, *, used):
    edges, vertices, loop_edges, starts, sizes = (arrays[name] for name in FIELDS)
    for values, limit in ((edges, counts["POINT"]), (vertices, counts["POINT"]), (loop_edges, counts["EDGE"])):
        if values.size and (values.min() < 0 or values.max() >= limit):
            raise ValueError("Topology index outside source domain")
    if len(edges) and np.any(edges[:, 0] == edges[:, 1]):
        raise ValueError("Degenerate collapsed edge")
    offset = 0
    for start, size in zip(starts, sizes):
        start, size = int(start), int(size)
        if start != offset or size < 3 or start + size > len(vertices):
            raise ValueError("Faces must cover loops in contiguous oriented polygons")
        vv, ee = vertices[start:start+size], loop_edges[start:start+size]
        if len(np.unique(vv)) != size or len(np.unique(ee)) != size:
            raise ValueError("Degenerate repeated vertex/edge within a face")
        following = np.roll(vv, -1)
        endpoints = edges[ee]
        if not np.all(((endpoints[:, 0] == vv) & (endpoints[:, 1] == following))
                      | ((endpoints[:, 1] == vv) & (endpoints[:, 0] == following))):
            raise ValueError("Loop edge does not connect current and following vertices")
        offset += size
    if offset != len(vertices):
        raise ValueError("Faces do not cover all loops")
    if used and (not len(vertices) or len(np.unique(vertices)) != counts["POINT"]
                 or len(np.unique(loop_edges)) != counts["EDGE"]):
        raise ValueError("Joined members must have no unused/wire geometry")


def _key(arrays, counts):
    digest = hashlib.sha256()
    digest.update(str(tuple(counts[domain] for domain in DOMAINS)).encode("ascii"))
    for name, values in arrays.items():
        digest.update(name.encode("ascii")); digest.update(values.dtype.str.encode("ascii"))
        digest.update(str(values.shape).encode("ascii")); digest.update(values)
    return digest.hexdigest()


def exact_topology(value, *, maximum_bytes=MAX_BYTES):
    """Hash validated complete topology, including unused singleton elements."""
    budget = _budget(maximum_bytes)
    arrays, counts = _inspect(value)
    if sum(a.nbytes for a in arrays.values()) + max(counts.values(), default=0)*64 > budget:
        raise ValueError("Topology validation exceeds array budget")
    _check(arrays, counts, used=False)
    return _key(arrays, counts)


def matches_topology(value, proven_key, *, maximum_bytes=MAX_BYTES):
    """Compare bytes to a caller's previously validated cold topology key.

    This proves equality only. It does not qualify a new topology or repeat
    connectivity/face checks: the supplied key must come from exact_topology
    or a compiled layout. Changed topology returns False for caller fallback.
    """
    budget = _budget(maximum_bytes)
    if (type(proven_key) is not str or len(proven_key) != 64
            or any(char not in "0123456789abcdef" for char in proven_key)):
        raise ValueError("Previously validated lowercase SHA256 topology key required")
    arrays, counts = _inspect(value)
    if sum(a.nbytes for a in arrays.values()) > budget:
        raise ValueError("Topology comparison exceeds array budget")
    return _key(arrays, counts) == proven_key


def _readonly(array):
    # A bytes-backed view cannot be made writable by setflags(write=True).
    return np.frombuffer(array.tobytes(), dtype=array.dtype).reshape(array.shape)


@dataclass(frozen=True)
class JoinedLayout:
    maps: object
    source_counts: object
    source_topology_keys: object
    source_names: object
    joined_topology_key: str
    allocated_bytes: int
    peak_array_bytes: int
    maximum_bytes: int

    def gather(self, domain, source_arrays):
        """Copy native-order element bytes without arithmetic or dtype conversion.

        Input fields must be contiguous arrays with one element per source
        domain entry. Compound dtype padding, signed zero and NaN bits survive.
        This allocation budget includes this layout, output and gather scratch;
        callers reserve their source fields and other cached layouts separately.
        """
        if domain not in DOMAINS or not isinstance(source_arrays, dict) or set(source_arrays) != set(self.source_counts):
            raise ValueError("Exact source array domain/ordinal coverage required")
        dtype = trailing = None
        for ordinal, values in source_arrays.items():
            if (not isinstance(values, np.ndarray) or values.ndim < 1 or values.dtype.hasobject
                    or values.dtype.itemsize <= 0 or not values.flags.c_contiguous
                    or values.shape[0] != self.source_counts[ordinal][domain]):
                raise ValueError("Contiguous complete numeric/value source field required")
            if dtype is None: dtype, trailing = values.dtype, values.shape[1:]
            elif values.dtype != dtype or values.shape[1:] != trailing:
                raise ValueError("Source field dtype/trailing shape differ")
        mapping = self.maps[domain]
        width = dtype.itemsize * math.prod(trailing)
        output_bytes = len(mapping) * width
        room = self.maximum_bytes - self.allocated_bytes - output_bytes
        if room < (width + 64 if len(mapping) and width else 0):
            raise ValueError("Gather output/temporary arrays exceed budget")
        result = np.empty((len(mapping), *trailing), dtype=dtype)
        if not width or not len(mapping): return result
        target = result.view(np.uint8).reshape(len(mapping), width)
        block = min(8192, max(1, room // (width + 64)))
        for start in range(0, len(mapping), block):
            stop = min(start+block, len(mapping)); rows = mapping[start:stop]
            for ordinal, source in source_arrays.items():
                selected = np.flatnonzero(rows[:, 0] == ordinal)
                if len(selected):
                    raw = source.view(np.uint8).reshape(len(source), width)
                    target[start+selected] = raw[rows[selected, 1]]
        return result


def _finish(maps, sources, joined, budget, peak, names):
    stored = sum(values.nbytes for values in maps.values())
    # Freeze one domain at a time; peak includes both writable and frozen maps.
    immutable = MappingProxyType({domain: _readonly(values) for domain, values in maps.items()})
    counts = MappingProxyType({ordinal: MappingProxyType(dict(value[1])) for ordinal, value in sources.items()})
    keys = MappingProxyType({ordinal: _key(*value) for ordinal, value in sources.items()})
    return JoinedLayout(immutable, counts, keys, MappingProxyType(dict(names)), _key(*joined), stored, peak, budget)


def _name(member):
    name = member.get("name")
    if type(name) is not str or not 0 < len(name) <= 256:
        raise ValueError("Bounded source name required")
    return name


def identity_layout(member, *, maximum_bytes=MAX_BYTES):
    """Preserve every singleton element, including isolated/wire geometry."""
    budget = _budget(maximum_bytes); arrays, counts = _inspect(member); name = _name(member)
    ordinal = member.get("ordinal")
    if type(ordinal) is not int or not 0 <= ordinal <= I32_MAX:
        raise ValueError("Unique bounded source ordinal required")
    stored = sum(counts.values())*8
    peak = sum(a.nbytes for a in arrays.values()) + 2*stored + max(counts.values(), default=0)*64
    if peak > budget: raise ValueError("Identity layout exceeds array budget")
    _check(arrays, counts, used=False)
    maps = {}
    for domain, count in counts.items():
        values = np.empty((count, 2), np.int32); values[:, 0] = ordinal; values[:, 1] = np.arange(count)
        maps[domain] = values
    return _finish(maps, {ordinal:(arrays, counts)}, (arrays, counts), budget, peak, {ordinal:name})


def compile_layout(members, joined, *, face_source, corner_source_loop, maximum_bytes=MAX_BYTES):
    """Compile source-element maps from actual native FACE/CORNER proof tags."""
    budget = _budget(maximum_bytes)
    if not isinstance(members, (list, tuple)) or not 1 <= len(members) <= 170:
        raise ValueError("Bounded explicit topology members required")
    sources, names = {}, {}
    for member in members:
        arrays, counts = _inspect(member); ordinal = member.get("ordinal")
        if type(ordinal) is not int or not 0 <= ordinal <= I32_MAX or ordinal in sources:
            raise ValueError("Unique bounded source ordinal required")
        name = _name(member)
        if name in names.values(): raise ValueError("Unique source names required")
        sources[ordinal] = (arrays, counts); names[ordinal] = name
    union, counts = _inspect(joined)
    face_source = _array(face_source, "face_source")
    corner_source_loop = _array(corner_source_loop, "corner_source_loop")
    if len(face_source) != counts["FACE"] or len(corner_source_loop) != counts["CORNER"]:
        raise ValueError("Joined proof-tag domain lengths differ")
    if any(sum(value[1][domain] for value in sources.values()) != counts[domain] for domain in DOMAINS):
        raise ValueError("Joined element counts drop/duplicate source geometry")
    stored = sum(counts.values())*8
    input_bytes = sum(a.nbytes for value in (*sources.values(), (union, counts)) for a in value[0].values())
    peak = input_bytes + face_source.nbytes + corner_source_loop.nbytes + 2*stored + max(counts.values(), default=0)*64
    if peak > budget: raise ValueError("Joined layout exceeds array budget")
    for arrays, sizes in (*sources.values(), (union, counts)): _check(arrays, sizes, used=True)
    maps = {domain: np.full((count, 2), -1, np.int32) for domain, count in counts.items()}

    def assign(domain, destination, ordinal, source):
        values = maps[domain][destination]
        occupied = values[:, 0] != -1
        if np.any(occupied & ((values[:, 0] != ordinal) | (values[:, 1] != source))):
            raise ValueError("Conflicting joined " + domain + " source mapping")
        maps[domain][destination, 0] = ordinal
        maps[domain][destination, 1] = source

    for face, (start, size) in enumerate(zip(union["face_starts"], union["face_counts"])):
        ordinal = int(face_source[face])
        if ordinal not in sources: raise ValueError("Unknown source ordinal in joined proof tag")
        source, sizes = sources[ordinal]; start, size = int(start), int(size)
        loops = np.arange(start, start+size); tags = corner_source_loop[loops]
        if np.any(tags < 0) or np.any(tags >= sizes["CORNER"]): raise ValueError("Original loop proof tag outside source domain")
        source_face = int(np.searchsorted(source["face_starts"], tags[0], side="right"))-1
        first, length = int(source["face_starts"][source_face]), int(source["face_counts"][source_face])
        offset = int(tags[0])-first
        expected = first+(np.arange(size,dtype=np.int64)+offset) % size
        if length != size or not np.array_equal(tags, expected):
            raise ValueError("Joined face loop order/orientation differs from source")
        maps["FACE"][face] = ordinal, source_face
        assign("CORNER", loops, ordinal, tags)
        assign("POINT", union["loop_vertices"][loops], ordinal, source["loop_vertices"][tags])
        assign("EDGE", union["loop_edges"][loops], ordinal, source["loop_edges"][tags])
    for domain, values in maps.items():
        if np.any(values < 0): raise ValueError("Missing joined element mapping")
        for ordinal, (_, sizes) in sources.items():
            indices = values[values[:, 0] == ordinal, 1]
            if len(indices) != sizes[domain] or not np.array_equal(np.sort(indices), np.arange(sizes[domain])):
                raise ValueError("Source element coverage is not one-to-one: " + domain)
    return _finish(maps, sources, (union, counts), budget, peak, names)
