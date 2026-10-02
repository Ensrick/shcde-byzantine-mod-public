"""Package the traditional review, preserving real Cycles frames and timing."""
import json
import hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
OUT=Path(__file__).resolve().parents[2]/'review/traditional_lance_r42'
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17)
BG=(45,48,52,255)

def tile(path,label,width=480,height=480):
    with Image.open(path) as src:
        im=src.convert('RGBA');assert im.size==(width,height)
        if width==480:
            box=im.getchannel('A').getbbox()
            assert box and min(box)>0 and max(box)<480,(path,box)
        result=Image.new('RGBA',(width,height+34),BG);result.alpha_composite(im)
        ImageDraw.Draw(result).text((10,height+4),label,font=FONT,fill='white')
        return result.convert('RGB')

def main():
    report=json.loads((OUT/'manifest.json').read_text())
    assert not report['probe'] and len(report['checks'])==73
    frames_by_view={}
    for view in ('game','side','front'):
        frames=[tile(OUT/'frames'/view/f'{k:02d}.png',f'Palm-down thrust / {view} / 1.8 s') for k in report['rendered_samples']]
        assert len(frames)==36
        path=OUT/f'border_rider_traditional_{view}_r42.gif'
        frames[0].save(path,save_all=True,append_images=frames[1:],duration=50,loop=0,optimize=False,disposal=2)
        with Image.open(path) as gif:
            total=0
            for i in range(gif.n_frames):gif.seek(i);total+=gif.info['duration']
            assert total==1800
        frames_by_view[view]=frames
        contacts=Image.new('RGB',(6*240,6*257),BG[:3])
        for i,frame in enumerate(frames):
            contacts.paste(frame.resize((240,257),Image.Resampling.LANCZOS),((i%6)*240,(i//6)*257))
        contacts.save(OUT/f'all_phases_{view}_r42.jpg',quality=94)
        print(view,path.stat().st_size,'bytes')
    sheet=Image.new('RGB',(4*480,3*514),BG[:3])
    for row,view in enumerate(('game','side','front')):
        for col,k in enumerate((0,8,19,31)):sheet.paste(frames_by_view[view][k],(col*480,row*514))
    sheet.save(OUT/'traditional_keyframes_r42.jpg',quality=94)
    detail=Image.new('RGB',(3*640,2*674),BG[:3])
    for row,view in enumerate(('right','right_front')):
        for col,k in enumerate((0,17,37)):
            detail.paste(tile(OUT/'arm_proof'/view/f'{k:02d}.png',f'{view}: phase {k}/72',640,640),(col*640,row*674))
    detail.save(OUT/'grip_and_arm_r42.jpg',quality=94)
    compare=Image.new('RGB',(960,1028),BG[:3])
    for row,view in enumerate(('game','front')):
        compare.paste(tile(OUT.parent/'underhand_lance_r41/frames'/view/'38.png',f'Rejected palm-up R41 / {view}'),(0,row*514))
        compare.paste(tile(OUT/'frames'/view/'38.png',f'Palm-down R42 / {view}'),(480,row*514))
    compare.save(OUT/'palm_up_down_r42.jpg',quality=94)
    close=OUT/'_work/arm_details'
    if (close/'manifest.json').exists():
        close_report=json.loads((close/'manifest.json').read_text())
        assert close_report['keys']==report['keys'] and len(close_report['checks'])==73
        frames=[tile(close/'frames/game'/f'{i:02d}.png','Palm-down thrust / close view / 1.8 s',640,640) for i in range(0,72,2)]
        path=OUT/'border_rider_traditional_close_r42.gif'
        frames[0].save(path,save_all=True,append_images=frames[1:],duration=50,loop=0,optimize=False,disposal=2)
        with Image.open(path) as gif:
            total=0
            for i in range(gif.n_frames):gif.seek(i);total+=gif.info['duration']
            assert total==1800
        proof=Image.new('RGB',(1920,1348),BG[:3])
        for row,view in enumerate(('front','diagnostic')):
            for col,i in enumerate((0,16,38)):
                label=f'{view}: {i}/72'+(' / shield hidden for review' if view=='diagnostic' else '')
                proof.paste(tile(close/'proofs'/view/f'{i:02d}.png',label,640,640),(col*640,row*674))
        proof.save(OUT/'front_and_unobstructed_arm_r42.jpg',quality=94)
        receipt={'source_sha256':close_report['source_sha256'],
                 'pose_manifest_sha256':hashlib.sha256((OUT/'manifest.json').read_bytes()).hexdigest(),
                 'detail_script_sha256':hashlib.sha256((Path(__file__).parent/'detail_traditional_r42.py').read_bytes()).hexdigest(),
                 'checks':close_report['checks'],'cycle_ms':1800,'frame_ms':50,'frames':36,
                 'camera':{'target':[-.16,-.30,1.96],'direction':[1,1,-.12],'ortho':1.6,'pixels':[640,640]},
                 'static_proof_samples':[0,16,38],'diagnostic_hidden_mesh':'BR_Chi_Rho_Shield_Arm',
                 'author_review':'pending','installed':False}
        (OUT/'detail_manifest.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
        print('close',path.stat().st_size,'bytes')

if __name__=='__main__':main()
