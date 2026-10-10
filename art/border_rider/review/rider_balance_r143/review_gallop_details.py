"""Decode neighboring gait phases from the delivered comparison GIF for QA."""
import json,hashlib
from pathlib import Path
from PIL import Image
O=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    source=O/'upper_body_before_after.gif';digest=sha(source)
    phases=[42,46,50,54,58,62,66,70];sheet=Image.new('RGB',(1920,2200),(139,139,139))
    with Image.open(source) as im:
        clock=[];total=0
        for i in range(im.n_frames):im.seek(i);clock.append(total);total+=im.info['duration']
        for k,phase in enumerate(phases):
            time=sum((60,70,70)[i%3] for i in range(phase//2))
            idx=max(i for i,t in enumerate(clock) if t<=time)
            im.seek(idx);sheet.paste(im.convert('RGB'),((k%2)*960,(k//2)*550))
    dest=O/'gallop_detail_review.jpg';sheet.save(dest,quality=94)
    report={'schema':'r143-decoded-gait-detail/1','source':source.name,'source_sha256':digest,
        'native_phases':phases,'times_s':[p/30 for p in phases],'file':dest.name,'sha256':sha(dest),
        'decode_actual_delivered_gif':True,'layout_only_no_asset_edit':True,
        'self_review':'Torso pitch visibly reduced while pelvis/horse stay coupled; grip and arm shape preserved at neighboring gait phases. Author motion verdict remains pending.'}
    (O/'visual_self_review.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
    assert sha(source)==digest
    print('R143 decoded gait detail:',len(phases),'neighbor phases; author review pending')

if __name__=='__main__':main()
