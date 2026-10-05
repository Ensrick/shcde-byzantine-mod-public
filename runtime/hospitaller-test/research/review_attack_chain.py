"""Review the approved atlas motion at original speed with no inter-attack idle holds."""
import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ATTACKS = ["overhead", "diagonal_right", "diagonal_left", "thrust_left", "thrust_right"]
FACINGS = [3, 4, 6, 1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("export", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    atlas = json.loads((args.export / "pack/atlas.json").read_text())
    clips = {c["key"]: c for c in atlas["clips"]}
    images = []
    records = []
    bbox = [384, 384, 0, 0]
    for key in ATTACKS:
        for phase in range(clips[key]["count"]):
            bank = []
            for facing in FACINGS:
                image = Image.open(args.export / "finished" / key / f"p{phase:03d}-f{facing}.png").convert("RGBA")
                b = image.getbbox()
                bbox = [min(bbox[0], b[0]), min(bbox[1], b[1]), max(bbox[2], b[2]), max(bbox[3], b[3])]
                bank.append(image)
            images.append(bank)
            records.append((key, phase, round(clips[key]["seconds"] * 1000 / clips[key]["count"])))
    bbox = (bbox[0]-6, bbox[1]-6, bbox[2]+6, bbox[3]+6)
    width, height = bbox[2]-bbox[0], bbox[3]-bbox[1]
    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 14)
    frames, durations = [], []
    for bank, (key, phase, duration) in zip(images, records):
        frame = Image.new("RGB", (width*4, height+48), (50, 58, 51))
        draw = ImageDraw.Draw(frame)
        draw.text((8, 4), f"Original Timing / Continuous Chain: {key.replace('_',' ')}", font=font, fill="white")
        for i, image in enumerate(bank):
            draw.text((i*width+8, 23), f"Facing {FACINGS[i]}", font=font, fill=(196, 205, 199))
            crop = image.crop(bbox); frame.paste(crop, (i*width, 48), crop)
        frames.append(frame); durations.append(max(10, round(duration/10)*10))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(args.out, save_all=True, append_images=frames[1:], duration=durations, loop=0, disposal=2)
    sheet = Image.new("RGB", (frames[0].width, frames[0].height*len(ATTACKS)*3), (50,58,51))
    offset = 0
    for row, key in enumerate(ATTACKS):
        count = clips[key]["count"]
        for p, phase in enumerate([0, count//2, count-1]):
            sheet.paste(frames[offset+phase], (0, (row*3+p)*frames[0].height))
        offset += count
    sheet.save(args.out.with_suffix(".png"))
    args.out.with_suffix(".json").write_text(json.dumps({"state": "PROPOSED", "source": "Existing R1 atlas/finished frames, unchanged",
        "frames": len(frames), "facings": FACINGS, "durations": {k: clips[k]["seconds"] for k in ATTACKS},
        "interAttackIdleHoldSeconds": 0, "nativeDamageRetimed": False, "installed": False,
        "limitations": "Review of visual pacing only; clock/hit integration still requires implementation. Existing R1 black art, not full team-colour export."}, indent=2))
    print(f"PROPOSED continuous five-attack review: {len(frames)} frames, {sum(durations)/1000:.2f}s, four facings; not installed.")


if __name__ == "__main__":
    main()
