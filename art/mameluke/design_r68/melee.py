"""Independent saber upswing: intact approved stroke with complete low preparation."""
from pathlib import Path
import sys,json,hashlib,importlib.util
import bpy,numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent
source=H.parent/'design_r65/melee.py'
spec=importlib.util.spec_from_file_location('protected_r65',source)
r65=importlib.util.module_from_spec(spec);spec.loader.exec_module(r65)
x=r65.x;env=r65.env;source_pose=r65.source_pose
O=Path('D:/CodexArt/shcde-mameluke-design/design_r68');O.mkdir(parents=True,exist_ok=True)
FRAMES=52
x['FRAMES']=FRAMES;x['O']=O
p0=r65.params(0);p42=r65.params(44)
source_approval=json.loads((H.parent/'design_r63/AUTHOR_UPSWING_APPROVAL_2026-10-08.json').read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(source_approval['scene'])==source_approval['scene_sha256']
def pose(f):
    f=f%FRAMES
    if f>=24:return source_pose(44+f-24)
    t=f/24;w=t*t*(3-2*t);p=(1-w)*p0+w*p42
    phase=44*w
    seat=env['apply_body'](phase,list(p[7:12]),list(p[12:]))
    env['set_arm'](env['clamp'](list(p[:7])))
    x['sabre'].matrix_world=(x['rig'].matrix_world@x['rig'].pose.bones['hand_r'].matrix)@x['sabre_rel']
    x['update_patch']();bpy.context.view_layer.update();return seat
x['pose']=pose;r65.pose=pose
capture=r65.capture

def local_check():
    frames=sorted(set(list(np.arange(0,24.5,.5))+list(np.arange(24,29.25,.25))))
    rows=[]
    for f in frames:pose(f);rows.append(x['checks'](float(f)))
    failed=[r for r in rows if r['native_arm_guard_failures'] or r['sabre_surface_intersections']]
    (H/'local_preparation_checks.json').write_text(json.dumps(dict(samples=rows,failed=failed,recipe_sha256=sha(__file__),prior_failed_source_phase=42.5,new_entry_source_phase=44,source_scene_unchanged=True),indent=2),encoding='utf-8')
    assert not failed,failed
    print('## R68 preparation correction',len(rows),'samples clear',flush=True)

def main():
    rows=[];protected=[]
    for f in np.arange(0,FRAMES+.5,.5):
        pose(f);row=x['checks'](float(f));rows.append(row)
        if 24<=f<52:
            want=capture();source_pose(44+f-24);actual=capture()
            diff=max(float(np.max(np.abs(np.array(want[k])-np.array(actual[k])))) for k in ('rig','sabre','hand','patch'))
            diff=max(diff,max(float(np.max(np.abs(np.array(want['rider'][n])-np.array(v)))) for n,v in actual['rider'].items()))
            protected.append(dict(frame=float(f),source_phase=44+float(f)-24,max_error=diff));assert diff<1e-6
        if f%12==0:print('## R68 checked',f,flush=True)
    failed=[r for r in rows if r['native_arm_guard_failures'] or r['sabre_surface_intersections']]
    result=dict(action='single_saber_upswing',recipe_sha256=sha(__file__),fps=40,frames=FRAMES,
        source_approval=source_approval,checks=rows,failed_samples=failed,unchanged_upswing_samples=protected,
        preparation='Complete bounded pose blend from source ready stance to clear source44; same coordinated horse-clock phase',
        author_review='pending new complete-action preparation; existing strike separately approved',installed=False)
    (H/'checks.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    assert not failed,failed
    for n,digest in x['protected'].items():assert x['c'].mesh_hash(bpy.data.objects[n])==digest,n
    assert sha(source_approval['scene'])==source_approval['scene_sha256']
    print('## R68 complete',len(rows),'checks;',len(protected),'exact approved strike samples',flush=True)
    if x['MODE']!='check':render(x['MODE'])
def render(mode):
    cfg=json.loads((x['R']/'art/hoplite/sprites/sprite_config.json').read_text(encoding='utf-8'))
    x['rs'].setup_render(cfg,8);x['rs'].setup_lights(cfg,'hoplite-b')
    scene=x['scene'];scene.render.threads=2;scene.render.use_motion_blur=False;scene.render.use_border=False
    cam=x['gk'].ensure_camera('Mameluke_R68_Downward_Cut')
    views={'right':((0,-.02,1.35),(1,0,-.16),3.9),'front_right':((0,-.02,1.35),(.72,.7,-.24),3.9)}
    frames=[int(s) for s in x['OPT'].get('frames','0+8+16+24+30+36+42+48+52').split('+')] if mode=='probe' else list(range(0,FRAMES,2))
    bow=bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow'];saved=bow.data
    pre={k:set(b.name for b in getattr(bpy.data,k)) for k in ('meshes','materials','images')}
    x['rb'].use_model(bow,'bow','cavalry')
    for f in frames:
        pose(f)
        for v,(target,d,ortho) in views.items():
            x['gk'].aim_camera(cam,Vector(target),d,ortho)
            folder=O/mode/v;folder.mkdir(parents=True,exist_ok=True)
            x['gk'].render_png(cam,folder/f'p{f:03d}.png',(640,640))
        print('## R68 rendered',f,flush=True)
    bow.data=saved
    for kind in pre:
        blocks=getattr(bpy.data,kind)
        for b in [b for b in blocks if b.name not in pre[kind] and 'gear_model' in b]:blocks.remove(b)
    assert bow.data==saved
    print('## R68 render finished',mode,flush=True)

if __name__=='__main__':
    if x['MODE']=='local':local_check()
    else:main()
