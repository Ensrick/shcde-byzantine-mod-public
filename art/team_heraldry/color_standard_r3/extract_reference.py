"""Read current installed native Archer/Spearman sprites and matching masks.

Writes only the scoped review directory. Never changes resources.assets or
the existing other-project extraction. Uses its already installed UnityPy.
"""
import copy
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT.parent / 'ranger-sprite-prototype/.deps'))
import UnityPy
import numpy as np
from PIL import Image

ASSET = Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition/Stronghold Crusader Definitive Edition_Data/resources.assets')
OUT = Path('C:/CodexArtReviews/team_color_standard_r3/current_native')
OLD = ROOT.parent / 'ranger-sprite-prototype/output/color-detail-review/native-military'


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    initial_stat = (ASSET.stat().st_size, ASSET.stat().st_mtime_ns)
    asset_sha = digest(ASSET)
    env = UnityPy.load(str(ASSET))
    desired = {f'body_{unit}-{f}' for unit in ('archer', 'spearman') for f in range(8)}
    sprites, textures = {}, {}
    for obj in env.objects:
        if obj.type.name == 'Sprite':
            name = obj.peek_name()
            if name in desired:
                sprites[name] = obj
        elif obj.type.name == 'Texture2D':
            textures[obj.peek_name()] = obj
    assert set(sprites) == desired, 'Missing native reference sprite'
    rows = []
    for name in sorted(desired):
        obj = sprites[name]
        sprite = obj.read()
        texture = sprite.m_RD.texture.deref_parse_as_object()
        mask_name = texture.m_Name + '_m'
        assert mask_name in textures
        original = sprite.m_RD.texture
        beauty = sprite.image.convert('RGBA')
        sprite.m_RD.texture = copy.copy(original)
        sprite.m_RD.texture.m_PathID = textures[mask_name].path_id
        mask = sprite.image.convert('RGBA')
        sprite.m_RD.texture = original
        assert beauty.size == mask.size
        raw = obj.read_typetree()
        same = []
        for suffix, im in (('', beauty), ('_m', mask)):
            path = OUT / (name + suffix + '.png')
            im.save(path)
            same.append(np.array_equal(np.array(im), np.array(Image.open(OLD / path.name).convert('RGBA'))))
        rows.append({'name': name, 'sprite_path_id': obj.path_id, 'color_texture': texture.m_Name,
                     'mask_texture': mask_name, 'ppu': raw['m_PixelsToUnits'], 'pivot': raw['m_Pivot'],
                     'prior_color_pixels_exact': bool(same[0]), 'prior_mask_pixels_exact': bool(same[1]),
                     'color_sha256': digest(OUT / (name + '.png')), 'mask_sha256': digest(OUT / (name + '_m.png'))})
        cache = sprite.assets_file._cache
        for key in list(cache):
            if key not in {original.path_id, textures[mask_name].path_id}:
                im = cache.pop(key)
                if isinstance(im, Image.Image):
                    im.close()
    assert (ASSET.stat().st_size, ASSET.stat().st_mtime_ns) == initial_stat
    assert digest(ASSET) == asset_sha, 'Native asset changed during collection'
    receipt = {'status': 'Read-only current native extraction; game bytes unchanged',
               'asset': str(ASSET), 'asset_sha256': asset_sha, 'asset_stat': initial_stat,
               'sprite_count': len(rows), 'rows': rows}
    (HERE / 'native_extraction.json').write_text(json.dumps(receipt, indent=2) + '\n')
    (OUT / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print('PASS: current stock Archer/Spearman, 16 sprites and 16 matching masks;',
          sum(r['prior_color_pixels_exact'] and r['prior_mask_pixels_exact'] for r in rows), 'prior pairs pixel-exact; native asset unchanged')


if __name__ == '__main__':
    main()
