"""R2 review from real Cycles renders; preserve the R1 review package."""
import json
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
R1 = HERE / '_work'
ROOT = R1 / 'arm_shield_r2'
DEST = HERE.parents[1] / 'review' / 'arm_shield_r2'
BG = (35,38,43)

def tile(path):
    im = Image.open(path).convert('RGBA')
    out = Image.new('RGB',im.size,BG)
    out.paste(im,(0,0),im.getchannel('A'))
    return out

def main():
    DEST.mkdir(parents=True,exist_ok=True)
    sheet = Image.new('RGB',(1680,1190),BG)
    d = ImageDraw.Draw(sheet)
    for row,root in enumerate((R1,ROOT)):
        y = row*590
        title = 'Before: 56 cm shield on saddle, bow across body' if row == 0 else 'After: 39.2 cm shield hung near left elbow; bow held upright, hand clear'
        d.text((14,y+10),title,fill='white')
        for col,view in enumerate(('front','side','three_quarter')):
            sheet.paste(tile(root/f'proof_{view}.png'),(col*560,y+30))
    sheet.save(DEST/'border_rider_shield_before_after.png')
    report = json.loads((ROOT/'loop_report.json').read_text())
    phase_images = {}
    for phase in range(1,33):
        im = Image.new('RGB',(720,404),BG)
        for col,view in enumerate(('game','three_quarter')):
            im.paste(tile(ROOT/view/f'{phase:02d}.png'),(col*360,28))
        d = ImageDraw.Draw(im)
        d.text((12,8),'Game camera - 30 degrees',fill='white')
        d.text((372,8),'Closer three-quarter view',fill='white')
        d.text((12,387),f'Elbow-side hanging shield - idle phase {phase:02d} - review only',fill='white')
        phase_images[phase] = im.quantize(colors=192)
    frames = [phase_images[p] for p in report['idle_table']]
    frames[0].save(DEST/'border_rider_arm_shield_idle.gif',save_all=True,append_images=frames[1:],
                  duration=150,loop=0,disposal=2,optimize=False)
    contact = Image.new('RGB',(1440,808),BG)
    for i,phase in enumerate((1,6,12,16,20,24,28,32)):
        contact.paste(phase_images[phase].convert('RGB').crop((360,0,720,404)),((i%4)*360,(i//4)*404))
    contact.save(DEST/'border_rider_arm_shield_keyframes.png')
    for name in ('proof_front.png','proof_side.png','proof_back.png','proof_three_quarter.png','mount.json'):
        (DEST/name).write_bytes((ROOT/name).read_bytes())
    (DEST/'changes.md').write_text(
        'Shield moved from horse to the elbow side of the left forearm, hanging below it.\n'
        'Same design at 70% scale; enarmes moved/extended to the upper board.\n'
        'Bow arm held forward/outward, bow upright; original finger grip preserved.\n'
        '32 idle phases checked/rendered; shooting and independent layer review remain.\n'
        'Author review pending; not installed.\n')
    print(DEST)

if __name__ == '__main__':
    main()
