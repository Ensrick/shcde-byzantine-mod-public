"""Icon Bearer sprite export R96: game-size previews from the finished atlas frames (system Python, Pillow).

Reads runtime/preview/out/icon_bearer_final/frames/<block>/<key>.png and _m.png (finish_sprites.py output) and
applies the game's TeamColour multiply, colour x ((1 - m) + m x palette) with m = mask red / 255 (packed at 1.0), using the
installed palette (preview_hoplite_team_colour.PALETTE). Offline prediction, not an in-game capture.

  py -3 art/icon_bearer/review/tools/preview_sprites_r96.py
writes art/icon_bearer/review/sprites_r96/: icon_bearer_sprites_r96.gif (each animation, facing 3 then 7, palette 1,
2x pixels) and icon_bearer_palettes_r96.png (one idle frame in all eight player colours, 1:1 and 3x).
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parents[4]
FR = REPO / 'runtime/preview/out/icon_bearer_final/frames'
OUT = REPO / 'art/icon_bearer/review/sprites_r96'
sys.path.insert(0, str(REPO / 'runtime/preview/tools'))
from preview_hoplite_team_colour import PALETTE  # noqa: E402
STRENGTH = 1.0
GROUND = (103, 95, 83, 255)
# block: (phases, in-betweens, ms per shown frame, label)
ANIMS = [('idle', range(1, 33), False, 75, 'Idle'), ('walk', range(16), True, 50, 'Walk'), ('run', range(16), True, 42, 'Run'),
         ('death_arrow', range(1, 25), False, 75, 'Arrow death'), ('death_struck', range(1, 25), False, 100, 'Melee death'),
         ('death_doubled', range(1, 25), False, 100, 'Disease death (no blood)')]


def tinted(block, key, team):
    c = np.asarray(Image.open(FR / block / f'{key}.png').convert('RGBA'), dtype=np.float64)
    m = np.asarray(Image.open(FR / block / f'{key}_m.png').convert('RGBA'), dtype=np.float64)
    red = np.rint(m[:, :, 0:1] * STRENGTH) / 255.0
    c[:, :, :3] = np.rint(c[:, :, :3] * ((1.0 - red) + red * np.array(team)))
    return Image.fromarray(c.astype(np.uint8), 'RGBA')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    W, H, S = 300, 230, 2                          # window around the pivot (192, 240 from the top), scale
    box = (192 - W // 2, 240 - H + 40, 192 + W // 2, 240 + 40)
    frames, durations = [], []
    for block, phases, alt, ms, label in ANIMS:
        for facing in (3, 7):
            keys = [f'{block}_p{p:02d}{x}_f{facing}' for p in phases for x in (('', 'x') if alt else ('',))]
            reps = 2 if block in ('walk', 'run') else 1
            for _ in range(reps):
                for i, k in enumerate(keys):
                    tile = Image.new('RGBA', (W, H), GROUND)
                    tile.alpha_composite(tinted(block, k, PALETTE[1]).crop(box))
                    tile = tile.resize((W * S, H * S), Image.NEAREST)
                    ImageDraw.Draw(tile).text((8, 6), f'{label}  (facing {facing})', fill='white')
                    frames.append(tile.convert('RGB'))
                    durations.append(ms if not (block.startswith('death') and i == len(keys) - 1) else 1200)
    gif = OUT / 'icon_bearer_sprites_r96.gif'
    frames[0].save(gif, save_all=True, append_images=frames[1:], duration=durations, loop=0, optimize=True)
    # all eight player colours, one idle frame and one walk frame
    keys = [('idle', 'idle_p01_f3'), ('walk', 'walk_p04_f2')]
    tw, th = 120, 150
    board = Image.new('RGB', (tw * 8 * 3 // 2 + 10, (th * 3 // 2 + 22) * (len(keys) + 1) + 30), (44, 42, 39))
    d = ImageDraw.Draw(board)
    d.text((8, 8), 'Team colour, game multiply, mask 1.0, 1.5x pixels; bottom row: stock Bedouin healer and spearman', fill='white')
    for r, (block, key) in enumerate(keys):
        for i in range(8):
            t = Image.new('RGBA', (tw, th), GROUND)
            t.alpha_composite(tinted(block, key, PALETTE[i]).crop((192 - tw // 2, 240 - th + 20, 192 + tw // 2, 240 + 20)))
            t = t.resize((tw * 3 // 2, th * 3 // 2), Image.NEAREST)
            x, y = 5 + i * tw * 3 // 2, 30 + r * (th * 3 // 2 + 22)
            board.paste(t.convert('RGB'), (x, y))
            d.text((x + 4, y + th * 3 // 2 + 4), f'Palette {i}', fill='white')
    nat = Path('C:/Users/danjo/source/repos/ranger-sprite-prototype/output/color-detail-review/native-military')
    y = 30 + len(keys) * (th * 3 // 2 + 22)
    for i in range(8):
        for j, unit in enumerate(('body_bedouin_healer', 'body_spearman')):
            c = np.asarray(Image.open(nat / f'{unit}-3.png').convert('RGBA'), dtype=np.float64)
            m = np.asarray(Image.open(nat / f'{unit}-3_m.png').convert('RGBA'), dtype=np.float64)
            r = m[:, :, 0:1] / 255.0
            c[:, :, :3] = np.rint(c[:, :, :3] * ((1.0 - r) + r * np.array(PALETTE[i])))
            sp = Image.fromarray(c.astype(np.uint8), 'RGBA')
            sp = sp.crop(sp.getbbox())
            t = Image.new('RGBA', (tw * 3 // 4, th * 3 // 2), GROUND)
            t.alpha_composite(sp.resize((sp.width * 3 // 2, sp.height * 3 // 2), Image.NEAREST), ((tw * 3 // 4 - sp.width * 3 // 2) // 2, th * 3 // 2 - sp.height * 3 // 2 - 6))
            board.paste(t.convert('RGB'), (5 + i * tw * 3 // 2 + j * tw * 3 // 4, y))
        d.text((5 + i * tw * 3 // 2 + 4, y + th * 3 // 2 + 4), f'Palette {i} (stock)', fill='white')
    board.save(OUT / 'icon_bearer_palettes_r96.png')
    print('gif', gif, gif.stat().st_size, len(frames))


if __name__ == '__main__':
    main()
