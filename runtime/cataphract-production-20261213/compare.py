"""Compare frames rendered by worker.py with the older renderer's, and draw them side by side.

python compare.py ACTION FRAME [FRAME ...] --sheet out.png
"""
import argparse, struct, sys, zlib
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'cataphract-fast-export-20261102'))
sys.path.insert(0, str(HERE))
from native_packet_read import decode
from run import BANK
from seed import OLD

CANVAS = 768  # Packets are twice the 384 pixel sprite canvas; deaths use 1280.


SHIFT = 0


def packet(root, action, key, slot):
    folder = root / action
    partial = folder / (key + '.idx.partial')
    if partial.exists():
        raw, data = partial.read_bytes(), folder / (key + '.bin.partial')
    else:
        raw, data = (folder / (key + '.bin.idx')).read_bytes()[8:], folder / (key + '.bin')
    offset, length = struct.unpack_from('<qI', raw, slot * 44)
    with data.open('rb') as stream:
        stream.seek(offset)
        return stream.read(length)


def layer(root, action, key, slot):
    """(x, y, pixels): linear colour, alpha, team as halves; depth in mm."""
    header, raw = decode(packet(root, action, key, slot))
    _, w, h, x, y, _, _ = struct.unpack('<4s6H', header)
    pixels = np.frombuffer(raw, np.dtype([('fields', '<f2', (5,)), ('depth', '<u2')])).reshape(h, w)
    if root == OLD:
        x, y = x + SHIFT, y + SHIFT
    return x, y, np.dstack([pixels['fields'].astype(np.float32), pixels['depth'].astype(np.float32)])


def place(value, box):
    x, y, pixels = value
    out = np.zeros((box[3] - box[1], box[2] - box[0], 6), np.float32)
    out[y - box[1]:y - box[1] + pixels.shape[0], x - box[0]:x - box[0] + pixels.shape[1]] = pixels
    return out


def pair(action, key, slot):
    both = [layer(root, action, key, slot) for root in (OLD, BANK)]
    box = (min(v[0] for v in both), min(v[1] for v in both),
           max(v[0] + v[2].shape[1] for v in both), max(v[1] + v[2].shape[0] for v in both))
    return [place(v, box) for v in both]


def compose(root, action, keys, slot):
    """Nearest layer wins; good enough to look at, not the game's exact blending."""
    best = None
    for key in keys:
        part = place(layer(root, action, key, slot), (0, 0, CANVAS, CANVAS))
        depth = np.where(part[..., 3] > .5, part[..., 5], 1e9)
        if best is None:
            best, nearest = part, depth
        else:
            closer = depth < nearest
            best[closer], nearest[closer] = part[closer], depth[closer]
    colour = np.clip(best[..., :3], 0, None)
    colour = np.where(colour <= .0031308, colour * 12.92, 1.055 * np.power(np.maximum(colour, 1e-8), 1 / 2.4) - .055)
    image = np.full(colour.shape, (95, 110, 80), np.float32)
    alpha = best[..., 3:4].clip(0, 1)
    return (image * (1 - alpha) + 255 * colour.clip(0, 1)).clip(0, 255).astype(np.uint8)


def main():
    global OLD, CANVAS, SHIFT
    parser = argparse.ArgumentParser()
    parser.add_argument('action')
    parser.add_argument('frames', type=int, nargs='+')
    parser.add_argument('--sheet', type=Path)
    parser.add_argument('--old', type=Path, default=OLD, help='bank to compare with')
    parser.add_argument('--shift', type=int, default=0, help='canvas offset of the new bank, in packet pixels')
    parser.add_argument('--new-only', action='store_true')
    parser.add_argument('--looks', default='core_scale_steel+horse_Black,core_lamellar_fire_gilded+horse_White')
    args = parser.parse_args()
    OLD, SHIFT = args.old, args.shift
    if 'death' in args.action:
        CANVAS = 1280
    keys = sorted({p.name.split('.')[0] for p in (BANK / args.action).glob('*.bin*')})
    if not args.new_only:
        worst = dict(alpha=0., colour=0., team=0., depth=0.)
        changed = total = 0
        for frame in args.frames:
            for key in keys:
                for face in range(8):
                    a, b = (packet(root, args.action, key, frame * 8 + face) for root in (OLD, BANK))
                    if key.startswith('shadow_'):
                        old, new = zlib.decompress(a[8:], -15), zlib.decompress(b[8:], -15)
                        (wa, ha), (wb, hb) = (struct.unpack('<2H', v[4:8]) for v in (a, b))
                        old = np.pad(np.frombuffer(old, np.uint8).reshape(ha, wa), SHIFT // 2)
                        assert np.array_equal(old, np.frombuffer(new, np.uint8).reshape(hb, wb)), (key, frame, face)
                        continue
                    a, b = pair(args.action, key, frame * 8 + face)
                    gap = np.abs(a - b)
                    worst['colour'] = max(worst['colour'], float(gap[..., :3].max()))
                    worst['alpha'] = max(worst['alpha'], float(gap[..., 3].max()))
                    worst['team'] = max(worst['team'], float(gap[..., 4].max()))
                    both = (a[..., 3] > 0) & (b[..., 3] > 0)
                    worst['depth'] = max(worst['depth'], float(gap[..., 5][both].max(initial=0)))
                    changed += int((gap[..., :4].max(axis=2) > 1 / 255).sum())
                    total += int((a[..., 3] > 0).sum())
        print('worst difference (linear colour, alpha, team; depth in mm):', worst)
        print(f'pixels differing by more than 1/255: {changed} of {total}')
    if args.sheet:
        rows = []
        for frame in args.frames:
            for look in args.looks.split(','):
                for root in ((BANK,) if args.new_only else (OLD, BANK)):
                    rows.append(np.hstack([np.asarray(Image.fromarray(compose(
                        root, args.action, look.split('+'), frame * 8 + face)).resize((240, 240)))
                        for face in range(8)]))
        Image.fromarray(np.vstack(rows)).save(args.sheet)


if __name__ == '__main__':
    main()
