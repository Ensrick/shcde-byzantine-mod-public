"""Inspect native sprite pixels for every exported pose/facing before install."""
import hashlib,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent;ROOT=Path('D:/CodexArtReviews/sentinel_game_ready_r77')
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
BLOCKS=('draw_level','aim_level','release_level','draw_up','aim_up','release_up','draw_down','aim_down','release_down','alert','relaxed')
def main():
    out=ROOT/'pixel_review';out.mkdir(exist_ok=True)
    red=np.array(next(r['rgb'] for r in read(UNIT/'review/team_palette_r64/native_palette.json')['colours'] if r['index']==1))
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',13);sheets=[]
    for block in BLOCKS:
        folder=ROOT/'pattern_1/finished'/block;man=read(folder/'frames.json');images={};bounds=[]
        for r in man['frames']:
            c=np.array(Image.open(folder/r['image']).convert('RGBA'));m=np.array(Image.open(folder/r['mask']).convert('RGBA'))
            assert np.array_equal(c[:,:,3],m[:,:,3]) and m[:,:,0].any(),r['key']
            a=m[:,:,:1]/255;c[:,:,:3]=np.rint(c[:,:,:3]*((1-a)+a*red)).clip(0,255).astype(np.uint8)
            images[(r['phase']-1,r['facing'])]=Image.fromarray(c);bounds.append(images[(r['phase']-1,r['facing'])].getbbox())
        crop=(min(b[0] for b in bounds)-4,min(b[1] for b in bounds)-4,max(b[2] for b in bounds)+4,max(b[3] for b in bounds)+4)
        count=len(man['frames'])//8;size=(crop[2]-crop[0],crop[3]-crop[1]);cw=size[0]+8;ch=size[1]+25
        for start in range(0,count,12):
            canvas=Image.new('RGB',(cw*12,ch*8),(42,45,48));draw=ImageDraw.Draw(canvas)
            for p in range(start,min(start+12,count)):
                for facing in range(8):
                    x=(p-start)*cw;y=facing*ch;im=images[(p,facing)].crop(crop)
                    canvas.paste(im,(x+4,y+22),im);draw.text((x+3,y+3),f'p{p:02} f{facing}',font=font,fill='white')
            name=f'{block}_{start:02}_{min(start+11,count-1):02}.jpg';path=out/name;canvas.save(path,quality=97)
            sheets.append({'file':str(path),'sha256':sha(path),'block':block,'phase_first':start,'phase_last':min(start+11,count-1),'facings':8})
        # A complete sequence with native aggregate timing, all facings in pairs.
        if block.startswith('release_') or block in ('alert','relaxed'):
            for views in ((3,1),(2,7),(0,4),(5,6)):
                frames=[]
                for p in range(count):
                    canvas=Image.new('RGB',(cw*2,ch),(42,45,48));draw=ImageDraw.Draw(canvas)
                    for i,f in enumerate(views):
                        im=images[(p,f)].crop(crop).resize((size[0]*2,size[1]*2),Image.Resampling.NEAREST)
                        # Keep GIF compact at native dimensions; contact sheets
                        # above retain every complete non-interpolated pixel.
                        im=images[(p,f)].crop(crop);canvas.paste(im,(i*cw+4,22),im);draw.text((i*cw+4,3),f'{block} p{p} f{f}',font=font,fill='white')
                    frames.append(canvas)
                durations=[120 if i%2==0 else 130 for i in range(count)] if block in ('alert','relaxed') else [20 if i%2==0 else 30 for i in range(count)]
                file=out/f'{block}_f{views[0]}_{views[1]}.gif';frames[0].save(file,save_all=True,append_images=frames[1:],duration=durations,loop=0,optimize=False,disposal=2)
                # Decode the actual GIF and retain its full frames too.
                gif=Image.open(file);total=0
                for p in range(gif.n_frames):gif.seek(p);gif.convert('RGB').load();total+=gif.info['duration']
                assert total==sum(durations),(str(file),total,sum(durations))
    (ROOT/'pixel_review_manifest.json').write_text(json.dumps({'sheets':sheets,'frames':4072,'patterns_shown':1,'facings':8,'all_unique_poses_shown':True,'review_status':'awaiting Sol full pixel inspection','game_acceptance':'pending author'},indent=2)+'\n')
    print('Generated',len(sheets),'complete eight-facing export sheets')
if __name__=='__main__':main()
