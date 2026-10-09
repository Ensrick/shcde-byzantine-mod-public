"""Publish fresh native-red previews after pixel and receipt checks."""
import argparse
import importlib.util
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image,ImageDraw,ImageFont

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('compose_r9',HERE.parent/'rest_cloth_shields_r9/compose.py')
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)


def main():
    parser = argparse.ArgumentParser()
    for name in ('views','candidate','out','publish'):
        parser.add_argument('--'+name,type=Path,required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    receipt = json.loads(args.candidate.with_name('fit.json').read_text())
    render = json.loads((args.views/'render.json').read_text())
    assert receipt['candidate_sha256'] == render['source_sha256'] == prior.sha(args.candidate)
    assert receipt['original_assets_preserved'] and receipt['original_constraints_IK_preserved']
    assert len(receipt['static_samples']) == 5
    palette = HERE.parents[1]/'sentinel/review/team_palette_r64/native_palette.json'
    rgb = np.array(json.loads(palette.read_text())['colours'][1]['rgb'])
    before = Path('C:/Users/danjo/AppData/Local/Temp/hospitaller-rest-cloth-shields-r9-20261009/views_c/templar_heater')
    before_render = before.parent/'render.json'
    assert json.loads(before_render.read_text())['source_sha256'] == receipt['source_sha256']
    before_checks = before.parent.parent/'publish_c/checks.json'
    prior_panels = {(p['folder'],p['view']):(p['neutral_sha256'],p['mask_sha256'])
                    for p in json.loads(before_checks.read_text())['panels']}
    font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf',25)
    label = ImageFont.truetype('C:/Windows/Fonts/arial.ttf',19)
    checks = []

    def sheet(filename,title,cells,columns):
        rows = (len(cells)+columns-1)//columns
        image = Image.new('RGB',(columns*530,rows*650+70),(243,246,247))
        draw = ImageDraw.Draw(image)
        draw.text((18,12),title,font=font,fill='#24343b')
        for i,(folder,view,text) in enumerate(cells):
            panel,check = prior.panel(folder,view,rgb)
            if folder == before:
                assert prior_panels[(check['folder'],view)] == (check['neutral_sha256'],check['mask_sha256'])
            checks.append(check)
            x,y = 5+(i%columns)*530,65+(i//columns)*650
            image.paste(panel,(x,y))
            draw.text((x+10,y-24),text,font=label,fill='#24343b')
        image.save(args.out/filename)

    sheet('Crusader_Right_Arm_Tuck_R10.png','Right arm / small connected rest tuck',
          [(args.views/'clothed',v,v.replace('_',' ').title()) for v in ('front','right','front_left')],3)
    sheet('Crusader_Right_Arm_Tuck_All_Angles_R10.png','Clothed rest / five fixed angles',
          [(args.views/'clothed',v,v.replace('_',' ').title()) for v in ('front','right','front_left','left','back')],3)
    sheet('Crusader_Right_Arm_Tuck_Arms_R10.png','Unobstructed shoulder, elbow and grip / diagnostic only',
          [(args.views/'arms',v,v.title()) for v in ('front','right','oblique')],3)
    sheet('Crusader_Right_Arm_Tuck_Before_After_R10.png','Matched cameras / R9 before and R10 proposed tuck',
          [(folder,view,text) for view in ('front','right') for folder,text in
           ((before,'Before / R9'),(args.views/'clothed','After / R10'))],2)
    published = []
    for path in sorted(args.out.glob('*.png')):
        target = args.publish/path.name
        assert not target.exists(), 'Refuse overwrite: '+str(target)
        shutil.copy2(path,target)
        assert prior.sha(path) == prior.sha(target)
        published.append(dict(path=str(target),sha256=prior.sha(target),dimensions=list(Image.open(target).size)))
    (args.out/'checks.json').write_text(json.dumps(dict(candidate_sha256=prior.sha(args.candidate),
        before_source_sha256=receipt['source_sha256'],before_render_receipt_sha256=prior.sha(before_render),
        before_pixel_receipt_sha256=prior.sha(before_checks),
        native_rgb=rgb.tolist(),palette_sha256=prior.sha(palette),panels=checks,published=published),indent=2)+'\n')
    print('PUBLISHED',json.dumps(published),flush=True)


if __name__ == '__main__':
    main()
