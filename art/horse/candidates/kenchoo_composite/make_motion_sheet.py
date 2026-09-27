"""Sample the finished walk/canter videos to inspect motion between hero frames."""

from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
WORK = HERE / "_work"
SAMPLES = tuple(range(0, 32, 4))
SIZE = 170
ROWS = ("walk", "canter")
width = 40 + SIZE * len(SAMPLES)
height = 50 + len(ROWS) * (SIZE + 28)
sheet = Image.new("RGB", (width, height), (33, 34, 37))
draw = ImageDraw.Draw(sheet)
font = ImageFont.load_default()
draw.text((18, 10), "Kenchoo + Naminoff armor | registered CC0 gaits | 32-frame loops, sample every 4", fill="white", font=font)

for row, label in enumerate(ROWS):
    video = WORK / f"kenchoo_geared_cc0_{label}_facing0.mp4"
    reader = imageio_ffmpeg.read_frames(str(video), pix_fmt="rgb24")
    metadata = next(reader)
    source_size = tuple(metadata["size"])
    y = 36 + row * (SIZE + 28)
    draw.text((20, y), label.upper(), fill="white", font=font)
    seen = set()
    for frame, raw in enumerate(reader):
        if frame not in SAMPLES:
            continue
        image = Image.frombytes("RGB", source_size, raw)
        if (label, frame) in (("walk", 12), ("canter", 4), ("canter", 20)):
            image.save(WORK / f"qa_{label}_{frame:02d}.png")
        image = image.resize((SIZE, SIZE), Image.Resampling.LANCZOS)
        x = 20 + SAMPLES.index(frame) * SIZE
        sheet.paste(image, (x, y + 16))
        draw.text((x + 4, y + 18), str(frame), fill="white", font=font)
        seen.add(frame)
    if seen != set(SAMPLES):
        raise RuntimeError(f"Missing {label} review frames: {sorted(set(SAMPLES) - seen)}")

output = WORK / "kenchoo_geared_cc0_motion_sheet.png"
sheet.save(output)
print(output)
