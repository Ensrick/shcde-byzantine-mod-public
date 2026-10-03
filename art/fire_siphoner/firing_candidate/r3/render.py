"""Complete firing cycles in unchanged production appearance; never save scene."""
import bpy,sys,json,hashlib,shutil
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;UNIT=HERE.parents[1];ART=UNIT.parent
sys.path[:0]=[str(UNIT/'finish_r1'),str(ART/'tools'),str(UNIT),str(UNIT/'carry_candidate')]
import finish_common,gear_kit as gk,fs_look,team_review_r22 as team
mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'candidate'
original=mode.startswith('original');reframe=mode.endswith('reframe')
draft=mode=='draft'
receipt=HERE.parent/'r2/receipt.json' if original else HERE/('motion_receipt.json' if draft else 'receipt.json')
r=json.loads(receipt.read_text());assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==r['candidate_sha256']
scene=bpy.context.scene;fs_look.review_render(scene,transparent=True)
scene.cycles.samples=12;scene.cycles.use_denoising=True
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for device in prefs.devices:device.use=device.type=='OPTIX'
scene.cycles.device='GPU';scene.render.threads_mode='FIXED';scene.render.threads=2
scene.render.use_persistent_data=True
team.apply('red');bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
if bpy.data.objects.get('Ground'):bpy.data.objects['Ground'].hide_render=True
cam=gk.three_quarter_camera(name='FS_Firing_Review_R3');root=HERE/'review'/('original' if original else 'draft' if draft else 'candidate_final')
views={'front':(0,1,-.12),'left':(-1,0,-.12),'right':(1,0,-.12),'rear':(0,-1,-.12),'quarter':(.7,1,-.20)}
records=[];rendered={}
for variant in ('middle','low','high','ready'):
    suffix='' if variant=='middle' else '_'+variant
    if (original or draft) and variant!='middle':continue
    hold='ready' if variant=='ready' else 'aim'+suffix
    timeline=[('rest_to_'+hold,1+2*i) for i in range(25)]+[(hold,1)]*8+[(hold+'_to_rest',1+2*i) for i in range(25)]
    useviews=views if variant=='middle' else {k:views[k] for k in ('right','quarter')}
    if reframe:useviews={k:v for k,v in useviews.items() if k in ('left','right')}
    for i,(label,frame) in enumerate(timeline):
        if draft and i not in (0,6,12,18,24,33,40,47,57):continue
        finish_common.pose(r,label,frame)
        for view,direction in useviews.items():
            folder=root/variant/view;folder.mkdir(parents=True,exist_ok=True)
            gk.aim_camera(cam,Vector((0,-.1,.9)),direction,2.7)
            path=folder/f'{i:03d}.png'
            size=(400 if view in ('left','right') else 280,340)
            key=(label,frame,view)
            if not reframe and not path.exists() and key in rendered:shutil.copy2(rendered[key],path)
            elif reframe or not path.exists():gk.render_png(cam,path,size)
            rendered[key]=path
            records.append({'variant':variant,'view':view,'index':i,'action':label,'source_frame':frame,'path':str(folder/f'{i:03d}.png'),'resolution':size})
        if i%12==0:print('REVIEW PROGRESS',mode,variant,i,len(timeline),flush=True)
    print('REVIEW COMPLETE',mode,variant,flush=True)
# Still comparison includes exact aim hold, not an arbitrary cycle frame.
for variant in (() if draft else ('low','middle','high')):
    label='aim' if variant=='middle' else 'aim_'+variant
    finish_common.pose(r,label,1)
    for view in ('right','quarter'):
        if reframe and view!='right':continue
        folder=root/'holds';folder.mkdir(parents=True,exist_ok=True)
        gk.aim_camera(cam,Vector((0,-.1,.9)),views[view],2.7)
        gk.render_png(cam,folder/f'{variant}_{view}.png',(480 if view=='right' else 360,440))
root.mkdir(parents=True,exist_ok=True)
if reframe:
    existing=json.loads((root/'frames.json').read_text());merged={(x['variant'],x['view'],x['index']):x for x in existing['frames']}
    merged.update({(x['variant'],x['view'],x['index']):x for x in records});records=list(merged.values())
(root/'frames.json').write_text(json.dumps({'source_sha256':r['candidate_sha256'],'views':views,'fps':20,'hold_seconds':.4,'frames':records,'framing':'Fixed world cameras; wider side-view aspect preserves complete nozzle, character scale and projection.'},indent=2)+'\n')
print('ALL REVIEWS COMPLETE',mode,flush=True)
