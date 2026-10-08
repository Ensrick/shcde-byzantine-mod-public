"""Extract local evaluation archives without overwriting sources or escaping the output root."""
import argparse
import hashlib
import io
import json
import zipfile
from pathlib import Path

FILES = [
    ("A", "medieval-sword-oakeshott-type-xiv.zip"),
    ("B", "sword-one-handed-01.zip"),
    ("C", "arming-sword.zip"),
    ("D", "arming-sword-241012.zip"),
]


def unpack(archive, root, depth=0):
    assert depth < 4
    root.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(archive) as z:
        for entry in z.infolist():
            dest = (root / entry.filename).resolve()
            if not dest.is_relative_to(root.resolve()):
                raise ValueError(f"Unsafe archive member: {entry.filename}")
            if entry.is_dir():
                dest.mkdir(parents=True, exist_ok=True)
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            data = z.read(entry)
            dest.write_bytes(data)
            if dest.suffix.lower() == ".zip":
                unpack(io.BytesIO(data), dest.with_suffix(""), depth + 1)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--downloads", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    inventory = []
    for letter, name in FILES:
        source = args.downloads / name
        unpack(source, args.out / letter)
        files = [str(f.relative_to(args.out / letter)).replace("\\", "/")
                 for f in sorted((args.out / letter).rglob("*")) if f.is_file()]
        inventory.append({"id": letter, "archive": name,
                          "sha256": hashlib.sha256(source.read_bytes()).hexdigest(), "files": files})
    (args.out / "inventory.json").write_text(json.dumps(inventory, indent=2) + "\n")
    print(json.dumps(inventory, indent=2))


if __name__ == "__main__":
    main()
