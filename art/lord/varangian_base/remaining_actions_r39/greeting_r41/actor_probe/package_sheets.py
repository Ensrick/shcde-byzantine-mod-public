"""Eight full-size original-pixel three-angle rows; no retouch or motion encode."""
import argparse
from pathlib import Path
from PIL import Image, ImageDraw
from adapter import PHASES, STATUS, c


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--bank',required=True); a = p.parse_args()
    bank,spec,freeze = c.verify_bank(a.bank)
    terminal = bank.parent/(bank.name+'_dispatch')/'COMPLETED.json'; closed = c.read(terminal)
    c.require(closed['status'].startswith(STATUS) and closed['exit_code'] == closed['caller_exit_code'] == 0
              and closed['freeze_sha256'] == c.sha(bank/'FREEZE.json'),'Original clean owned diagnostic completion required')
    result = c.read(bank/'RENDER.json'); out = bank/'review'
    c.require(not out.exists(),'Previous review immutable'); out.mkdir()
    order = ('front_quarter','right_side','rear_quarter'); bindings = []; sheets = []
    for index,phase in enumerate(PHASES):
        sheet = Image.new('RGB',(1440,608),(36,36,36)); draw = ImageDraw.Draw(sheet)
        for column,view in enumerate(order):
            row = result['views'][view][str(phase)]; path = Path(row['path'])
            c.require(c.sha(path) == row['sha256'],'Original native pixels changed'); c.validate_png(path,spec,view,phase)
            with Image.open(path) as image: sheet.paste(image.convert('RGB'),(column*480,32))
            draw.text((column*480+8,8),f'INTERNAL CAPELESS DIAGNOSTIC | pose {phase:g} | {view}',fill=(240,240,240))
            bindings.append(dict(phase=phase,view=view,png=str(path),sha256=row['sha256']))
        target = out/f'pose_{index:02d}_{int(phase):03d}.png'; sheet.save(target); sheet.close()
        c.require(target.stat().st_size < c.MAX_BYTES,'Review row exceeds bounded artifact size')
        sheets.append(dict(path=str(target),sha256=c.sha(target)))
    c.write_new(out/'REVIEW.json',dict(status='24 ORIGINAL KEYPOSE PNGS COMPOSED; CONTACT/PIXEL/AUTHOR REVIEW PENDING',
        source=spec['scene'],render_sha256=c.sha(bank/'RENDER.json'),terminal_sha256=c.sha(terminal),
        phases=PHASES,order=list(order),sheets=sheets,native_png_bindings=bindings,panels=24,
        body_panels_unchanged_size=[480,576],recipe_sha256=c.sha(__file__),native_launches=0,
        motion_playback=False,cape_present=False,export_allowed=False))
    print(dict(review=str(out/'REVIEW.json'),sha256=c.sha(out/'REVIEW.json'),sheets=len(sheets)))


if __name__ == '__main__': main()
