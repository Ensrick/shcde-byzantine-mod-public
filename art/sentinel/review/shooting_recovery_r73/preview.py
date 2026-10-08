"""Decode and inspect the entire native-material source-preview cycle."""
import argparse,csv,hashlib,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;UNIT=HERE.parents[1]
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,required=True);ap.add_argument('--atlas',type=Path,required=True);a=ap.parse_args();root=a.root
    red=np.array(next(r['rgb'] for r in read(UNIT/'review/team_palette_r64/native_palette.json')['colours'] if r['index']==1))
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',14);images={};bbox=None;audits=[]
    def tint(colour,mask):
        c=np.array(colour.convert('RGBA'));m=np.array(mask.convert('RGBA'));assert np.array_equal(c[:,:,3],m[:,:,3])
        blend=m[:,:,:1]/255;c[:,:,:3]=np.rint(c[:,:,:3]*((1-blend)+blend*red)).clip(0,255).astype(np.uint8)
        return Image.fromarray(c)
    for block in ('draw_level','release_level','relaxed','alert','rest'):
        bankroot=root/'final' if block.startswith(('draw_','release_')) else root
        folder=bankroot/'pattern_1/finished'/block;man=read(folder/'frames.json')
        for row in man['frames']:
            im=tint(Image.open(folder/row['image']),Image.open(folder/row['mask']));box=im.getbbox()
            assert box and 0<box[0]<box[2]<384 and 0<box[1]<box[3]<384
            bbox=box if bbox is None else (min(box[0],bbox[0]),min(box[1],bbox[1]),max(box[2],bbox[2]),max(box[3],bbox[3]))
            images[(block,row['phase']-1,row['facing'])]=im
        audits.append({'block':block,'frames':len(man['frames']),'render_pose_error':max(r['render_evaluated_pose_error'] for r in man['frames']),'mask_alpha_equal':True,'clipping':False})
    crop=(bbox[0]-6,bbox[1]-6,bbox[2]+6,max(250,bbox[3]+6));size=(int((crop[2]-crop[0])*1.75),int((crop[3]-crop[1])*1.75));cw=size[0]+12;ch=size[1]+35
    def cell(im,label):
        out=Image.new('RGB',(cw,ch),(42,45,48));ImageDraw.Draw(out).text((6,6),label,font=font,fill='white')
        im=im.crop(crop).resize(size,Image.Resampling.NEAREST);out.paste(im,(6,28),im);return out
    views=((3,'Front'),(1,'Side'),(2,'Quarter'),(7,'Rear'))
    def grid(block,p):
        out=Image.new('RGB',(cw*2,ch*2),(42,45,48))
        for i,(f,label) in enumerate(views):out.paste(cell(images[(block,p,f)],f'{label}: {block} {p+1}'),(i%2*cw,i//2*ch))
        return out
    sequence=[('relaxed',0)]*12+[('draw_level',p) for p in range(57)]+[('draw_level',56)]*3+[('release_level',p) for p in range(69)]+[('relaxed',0)]*17
    # The 12 initial/16 final poses are context holds, outside native shot cadence.
    frames=[grid(block,p) for block,p in sequence];out=root/'shot_complete_40fps.gif'
    frames[0].save(out,save_all=True,append_images=frames[1:],duration=[20 if i%2==0 else 30 for i in range(len(frames))],loop=0,optimize=False,disposal=2)
    decoded=Image.open(out);durations=[];decoded_frames=[]
    for i in range(decoded.n_frames):decoded.seek(i);durations.append(decoded.info['duration']);decoded_frames.append(decoded.convert('RGB').copy())
    # GIF may merge truly identical context/aim holds; retain time and inspect all decoded frames.
    assert sum(durations)==3950,(len(frames),sum(durations))
    for start in range(0,len(decoded_frames),8):
        ts=(decoded.width//2,decoded.height//2);sheet=Image.new('RGB',(ts[0]*4,ts[1]*2),(42,45,48))
        for j,im in enumerate(decoded_frames[start:start+8]):sheet.paste(im.resize(ts,Image.Resampling.NEAREST),(j%4*ts[0],j//4*ts[1]))
        sheet.save(root/f'decoded_{start+1:03}_{min(start+8,len(decoded_frames)):03}.jpg',quality=96)
    for block in ('relaxed','alert','rest'):
        frames=[];count=15 if block=='rest' else 16
        for p in range(count):
            out=Image.new('RGB',(cw*4,ch*2),(42,45,48))
            for f in range(8):out.paste(cell(images[(block,p,f)],f'{block}: direction {f}'),(f%4*cw,f//4*ch))
            frames.append(out)
        frames[0].save(root/(block+'_eight_directions.gif'),save_all=True,append_images=frames[1:],duration=100,loop=0,optimize=False,disposal=2)
        frames[0].save(root/(block+'_eight_directions.png'))
        for start in range(0,count,4):
            ts=(frames[0].width//2,frames[0].height//2);sheet=Image.new('RGB',(ts[0]*2,ts[1]*2),(42,45,48))
            for j,im in enumerate(frames[start:start+4]):sheet.paste(im.resize(ts,Image.Resampling.NEAREST),(j%2*ts[0],j//2*ts[1]))
            sheet.save(root/f'{block}_phases_{start+1:02}_{min(start+4,count):02}.jpg',quality=96)
    # Before/after recovery proof uses actual installed atlas crops and saved pivots.
    atlas=read(a.atlas/'manifest.json');rows={int(r['slot']):r for r in csv.DictReader((a.atlas/'frames.tsv').open(),delimiter='\t') if r['alt']=='0'};pages={}
    def old(slot):
        r=rows[slot];page=int(r['page'])
        if page not in pages:pages[page]=(Image.open(a.atlas/atlas['pages'][page]['name']).convert('RGBA'),Image.open(a.atlas/atlas['pages'][page]['mask']).convert('RGBA'))
        c,m=pages[page];x,y,w,h=[int(r[k]) for k in ('x','y','w','h')];box=(x,c.height-y-h,x+w,c.height-y)
        im=tint(c.crop(box),m.crop(box));out=Image.new('RGBA',(384,384))
        dx=round(192-float(r['pivot_x'])*w);dy=round(240-(1-float(r['pivot_y']))*h)
        out.alpha_composite(im,(dx,dy));return out
    proof=Image.new('RGB',(cw*4,ch*2),(42,45,48))
    for i,(p,f) in enumerate(((5,1),(6,1),(7,1),(0,3))):
        oldSlot=384+p*8+f if i<3 else 1752
        proof.paste(cell(old(oldSlot),'Installed: '+('release '+str(p+1) if i<3 else 'idle/front only')),(i*cw,0))
        newp=(45,53,68,0)[i];block='release_level' if i<3 else 'relaxed'
        proof.paste(cell(images[(block,newp,f)],'Candidate: '+str(newp+1)),(i*cw,ch))
    proof.save(root/'recovery_before_after.png')
    draw=read(root/'final/pattern_1/draw_level_motion.json')['samples'];release=read(root/'final/pattern_1/release_level_motion.json')['samples'];idle=read(root/'probe_relaxed.json')['relaxed']['frames'][0]
    def angular(a,b):
        values=[]
        for n in a:
            x=np.array(a[n])[:3,:3];y=np.array(b[n])[:3,:3];x=x/np.linalg.norm(x,axis=0);y=y/np.linalg.norm(y,axis=0)
            values.append(float(np.degrees(np.arccos(np.clip((np.trace(x.T@y)-1)/2,-1,1)))))
        return max(values)
    baseline=read(root/'probe_draw_level.json')['draw_level']['frames'][-1]
    redJoin=angular(baseline['basis'],idle['basis']);greenJoin=angular(release[-1]['basis'],idle['basis'])
    matrixJoin=max(abs(np.array(release[-1]['basis'][n])-np.array(idle['basis'][n])).max() for n in idle['basis'])
    assert redJoin>40 and greenJoin<.1 and matrixJoin<2e-5,(redJoin,greenJoin,matrixJoin)
    assert all(r['frame']['arrow'] is None for r in release[45:])
    report={'state':'complete_level_source_preview_pending_author','source_hz':40,'native_shot_updates':129,'native_shot_s':3.225,
        'context_holds_s':.725,'gif_s':sum(durations)/1000,'decoded_frames':len(decoded_frames),'facings_shot':4,'idle_facings':8,
        'shield_pattern':1,'samples':audits,'baseline_idle_join_degrees':redJoin,'candidate_idle_join_degrees':greenJoin,'candidate_idle_join_matrix_error':float(matrixJoin),
        'arrow_hidden_at_native_release':True,'outputs':[{ 'file':p.name,'sha256':sha(p)} for p in root.glob('*.gif')],
        'installed':False,'author_review':'pending','remaining':'Other heights/alert-entry source previews and complete seven-pattern release export; corrected in-game acceptance.'}
    (root/'preview_receipt.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
