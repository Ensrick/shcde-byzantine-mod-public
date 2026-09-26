"""Pack finished Hoplite frames into a colour + mask atlas with a slot index, and validate (system Python + Pillow).

Packing follows the Expansion packer (ranger-sprite-prototype/pack_ranger_atlas.py:63-110): 2048 px wide,
2 px gutters, shelves sorted by height, power-of-two height, Unity bottom-left rects, the pivot stored per
crop as a fraction of the rect. Identical crops (colour and mask) share one rect.

Outputs:
  out/atlas/atlas.png, out/atlas/atlas_m.png        (large binaries, git-ignored)
  index/atlas.json                                  slot -> rect, pivot, source frame
  index/validation.json                             every check, pass or fail, with the evidence

  py -3 art/hoplite/sprites/pack_sprites.py
"""

import hashlib
import json
import math
import statistics
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import carrier  # noqa: E402

FRAMES = HERE / "out" / "frames"
ATLAS = HERE / "out" / "atlas"
INDEX = HERE / "index"

# CARRIER_PIKEMAN.md "Native frame sizes and pivot" (numbers only; native rects carry a 0-52 px margin,
# median 4-5 px per side, ours are tight): rect h min/median/max, rect w median/max, top median/max, below max
NATIVE = {
    "walk": (88, 127, 171, 108, 160, 89.5, 120, 49), "walk_x": (88, 125.5, 168, 110, 163, 89.5, 120, 54),
    "celebrate": (111, 138, 169, 55, 112, 111, 135, 32), "idle": (123, 134, 154, 89, 116, 108, 110, 13),
    "sit": (114, 132.5, 164, 63, 72, 98, 102, 30), "melee_up": (87, 123, 167, 96, 138, 91.5, 130, 42),
    "melee_level": (83, 117, 166, 84, 160, 80.5, 128, 42), "melee_down": (86, 109, 177, 94.5, 182, 79, 128, 37),
    "dig": (63, 91.5, 137, 63.5, 139, 72, 95, 26), "death_back": (39, 93.5, 162, 104, 175, 50.5, 118, 58),
    "death_back_arrow": (39, 93.5, 167, 105.5, 175, 50.5, 118, 55),
    "death_forward": (44, 90, 158, 97.5, 192, 50, 120, 54),
}


def load_frames():
    groups, records = [], []
    for man_path in sorted(FRAMES.glob("*/frames.json")):
        man = json.loads(man_path.read_text(encoding="utf-8"))
        groups.append((man_path.parent.name, man))
        for f in man["frames"]:
            records.append(dict(f, _group=man_path.parent.name, _man=man))
    return groups, records


def check(name, ok, **detail):
    return {"check": name, "pass": bool(ok), **detail}


def main():
    cfg = json.loads((HERE / "sprite_config.json").read_text(encoding="utf-8"))
    groups, records = load_frames()
    records = [r for r in records if r.get("slot")]            # lighting tests have no slot
    assert records, "no finished frames with slots under out/frames"
    checks = []

    # ---- slots: every carrier name at most once; report the missing ones by block
    expected = carrier.all_slot_names()
    by_slot = {}
    for r in records:
        by_slot.setdefault(r["slot"], []).append(r["key"])
    dup = {k: v for k, v in by_slot.items() if len(v) > 1}
    unknown = sorted(set(by_slot) - set(expected))
    missing = [n for n in expected if n not in by_slot]
    missing_blocks = {}
    for b in carrier.BLOCKS:
        names = [n for _p, _f, n in carrier.block_frames(b)]
        gone = [n for n in names if n not in by_slot]
        if gone:
            missing_blocks[b] = f"{len(gone)}/{len(names)} missing"
    checks.append(check("slots filled exactly once", not dup and not unknown and not missing,
                        filled=len(by_slot), expected=len(expected), duplicates=dup, unknown=unknown,
                        missing=len(missing), missing_by_block=missing_blocks))

    # ---- identical camera, scale and pivot on every frame
    cams = {json.dumps({k: g[1]["camera"][k] for k in ("px_per_m", "ortho_scale_m", "canvas", "pivot_px_bottom_left",
                                                       "elevation_deg", "location_m", "view_dir")}, sort_keys=True)
            for g in groups if any(r["_group"] == g[0] for r in records)}
    cam = json.loads(next(iter(cams)))
    pivot_ok = all(abs(v - round(v)) < 1e-9 for v in cam["pivot_px_bottom_left"])
    proj = [g[1]["camera"]["pivot_projected_check"] for g in groups]
    checks.append(check("one camera, scale and pivot for every frame", len(cams) == 1 and pivot_ok
                        and cam["px_per_m"] == cfg["px_per_m"] and cam["canvas"] == [cfg["canvas"]["width"], cfg["canvas"]["height"]]
                        and all(abs(p[0] - cam["pivot_px_bottom_left"][0]) < 1e-3 and abs(p[1] - cam["pivot_px_bottom_left"][1]) < 1e-3 for p in proj),
                        distinct_cameras=len(cams), camera=cam, pivot_projection_checks=proj))
    samples = sorted({g[1]["render"]["samples"] for g in groups})
    checks.append(check("render settings as briefed (Cycles CPU, 64 samples, no denoise, 0.75 px filter, Standard)",
                        all(g[1]["render"]["samples"] == 64 and not g[1]["render"]["denoise"]
                            and g[1]["render"]["filter_width"] == 0.75 and g[1]["render"]["view_transform"] == "Standard"
                            for g in groups), samples=samples))
    decided = {g: (m["lighting"]["preset"], (m.get("readability") or {}).get("shaft_scale")) for g, m in groups}
    checks.append(check("decided look on every block (lighting preset and shaft scale as in the config)",
                        all(v == (cfg["lighting"]["preset"], cfg["readability"]["shaft_scale"]) for v in decided.values()),
                        per_block=decided))
    sources = sorted({json.dumps(r["source"], sort_keys=True) for r in records})
    checks.append(check("one builder scale for every source", len({json.loads(s)["px_per_m_builder"] for s in sources}) == 1
                        and all(json.loads(s)["px_per_m_builder"] == cfg["px_per_m"] for s in sources),
                        sources=[json.loads(s) for s in sources]))

    # ---- no frame touches the canvas edge (body or shadow)
    W, H = cam["canvas"]
    touching = [r["key"] for r in records
                if not (r["finished_bounds"] and r["finished_bounds"][0] > 0 and r["finished_bounds"][1] > 0
                        and r["finished_bounds"][2] < W and r["finished_bounds"][3] < H)]
    margins = [min(r["finished_bounds"][0], r["finished_bounds"][1], W - r["finished_bounds"][2],
                   H - r["finished_bounds"][3]) for r in records]
    checks.append(check("no frame touches the canvas edge", not touching, touching=touching,
                        smallest_margin_px=min(margins)))

    # ---- facing order: the shield is on his LEFT
    fails, notes = [], []
    by_pose = {}
    for r in records:
        by_pose.setdefault((r["block"], r["phase"]), {})[r["facing"]] = r
    for (block, phase), fac in sorted(by_pose.items()):
        # the test needs the shield on his left arm: deaths and the sit set it down from phase 2, and the
        # dig carries it slung on the back
        if block == "dig" or ((block.startswith("death") or block == "sit") and phase > 1):
            continue
        for f, r in fac.items():
            geo = r["shield_dx_px"]
            pix = None if r["shield_px_centroid"] is None else r["shield_px_centroid"][0] - r["pelvis_px"][0]
            if f == 3 and not (geo > 0 and pix is not None and pix > 0):
                fails.append(f"{r['key']}: facing 3 (front) shield not on screen right (geo {geo}, pixels {pix})")
            if f == 7 and not (geo < 0 and pix is not None and pix < 0):
                fails.append(f"{r['key']}: facing 7 (back) shield not on screen left (geo {geo}, pixels {pix})")
            if pix is not None and abs(geo) >= 3 and r["shield_px_weight"] >= 20 and math.copysign(1, geo) != math.copysign(1, pix):
                fails.append(f"{r['key']}: image shield side {pix:+.1f} px disagrees with the geometry {geo:+.1f} px")
        if 1 in fac and 5 in fac:
            if not fac[5]["shield_depth_m"] < fac[1]["shield_depth_m"]:
                fails.append(f"{block} {phase}: shield not nearer the camera at facing 5 (left) than at 1 (right)")
            if not fac[5]["shield_px_weight"] > fac[1]["shield_px_weight"]:
                notes.append(f"{block} {phase}: visible shield area f5 {fac[5]['shield_px_weight']} <= f1 {fac[1]['shield_px_weight']}")
    checks.append(check("facing order: shield on his left (f3 screen right, f7 screen left, nearer at f5 than f1, "
                        "image agrees with geometry)", not fails, failures=fails, notes=notes,
                        poses_checked=len(by_pose)))

    # ---- constant scale in the pictures: helmet top above the pivot
    helm = {}
    for r in records:
        helm.setdefault(r["block"], []).append(r["helmet_top_above_pivot_px"])
    idle_front = [r["helmet_top_above_pivot_px"] for r in records if r["block"] == "idle"]
    checks.append(check("scale: standing helmet top 84-85 px above the pivot like the native Pikeman (idle within 82-88)",
                        not idle_front or all(82 <= v <= 88 for v in idle_front),
                        helmet_top_px_by_block={b: [round(min(v), 1), round(statistics.median(v), 1), round(max(v), 1)]
                                                for b, v in helm.items()}))

    # ---- mask contract on every finished frame
    bad = []
    for r in records:
        m = np.asarray(Image.open(FRAMES / r["_group"] / r["mask"]))
        c = np.asarray(Image.open(FRAMES / r["_group"] / r["image"]))
        if not np.array_equal(m[:, :, 3], c[:, :, 3]):
            bad.append(f"{r['key']}: mask alpha != colour alpha")
        if m[:, :, 2].any():
            bad.append(f"{r['key']}: blue not zero")
        if r["team_on_shadow_only"]:
            bad.append(f"{r['key']}: team colour on shadow-only pixels")
        if r["raw_mask_alpha_max_diff"] > 1:
            bad.append(f"{r['key']}: raw mask alpha differs from the beauty by {r['raw_mask_alpha_max_diff']}")
    checks.append(check("mask: A = colour A, B = 0, no team colour on the shadow, mask pass aligned", not bad,
                        failures=bad[:50]))
    checks.append(check("shadow: spear excluded, alpha 149", all(r["shadow_alpha_max"] <= 149 for r in records)
                        and all("Byzantine_Right_Hand_Spear" in g[1]["shadow"]["exclude_objects"] for g in groups),
                        shadow_alpha_max=max(r["shadow_alpha_max"] for r in records)))

    # ---- no stray objects: blocks without per-phase extras render exactly the base set of meshes; an
    # extras block (deaths, sit, dig) only adds its own (arrow, blood, shovel, soil)
    counted = [r for r in records if r.get("rendered_objects") is not None]
    plain = [r["rendered_objects"] for r in counted if not cfg["blocks"][r["block"]].get("extras")]
    base = min(plain) if plain else None
    stray = [r["key"] for r in counted if base is not None and (
        (not cfg["blocks"][r["block"]].get("extras") and r["rendered_objects"] != base)
        or r["rendered_objects"] < base)]
    checks.append(check("no stray objects (plain blocks render the base mesh set; extras blocks only add theirs)",
                        not stray, base_objects=base, frames_counted=len(counted),
                        frames_without_count=len(records) - len(counted), stray=stray[:50]))

    # ---- the sprites reproduce the builders' spear placement: the butt's height above the ground, per state,
    # against the range each builder reported (idle, walk, melee: checks.props; celebrate: per phase)
    actions = HERE.parent / "actions"
    by_src, butt_rows, butt_bad = {}, {}, []
    for r in records:
        if r.get("spear_butt_mm") is not None:
            by_src.setdefault(r["source"]["source"], []).append(r["spear_butt_mm"])
    for src, vals in sorted(by_src.items()):
        c = json.loads((actions / src).read_text(encoding="utf-8"))["meta"]["checks"]
        ref = (c.get("props") or {}).get("spear_butt_mm") or c.get("spear_butt_mm")
        if isinstance(ref, dict):
            ref = [min(ref.values()), max(ref.values())]
        if not ref:
            continue
        ours = [min(vals), max(vals)]
        butt_rows[src] = {"ours_mm": ours, "builder_mm": ref}
        if abs(ours[0] - ref[0]) > 1.0 or abs(ours[1] - ref[1]) > 1.0:
            butt_bad.append(src)
    if butt_rows:
        checks.append(check("spear placement matches the builders (butt height range within 1 mm)", not butt_bad,
                            per_source=butt_rows, mismatched=butt_bad))

    # ---- walk x alternates sit halfway between phase p and p + 1 (native: median 0.50, 10-90 % 0.43-0.57)
    keyed = {r["key"]: r for r in records}
    fracs = []

    def premult(r):
        a = np.asarray(Image.open(FRAMES / r["_group"] / r["image"]).convert("RGBA")).astype(np.float64) / 255.0
        return np.concatenate([a[:, :, :3] * a[:, :, 3:], a[:, :, 3:]], axis=2)

    for f in range(8):
        for p in range(16):
            ka, kx, kb = f"walk_p{p:02d}_f{f}", f"walk_x_p{p:02d}_f{f}", f"walk_p{(p + 1) % 16:02d}_f{f}"
            if ka in keyed and kx in keyed and kb in keyed:
                A, X, B = premult(keyed[ka]), premult(keyed[kx]), premult(keyed[kb])
                dax, dxb = np.abs(A - X).sum(), np.abs(X - B).sum()
                if dax + dxb > 0:
                    fracs.append(dax / (dax + dxb))
    if fracs:
        q = np.percentile(fracs, [10, 50, 90])
        checks.append(check("walk x frames halfway between phases (pixel change p->x over p->p+1; native median 0.50, "
                            "10-90 % 0.43-0.57)", 0.40 <= q[1] <= 0.60, pairs=len(fracs),
                            p10_median_p90=[round(float(v), 3) for v in q]))

    # ---- crop, dedupe, pack
    crops, where = {}, {}
    for r in records:
        colour = Image.open(FRAMES / r["_group"] / r["image"]).convert("RGBA")
        mask = Image.open(FRAMES / r["_group"] / r["mask"]).convert("RGBA")
        box = colour.getchannel("A").getbbox()
        c, m = colour.crop(box), mask.crop(box)
        h = hashlib.sha256(c.tobytes() + m.tobytes() + str(box).encode()).hexdigest()
        if h not in crops:
            crops[h] = {"colour": c, "mask": m, "box": box}
        where[r["key"]] = h
    width, pad = cfg["atlas"]["width"], cfg["atlas"]["padding"]
    x, y, row_h = pad, pad, 0
    for h in sorted(crops, key=lambda k: (-crops[k]["colour"].height, k)):
        it = crops[h]
        cw, ch = it["colour"].size
        assert cw + 2 * pad <= width, "frame wider than the atlas"
        if x + cw + pad > width:
            x, y, row_h = pad, y + row_h + pad, 0
        it["x"], it["top"] = x, y
        row_h = max(row_h, ch)
        x += cw + pad
    height = 2 ** math.ceil(math.log2(y + row_h + pad))
    atlas, atlas_m = Image.new("RGBA", (width, height)), Image.new("RGBA", (width, height))
    for it in crops.values():
        atlas.paste(it["colour"], (it["x"], it["top"]))
        atlas_m.paste(it["mask"], (it["x"], it["top"]))
    ATLAS.mkdir(parents=True, exist_ok=True)
    atlas.save(ATLAS / "atlas.png", optimize=True)
    atlas_m.save(ATLAS / "atlas_m.png", optimize=True)

    px, py = cam["pivot_px_bottom_left"]
    entries, pivot_bad, pixel_bad = [], [], []
    for r in sorted(records, key=lambda r: (int(r["slot"].split("-")[1].rstrip("x")), r["slot"].endswith("x"))):
        it = crops[where[r["key"]]]
        left, top, right, bottom = it["box"]
        cw, ch = it["colour"].size
        piv_x, piv_y = px - left, py - (H - bottom)                 # pivot in rect pixels, from bottom-left
        if piv_x != int(piv_x) or piv_y != int(piv_y):
            pivot_bad.append(r["key"])
        rect = {"x": it["x"], "y": height - it["top"] - ch, "w": cw, "h": ch}
        back = atlas.crop((it["x"], it["top"], it["x"] + cw, it["top"] + ch))
        back_m = atlas_m.crop((it["x"], it["top"], it["x"] + cw, it["top"] + ch))
        if back.tobytes() != it["colour"].tobytes() or back_m.tobytes() != it["mask"].tobytes():
            pixel_bad.append(r["key"])
        entries.append({"name": r["slot"], "slot": int(r["slot"].split("-")[1].rstrip("x")),
                        "alt": r["slot"].endswith("x"), "block": r["block"], "phase": r["phase"], "facing": r["facing"],
                        "key": r["key"], "rect": rect, "pivot": {"x": piv_x / cw, "y": piv_y / ch},
                        "pivot_px": {"x": piv_x, "y": piv_y}, "pixelsPerUnit": cfg["atlas"]["pixels_per_unit"]})
    checks.append(check("atlas: pivot on a whole pixel of every rect, pixels round-trip exactly",
                        not pivot_bad and not pixel_bad, pivot_bad=pivot_bad, pixel_bad=pixel_bad))

    # ---- native comparison (margin-free measures are the fair ones)
    comp = {}
    for b in carrier.BLOCKS:
        rs = [r for r in records if r["block"] == b]
        if not rs:
            continue
        hs = [r["finished_bounds"][3] - r["finished_bounds"][1] for r in rs]
        ws = [r["finished_bounds"][2] - r["finished_bounds"][0] for r in rs]
        tops = [r["top_above_pivot_px"] for r in rs]
        below = [r["below_pivot_px"] for r in rs]
        n = NATIVE[b]
        comp[b] = {"ours_rect_h_min_med_max": [min(hs), statistics.median(hs), max(hs)],
                   "native_rect_h_min_med_max": list(n[0:3]),
                   "ours_rect_w_med_max": [statistics.median(ws), max(ws)], "native_rect_w_med_max": list(n[3:5]),
                   "ours_top_med_max": [statistics.median(tops), max(tops)], "native_top_med_max": list(n[5:7]),
                   "ours_below_max": max(below), "native_below_max": n[7]}

    INDEX.mkdir(parents=True, exist_ok=True)
    index = {"schema": "hoplite_atlas_index/1", "provisional": True, "unit": "Hoplite",
             "carrier": "Pikeman (body_pikeman, CARRIER_PIKEMAN.md)", "pixelsPerUnit": cfg["atlas"]["pixels_per_unit"],
             "atlas": {"colour": "out/atlas/atlas.png", "mask": "out/atlas/atlas_m.png", "size": [width, height],
                       "sha256_colour": hashlib.sha256((ATLAS / "atlas.png").read_bytes()).hexdigest(),
                       "sha256_mask": hashlib.sha256((ATLAS / "atlas_m.png").read_bytes()).hexdigest()},
             "rect_origin": "bottom-left (Unity)", "pivot": "fraction of the rect from its bottom-left; pivot_px in rect pixels",
             "camera": cam, "team_colour": groups[0][1]["team_colour"], "unique_images": len(crops),
             "slots_filled": len(entries), "slots_total": carrier.TOTAL_SLOTS, "frames": entries}
    (INDEX / "atlas.json").write_text(json.dumps(index, indent=1), encoding="utf-8")
    val = {"schema": "hoplite_sprite_validation/1", "complete": len(by_slot) == carrier.TOTAL_SLOTS and not dup,
           "all_checks_pass": all(c["pass"] for c in checks), "checks": checks, "native_comparison": comp,
           "atlas_size": [width, height], "unique_images": len(crops), "frames": len(records)}
    (INDEX / "validation.json").write_text(json.dumps(val, indent=1), encoding="utf-8")
    for c in checks:
        print(("PASS " if c["pass"] else "FAIL ") + c["check"])
    print(f"atlas {width}x{height}, {len(crops)} unique images for {len(entries)} slots "
          f"({len(by_slot)}/{carrier.TOTAL_SLOTS} filled)")


if __name__ == "__main__":
    main()
