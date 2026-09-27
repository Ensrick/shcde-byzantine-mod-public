"""Old/new bow sheet for the Sentinel's level shot at full draw (draw 8): Sol's procedural bow and review arrow
(SENTINEL_GEAR=procedural) beside the author's recurve bow and arrow (art/sentinel/gear/NOTES.md), from
build_shot.py's "still" renders in _work/still_procedural/ and _work/still_model/. The same body pose in both:
the shot's motion does not change with the bow. System Python 3 with Pillow:

  py -3 art/sentinel/b3/compare_bow.py

writes art/sentinel/b3/review/shot_level_bow_old_new.png.
"""

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "horse"))
import sheet as hs  # noqa: E402  (the review sheets' fonts, colours and cells)

OUT = HERE / "review" / "shot_level_bow_old_new.png"
PAD, GUTTER = 10, 230
ROWS = [("3q", 1, hs.BG_3Q, ["three-quarter", "120 px/m"]),
        ("g1", hs.SCALE, hs.BG_GAME, ["game camera", "facing 1 (right)", "57.37 px/m, 3x"]),
        ("g3", hs.SCALE, hs.BG_GAME, ["game camera", "facing 3 (front)", "57.37 px/m, 3x"]),
        ("bow", 1, hs.BG_3Q, ["the bow and string", "300 px/m"]),
        ("bow_hand", 1, hs.BG_3Q, ["bow hand", "three-quarter", "1000 px/m"]),
        ("bow_hand_back", 1, hs.BG_3Q, ["bow hand from behind:", "the arrow's side", "1000 px/m"]),
        ("draw_hand", 1, hs.BG_3Q, ["draw hand at the jaw", "800 px/m"])]
COLUMNS = [("procedural", ["Before: Sol's bow (0.96 m)", "and review arrow (0.87 m, 34 mm thick)"]),
           ("model", ["Now: the author's recurve bow (1.20 m)", "and its arrow (0.73 m, 7.5 mm thick)"])]


def load(gear):
    path = HERE / "_work" / f"still_{gear}" / "still.json"
    if not path.exists():
        raise SystemExit(f"{path} is missing: run build_shot.py with 'level still' (SENTINEL_GEAR={gear})")
    return json.loads(path.read_text(encoding="utf-8"))


def notes(old, new):
    o, n = old["crossings_max"], new["crossings_max"]
    g_o, g_n = old["fist_gate"], new["fist_gate"]
    rest = new["arrow_rest_gaps_mm"]
    b = new["bow"]
    return [
        "Full draw (draw 8), the same pose in both: the bow is swapped onto the same grip, axis and string plane, and the "
        f"shot's motion is unchanged ({new['draw_length_m']} m draw to the jaw).",
        f"Now: the CGTrader \"Recurve Bow\" by formidabelt, scaled to {b['bow_tip_to_tip_m']:.2f} m tip to tip, its grip "
        f"leather made round, {b['grip_leather_m']['width_x'] * 1000:.0f} mm; strung by us from its own string nocks over "
        f"the recurves (brace {b['brace_m']:.2f} m); its arrow sized to the draw ({b['arrow_length_m']:.2f} m) and three "
        "more in the quiver.",
        f"Bow fist (grip_enclosure gate): before, the palm {abs(g_o['palm_gap_mm']):.1f} mm and the fingers up to "
        f"{max(g_o['finger_overlap_mm'].values()):.1f} mm inside the 52 mm grip; now the palm {g_n['palm_gap_mm']:.1f} mm "
        f"off, the fingers at most {max(g_n['finger_overlap_mm'].values()):.1f} mm in, wrapped {g_n['coverage_deg']:.0f} deg"
        + ("." if g_n["pass"] else f"; gate: {', '.join(g_n['failed'])} (the ring finger "
                                   f"{g_n['finger_pad_gap_mm']['ring']:.1f} mm off, 3 mm allowed)."),
        f"Arrow on the bow hand: before, the review arrow ran through the grip ({o['arrow_bow']} triangle pairs with the "
        f"bow); now it lies on the fist ({rest['hand']:.1f} mm) beside the riser ({rest['bow']:.1f} mm), crossing nothing.",
        f"Crossings over the whole shot, worst phase, before / now: bow/body {o['bow_body']} / {n['bow_body']}, arrow/body "
        f"{o['arrow_body']} / {n['arrow_body']}, arrow/bow {o['arrow_bow']} / {n['arrow_bow']}, string/body "
        f"{o['string_body']} / {n['string_body']} (the fists left out). The string still passes the bow arm's shoulder "
        "at full draw and its padded sleeve after the loose, as before: that comes from the pose, not the bow.",
    ]


def main():
    old, new = load("procedural"), load("model")
    cols = {"procedural": old, "model": new}
    rows = []
    for key, scale, background, label in ROWS:
        cells = []
        for gear, _title in COLUMNS:
            v = cols[gear]["views"][key]
            pivot = v["pivot_px"] if key in ("3q", "g1", "g3") else None
            cells.append(hs.cell(v["paths"][0], scale, background, pivot))
        rows.append((label, cells))
    measure = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    col_w = [max(max(r[1][c].width for r in rows), *(measure.textlength(t, font=hs.F_HEAD) + PAD for t in COLUMNS[c][1]))
             for c in range(2)]
    col_w = [int(w) for w in col_w]
    lines = notes(old, new)
    title = "Sentinel shot, level: Sol's bow and the author's recurve bow at full draw (draw 8)"
    width = GUTTER + sum(col_w) + PAD * 3
    text_w = max(measure.textlength(t, font=hs.F_BODY) for t in lines) + 2 * PAD
    width = int(max(width, text_w))
    head = 44 + 20 * len(lines) + 58
    height = head + sum(max(c.height for c in cells) + PAD for _l, cells in rows) + PAD
    img = Image.new("RGBA", (width, height), hs.BG + (255,))
    d = ImageDraw.Draw(img)
    d.text((PAD, 8), title, font=hs.F_TITLE, fill=hs.TEXT)
    y = 44
    for t in lines:
        d.text((PAD, y), t, font=hs.F_BODY, fill=hs.MUTED)
        y += 20
    x = GUTTER
    for c, (_gear, heading) in enumerate(COLUMNS):
        for k, part in enumerate(heading):
            d.text((x, y + 6 + 24 * k), part, font=hs.F_HEAD, fill=hs.ACCENT)
        x += col_w[c] + PAD
    y += 58
    for label, cells in rows:
        for k, part in enumerate(label):
            d.text((PAD, y + 4 + 17 * k), part, font=hs.F_SMALL, fill=hs.MUTED)
        x = GUTTER
        for c, cell in enumerate(cells):
            img.alpha_composite(cell, (x, y))
            x += col_w[c] + PAD
        y += max(c.height for c in cells) + PAD
    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(OUT, optimize=True)
    print("wrote", OUT, img.size)


if __name__ == "__main__":
    main()
