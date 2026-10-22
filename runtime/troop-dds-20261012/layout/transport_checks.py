"""Independent readback assertions: no placement or block-copy implementation."""
from block_repacker import BLOCK, HEADER, COLUMNS, require


def blocks(original, candidate, plan, page):
    n = plan.side // 4
    occupied = bytearray(n * n)
    source, target = memoryview(original.data), memoryview(candidate.data)
    expected_header = bytearray(original.data[:HEADER])
    expected_header[12:24] = candidate.data[12:24]
    require(bytes(expected_header) == candidate.data[:HEADER], 'only dimension/linear-size header fields change')
    for t in plan.tiles:
        if t.page != page:
            continue
        sx, sy, w, h = t.source
        dx, dy, _, _ = t.destination
        for y in range(h):
            for x in range(w):
                at = (dy + y) * n + dx + x
                require(occupied[at] == 0, 'independent destination overlap')
                occupied[at] = 1
                old = HEADER + ((sy + y) * (original.width // 4) + sx + x) * BLOCK
                new = HEADER + at * BLOCK
                require(source[old:old + BLOCK] == target[new:new + BLOCK], 'final block equality')
    for i, flag in enumerate(occupied):
        if not flag:
            a = HEADER + i * BLOCK
            require(target[a:a + BLOCK] == source[HEADER:HEADER + BLOCK], 'existing-block padding fill')
    return sum(occupied), len(occupied) - sum(occupied)


def frames(before, after, plan):
    require(len(before) == len(after), 'frame count preserved')
    for old, new in zip(before, after):
        require(old.raw[:2] == new.raw[:2] and old.raw[5:] == new.raw[5:], 'literal frame identity/size/pivot/PPU')
        x, y, w, h = new.rect
        require(0 <= new.number('page') < plan.pages and 0 <= x < x + w <= plan.side
                and 0 <= y < y + h <= plan.side, 'moved frame bounds')
        require((x - old.rect[0]) % 4 == 0 and (y - old.rect[1]) % 4 == 0, 'local BC7 texel phase')


def symbolic_texel(dds, x, y):
    x, y = min(dds.width - 1, max(0, x)), min(dds.height - 1, max(0, y))
    at = HEADER + ((y // 4) * (dds.width // 4) + x // 4) * BLOCK
    return dds.data[at:at + BLOCK], x % 4, y % 4


def exhaustive_neighborhood(original, candidates, before, after):
    # Equal block bits + local coordinates imply equal outputs for any valid
    # position-independent BC7 decoder. This does not emulate a GPU or shader.
    for old, new in zip(before, after):
        x, y, w, h = old.rect
        a, b, _, _ = new.rect
        target = candidates[new.number('page')]
        for oy in range(-2, h + 2):
            for ox in range(-2, w + 2):
                require(symbolic_texel(original, x + ox, y + oy) == symbolic_texel(target, a + ox, b + oy),
                        'independent exhaustive clamped neighborhood')
