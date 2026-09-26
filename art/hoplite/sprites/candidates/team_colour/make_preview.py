"""Compare the isolated team-colour candidate with the approved shield-only sprite."""

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
BASE = HERE / "out" / "baseline" / "frames" / "lighting" / "hoplite-b"
TRIAL = HERE / "out" / "frames" / "lighting" / "hoplite-b"
MUTED = HERE / "out" / "muted" / "frames" / "lighting" / "hoplite-b"
FACINGS = (1, 3, 5, 7)
CROP = (150, 75, 240, 270)  # one fixed native-pixel window; 90 x 195
CELL = (125, 220)
BG = (102, 95, 84)
RED = np.array((220, 57, 46), dtype=np.float64) / 255.0
BLUE = np.array((70, 123, 220), dtype=np.float64) / 255.0


def tinted(folder, facing, team):
    key = f"idle_p01_f{facing}"
    src = np.asarray(Image.open(folder / f"{key}.png").convert("RGBA"), dtype=np.float64)
    mask = np.asarray(Image.open(folder / f"{key}_m.png").convert("RGBA"), dtype=np.float64)
    amt = mask[:, :, 0:1] / 255.0
    src[:, :, :3] = np.rint(src[:, :, :3] * (1.0 - amt + amt * team))
    im = Image.fromarray(src.astype(np.uint8), "RGBA")
    tile = Image.new("RGBA", im.size, BG + (255,))
    tile.alpha_composite(im)
    return tile.crop(CROP).convert("RGB"), mask


def make():
    font = ImageFont.load_default()
    columns = ("Existing red", "Candidate red", "Candidate blue", "Candidate mask R")
    w, h = CELL
    sheet = Image.new("RGB", (w * 4, 28 + h * len(FACINGS)), (39, 38, 35))
    draw = ImageDraw.Draw(sheet)
    for col, title in enumerate(columns):
        draw.text((col * w + 5, 8), title, fill=(235, 231, 220), font=font)
    checks = []
    for facing in range(8):
        key = f"idle_p01_f{facing}"
        old_image = np.asarray(Image.open(BASE / f"{key}.png").convert("RGBA"))
        image = np.asarray(Image.open(TRIAL / f"{key}.png").convert("RGBA"))
        mask = np.asarray(Image.open(TRIAL / f"{key}_m.png").convert("RGBA"))
        muted_image = np.asarray(Image.open(MUTED / f"{key}.png").convert("RGBA"))
        muted_mask = np.asarray(Image.open(MUTED / f"{key}_m.png").convert("RGBA"))
        raw_body = np.asarray(Image.open(HERE / "out" / "raw" / "lighting" / "hoplite-b" /
                                         f"{key}.png").convert("RGBA"))
        assert np.array_equal(old_image[:, :, 3], image[:, :, 3]), f"{key}: alpha/silhouette changed"
        assert np.array_equal(image[:, :, 3], muted_image[:, :, 3]), f"{key}: muted shield silhouette changed"
        assert np.array_equal(mask[:, :, 3], image[:, :, 3]), f"{key}: mask alpha differs"
        assert np.array_equal(mask, muted_mask), f"{key}: muted shield changed the team mask"
        assert not np.any(mask[:, :, 2]), f"{key}: game mask B is nonzero"
        assert not np.any(mask[:, :, 0][raw_body[:, :, 3] == 0]), f"{key}: team tint on shadow-only pixels"
        assert np.any(mask[:, :, 0]), f"{key}: no team-colour coverage"
    for row, facing in enumerate(FACINGS):
        baseline, mask0 = tinted(BASE, facing, RED)
        trial_red, mask1 = tinted(TRIAL, facing, RED)
        trial_blue, _ = tinted(TRIAL, facing, BLUE)
        mask = Image.fromarray(np.uint8(mask1[:, :, 0]), "L").convert("RGB").crop(CROP)
        for col, im in enumerate((baseline, trial_red, trial_blue, mask)):
            x, y = col * w + (w - im.width) // 2, 28 + row * h + 15
            sheet.paste(im, (x, y))
            if col == 0:
                draw.text((col * w + 5, 28 + row * h + 2), f"Facing {facing}", fill=(235, 231, 220), font=font)
        old_px = int((mask0[:, :, 0] > 16).sum())
        new_px = int((mask1[:, :, 0] > 16).sum())
        assert new_px > old_px, (facing, old_px, new_px)
        checks.append({"facing": facing, "existing_team_pixels": old_px, "candidate_team_pixels": new_px})
    sheet.save(HERE / "review_native.png")
    sheet.resize((sheet.width * 3, sheet.height * 3), Image.Resampling.NEAREST).save(HERE / "review_3x.png")

    shield = Image.new("RGB", sheet.size, (39, 38, 35))
    sd = ImageDraw.Draw(shield)
    titles = ("Existing .70", "Cloth .67 / shield .61", "Cloth .67 / shield .50", "Muted blue team")
    for col, title in enumerate(titles):
        sd.text((col * w + 5, 8), title, fill=(235, 231, 220), font=font)
    for row, facing in enumerate(FACINGS):
        images = (tinted(BASE, facing, RED)[0], tinted(TRIAL, facing, RED)[0],
                  tinted(MUTED, facing, RED)[0], tinted(MUTED, facing, BLUE)[0])
        for col, im in enumerate(images):
            x, y = col * w + (w - im.width) // 2, 28 + row * h + 15
            shield.paste(im, (x, y))
            if col == 0:
                sd.text((col * w + 5, 28 + row * h + 2), f"Facing {facing}", fill=(235, 231, 220), font=font)
    shield.save(HERE / "review_shield_native.png")
    shield.resize((shield.width * 3, shield.height * 3), Image.Resampling.NEAREST).save(HERE / "review_shield_3x.png")
    (HERE / "mask_coverage.json").write_text(json.dumps({"checks": "8 facings: unchanged silhouette, mask alpha, no tint on shadow, mask B=0, team coverage", "sample_pixels": checks}, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(checks))


if __name__ == "__main__":
    make()
