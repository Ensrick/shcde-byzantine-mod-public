"""Extract the exact downloaded Sketchfab Collada source into ignored scratch."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
OUT = HERE / '_work' / 'model'
ARCHIVE = Path.home() / 'Downloads' / 'armored-horse.zip'
EXPECTED = '26529b159799afce45a283bf9c8f78eeff1d7a058b4a4ce6dceab46b0594b899'

raw = ARCHIVE.read_bytes()
actual = sha256(raw).hexdigest()
if actual != EXPECTED:
    raise ValueError(f'Unexpected armored-horse.zip SHA-256: {actual}')
with ZipFile(BytesIO(raw)) as outer:
    with ZipFile(BytesIO(outer.read('source/model.zip'))) as inner:
        count = 0
        for name in inner.namelist():
            path = PurePosixPath(name)
            if not path.parts or path.parts[0] != 'model' or '..' in path.parts:
                raise ValueError(f'Unexpected path in source archive: {name}')
            if name.endswith('/'):
                continue
            dest = HERE / '_work' / Path(*path.parts)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(inner.read(name))
            count += 1
print(f'Extracted {count} files under {OUT}')
