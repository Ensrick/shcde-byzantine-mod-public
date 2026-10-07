"""Review the exact compiled-selector trace using finished native sprite pixels."""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent; REPO=HERE.parents[2]
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p): return json.loads(Path(p).read_text())

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,required=True);args=ap.parse_args();root=args.root
    contract=read(HERE/'playback_contract.json');trace=read(root/'playback_trace.json')
    palette=read(HERE.parent/'review/team_palette_r64/native_palette.json')
    red=np.array(next(c['rgb'] for c in palette['colours'] if c['index']==1))
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',15)
    views=((3,'Front'),(1,'Side'),(2,'Quarter'),(7,'Rear'))
    sources={}; audit=[]; bbox=None
    for action,spec in contract['actions'].items():
        folder=root/'pattern_1'/'finished'/action;man=read(folder/'frames.json')
        for rec in man['frames']:
            image=np.array(Image.open(folder/rec['image']).convert('RGBA'))
            mask=np.array(Image.open(folder/rec['mask']).convert('RGBA'))
            assert np.array_equal(image[:,:,3],mask[:,:,3]),rec['key']
            assert mask[:,:,0].any(),rec['key']
            box=Image.fromarray(image).getbbox();assert box
            assert 0<box[0]<box[2]<384 and 0<box[1]<box[3]<384,('canvas clipping',rec['key'],box)
            bbox=box if bbox is None else (min(bbox[0],box[0]),min(bbox[1],box[1]),max(bbox[2],box[2]),max(bbox[3],box[3]))
            a=mask[:,:,:1]/255
            image[:,:,:3]=np.rint(image[:,:,:3]*((1-a)+a*red)).clip(0,255).astype(np.uint8)
            sources[(action,rec['phase']-1,rec['facing'])]=Image.fromarray(image)
        audit.append({'action':action,'frames':len(man['frames']),'mask_alpha_exact':True,'canvas_clipping':False,
            'source_sha256':spec['source_sha256'],'render_evaluated_pose_max_error':max(r['render_evaluated_pose_error'] for r in man['frames'])})
    crop=(bbox[0]-8,bbox[1]-8,bbox[2]+8,max(250,bbox[3]+8))
    # One crop and pivot for every pose/action; retain approved 85% world size.
    scale=1.7;size=(round((crop[2]-crop[0])*scale),round((crop[3]-crop[1])*scale))
    cw=size[0]+16;ch=size[1]+46
    def cell(action,phase,facing,label):
        frame=Image.new('RGB',(cw,ch),(42,45,48));d=ImageDraw.Draw(frame)
        d.text((8,6),label,font=font,fill='white')
        im=sources[(action,phase,facing)].crop(crop).resize(size,Image.Resampling.NEAREST)
        frame.paste(im,(8,35),im);return frame
    def grid(row):
        frame=Image.new('RGB',(cw*2,ch*2),(42,45,48))
        for i,(facing,name) in enumerate(views):
            frame.paste(cell(row['action'],row['phase'],facing,f"{name} / {row['action']} {row['phase']+1}"),(i%2*cw,i//2*ch))
        return frame
    join_checks=[]
    for outgoing,incoming,name in (('chop','sweep','chop_to_sweep'),('sweep','chop','sweep_to_chop')):
        def poses(action):return sorted(read(root/'pattern_1'/'raw'/action/'poses.json')['poses'],key=lambda r:r['p'])
        sequence=[poses(outgoing)[-1]]+poses(name)+[poses(incoming)[0]]
        maximum=0;translation=0
        for left,right in zip(sequence,sequence[1:]):
            for bone,mat in left['basis'].items():
                a=np.array(mat);b=np.array(right['basis'][bone])
                ar=a[:3,:3]/np.linalg.norm(a[:3,:3],axis=0);br=b[:3,:3]/np.linalg.norm(b[:3,:3],axis=0)
                angle=float(np.degrees(np.arccos(np.clip((np.trace(ar.T@br)-1)/2,-1,1))))
                maximum=max(maximum,angle)
                translation=max(translation,float(np.linalg.norm(a[:3,3]-b[:3,3])))
        assert maximum<3 and translation<.001,('guard transition jumps',name,maximum,translation)
        join_checks.append({'join':name,'max_bone_step_degrees':maximum,'max_local_translation_m':translation,'passed':True})
    outputs=[]
    for action in ('chop','sweep','pair'):
        rows=[r for r in trace['samples'] if r['cycle']<4 and (action=='pair' or r['action']==action)]
        frames=[grid(r) for r in rows]
        durations=[20 if i%2==0 else 30 for i in range(len(frames))] # GIF centisecond quantization, exact aggregate 40 fps.
        path=root/f'melee_{action}_40fps.gif'
        frames[0].save(path,save_all=True,append_images=frames[1:],duration=durations,loop=0,optimize=False,disposal=2)
        decoded=Image.open(path);assert decoded.n_frames==len(rows)
        total=0
        for i in range(decoded.n_frames):decoded.seek(i);total+=decoded.info['duration']
        assert total==len(rows)*25,(action,total)
        outputs.append({'file':path.name,'sha256':sha(path),'frames':len(rows),'duration_ms':total})
        if action=='pair':
            # Decode the actual GIF, not an independent re-render: all 184
            # phases in four views, including both complete guard transitions.
            thumb_size=(round(decoded.width*.5),round(decoded.height*.5))
            for start in range(0,decoded.n_frames,8):
                sheet=Image.new('RGB',(thumb_size[0]*4,thumb_size[1]*2),(42,45,48))
                for j,index in enumerate(range(start,min(start+8,decoded.n_frames))):
                    decoded.seek(index)
                    sheet.paste(decoded.convert('RGB').resize(thumb_size,Image.Resampling.NEAREST),(j%4*thumb_size[0],j//4*thumb_size[1]))
                sheet.save(root/f'decoded_pair_{start+1:03d}_{min(start+8,decoded.n_frames):03d}.png')
        if action!='pair':
            # Every phase in a contact sheet; use strips to inspect fast-cut neighborhoods.
            thumbs=[cell(r['action'],r['phase'],1,f"{action} {r['phase']+1}/{len(rows)}") for r in rows]
            for start in range(0,len(thumbs),16):
                subset=thumbs[start:start+16];sheet=Image.new('RGB',(cw*8,ch*2),(42,45,48))
                for j,im in enumerate(subset):sheet.paste(im,(j%8*cw,j//8*ch))
                sheet.save(root/f'{action}_phases_{start+1:02d}_{start+len(subset):02d}.jpg',quality=95)
            # Source pose changes locate the largest rotational neighborhoods for pixel review.
            poses=read(root/'pattern_1'/'raw'/action/'poses.json')['poses'];poses=sorted(poses,key=lambda r:r['p'])
            steps=[]
            for left,right in zip(poses,poses[1:]):
                worst=(0,'')
                for bone,mat in left['basis'].items():
                    a=np.array(mat)[:3,:3];b=np.array(right['basis'][bone])[:3,:3]
                    # Normalize basis axes; original rig may carry constant scale.
                    a=a/np.linalg.norm(a,axis=0);b=b/np.linalg.norm(b,axis=0)
                    angle=float(np.degrees(np.arccos(np.clip((np.trace(a.T@b)-1)/2,-1,1))))
                    if angle>worst[0]:worst=(angle,bone)
                steps.append({'phase':right['p']+1,'degrees':worst[0],'bone':worst[1]})
            next(r for r in audit if r['action']==action)['largest_rotation_steps']=sorted(steps,key=lambda r:r['degrees'],reverse=True)[:5]
    report={'status':'candidate_pending_author_review','native_pixels':True,'fps':40,'world_size':.85,
        'shared_crop':crop,'trace_sha256':sha(root/'playback_trace.json'),'outputs':outputs,'pixel_checks':audit,'guard_join_checks':join_checks,
        'installed':False,'live_game_test':'pending','agent_pixel_review':'pending'}
    (root/'review_receipt.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))
if __name__=='__main__':main()
