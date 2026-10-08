"""Read-only size comparison from installed native/Byzantine sprite assets.

No game process, screenshot, rerender, AI art or installed-file mutation. Use a
Python interpreter compatible with UNITYPY_DEPS (the local vendored tree is 3.12).
Scale from pixels-per-unit, retain the sprite pivot, never fit units to a cell.
The source atlas colours are shown before the game's team-colour shader.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


@dataclass
class Layer:
    image: Image.Image
    pivot: tuple[float, float]
    ppu: float
    source: str


@dataclass
class Unit:
    name: str
    layers: list[Layer]
    scale: float = 1.0


def sha(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


class InstalledArt:
    def __init__(self, game: Path):
        self.game = game
        self.before: dict[Path, str] = {}
        self.frames: dict[Path, dict[int, dict]] = {}

    def track(self, path: Path):
        if path not in self.before:
            self.before[path] = sha(path)

    @staticmethod
    @lru_cache(maxsize=2)
    def page(path: Path) -> Image.Image:
        with Image.open(path) as image:
            return image.convert('RGBA')

    def layer(self, owner: str, unit: str, body: str, slot: int,
              coat: str | None = None) -> Layer:
        base = self.game / 'BepInEx/plugins' / owner / 'units' / unit
        if coat and (base / 'coats' / coat / body / 'manifest.json').is_file():
            base = base / 'coats' / coat
        directory = base / body
        manifest_path, table_path = directory / 'manifest.json', directory / 'frames.tsv'
        self.track(manifest_path)
        self.track(table_path)
        manifest = json.loads(manifest_path.read_bytes())
        if table_path not in self.frames:
            with table_path.open(encoding='utf-8', newline='') as stream:
                self.frames[table_path] = {
                    int(row['slot']): row for row in csv.DictReader(stream, delimiter='\t')
                    if int(row['alt']) == 0
                }
        row = self.frames[table_path][slot]
        page_info = manifest['pages'][int(row['page'])]
        page_path = directory / page_info['name']
        self.track(page_path)
        assert self.before[page_path].lower() == page_info['sha256'].lower(), page_path
        page = self.page(page_path)
        x, y, w, h = (int(row[key]) for key in ('x', 'y', 'w', 'h'))
        top = page.height - y - h
        assert min(x, top) >= 0 and x + w <= page.width and top + h <= page.height
        image = page.crop((x, top, x + w, top + h))
        assert image.getbbox() is not None, (directory, slot)
        return Layer(image, (float(row['pivot_x']), float(row['pivot_y'])),
                     float(row['ppu']), page_path.relative_to(self.game).as_posix() + ':' + str(slot))

    def check_unchanged(self):
        for path, before in self.before.items():
            assert sha(path) == before, 'Source changed during comparison: ' + str(path)


def native_layers(asset: Path, names: set[str], out: Path) -> dict[str, Layer]:
    import UnityPy
    environment = UnityPy.load(str(asset))
    result = {}
    for obj in environment.objects:
        if obj.type.name != 'Sprite' or obj.peek_name() not in names:
            continue
        sprite = obj.read()
        image = sprite.image.convert('RGBA')
        # Sprite exports can be trimmed. Restore their untrimmed rect before
        # applying the actual normalized game pivot; do not silently move feet.
        w, h = round(sprite.m_Rect.width), round(sprite.m_Rect.height)
        if image.size != (w, h):
            offset = sprite.m_RD.textureRectOffset
            restored = Image.new('RGBA', (w, h))
            restored.alpha_composite(image, (round(offset.x), h - round(offset.y) - image.height))
            image = restored
        assert image.size == (w, h) and sprite.m_PixelsToUnits > 0
        image.save(out / (sprite.m_Name + '.png'))
        result[sprite.m_Name] = Layer(image, (sprite.m_Pivot.x, sprite.m_Pivot.y),
                                     sprite.m_PixelsToUnits, 'resources.assets:' + sprite.m_Name)
    assert names == set(result), 'Native sprites missing: ' + repr(names - set(result))
    return result


def pose(unit: Unit, density: float) -> tuple[Image.Image, tuple[int, int]]:
    parts = []
    for layer in unit.layers:
        factor = density * unit.scale / layer.ppu
        assert factor > 0
        size = (max(1, round(layer.image.width * factor)), max(1, round(layer.image.height * factor)))
        image = layer.image.resize(size, Image.Resampling.LANCZOS)
        x = round(-layer.image.width * layer.pivot[0] * factor)
        y = round(-layer.image.height * (1 - layer.pivot[1]) * factor)
        parts.append((image, x, y))
    left = min(x for _, x, _ in parts)
    top = min(y for _, _, y in parts)
    right = max(x + image.width for image, x, _ in parts)
    bottom = max(y + image.height for image, _, y in parts)
    canvas = Image.new('RGBA', (right - left, bottom - top))
    for image, x, y in parts:
        canvas.alpha_composite(image, (x - left, y - top))
    return canvas, (-left, -top)


def font(size: int):
    path = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts/segoeui.ttf'
    return ImageFont.truetype(str(path), size) if path.exists() else ImageFont.load_default(size=size)


def sheet(rows: list[tuple[str, list[Unit]]], path: Path, title: str, density: int):
    poses = [[pose(unit, density) for unit in units] for _, units in rows]
    columns = max(len(units) for _, units in rows)
    # Feet need not lie at the image centre (standards/lances extend sideways).
    # Reserve both pivot-relative extents rather than cropping or shrinking art.
    extent = max(max(pivot[0], image.width - pivot[0]) for row in poses for image, pivot in row)
    cell = max(172, extent * 2 + 30)
    width = 36 + columns * cell
    row_heights = []
    for row in poses:
        above = max(pivot[1] for _, pivot in row)
        below = max(image.height - pivot[1] for image, pivot in row)
        row_heights.append((above, below, 48 + above + below + 80))
    canvas = Image.new('RGB', (width, 105 + sum(height for _, _, height in row_heights)), '#2f3430')
    draw = ImageDraw.Draw(canvas)
    draw.text((22, 15), title, font=font(25), fill='#f5eee0')
    draw.text((22, 53), f'Same world scale: {density} pixels/world unit. Sprite pivots aligned; figures never resized to fit.',
              font=font(17), fill='#d0d2ca')
    draw.text((22, 77), 'Installed sprite pixels, first walk pose; neutral atlas colours before team tint. Not a live screenshot.',
              font=font(15), fill='#b8bcb3')
    top = 105
    for (heading, units), items, (above, below, height) in zip(rows, poses, row_heights):
        draw.text((22, top + 9), heading, font=font(20), fill='#efd5a0')
        baseline = top + 48 + above
        draw.line((18, baseline, width - 18, baseline), fill='#7e8978', width=1)
        for index, (unit, (image, pivot)) in enumerate(zip(units, items)):
            centre = 18 + cell * index + cell // 2
            dest = (centre - pivot[0], baseline - pivot[1])
            assert 0 <= dest[0] and dest[0] + image.width <= width
            assert dest[1] >= top + 48 and dest[1] + image.height < top + height - 40
            canvas.paste(image, dest, image)
            label_y = baseline + below + 14
            draw.multiline_text((centre, label_y), unit.name, font=font(16), fill='#f4f0e7',
                                anchor='ma', align='center', spacing=2)
        top += height
    canvas.save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game', required=True, type=Path)
    parser.add_argument('--unitypy-deps', type=Path, default=os.environ.get('UNITYPY_DEPS'))
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    if args.unitypy_deps:
        sys.path.insert(0, str(args.unitypy_deps))
    args.out.mkdir(parents=True, exist_ok=True)
    native_out = args.out / 'native'
    native_out.mkdir(exist_ok=True)
    native_specs = [
        ('Archer', 'body_archer', 3), ('Spearman', 'body_spearman', 3),
        ('Crossbowman', 'body_crossbowman', 3), ('Maceman', 'body_maceman', 3),
        ('Pikeman', 'body_pikeman', 3), ('Swordsman', 'body_swordsman', 3),
        ('Knight\nmace', 'body_knight', 3), ('Knight\nlance', 'body_knight', 723),
        ('Slave', 'body_arab_slave', 3), ('Slinger', 'body_arab_slinger', 3),
        ('Arabian Archer', 'body_arab_shortbow', 3), ('Assassin', 'body_arab_assasin', 3),
        ('Horse Archer', 'body_horse_archer', 3), ('Arabian Swordsman', 'body_arab_swordsman', 3),
        ('Fire Thrower', 'body_arab_grenadier', 3),
        ('Camel Lancer', 'body_camel_lancer', 3), ('Healer', 'body_bedouin_healer', 3),
        ('Eunuch', 'body_eunuch', 3), ('Ambusher', 'body_ambusher', 3),
        ('Skirmisher', 'body_skirmisher', 3), ('Heavy Camel', 'body_heavy_camel', 3),
        ('Sapper', 'body_sapper', 3), ('Demolisher', 'body_demolisher', 3),
        ('Engineer', 'body_siege_engineer', 3), ('Tunneller', 'body_tunnelor', 3),
        ('Ladderman', 'body_ladder_bearer', 3), ('Fighting Monk', 'body_fighting_monk', 3),
        ('Temple Guard', 'body_temple_guard', 3), ('Peasant', 'body_peasant', 3),
        ('Crusader Lord', 'body_lord', 3), ('Arabian Lord', 'body_saladin', 3),
        ('Bedouin Lord', 'body_bedouin_lord', 3),
    ]
    names = {f'{body}-{slot}' for _, body, slot in native_specs} | {'body_horse_archer_top-3'}
    native_asset = args.game / 'Stronghold Crusader Definitive Edition_Data/resources.assets'
    native_sha = sha(native_asset)
    native = native_layers(native_asset, names, native_out)
    stock = {name: Unit(name, [native[f'{body}-{slot}']]) for name, body, slot in native_specs}
    stock['Horse Archer'].layers.append(native['body_horse_archer_top-3'])
    art = InstalledArt(args.game)
    icon_receipt_path = Path(__file__).resolve().parents[1] / 'runtime/icon-bearer/installed.json'
    icon_receipt = json.loads(icon_receipt_path.read_bytes())
    controller = args.game / icon_receipt['target'] / 'ByzantineIconBearerController.dll'
    controller_hash = next(item['sha256'] for item in icon_receipt['files']
                           if item['name'] == controller.name)
    assert sha(controller).upper() == controller_hash.upper(), 'Icon Bearer receipt does not match installed DLL'
    icon_scale = float(icon_receipt['presentation']['worldScale'])
    art.track(controller)
    owner = 'ByzantineUnits'
    preview = 'ByzantinePreview'
    def b(name, unit, body, slot=3, scale=1.0, plugin=owner, coat=None):
        return Unit(name, [art.layer(plugin, unit, body, slot, coat)], scale)
    hoplite = b('Hoplite', 'Hoplite', 'body_pikeman', plugin=preview)
    sentinel = b('Sentinel', 'Sentinel', 'body_archer')
    vanguard = b('Vanguard', 'Vanguard', 'body_skirmisher')
    icon = b(f'Icon Bearer\ncurrent {icon_scale:.0%}', 'IconBearer', 'body_bedouin_healer', scale=icon_scale)
    original = Unit('Icon Bearer\noriginal 100%', icon.layers, 1.0)
    sword = b('Varangian\nsword + shield', 'Varangian/sword_shield', 'body_swordsman')
    axe = b('Varangian\naxe + shield', 'Varangian/one_hand_axe', 'body_swordsman')
    dane = b('Varangian\nDanish axe', 'Varangian/danish_axe', 'body_swordsman')
    fire = b('Fire Siphoner', 'FireSiphoner', 'body_arab_grenadier', scale=.9)
    lord = b('Byzantine Lord', 'Lord', 'body_lord', plugin=preview)
    border = b('Border Rider', 'BorderRider', 'body_horse_archer', plugin=preview, coat='Bay')
    border.layers.append(art.layer(preview, 'BorderRider', 'body_horse_archer_top', 3, 'Bay'))
    cat_mace = b('Cataphract\nmace', 'Cataphract', 'body_knight', coat='Bay')
    cat_lance = b('Cataphract\nlance', 'Cataphract', 'body_knight', slot=723, coat='Bay')
    rows = [
        ('Foot troops and the two Icon Bearer sizes', [stock['Swordsman'], stock['Pikeman'], stock['Crossbowman'],
            hoplite, sentinel, vanguard, icon, original]),
        ('Varangian loadouts, Fire Siphoner and Lords', [stock['Swordsman'], stock['Arabian Swordsman'],
            sword, axe, dane, fire, stock['Crusader Lord'], lord]),
        ('Mounted troops - native references beside our cavalry', [stock['Knight\nmace'], stock['Horse Archer'],
            stock['Camel Lancer'], stock['Heavy Camel'], border, cat_mace, cat_lance]),
    ]
    vanilla_rows = [
        ('Crusader troops', [stock[n] for n in ('Archer', 'Spearman', 'Crossbowman', 'Maceman', 'Pikeman',
            'Swordsman', 'Knight\nmace', 'Knight\nlance')]),
        ('Arabian troops', [stock[n] for n in ('Slave', 'Slinger', 'Arabian Archer', 'Assassin', 'Horse Archer',
            'Arabian Swordsman', 'Fire Thrower')]),
        ('Bedouin troops', [stock[n] for n in ('Camel Lancer', 'Healer', 'Eunuch', 'Ambusher', 'Skirmisher',
            'Heavy Camel', 'Sapper', 'Demolisher')]),
        ('Specialist/support troops and Lord references', [stock[n] for n in ('Engineer', 'Tunneller', 'Ladderman',
            'Fighting Monk', 'Temple Guard', 'Peasant', 'Arabian Lord', 'Bedouin Lord')]),
    ]
    sheet(rows, args.out / 'byzantine-vs-vanilla.png', 'Current Byzantine roster vs vanilla - actual sprite sizes', 128)
    sheet(vanilla_rows, args.out / 'vanilla-roster.png', 'Vanilla troop size reference - all three recruitment rosters', 128)
    # A focused side-by-side uses exactly the same Icon Bearer source frame.
    sheet([('Original and current size against vanilla/Byzantine infantry',
            [stock['Swordsman'], sword, icon, original, stock['Pikeman']])],
          args.out / 'icon-bearer-size.png', f'Icon Bearer {icon_scale:.0%} vs original 100% - same source pose', 192)
    art.check_unchanged()
    assert sha(native_asset) == native_sha
    units = {id(unit): unit for _, row in rows + vanilla_rows for unit in row}
    inventory = [{'name': unit.name.replace('\n', ' '), 'scale': unit.scale,
                  'layers': [{'source': layer.source, 'ppu': layer.ppu, 'pivot': layer.pivot,
                              'pixels': layer.image.size} for layer in unit.layers]} for unit in units.values()]
    evidence = {'schema': 'installed-unit-size-comparison/1', 'nativeAssetSha256': native_sha,
                'iconBearerController': {'version': icon_receipt['version'], 'sourceCommit': icon_receipt['sourceCommit'],
                                        'dllSha256': controller_hash, 'worldScale': icon_scale},
                'units': inventory, 'unchangedInstalledInputs': len(art.before) + 1,
                'sourceColourMode': 'Neutral source atlas; no team shader applied',
                'pose': 'First normal walk phase, facing 3; lance Knight/Cataphract use second family offset 720',
                'display': '128 pixels/world unit for overview, 192 for Icon focus. No per-cell size fitting.',
                'excluded': 'Siege engines, wildlife, worker professions and alternate native Lord skins; not troop-size references.'}
    (args.out / 'comparison.json').write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    print(f'Comparison ready: {len(stock)} native entries, 8 Byzantine troop types / all Varangian loadouts, Byzantine Lord, {icon_scale:.0%}/100% Icon Bearer.')
    print(f'Verified {len(art.before)+1} installed inputs unchanged. No game or desktop input.')


if __name__ == '__main__':
    main()
