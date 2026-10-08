"""Compose evaluation sheets and collect public source metadata, not source binaries."""
import argparse
import hashlib
import json
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OPTIONS = [
    ("A", "Oakeshott Type XIV", "leeeck", "93250a47802d49b8893d3fca4e7edcb2", "medieval-sword-oakeshott-type-xiv"),
    ("B", "Sword One Handed 01", "vegu (CC BY-NC)", "382d19ef125d4df8b158a0cfe59ab068", "soldiers-sword-one-handed-sword"),
    ("C", "Arming Sword", "FlukierJupiter", "9cb2f6bc2f544997bf15d30f55a6b289", "arming-sword"),
    ("D", "Arming Sword 241012", "leeeck", "662316616b8045ba8157146acfc217cb", "arming-sword-241012"),
]


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--renders", type=Path, required=True)
    p.add_argument("--downloads", type=Path, required=True)
    p.add_argument("--receipt", type=Path, required=True)
    p.add_argument("--font", type=Path, required=True)
    p.add_argument("--filename", default="Crusader_One_Handed_Sword_Options_R1.png")
    args = p.parse_args()
    titlefont = ImageFont.truetype(str(args.font), 30)
    heading = ImageFont.truetype(str(args.font), 22)
    small = ImageFont.truetype(str(args.font), 17)
    sheet = Image.new("RGB", (1648, 1180), "#eef0f2")
    draw = ImageDraw.Draw(sheet)
    draw.text((24, 15), "Downloaded One-Handed Sword Options", font=titlefont, fill="#20252b")
    draw.text((24, 55), "Length-normalized comparison, not final in-hand scale. Original geometry; supplied textures.", font=small, fill="#404851")
    receipt = {"status": "AUTHOR_SELECTION_PENDING", "scope": "Private local sword evaluation; no unit swap/export/install.",
               "sources": [], "outputs": []}
    inventory = json.loads((args.root / "inventory.json").read_text())
    imported = json.loads((args.root / "import_inventory.json").read_text())
    receipt['render'] = json.loads((args.renders / "render_receipt.json").read_text())
    for i, (letter, title, creator, uid, slug) in enumerate(OPTIONS):
        x = 18 + 408 * i
        draw.text((x + 10, 91), f"{letter}. {title}", font=heading, fill="#20252b")
        for kind, y in [("full", 124), ("hilt", 833)]:
            file = args.renders / f"{letter}_{kind}.png"
            image = Image.open(file).convert("RGBA")
            assert image.getchannel("A").getbbox(), file
            bg = Image.new("RGB", image.size, "#b9c0c8")
            bg.paste(image, (0, 0), image)
            sheet.paste(bg, (x, y))
            receipt['outputs'].append({"file": file.name, "sha256": digest(file), "size": list(image.size)})
        draw.text((x + 10, 809), "Grip & guard detail", font=small, fill="#404851")
        draw.text((x + 10, 1140), creator, font=small, fill="#20252b")
        if letter == "A":
            draw.text((x + 10, 1160), "Grip color provisional (missing shader)", font=small, fill="#404851")
        source = {"id": letter, "archive": inventory[i]['archive'], "archive_sha256": inventory[i]['sha256'],
                  "imported_vertex_count": sum(o['verts'] for o in imported[i]['objects']),
                  "creator": creator, "status": "unverified_blocked_from_unit_use"}
        if uid:
            with urllib.request.urlopen(f"https://api.sketchfab.com/v3/models/{uid}") as response:
                data = json.load(response)
            if letter != "B":
                assert source['imported_vertex_count'] == data['vertexCount'], (letter, data['vertexCount'])
            source.update({"status": "source_uid_matches_download_zone_archive_uid",
                           "title": data['name'], "url": f"https://sketchfab.com/3d-models/{slug}-{uid}",
                           "creator": data['user']['displayName'], "license": data['license'],
                           "published_vertex_count": data['vertexCount'], "published_face_count": data['faceCount'],
                           "metadata_source": f"https://api.sketchfab.com/v3/models/{uid}"})
        receipt['sources'].append(source)
    output = args.downloads / args.filename
    assert not output.exists(), output
    sheet.save(output)
    receipt['comparison'] = {"file": output.name, "sha256": digest(output), "size": list(sheet.size)}
    args.receipt.write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt['comparison'], indent=2))


if __name__ == "__main__":
    main()
