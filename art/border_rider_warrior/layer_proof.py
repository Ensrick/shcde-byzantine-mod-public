"""Prove his atlas's two layers for the Border Rider in the warrior outfit (layer_split.py, layer_choose.py), from the
proof renders (system Python with Pillow, from the repository root):  py -3 art/border_rider_warrior/layer_proof.py

For the gallop (phases 1, 5), the shot (20, 22) and the melee (4, 8) at the 8 facings, for his rule alone and for
both splits (keep_team_colour, the one used, and fewest_errors):
- test atlases as his packer lays them out: each layer's frames cropped to what they show on one page, with their
  rects; the rider layer's mask page from its team-mask ID pass by his own team_mask_pixels.from_id (red 0.76 where
  the ID is white), the horse layer's mask empty as his packer keeps it;
- each frame read back from the pages and drawn as the game draws it, at the unit's ground point: the horse layer,
  then the rider layer over it, the rider tinted by the game's shader, (1 - m) + m x team, in palette 1 (red);
- beside it the plain render of the whole scene, tinted by its own mask;
- flags: every pixel where the rider layer is drawn (alpha at least half) but the object-ID render of the whole scene
  shows a horse-layer object in front (the horse, the tack, the reins, or a part the split moves there): where the
  draw order differs from the true 3D occlusion; "inside" counts only those whose 3 x 3 neighbourhood in the ID
  render is one object (not the one-pixel fringe where the antialiased layers meet). Also counted: pixels where the
  scene shows team colour but the drawn pixel comes from the horse layer (team colour lost), and pixels differing
  from the plain render by more than 48 of 255 (colour times alpha, or alpha).
Writes _work/layers/proof.json and review/border_rider_layers_proof.png."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "border_rider"), str(HERE.parent / "horse")]
import sheet  # noqa: E402
import team_mask_pixels  # noqa: E402

WORK = HERE / "_work" / "layers"
OUT = HERE / "review" / "border_rider_layers_proof.png"
DATA = WORK / "proof.json"
POSES = (("ride", "ride", 1, "gallop, phase 1"), ("ride", "ride", 5, "gallop, phase 5"),
         ("shot", "shot", 20, "standing shot, phase 20"), ("shot", "shot", 22, "standing shot, phase 22"),
         ("shot", "melee", 4, "melee, phase 4"), ("shot", "melee", 8, "melee, phase 8"))
RULES = (("his", "his rule"), ("keep_team_colour", "the split (used)"), ("fewest_errors", "fewest errors"))
FACINGS = range(8)
RED = np.array((0.800, 0.109, 0.219))
FLAG = (255, 0, 255, 255)
DIFF = 48


def rgba(path):
    return Image.open(path).convert("RGBA")


def pack(frames):
    """His packer's layout in brief: tight crops on shelves of one page. Returns the page and {name: (x, y, box)}."""
    crops = {n: (im.crop(im.getchannel("A").getbbox()), im.getchannel("A").getbbox()) for n, im in frames.items()
             if im.getchannel("A").getbbox()}
    width = max(sum(c.width + 2 for c, _b in crops.values()) // 4, max(c.width for c, _b in crops.values())) + 4
    x = y = 2
    row, where = 0, {}
    for name, (c, box) in sorted(crops.items(), key=lambda kv: -kv[1][0].height):
        if x + c.width + 2 > width:
            x, y, row = 2, y + row + 2, 0
        where[name] = (x, y, box)
        x += c.width + 2
        row = max(row, c.height)
    page = Image.new("RGBA", (width, y + row + 2))
    for name, (px, py, _box) in where.items():
        page.paste(crops[name][0], (px, py))
    return page, where


def read_back(page, where, name, size):
    """A frame from its page, set back on its canvas at its rect (the game places both layers' sprites by their
    shared ground pivot, which puts each crop where it was on the canvas)."""
    canvas = Image.new("RGBA", (size, size))
    if name in where:
        x, y, box = where[name]
        canvas.paste(page.crop((x, y, x + box[2] - box[0], y + box[3] - box[1])), box[:2])
    return canvas


def tint(colour, mask):
    """The game's shader: the colour times (1 - m) + m x team, m the mask's red."""
    c = np.asarray(colour, dtype=np.float32) / 255.0
    m = np.asarray(mask, dtype=np.float32)[..., :1] / 255.0
    c[..., :3] *= (1.0 - m) + m * RED
    return c


def over(bottom, top):
    """Straight-alpha source over."""
    a_t, a_b = top[..., 3:], bottom[..., 3:]
    a = a_t + a_b * (1.0 - a_t)
    rgb = np.where(a > 0, (top[..., :3] * a_t + bottom[..., :3] * a_b * (1.0 - a_t)) / np.maximum(a, 1e-6), 0.0)
    return np.concatenate([rgb, a], axis=-1)


def classes(path, codes):
    """The object-ID render: each pixel's class name ('' where empty), and whether its 3 x 3 neighbourhood is one."""
    px = np.asarray(Image.open(path).convert("RGBA")).astype(np.float32)
    q = np.rint(px[..., :3] / 127.5)
    ok = (px[..., 3] > 250) & (np.abs(px[..., :3] - q * 127.5) < 20).all(-1)
    code = np.where(ok, (q[..., 0] * 9 + q[..., 1] * 3 + q[..., 2]).astype(int), 0)
    names = np.full(code.shape, "", dtype=object)
    for name, c in codes.items():
        names[code == c] = name
    pad = np.pad(code, 1, mode="edge")
    inside = np.ones(code.shape, dtype=bool)
    for dy in (0, 1, 2):
        for dx in (0, 1, 2):
            inside &= pad[dy:dy + code.shape[0], dx:dx + code.shape[1]] == code
    return names, inside


def main():
    result, rows = {"poses": {}}, []
    for mode, block, phase, label in POSES:
        info = json.loads((WORK / mode / "split.json").read_text(encoding="utf-8"))
        codes, size = info["codes"], info["canvas_px"]
        d = WORK / mode
        stems = {f: f"{block}_{phase:02d}_f{f}" for f in FACINGS}
        layouts = {}
        for rule, _label in RULES:
            for tag in ("horse", "rider"):
                layouts[(rule, tag)] = pack({f: rgba(d / f"{stems[f]}_{rule}_{tag}.png") for f in FACINGS})
            page, where = layouts[(rule, "rider")]              # the mask page, laid out as its colour page
            mask = Image.new("RGBA", page.size)
            for f in FACINGS:
                if f in where:
                    x, y, box = where[f]
                    colour = rgba(d / f"{stems[f]}_{rule}_rider.png").crop(box)
                    mask.paste(team_mask_pixels.from_id(colour, rgba(d / f"{stems[f]}_{rule}_rider_m.png").crop(box)), (x, y))
            layouts[(rule, "mask")] = (mask, where)
        per = {}
        for f in FACINGS:
            ids, inside = classes(d / f"{stems[f]}_id.png", codes)
            plain = rgba(d / f"{stems[f]}_plain.png")
            plain_mask = team_mask_pixels.from_id(plain, rgba(d / f"{stems[f]}_plain_m.png"))
            truth = tint(plain, plain_mask)
            team_seen = np.asarray(plain_mask)[..., 0] > 0
            cells = {"plain": (truth, None)}
            for rule, _label in RULES:
                horse_classes = info["always_horse_layer"] + info["horse_layer"][rule][str(f)]
                horse = np.asarray(read_back(*layouts[(rule, "horse")], f, size), dtype=np.float32) / 255.0
                rider_c = read_back(*layouts[(rule, "rider")], f, size)
                drawn = over(horse, tint(rider_c, read_back(*layouts[(rule, "mask")], f, size)))
                rider_on = np.asarray(rider_c)[..., 3] >= 128
                flags = rider_on & np.isin(ids, horse_classes)
                lost = team_seen & ~rider_on & inside
                premult = lambda a: np.concatenate([a[..., :3] * a[..., 3:], a[..., 3:]], axis=-1)  # noqa: E731
                diff = (np.abs(premult(drawn) - premult(truth)) * 255 > DIFF).any(-1)
                cells[rule] = (drawn, flags)
                per.setdefault(str(f), {})[rule] = {
                    "flags": int(flags.sum()), "flags_inside": int((flags & inside).sum()), "team_lost": int(lost.sum()),
                    "differs": int(diff.sum()),
                    "flags_by_object_in_front": {c: int((flags & (ids == c)).sum()) for c in horse_classes
                                                 if (flags & (ids == c)).any()}}
            rows.append((label, f, cells))
        result["poses"][label] = per
        print(label, {f: tuple(v[r]["flags"] for r, _l in RULES) for f, v in per.items()})
    totals = {rule: {k: sum(v[rule][k] for p in result["poses"].values() for v in p.values())
                     for k in ("flags", "flags_inside", "team_lost", "differs")} for rule, _l in RULES}
    result["totals"] = totals
    DATA.write_text(json.dumps(result, indent=1), encoding="utf-8")
    print("totals", totals)
    compose(rows, totals)


def image(arr, flags=None):
    a = (np.clip(arr, 0.0, 1.0) * 255).astype(np.uint8)
    if flags is not None:
        a = a.copy()
        a[flags] = FLAG
    return Image.fromarray(a, "RGBA")


def compose(rows, totals):
    """For each pose: the plain render and each rule drawn as the game draws it, at the 8 facings, the flagged pixels
    in magenta; each facing's cells cropped to what they show, at 1x."""
    parts = []
    by_pose = {}
    for label, f, cells in rows:
        by_pose.setdefault(label, []).append((f, cells))
    keys = ("plain",) + tuple(r for r, _l in RULES)
    for label, facings in by_pose.items():
        out_rows = {k: [] for k in keys}
        names = [f"facing {f}" for f, _c in facings]
        for f, cells in facings:
            ims = [image(*cells[k]) for k in keys]
            box = None
            for im in ims:
                b = im.getchannel("A").getbbox()
                if b:
                    box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
            box = (max(box[0] - 3, 0), max(box[1] - 3, 0), box[2] + 3, box[3] + 3)
            for k, im in zip(keys, ims):
                bg = Image.new("RGBA", (box[2] - box[0], box[3] - box[1]), sheet.BG_GAME + (255,))
                bg.alpha_composite(im.crop(box))
                out_rows[k].append(bg)
        grid = [([label, "plain render", "(true 3D)"], out_rows["plain"], names)]
        for rule, rule_label in RULES:
            grid.append(([label, rule_label, "as the game", "draws it"], out_rows[rule],
                         [f"{int(c[rule][1].sum())} flagged" for _f, c in facings]))
        parts.append(sheet._compose(grid, f"{label}: the horse layer, then the rider layer over it; magenta where the "
                                          f"rider layer is drawn over what is in front of it (1x)"))
    t = totals
    title = "Border Rider in the warrior outfit: his atlas's two layers, drawn as the game draws them"
    notes = [
        "The game draws the horse layer (body_horse_archer), then the rider layer (body_horse_archer_top) over it. His writer's rule: the horse, the tack, the "
        "reins and his own legs in the horse layer, every other mesh in the rider layer.",
        "The split (layer_split.py, a render-time override; his writer and packer unchanged) also puts, per facing, those of the outfit's legs and skirts, "
        "the shields and his quiver and bow case that lie behind the horse in the horse layer.",
        "Chosen by counting every split exactly over 50 poses of the gallop, the shot and the melee at each facing (layer_choose.py): the split used loses "
        "no team colour; \"fewest errors\" moves the team-coloured skirts too.",
        f"These 48 frames, packed into test atlases and read back: flagged pixels his rule {t['his']['flags']:,}, the split used {t['keep_team_colour']['flags']:,}, "
        f"fewest errors {t['fewest_errors']['flags']:,} (of them inside, not on a one-pixel fringe: {t['his']['flags_inside']:,}, "
        f"{t['keep_team_colour']['flags_inside']:,}, {t['fewest_errors']['flags_inside']:,}).",
        f"Team colour lost to the horse layer: the split used {t['keep_team_colour']['team_lost']:,} px, fewest errors {t['fewest_errors']['team_lost']:,} px "
        f"(his rule {t['his']['team_lost']:,}).",
    ]
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    head_h = 46 + 20 * len(notes) + 10
    width = max([p.width for p in parts] + [sheet.PAD * 2 + int(probe.textlength(n, font=sheet.F_BODY)) for n in notes])
    img = Image.new("RGBA", (width, head_h + sum(p.height + 4 for p in parts)), (12, 12, 14, 255))
    d = ImageDraw.Draw(img)
    d.text((sheet.PAD, 8), title, font=sheet.F_TITLE, fill=sheet.TEXT)
    for i, line in enumerate(notes):
        d.text((sheet.PAD, 46 + 20 * i), line, font=sheet.F_BODY, fill=sheet.MUTED)
    y = head_h
    for p in parts:
        img.alpha_composite(p, (0, y))
        y += p.height + 4
    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(OUT, optimize=True)
    print("wrote", OUT, img.size)


main()
