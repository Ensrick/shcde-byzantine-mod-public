"""Private one-bank BC7 transport: typed pure validation/planning, no import-time I/O.

The strict header subset matches current DdsHeader.cs, narrowed to this bank's
DX10/BC7/one-mip straight-colour and opaque-mask contracts. No encoder/decoder.
"""
from dataclasses import dataclass, replace
import csv
import hashlib
import io
import json
import math
import struct

HEADER, BLOCK = 148, 16
COLUMNS = ('slot', 'alt', 'page', 'x', 'y', 'w', 'h', 'pivot_x', 'pivot_y', 'ppu')


def require(value: bool, message: str) -> None:
    if not value:
        raise ValueError(message)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class ValidatedDds:
    data: bytes
    width: int
    height: int
    role: str

    @classmethod
    def admit(cls, data: bytes, expected_hash: str, role: str) -> 'ValidatedDds':
        require(type(data) is bytes and HEADER <= len(data) <= HEADER + 4096 ** 2, 'DDS bound/type')
        require(role in ('colour', 'mask'), 'DDS role')
        u = struct.unpack('<37I', data[:HEADER])
        require(u[0] == 0x20534444 and u[1] == 124 and u[19] == 32, 'DDS magic/sizes')
        require(u[2] in (0x81007, 0xA1007), 'compressed 2D flags')
        w, h = u[4], u[3]
        require(4 <= w <= 4096 and 4 <= h <= 4096 and w % 4 == h % 4 == 0, 'dimensions')
        require(u[6] <= 1 and u[7] == 1 and not any(u[8:19]), 'single mip/reserved')
        require(u[20] in (4, 5) and u[21] == 0x30315844 and not any(u[22:27]), 'DX10 pixels')
        require(u[27] == 0x1000 and not any(u[28:32]), '2D texture caps')
        require(u[32:36] == (98, 3, 0, 1), 'BC7 UNORM 2D single array')
        require(u[36] == (1 if role == 'colour' else 3), 'native straight/opaque alpha role')
        require(u[5] == w * h and len(data) == HEADER + w * h, 'exact payload/no trailer')
        require(len(expected_hash) == 64 and sha(data) == expected_hash.lower(), 'complete DDS preimage')
        return cls(data, w, h, role)

    def page(self, plan: 'PackingPlan', page: int) -> bytes:
        require((self.width, self.height) == plan.source_size and 0 <= page < plan.pages, 'page source')
        side, n = plan.side, plan.side // 4
        # Unused blocks copy an existing admitted block; never invent BC7 bits.
        payload = bytearray(self.data[HEADER:HEADER + BLOCK]) * (n * n)
        source = memoryview(self.data)
        for t in plan.tiles:
            if t.page != page:
                continue
            sx, sy, w, h = t.source
            dx, dy, _, _ = t.destination
            for row in range(h):
                a = HEADER + ((sy + row) * (self.width // 4) + sx) * BLOCK
                b = ((dy + row) * n + dx) * BLOCK
                payload[b:b + w * BLOCK] = source[a:a + w * BLOCK]
                require(memoryview(payload)[b:b + w * BLOCK] == source[a:a + w * BLOCK], 'block transport')
        prefix = bytearray(self.data[:HEADER])
        struct.pack_into('<III', prefix, 12, side, side, side * side)
        result = bytes(prefix + payload)
        ValidatedDds.admit(result, sha(result), self.role)
        return result


@dataclass(frozen=True)
class Frame:
    raw: tuple[str, ...]

    def number(self, key: str) -> int:
        return int(self.raw[COLUMNS.index(key)])

    @property
    def rect(self) -> tuple[int, int, int, int]:
        return tuple(self.number(k) for k in ('x', 'y', 'w', 'h'))


def admit_metadata(table: bytes, manifest_bytes: bytes) -> tuple[tuple[Frame, ...], dict]:
    require(len(table) <= 128 * 1024 and len(manifest_bytes) <= 16 * 1024, 'metadata bounds')
    manifest = json.loads(manifest_bytes)
    require(manifest['schema'] == 'byzantine_preview_assets/1' and manifest['unit'] == 'BorderRider'
            and manifest['file'] == 'body_horse_archer_top', 'exact bank')
    require(manifest['framesSha256'].lower() == sha(table), 'frame table preimage')
    pages = manifest['pages']
    require(len(pages) == 1 and pages[0]['name'] == 'page0.dds' and pages[0]['mask'] == 'page0_m.dds', 'one source pair')
    reader = csv.reader(io.StringIO(table.decode('utf-8-sig')), delimiter='\t')
    require(tuple(next(reader)) == COLUMNS, 'exact frame columns')
    frames = tuple(Frame(tuple(row)) for row in reader)
    require(0 < len(frames) <= 2048 and len(frames) == manifest['frames'], 'frame count')
    seen = set()
    for f in frames:
        require(len(f.raw) == len(COLUMNS), 'frame arity')
        key = f.number('slot'), f.number('alt')
        require(key not in seen and 0 <= key[0] <= 1455 and key[1] in (0, 1) and f.number('page') == 0, 'frame identity')
        seen.add(key)
        x, y, w, h = f.rect
        require(0 <= x < x + w <= pages[0]['width'] and 0 <= y < y + h <= pages[0]['height'], 'frame bounds')
        require(all(math.isfinite(float(v)) for v in f.raw[7:]) and float(f.raw[9]) > 0, 'pivot/PPU')
    require(sum(f.number('alt') == 0 for f in frames) == manifest['normal']
            and sum(f.number('alt') == 1 for f in frames) == manifest['alternate'], 'normal/alternate counts')
    return frames, manifest


@dataclass(frozen=True)
class Tile:
    source: tuple[int, int, int, int]
    delta: tuple[int, int]
    edges: tuple[bool, bool, bool, bool]
    rows: tuple[int, ...]
    priority: bool
    page: int = -1
    destination: tuple[int, int, int, int] = (0, 0, 0, 0)


def subtract(free: list[tuple[int, int, int, int]], box: tuple[int, int, int, int]) -> list[tuple[int, int, int, int]]:
    """Standard MaxRects subtraction; overlapping free rectangles are intentional."""
    x, y, w, h = box
    result = []
    for a, b, c, d in free:
        if x >= a + c or x + w <= a or y >= b + d or y + h <= b:
            result.append((a, b, c, d))
            continue
        if x > a: result.append((a, b, x - a, d))
        if x + w < a + c: result.append((x + w, b, a + c - x - w, d))
        if y > b: result.append((a, b, c, y - b))
        if y + h < b + d: result.append((a, y + h, c, b + d - y - h))
    unique = sorted(set(result))
    return [r for r in unique if not any(r != s and s[0] <= r[0] and s[1] <= r[1]
            and r[0] + r[2] <= s[0] + s[2] and r[1] + r[3] <= s[1] + s[3] for s in unique)]


@dataclass(frozen=True)
class PackingPlan:
    source_size: tuple[int, int]
    side: int
    pages: int
    tiles: tuple[Tile, ...]

    @classmethod
    def create(cls, frames: tuple[Frame, ...], source_size: tuple[int, int], side: int = 2048) -> 'PackingPlan':
        require(side % 4 == 0 and 16 <= side <= 2048, 'destination bound')
        width, height = source_size
        require(4 <= width <= 4096 and 4 <= height <= 4096 and width % 4 == height % 4 == 0,
                'source dimensions')
        require(0 < len(frames) <= 2048, 'bounded frames')
        unique = {}
        for i, f in enumerate(frames):
            x, y, w, h = f.rect
            require(0 <= x < x + w <= width and 0 <= y < y + h <= height, 'source frame bounds')
            if f.rect in unique:
                old = unique[f.rect]
                unique[f.rect] = replace(old, rows=old.rows + (i,))
                continue
            a, b = max(0, x - 2) // 4, max(0, y - 2) // 4
            c, d = (min(width, x + w + 2) + 3) // 4, (min(height, y + h + 2) + 3) // 4
            unique[f.rect] = Tile((a, b, c - a, d - b), (x - 4 * a, y - 4 * b),
                (x < 2, y < 2, x + w > width - 2, y + h > height - 2), (i,), 1200 <= f.number('slot') <= 1455)
        order = sorted(unique.values(), key=lambda t: (-sum(t.edges), -t.priority, -t.source[3], -t.source[2], t.rows[0]))
        n, bins, placed = side // 4, [], []
        for t in order:
            _, _, w, h = t.source
            left, bottom, right, top = t.edges
            require(w <= n and h <= n and not (left and right) and not (bottom and top), 'tile cannot preserve edges')
            choices = []
            for page, free in enumerate(bins):
                for a, b, c, d in free:
                    x, y = 0 if left else n - w if right else a, 0 if bottom else n - h if top else b
                    if a <= x and b <= y and x + w <= a + c and y + h <= b + d:
                        choices.append((c * d - w * h, min(c - w, d - h), page, y, x))
            if not choices:
                require(len(bins) < 8, 'bounded destination count')
                bins.append([(0, 0, n, n)])
                choices.append((n * n - w * h, min(n - w, n - h), len(bins) - 1, n - h if top else 0, n - w if right else 0))
            _, _, page, y, x = min(choices)
            placed.append(replace(t, page=page, destination=(x, y, w, h)))
            bins[page] = subtract(bins[page], (x, y, w, h))
        plan = cls(source_size, side, len(bins), tuple(placed))
        plan.check_structure(frames)
        plan.check_neighborhood(frames)
        return plan

    def check_structure(self, frames: tuple[Frame, ...]) -> None:
        seen = []
        for i, t in enumerate(self.tiles):
            x, y, w, h = t.destination
            require(0 <= t.page < self.pages and 0 <= x < x + w <= self.side // 4
                    and 0 <= y < y + h <= self.side // 4, 'destination tile bounds')
            seen.extend(t.rows)
            for other in self.tiles[:i]:
                a, b, c, d = other.destination
                require(t.page != other.page or x >= a + c or a >= x + w or y >= b + d or b >= y + h,
                        'overlapping destination tiles')
        require(sorted(seen) == list(range(len(frames))), 'every frame once, aliases explicit')

    def check_neighborhood(self, frames: tuple[Frame, ...]) -> None:
        """Clamped texel-coordinate equality around all clamp transition points.

        Equal copied blocks and local texel phase imply equal decoder texels and
        their bilinear blends within2px. This is not a shader/GPU float-rounding proof.
        """
        for t in self.tiles:
            for i in t.rows:
                f = frames[i]
                for axis, base, target, limit in ((0, 4 * t.source[0], 4 * t.destination[0], self.source_size[0]),
                                                 (1, 4 * t.source[1], 4 * t.destination[1], self.source_size[1])):
                    start, extent = f.rect[axis], f.rect[axis + 2]
                    move, lo, hi = target - base, start - 2, start + extent + 1
                    require(move % 4 == 0, 'native texel phase')
                    points = {lo, hi, start, start + extent - 1, -1, 0, limit - 1, limit,
                              -move - 1, -move, self.side - move - 1, self.side - move}
                    for p in points:
                        if lo <= p <= hi:
                            require(min(limit - 1, max(0, p)) - base == min(self.side - 1, max(0, p + move)) - target,
                                    'clamped neighborhood changed')

    def moved_table(self, frames: tuple[Frame, ...]) -> tuple[bytes, tuple[Frame, ...]]:
        rows = [list(f.raw) for f in frames]
        for t in self.tiles:
            for i in t.rows:
                rows[i][2:5] = map(str, (t.page, 4 * t.destination[0] + t.delta[0], 4 * t.destination[1] + t.delta[1]))
        stream = io.StringIO(newline='')
        writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
        writer.writerow(COLUMNS); writer.writerows(rows)
        return stream.getvalue().encode('utf-8'), tuple(Frame(tuple(r)) for r in rows)
