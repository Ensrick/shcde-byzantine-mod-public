"""Fit the installed Arabian tent cloth to the native eight-bay geometry."""
import argparse
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

from PIL import Image, ImageDraw


def build(game, output):
    import UnityPy

    xaml = game / 'BepInEx/plugins/000shcdese/Override/Assets/GUI/Sprites/UI-MasterAtlas.xaml'
    assets = game / 'Stronghold Crusader Definitive Edition_Data/globalgamemanagers.assets'
    rects = {node.get('{http://schemas.microsoft.com/winfx/2006/xaml}Key'):
             tuple(map(int, node.get('SourceRect').split(',')))
             for node in ET.parse(xaml).getroot() if node.get('SourceRect')}
    def frame(key):
        x, y, width, height = rects[key]
        assert (width, height) == (1600, 390)
        return atlas.crop((x, y, x + width, y + height))
    loaded = UnityPy.load(str(assets))
    atlas = next(obj.read().image.convert('RGBA') for obj in loaded.objects
                 if obj.type.name == 'Texture2D' and obj.peek_name() == 'UI-MasterAtlas')
    original = frame('UI-HUD 009')
    template = frame('UI-HUD 010')
    result = original.copy()
    # Native cloth bay dividers at 2x game pixels. Retain the right-hand
    # ledger, border and all floor pixels past the final divider at x1114.
    src = (12, 162, 320, 480, 638, 796, 954, 1114)
    dst = (12, 146, 284, 424, 562, 702, 838, 976, 1114)
    for i, bay in enumerate((0, 1, 2, 3, 4, 5, 5, 6)):
        cloth = original.crop((src[bay], 0, src[bay + 1], original.height))
        result.paste(cloth.resize((dst[i + 1] - dst[i], original.height), Image.Resampling.LANCZOS), (dst[i], 0))
    floor = Image.new('L', result.size)
    gradient = ImageDraw.Draw(floor)
    for y in range(305, 336):
        gradient.line((0, y, 1113, y), fill=round(255 * (y - 305) / 30))
    gradient.rectangle((0, 336, 1113, 389), fill=255)
    result.paste(original, (0, 0), floor)
    # Restore the Bedouin pole shafts over the bay junctions. Stop before
    # the green floor pixels on the reference pole crop.
    for center in dst[1:-1]:
        pole = template.crop((center - 12, 0, center + 12, 306))
        result.alpha_composite(pole, (center - 12, 0))
    assert result.crop((1114, 0, 1600, 390)).tobytes() == original.crop((1114, 0, 1600, 390)).tobytes()
    with output.open('xb') as stream:
        result.save(stream, format='PNG')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--game', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--unitypy', type=Path, help='Existing local UnityPy package directory')
    args = parser.parse_args()
    if args.unitypy:
        sys.path.insert(0, str(args.unitypy))
    build(args.game, args.out)
