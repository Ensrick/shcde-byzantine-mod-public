"""R51 review media from render.py frames (plain Python + Pillow):
  mameluke_gallop_barding_shot.gif   : R50 riding forward shot, game + side, barding from the physics loop
  mameluke_gallop_barding_cycle.gif  : one gallop cycle at the 32 simulated phases, game + side + front
  mameluke_front_opening_before_after.png : R50 as rendered vs R51 physics at the widest front-opening phase
    py -3 art/mameluke/design_r51/compose.py
"""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
import sys
RAW = 'raw' in sys.argv[1:]                                  # py -3 compose.py raw  -> review_raw_unclosed/
NOLEGS = 'nolegs' in sys.argv[1:]                            # py -3 compose.py nolegs -> review_nolegs/ (R51b)
R51C = 'r51c' in sys.argv[1:]                                # py -3 compose.py r51c   -> review_r51c/ (R51c)
C20 = 'r51c20' in sys.argv[1:]                               # py -3 compose.py r51c20 -> review_r51c20_raw_unclosed/
R51D = 'r51d' in sys.argv[1:]                                # py -3 compose.py r51d   -> review_r51d/
R51E = 'r51e' in sys.argv[1:]                                # py -3 compose.py r51e   -> review_r51e/
R51F = 'r51f' in sys.argv[1:]                                # py -3 compose.py r51f   -> review_r51f/
R51C = R51C or C20
ROOT = Path('D:/CodexArt/shcde-mameluke-design/design_r51') / ('review_raw_unclosed' if RAW else 'review_nolegs' if NOLEGS else 'review_r51c20_raw_unclosed' if C20 else 'review_r51c' if R51C else 'review_r51d' if R51D else 'review_r51e' if R51E else 'review_r51f' if R51F else ''); FR = ROOT / 'frames'
font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 20); small = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 16)
BG = (32, 33, 37)
rec = json.loads((HERE / ('review_receipt_raw_unclosed.json' if RAW else 'review_receipt_nolegs.json' if NOLEGS else 'review_receipt_r51c20_raw_unclosed.json' if C20 else 'review_receipt_r51c.json' if R51C else 'review_receipt_r51d.json' if R51D else 'review_receipt_r51e.json' if R51E else 'review_receipt_r51f.json' if R51F else 'review_receipt.json')).read_text()); op = rec['opening']
TAG = '  R51f: whole hind top surface rigid and taut, side curtains cloth' if R51F else '  R51e: rigid parts rigged to the horse (croup lifted over hip fold), hanging parts cloth' if R51E else '  R51d: resting parts rigid (rigged to the horse), hanging parts cloth' if R51D else '  UNCLOSED native bake: front seam fails the 60 mm gate' if RAW else '  (R51b: rider legs not colliding, closed loop)' if NOLEGS else '  R51c: fitted parts skinned, curtains simulated, stirrups re-hung; UNCLOSED (hind seam 67 mm > 60)' if C20 else '  (R51c: fitted parts skinned, curtain physics, stirrups re-hung)' if R51C else ''


def tile(path):
    im = Image.open(path).convert('RGBA'); bg = Image.new('RGBA', im.size, BG + (255,)); bg.alpha_composite(im)
    return bg.convert('RGB')


def strip(paths, label):
    tiles = [tile(p) for p in paths]; w, h = tiles[0].size
    f = Image.new('RGB', (w * len(tiles), h + 34), BG); d = ImageDraw.Draw(f)
    for k, t in enumerate(tiles): f.paste(t, (k * w, 34))
    d.text((10, 7), label, font=font, fill='white'); return f


out = []
names = sorted(p.name for p in (FR / 'shot' / 'game').glob('*.png'))
if names:
    step = int(names[1][:3]) - int(names[0][:3]) if len(names) > 1 else 1
    frames = [strip([FR / 'shot' / v / n for v in ('game', 'side')],
                    f'Mameluke R51: gallop barding physics (Cataphract R53 recipe), forward shot  ({n[:3]}/120){TAG}') for n in names]
    gif = ROOT / 'mameluke_gallop_barding_shot.gif'
    frames[0].save(gif, save_all=True, append_images=frames[1:], duration=int(1000 * step / 30), loop=0); out.append(gif)
names = sorted(p.name for p in (FR / 'cycle' / 'game').glob('*.png'))
if names:
    frames = []
    for n in names:
        ph = int(n[:2])
        frames.append(strip([FR / 'cycle' / v / n for v in ('game', 'side', 'front')],
                            f'R51 gallop cycle, simulated phase {ph:02d}/32  front slit at hem {op["after_hem_opening_mm_per_phase"][ph]:.0f} mm'
                            f'  (R50: {op["before_r50_hem_opening_mm_per_phase"][ph]:.0f} mm){TAG}'))
    gif = ROOT / 'mameluke_gallop_barding_cycle.gif'
    frames[0].save(gif, save_all=True, append_images=frames[1:], duration=30, loop=0); out.append(gif)
p = op['widest_phase_by_hem']
st = ROOT / 'stills'
if (st / f'after_r51_side_p{p:02d}.png').exists():
    rows = []
    for v in ('game', 'side', 'front'):
        a, b = tile(st / f'before_r50_{v}_p{p:02d}.png'), tile(st / f'after_r51_{v}_p{p:02d}.png')
        w, h = a.size; r = Image.new('RGB', (2 * w, h), BG); r.paste(a, (0, 0)); r.paste(b, (w, 0)); rows.append(r)
    w = rows[0].size[0]; H = sum(r.size[1] for r in rows) + 64
    sheet = Image.new('RGB', (w, H), BG); d = ImageDraw.Draw(sheet)
    d.text((10, 6), f'Gallop phase {p:02d}/32 (t = {p * .025:.3f} s), widest front opening{TAG}', font=font, fill='white')
    d.text((10, 36), f'Before: R50 as rendered, slit {op["before_r50_hem_opening_mm_per_phase"][p]:.0f} mm', font=small, fill='white')
    d.text((w // 2 + 10, 36), f'After: R51 Cataphract cloth physics + form, slit {op["after_hem_opening_mm_per_phase"][p]:.0f} mm at hem',
           font=small, fill='white')
    y = 64
    for r in rows: sheet.paste(r, (0, y)); y += r.size[1]
    path = ROOT / 'mameluke_front_opening_before_after.png'; sheet.save(path); out.append(path)
if R51C and (ROOT / 'stills').exists():
    # Close-up sheet: leg before (R51 review bake) / after, neck side / front, left / right foot in the stirrup.
    st = ROOT / 'stills'; before = sorted((ROOT.parent / 'review_raw_unclosed' / 'stills').glob('before_r51_leg_p*.png'))
    pairs = [('Leg contact, before: R51 bake as reviewed', before[0] if before else None),
             ('Leg contact, after: R51c', next(iter(sorted(st.glob('after_r51c*_leg_p*.png'))), None)),
             ('Neck part, side (no physics, skinned + shrinkwrapped)', next(iter(sorted(st.glob('neck_side_p*.png'))), None)),
             ('Neck part, front', next(iter(sorted(st.glob('neck_front_p*.png'))), None)),
             ('Left foot in re-hung R6 stirrup', st / 'foot_stirrup_l_p00.png'),
             ('Right foot in re-hung R6 stirrup', st / 'foot_stirrup_r_p00.png')]
    tiles = [(lab, tile(pth).resize((480, 480))) for lab, pth in pairs if pth is not None and Path(pth).exists()]
    sheet = Image.new('RGB', (2 * 480, ((len(tiles) + 1) // 2) * 514), BG); d = ImageDraw.Draw(sheet)
    for k, (lab, im) in enumerate(tiles):
        x, y = (k % 2) * 480, (k // 2) * 514; sheet.paste(im, (x, y + 34)); d.text((x + 8, y + 8), lab, font=small, fill='white')
    path = ROOT / 'mameluke_r51c_closeups.png'; sheet.save(path); out.append(path)
if R51D and (ROOT / 'stills').exists():
    st = ROOT / 'stills'; bst = ROOT.parent / 'review_r51c20_raw_unclosed' / 'stills'
    rows = [('Partition: rigid (amber) / hanging cloth (blue), side', st / 'partition_side_p00.png'),
            ('Partition, high quarter', st / 'partition_quarter_high_p00.png'),
            ('Tail root, before (R51c, phase 23)', bst / 'shell_tailroot_p23.png'), ('Tail root, after (R51d, phase 23)', st / 'shell_tailroot_p23.png'),
            ('Cantle edge, before (R51c, phase 17)', bst / 'shell_cantle_p17.png'), ('Cantle edge, after (R51d, phase 17)', st / 'shell_cantle_p17.png')]
    tiles = [(lab, tile(pth).resize((480, 480))) for lab, pth in rows if Path(pth).exists()]
    sheet = Image.new('RGB', (2 * 480, ((len(tiles) + 1) // 2) * 514), BG); d = ImageDraw.Draw(sheet)
    for k, (lab, im) in enumerate(tiles):
        x, y = (k % 2) * 480, (k // 2) * 514; sheet.paste(im, (x, y + 34)); d.text((x + 8, y + 8), lab, font=small, fill='white')
    path = ROOT / 'mameluke_r51d_partition_and_shell.png'; sheet.save(path); out.append(path)
if R51F:
    b = sorted((ROOT.parent / 'review_r51e' / 'stills').glob('rump_rear_quarter_p*.png')); a = sorted((ROOT / 'stills').glob('rump_rear_quarter_p*.png'))
    if b and a:
        A, B = tile(b[0]), tile(a[0]); w, h = A.size
        sheet = Image.new('RGB', (2 * w, h + 34), BG); d = ImageDraw.Draw(sheet); sheet.paste(A, (0, 34)); sheet.paste(B, (w, 34))
        d.text((8, 8), f'Rump, rear three-quarter, phase {a[0].stem[-2:]}: before R51e (curtain lifts off)', font=small, fill='white')
        d.text((w + 8, 8), 'after R51f (top surface rigid and taut)', font=small, fill='white')
        path = ROOT / 'mameluke_r51f_rump_before_after.png'; sheet.save(path); out.append(path)
for o in out: print(o)
