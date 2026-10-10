"""Native-palette R11 static sheets; immutable R10 camera-matched comparison."""
import argparse
import importlib.util
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image,ImageDraw,ImageFont

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('sheets_r9',HERE.parent/'rest_cloth_shields_r9/compose.py')
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)


def main():
    parser = argparse.ArgumentParser()
    for name in ('views','candidate','out','publish'):
        parser.add_argument('--'+name,type=Path,required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    palette = HERE.parents[1]/'sentinel/review/team_palette_r64/native_palette.json'
    rgb = np.array(json.loads(palette.read_text())['colours'][1]['rgb'])
    receipt = json.loads(args.candidate.with_name('fit.json').read_text())
    render = json.loads((args.views/'render.json').read_text())
    assert receipt['candidate_sha256'] == render['source_sha256'] == base.sha(args.candidate)
    before = Path('C:/Users/danjo/AppData/Local/Temp/hospitaller-rest-arm-tuck-r10-20261009/views_e/clothed')
    before_render = json.loads((before.parent/'render.json').read_text())
    assert before_render['source_sha256'] == receipt['source_sha256']
    assert render['samples']==before_render['samples']==32
    title = ImageFont.truetype('C:/Windows/Fonts/arial.ttf',25)
    label = ImageFont.truetype('C:/Windows/Fonts/arial.ttf',19)
    small = ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16)
    checks = []

    def sheet(name,heading,cells,columns=3):
        rows = (len(cells)+columns-1)//columns
        output = Image.new('RGB',(columns*530,rows*650+90),(243,246,247))
        draw = ImageDraw.Draw(output)
        draw.text((18,12),heading,font=title,fill='#24343b')
        for i,(folder,view,text) in enumerate(cells):
            panel,check = base.panel(folder,view,rgb)
            checks.append(check)
            x,y = 5+(i%columns)*530,65+(i//columns)*650
            output.paste(panel,(x,y))
            draw.text((x+10,y-24),text,font=label,fill='#24343b')
        draw.text((18,output.height-23),'Native red. Static review only; original cloth preserved. Full animation/game not tested.',
                  font=small,fill='#51636b')
        output.save(args.out/name)

    sheet('Crusader_Shorter_Sword_R11.png','Blade 10% shorter / existing R10 arm and cloth retained',
          [(args.views/'templar_heater',v,v.replace('_',' ').title()) for v in ('front','right','front_left')])
    sheet('Crusader_Larger_Shields_R11.png','Heater 1 unchanged / other three shapes 15% larger',
          [(args.views/s,'front',name) for s,name in base.LABELS.items()],4)
    for shape,name in base.LABELS.items():
        sheet(f'Crusader_{shape}_All_Angles_R11.png',name+' / five fixed angles',
              [(args.views/shape,v,v.replace('_',' ').title()) for v in ('front','right','front_left','left','back')])
    sheet('Crusader_Sword_Before_After_R11.png','R10 before / R11 shorter blade; same arm and cloth',
          [(folder,view,text) for view in ('front','right','front_left') for folder,text in
           ((before,'Before / R10'),(args.views/'templar_heater','After / R11'))],2)
    published = []
    for path in sorted(args.out.glob('*.png')):
        destination = args.publish/path.name
        assert not destination.exists(), 'Refuse overwrite: '+str(destination)
        shutil.copy2(path,destination)
        assert base.sha(destination)==base.sha(path)
        published.append(dict(path=str(destination),sha256=base.sha(destination),dimensions=list(Image.open(destination).size)))
    (args.out/'checks.json').write_text(json.dumps(dict(candidate_sha256=receipt['candidate_sha256'],
        before_source_sha256=receipt['source_sha256'],native_rgb=rgb.tolist(),palette_sha256=base.sha(palette),
        panels=checks,published=published),indent=2)+'\n')
    print('PUBLISHED',json.dumps(published),flush=True)


if __name__ == '__main__':
    main()
