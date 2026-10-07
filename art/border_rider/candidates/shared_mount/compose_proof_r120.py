"""Compose native anatomy phases and a fixed-camera R119/R120 height comparison."""
import json,sys
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import compose_views_r116 as original
REPO=HERE.parents[3]

def main():
    motion=HERE.parents[1]/'review/medium_stab_r120'
    cape=HERE.parents[1]/'review/cape_medium_r120'
    proof=json.loads((motion/'arm_proof_receipt.json').read_text(encoding='utf-8'))
    root=REPO/proof['render_root'];frames=(1,5,7,10,13,17,20,25,30,35,43,49);outputs={}
    for rel,digest in proof['frames'].items():assert original.sha(root/rel)==digest,rel
    for view in ('side','front','quarter'):
        im=Image.new('RGB',(420*6,456*2),original.media.BG)
        for cell,frame in enumerate(frames):
            im.paste(original.media.panel(root/view/f'{frame:02d}.png',f'{view} / source frame {frame}',420),((cell%6)*420,(cell//6)*456))
        path=motion/f'arm_proof_{view}.jpg';im.save(path,quality=94);outputs[str(path.relative_to(REPO))]=original.sha(path)
    old=HERE.parents[1]/'review/cape_middle_r119';new=json.loads((cape/'views_receipt.json').read_text(encoding='utf-8'));before=json.loads((old/'views_receipt.json').read_text(encoding='utf-8'))
    comparison=Image.new('RGB',(600*2,636*2),original.media.BG)
    inputs={}
    for row,view in enumerate(('right_weapon_side','front_right')):
        for col,(data,label) in enumerate(((before,'R119 rejected medium height'),(new,'R120 raised near-level thrust'))):
            rel=f'{view}/021.png';path=REPO/Path(data['render_root'])/rel
            assert original.sha(path)==data['frames'][rel],path
            inputs[str(path.relative_to(REPO))]=original.sha(path)
            comparison.paste(original.media.panel(path,f'{label} / 0.67s',600),(col*600,row*636))
    path=cape/'medium_vs_r119.jpg';comparison.save(path,quality=95);outputs[str(path.relative_to(REPO))]=original.sha(path)
    (cape/'proof_media_receipt.json').write_text(json.dumps({'composer_sha256':original.sha(__file__),'native_inputs':inputs,'arm_proof_receipt_sha256':original.sha(motion/'arm_proof_receipt.json'),'views_receipt_sha256':original.sha(cape/'views_receipt.json'),'outputs':outputs,'method':'Native frame tiling with labels only, no anatomy or asset repainting','review_only':True,'installed':False},indent=2),encoding='utf-8')
    print('R120 proof sheets and matched height comparison complete')
if __name__=='__main__':main()
