"""Bounded packed headers and exact native image-hash formatting.

Parsing is not native validation. Fast formatting requires an in-run registry
qualified against every original image hash; unsupported images use the original.
No image, material, node or decoded buffer is mutated here.
"""
from dataclasses import dataclass
import hashlib
from types import MappingProxyType
import struct
import zlib

MAX_BYTES = 64*1024*1024
MAX_DIMENSION = 65536
SCHEMA = "cat-native-image-header-oracle/1"
_SEAL = object()


class UnsupportedHeader(ValueError): pass


@dataclass(frozen=True)
class Header:
    format: str
    width: int
    height: int

    def __post_init__(self):
        if (self.format not in ("PNG", "JPEG") or type(self.width) is not int
                or type(self.height) is not int or not 1 <= self.width <= MAX_DIMENSION
                or not 1 <= self.height <= MAX_DIMENSION):
            raise UnsupportedHeader("unsupported_dimensions")

    @property
    def size(self): return [self.width, self.height]


def parse_header(data):
    if type(data) is not bytes or not 1 <= len(data) <= MAX_BYTES:
        raise UnsupportedHeader("payload_bound")
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        offset, header, idat, chunks = 8, None, False, 0
        while offset+12 <= len(data) and chunks < 65536:
            length = struct.unpack_from(">I", data, offset)[0]
            kind = data[offset+4:offset+8]
            end = offset+12+length
            if end > len(data): raise UnsupportedHeader("png_truncated_chunk")
            if zlib.crc32(memoryview(data)[offset+4:end-4]) & 0xffffffff != struct.unpack_from(">I", data, end-4)[0]:
                raise UnsupportedHeader("png_crc")
            if chunks == 0 and (kind != b"IHDR" or length != 13):
                raise UnsupportedHeader("png_first_ihdr")
            if kind == b"IHDR":
                if header is not None or length != 13: raise UnsupportedHeader("png_duplicate_ihdr")
                w, h, bits, color, compression, filtering, interlace = struct.unpack_from(">IIBBBBB", data, offset+8)
                allowed = {0:(1,2,4,8,16), 2:(8,16), 3:(1,2,4,8), 4:(8,16), 6:(8,16)}
                if bits not in allowed.get(color, ()) or compression or filtering or interlace not in (0,1):
                    raise UnsupportedHeader("png_mode")
                header = Header("PNG", w, h)
            elif kind == b"acTL": raise UnsupportedHeader("png_animation")
            elif kind == b"IDAT": idat = True
            elif kind == b"IEND":
                if length or not idat or end != len(data): raise UnsupportedHeader("png_incomplete")
                return header
            elif not kind[0] & 32 and kind != b"PLTE":
                raise UnsupportedHeader("png_unknown_critical")
            offset, chunks = end, chunks+1
        raise UnsupportedHeader("png_incomplete")
    if data.startswith(b"\xff\xd8"):
        if not data.endswith(b"\xff\xd9"): raise UnsupportedHeader("jpeg_missing_eoi")
        offset, header, markers = 2, None, 0
        while offset < min(len(data)-2, 1024*1024) and markers < 4096:
            if data[offset] != 255: raise UnsupportedHeader("jpeg_marker")
            while offset < len(data) and data[offset] == 255: offset += 1
            if offset >= len(data): raise UnsupportedHeader("jpeg_truncated_marker")
            marker = data[offset]; offset += 1; markers += 1
            if marker in (0, 0xd8, 0xd9) or 0xd0 <= marker <= 0xd7:
                raise UnsupportedHeader("jpeg_unexpected_marker")
            if marker == 1: continue
            if offset+2 > len(data): raise UnsupportedHeader("jpeg_truncated_length")
            length = struct.unpack_from(">H", data, offset)[0]
            if length < 2 or offset+length > len(data): raise UnsupportedHeader("jpeg_segment_bound")
            if marker == 0xe1 and data[offset+2:offset+8] == b"Exif\0\0":
                raise UnsupportedHeader("jpeg_exif_unqualified")
            if marker in range(0xc0, 0xd0) and marker not in (0xc4,0xc8,0xcc):
                if marker not in (0xc0,0xc2) or header is not None or length < 8:
                    raise UnsupportedHeader("jpeg_sof_mode")
                precision, h, w, components = struct.unpack_from(">BHHB", data, offset+2)
                if precision != 8 or components not in (1,3,4) or length != 8+3*components:
                    raise UnsupportedHeader("jpeg_sof_layout")
                header = Header("JPEG", w, h)
            if marker == 0xda:
                if header is None: raise UnsupportedHeader("jpeg_missing_sof")
                return header
            if marker in (0xdc,0xde,0xdf): raise UnsupportedHeader("jpeg_dynamic_dimensions")
            offset += length
        raise UnsupportedHeader("jpeg_incomplete_or_bound")
    raise UnsupportedHeader("unknown_format")


@dataclass(frozen=True)
class Payload:
    sha256: str
    length: int
    header: Header
    source: str
    colorspace: str


def image_payload(image):
    """Only ID/packed metadata; never size/channels/float/pixel getters."""
    if image.source != "FILE" or image.type != "IMAGE" or image.is_dirty:
        raise UnsupportedHeader("nonstatic_or_dirty")
    # Static input is established by FILE/IMAGE, one packed payload and no views.
    # Image does not expose animation_data in the installed4.4 RNA API.
    if image.is_multiview or image.is_stereo_3d or image.use_multiview:
        raise UnsupportedHeader("multiple_views")
    packed = image.packed_file
    if packed is None or len(image.packed_files) != 1:
        raise UnsupportedHeader("not_one_packed_file")
    if type(packed.size) is not int or not 1 <= packed.size <= MAX_BYTES:
        raise UnsupportedHeader("payload_bound")
    data = packed.data
    if len(data) != packed.size: raise UnsupportedHeader("packed_length_changed")
    return Payload(hashlib.sha256(data).hexdigest(), len(data), parse_header(data),
                   image.source, image.colorspace_settings.name)


def native_hash(payload, digest):
    return digest(dict(size=payload.header.size, source=payload.source,
                       colorspace=payload.colorspace, packed=payload.sha256))


class VerifiedRegistry:
    """No disk-loader or parser-only constructor: require complete oracle rows."""
    def __init__(self, entries, proof, *, image_ids=None, _token=None):
        if _token is not _SEAL: raise ValueError("Native oracle qualification required")
        self.entries, self.proof = MappingProxyType(dict(entries)), MappingProxyType(dict(proof))
        self.image_ids = MappingProxyType(dict(image_ids or {}))

    @classmethod
    def from_native_oracle(cls, rows, proof):
        if (proof.get("schema") != SCHEMA or proof.get("logical_checks") != 246
                or proof.get("unique_image_ids") != 170 or proof.get("source_guard_passed") is not True
                or not proof.get("blender_build") or not proof.get("source_ref") or "main_identity" not in proof
                or len(rows) != 170 or len({r["pointer"] for r in rows}) != 170):
            raise ValueError("Complete170-image/246-check native oracle proof required")
        entries, image_ids = {}, {}
        for row in rows:
            if row.get("mismatch") or not row.get("original_sha256"):
                raise ValueError("Native header oracle mismatch; no catalog may publish")
            if row.get("fallback_reason"): continue
            header = Header(**row["header"])
            if (row["native_size"] != header.size
                    or row["original_sha256"] != row["proposed_sha256"]):
                raise ValueError("Native dimensions/hash mismatch; no catalog may publish")
            key = row["payload_sha256"]
            value = (row["payload_bytes"], header)
            if key in entries and entries[key] != value:
                raise ValueError("Contradictory native payload dimensions")
            entries[key] = value
            image_ids[row["pointer"]] = (key,row["payload_bytes"],header,row["source"],row["colorspace"])
        if not entries:
            raise ValueError("No supported native-validated payloads; no fast catalog")
        return cls(entries, proof, image_ids=image_ids, _token=_SEAL)

    def catalog(self):
        return dict(proof=dict(self.proof), entries=[dict(sha256=key, bytes=value[0],
            header=dict(format=value[1].format,width=value[1].width,height=value[1].height))
            for key,value in sorted(self.entries.items())])


class HeaderFormatter:
    """Fresh packedSHA/source/colorspace each call; no live-RNA memoization."""
    def __init__(self, original, digest, registry, *, scene_identity):
        if type(registry) is not VerifiedRegistry: raise TypeError("Typed native registry required")
        if not callable(scene_identity): raise TypeError("Fresh Main identity callback required")
        self.scene_identity=scene_identity
        self.original, self.digest, self.registry = original, digest, registry
        self.logical_calls = self.fast_calls = self.fallback_calls = self.packed_bytes = 0
        self.reasons = {}

    def __call__(self, image):
        if self.scene_identity()!=self.registry.proof["main_identity"]:
            raise RuntimeError("Native header registry Main/scene changed")
        self.logical_calls += 1
        try:
            payload = image_payload(image)
            identity=self.registry.image_ids.get(image.as_pointer())
            if identity!=(payload.sha256,payload.length,payload.header,payload.source,payload.colorspace):
                raise UnsupportedHeader("unvalidated_image_identity_or_metadata")
            if self.registry.entries.get(payload.sha256) != (payload.length,payload.header):
                raise UnsupportedHeader("unvalidated_payload")
        except (UnsupportedHeader, AttributeError) as error:
            self.fallback_calls += 1
            reason = str(error) if isinstance(error,UnsupportedHeader) else "unsupported_rna"
            self.reasons[reason] = self.reasons.get(reason,0)+1
            return self.original(image)
        self.fast_calls += 1; self.packed_bytes += payload.length
        return native_hash(payload,self.digest)

    def report(self):
        return dict(logical_calls=self.logical_calls,fast_calls=self.fast_calls,
                    fallback_calls=self.fallback_calls,fallback_reasons=dict(self.reasons),
                    packed_bytes_hashed=self.packed_bytes,decoded_size_reads_fastpath=0,
                    live_image_references_retained=0,stateless_per_call=True)
