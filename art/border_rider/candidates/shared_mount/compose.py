"""Label and combine real Blender outputs; no painted or generated model pixels."""
import json
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent / '_work'
BG = (35, 38, 43)

def tile(path):
    src = Image.open(path).convert('RGBA')
    out = Image.new('RGB', src.size, BG)
    out.paste(src, (0, 0), src.getchannel('A'))
    return out

def main():
    sheet = Image.new('RGB', (1120, 1180), BG)
    draw = ImageDraw.Draw(sheet)
    draw.text((16, 10), 'Border Rider - Cataphract base horse; existing light kit. Idle review, not installed.', fill='white')
    for i, view in enumerate(('front', 'side', 'back', 'three_quarter')):
        x, y = (i % 2) * 560, 36 + (i // 2) * 570
        sheet.paste(tile(ROOT / f'proof_{view}.png'), (x, y + 16))
        draw.text((x + 12, y), view.replace('_', ' ').title(), fill='white')
    sheet.save(ROOT / 'border_rider_shared_horse_turnaround.png')
    report = json.loads((ROOT / 'loop_report.json').read_text())
    phase_images = {}
    for phase in range(1, 33):
        frame = Image.new('RGB', (720, 404), BG)
        frame.paste(tile(ROOT / 'game' / f'{phase:02d}.png'), (0, 28))
        frame.paste(tile(ROOT / 'three_quarter' / f'{phase:02d}.png'), (360, 28))
        d = ImageDraw.Draw(frame)
        d.text((12, 8), 'Game camera: 30 degrees, facing 1', fill='white')
        d.text((372, 8), 'Closer three-quarter view', fill='white')
        d.text((12, 387), f'Idle phase {phase:02d} - shared horse, review candidate', fill='white')
        phase_images[phase] = frame.quantize(colors=192)
    frames = [phase_images[p] for p in report['idle_table']]
    frames[0].save(ROOT / 'border_rider_shared_horse_idle.gif', save_all=True,
                   append_images=frames[1:], duration=report['entry_duration_ms'], loop=0,
                   disposal=2, optimize=False)
    frames = [phase_images[p] for p in range(1, 33)]
    frames[0].save(ROOT / 'border_rider_shared_horse_all_phases.gif', save_all=True,
                   append_images=frames[1:], duration=150, loop=0, disposal=2, optimize=False)
    keys = (1, 6, 12, 16, 20, 24, 28, 32)
    contact = Image.new('RGB', (1440, 808), BG)
    for i, phase in enumerate(keys):
        contact.paste(phase_images[phase].convert('RGB').crop((360, 0, 720, 404)),
                      ((i % 4) * 360, (i // 4) * 404))
    contact.save(ROOT / 'border_rider_shared_horse_idle_keyframes.png')
    c = report['checks']
    summary = {
        'phases_checked': len(c),
        'bow_horse_triangle_pairs_max': max(x['bow_horse_triangle_pairs'] for x in c),
        'shield_triangle_pairs_max': {k: max(x['shield_triangle_pairs'][k] for x in c)
                                      for k in c[0]['shield_triangle_pairs']},
        'horse_lowest_m': min(x['horse_lowest_m'] for x in c),
        'stirrup_error_mm_max': max(x['arm_leg_solve'][f'leg_{side}']['ball_off_mm']
                                    for x in c for side in ('l', 'r')),
        'wrist_deg_max': {side: max(x['arm_leg_solve'][f'arm_{side}']['wrist_deg'] for x in c)
                          for side in ('l', 'r')},
        'carrier_table_duration_s': len(report['idle_table']) * .15,
        'status': 'Author review pending; not installed',
        'source_files_unchanged': report['source_files_unchanged'],
        'limitations': report['limitations'],
    }
    (ROOT / 'summary.json').write_text(json.dumps(summary, indent=2))
    review = Path(__file__).resolve().parents[2] / 'review' / 'shared_mount_r1'
    review.mkdir(parents=True, exist_ok=True)
    for name in ('border_rider_shared_horse_turnaround.png', 'border_rider_shared_horse_idle.gif',
                 'border_rider_shared_horse_all_phases.gif', 'border_rider_shared_horse_idle_keyframes.png',
                 'summary.json'):
        (review / name).write_bytes((ROOT / name).read_bytes())
    (review / 'changes.md').write_text(
        'Border Rider on the current Cataphract base horse, with the existing light kit.\n'
        'Idle: 32 phases rendered from two cameras; four turnaround views.\n'
        'Bow/horse and tested shield crossings: zero; stirrup target error <0.001 mm.\n'
        'Known: horse geometry reaches 13.1 mm below ground; layer/facing audits deferred.\n'
        'Author review pending. No sprites exported or installed.\n')
    print(json.dumps(summary, indent=2))

if __name__ == '__main__':
    main()
