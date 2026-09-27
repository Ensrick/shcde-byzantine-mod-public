"""Extract only the named Kenchoo GLB and texture files into ignored scratch."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
OUT = HERE / "_work" / "source"
ARCHIVE = Path.home() / "Downloads" / "horse.zip"
ALLOWED = {"source/horse.glb", "textures/Image_1_1.png", "textures/horse_2.png"}

raw = ARCHIVE.read_bytes()
with ZipFile(ARCHIVE) as z:
    if set(z.namelist()) != ALLOWED:
        raise ValueError(f"Unexpected archive contents: {z.namelist()}")
    for name in sorted(ALLOWED):
        dest = OUT / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(z.read(name))
print(f"Archive SHA256: {sha256(raw).hexdigest()}")
print(f"Extracted {len(ALLOWED)} files to {OUT}")
