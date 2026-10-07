"""Package the complete native-pixel replacement at the dense selector's rate."""
import hashlib, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent;UNIT=HERE.parents[1]
ROOT=Path('D:/CodexArtReviews/sentinel_axe_varangian_r69')
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
fit=read(ROOT/'fitted.json')
palette=read(UNIT/'review/team_palette_r64/native_palette.json')
red=np.array(next(c['rgb'] for c in palette['colours'] if c['index']==1))
folder=ROOT/'pattern_1/finished/chop';manifest=read(folder/'frames.json')
views=((3,'Front'),(1,'Side'),(2,'Quarter'),(7,'Rear'))
images={};bbox=None
for rec in manifest['frames']:
    pixels=np.array(Image.open(folder/rec['image']).convert('RGBA'))
    mask=np.array(Image.open(folder/rec['mask']).convert('RGBA'))
    assert np.array_equal(pixels[:,:,3],mask[:,:,3]) and mask[:,:,0].any()
    box=Image.fromarray(pixels).getbbox();assert box
    assert 0<box[0]<box[2]<384 and 0<box[1]<box[3]<384,(rec['key'],box)
    bbox=box if bbox is None else (min(bbox[0],box[0]),min(bbox[1],box[1]),max(bbox[2],box[2]),max(bbox[3],box[3]))
    alpha=mask[:,:,:1]/255
    pixels[:,:,:3]=np.rint(pixels[:,:,:3]*((1-alpha)+alpha*red)).clip(0,255).astype(np.uint8)
    images[(rec['phase']-1,rec['facing'])]=Image.fromarray(pixels)
assert len(images)==256
trace=read(Path('D:/CodexArtReviews/sentinel_game_ready_r68/playback_trace.json'))
rows=[r for r in trace['samples'] if r['cycle']==0 and r['action']=='chop']
assert [r['phase'] for r in rows]==list(range(64))
crop=(bbox[0]-8,bbox[1]-8,bbox[2]+8,max(250,bbox[3]+8))
size=(round((crop[2]-crop[0])*1.7),round((crop[3]-crop[1])*1.7))
cw=size[0]+16;ch=size[1]+46;font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',15)
def cell(p,f,label):
    out=Image.new('RGB',(cw,ch),(42,45,48));d=ImageDraw.Draw(out);d.text((8,6),label,font=font,fill='white')
    im=images[(p,f)].crop(crop).resize(size,Image.Resampling.NEAREST);out.paste(im,(8,35),im);return out
def grid(p):
    out=Image.new('RGB',(cw*2,ch*2),(42,45,48))
    for i,(f,name) in enumerate(views):out.paste(cell(p,f,f'{name} / overhead {p+1}/64'),(i%2*cw,i//2*ch))
    return out
frames=[grid(r['phase']) for r in rows];gif=ROOT/'sentinel_varangian_overhead_40fps.gif'
frames[0].save(gif,save_all=True,append_images=frames[1:],duration=[20,30]*32,loop=0,optimize=False,disposal=2)
decoded=Image.open(gif);assert decoded.n_frames==64
duration=0
for p in range(64):decoded.seek(p);duration+=decoded.info['duration']
assert duration==1600
for f,name in views:
    for start in range(0,64,16):
        sheet=Image.new('RGB',(cw*8,ch*2),(42,45,48))
        for i,p in enumerate(range(start,start+16)):sheet.paste(cell(p,f,f'{name} {p+1}/64'),(i%8*cw,i//8*ch))
        sheet.save(ROOT/f'{name.lower()}_{start+1:02d}_{start+16:02d}.jpg',quality=95)
    # Larger native sprite details at guard, preparation, delivery and recovery.
    sheet=Image.new('RGB',(cw*8,ch*2),(42,45,48))
    for i,p in enumerate((0,8,16,24,28,32,36,40,44,48,50,52,54,56,60,63)):
        sheet.paste(cell(p,f,f'{name} {p+1}/64'),(i%8*cw,i//8*ch))
    sheet.save(ROOT/f'{name.lower()}_key_phases.jpg',quality=95)
report={'state':'candidate_pending_author_review','installed':False,'candidate_sha256':fit['candidate_sha256'],
    'source_sha256':fit['source_sha256'],'source_action':fit['source_action'],'source_interval':[25,73],
    'frames':64,'facings':[v[0] for v in views],'rendered_frames':256,'duration_ms':duration,'pose_hz':40,
    'appearance_scale':.85,'team':'approved deep red','pattern':'Chi Rho','shared_crop':crop,
    'mask_alpha_exact':True,'canvas_clipping':False,
    'render_evaluated_pose_max_error':max(r['render_evaluated_pose_error'] for r in manifest['frames']),
    'preview':str(gif),'preview_sha256':sha(gif),'agent_pixel_review':'pending',
    'clock':'Existing compiled R68 chop selector order only; this receipt supersedes its vertical source, not its frozen release approval.',
    'release_remaining':'Author review, update source freeze and regenerate both guard transitions, complete eight-facing/seven-pattern export, scoped release checks and deployment.'}
(ROOT/'review_receipt.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report))
