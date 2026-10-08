"""Complete native-pixel candidate and equal-duration overhead comparison."""
import hashlib,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;UNIT=HERE.parents[1]
ROOT=Path('D:/CodexArtReviews/sentinel_axe_acceleration_r71')
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    palette=read(UNIT/'review/team_palette_r64/native_palette.json')
    red=np.array(next(r['rgb'] for r in palette['colours'] if r['index']==1))
    images={};bbox=None;source=None
    folders={'horizontal':ROOT/'pattern_1/finished/sweep',
             'overhead':Path('D:/CodexArtReviews/sentinel_game_ready_r70/pattern_1/finished/chop')}
    for action,folder in folders.items():
        man=read(folder/'frames.json');assert len(man['frames'])==64*8
        for row in man['frames']:
            im=np.array(Image.open(folder/row['image']).convert('RGBA'))
            mask=np.array(Image.open(folder/row['mask']).convert('RGBA'))
            assert np.array_equal(im[:,:,3],mask[:,:,3]) and mask[:,:,0].any()
            box=Image.fromarray(im).getbbox();assert 0<box[0]<box[2]<384 and 0<box[1]<box[3]<384
            bbox=box if bbox is None else (min(bbox[0],box[0]),min(bbox[1],box[1]),max(bbox[2],box[2]),max(bbox[3],box[3]))
            a=mask[:,:,:1]/255;im[:,:,:3]=np.rint(im[:,:,:3]*((1-a)+a*red)).clip(0,255).astype(np.uint8)
            images[(action,row['phase']-1,row['facing'])]=Image.fromarray(im)
        if action=='horizontal':source=man['frames'][0]['source']['sha256']
    crop=(bbox[0]-8,bbox[1]-8,bbox[2]+8,max(250,bbox[3]+8))
    size=(round((crop[2]-crop[0])*1.7),round((crop[3]-crop[1])*1.7));cw=size[0]+16;ch=size[1]+38
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16)
    def cell(action,p,facing,label):
        out=Image.new('RGB',(cw,ch),(42,45,48));ImageDraw.Draw(out).text((8,8),label,font=font,fill='white')
        im=images[(action,p,facing)].crop(crop).resize(size,Image.Resampling.NEAREST);out.paste(im,(8,31),im);return out
    def grid(p,compare):
        out=Image.new('RGB',(cw*2,ch*2),(42,45,48))
        choices=[('overhead',3,'Overhead · 1.6s'),('horizontal',3,'Horizontal · 1.6s'),('overhead',1,'Overhead · side'),('horizontal',1,'Horizontal · side')] if compare else [('horizontal',3,'Front'),('horizontal',1,'Side'),('horizontal',2,'Quarter'),('horizontal',7,'Rear')]
        for i,(action,facing,label) in enumerate(choices):out.paste(cell(action,p,facing,label),(i%2*cw,i//2*ch))
        return out
    outputs=[]
    for compare,name in ((False,'horizontal_40fps.gif'),(True,'overhead_horizontal_comparison_40fps.gif')):
        frames=[grid(p,compare) for p in range(64)];path=ROOT/name
        frames[0].save(path,save_all=True,append_images=frames[1:],duration=[20,30]*32,loop=0,optimize=False,disposal=2)
        decoded=Image.open(path);assert decoded.n_frames==64
        durations=[]
        for i in range(64):decoded.seek(i);durations.append(decoded.info['duration'])
        assert sum(durations)==1600
        outputs.append({'file':name,'sha256':sha(path),'frames':64,'duration_ms':1600})
        if not compare:
            for first in range(0,64,8):
                ts=(decoded.width//2,decoded.height//2);sheet=Image.new('RGB',(ts[0]*4,ts[1]*2))
                for j in range(8):decoded.seek(first+j);sheet.paste(decoded.convert('RGB').resize(ts,Image.Resampling.NEAREST),(j%4*ts[0],j//4*ts[1]))
                sheet.save(ROOT/f'decoded_{first+1:02d}_{first+8:02d}.jpg',quality=96)
    result={'state':'complete_preview_pending_agent_and_author_review','native_pixels':True,
            'scope':'R71 horizontal timing preview only; installed runtime remains R70',
            'pose_hz':40,'duration_s':1.6,'frames':64,'facings_rendered':8,'shield_pattern':1,
            'source_sha256':source,'same_complete_path':True,'shared_crop':crop,'outputs':outputs,
            'compiled_runtime_trace':'not applicable to this uninstalled 3D timing preview',
            'author_review':'pending','installed':False}
    (ROOT/'preview_receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
if __name__=='__main__':main()
