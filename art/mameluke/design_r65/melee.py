"""A single continuous descending saber cut with a separate tucked recovery.

Reuse complete native poses and the approved low backswing trajectory. Do not
pause/rebound at the mace contact, invent finger corrections or rewrite upswing.
"""
from pathlib import Path
import sys,json,math,hashlib,importlib.util
import bpy,numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent
previous=H.parent/'design_r64/melee.py'
spec=importlib.util.spec_from_file_location('mameluke_r64_preserved',previous)
r64=importlib.util.module_from_spec(spec);spec.loader.exec_module(r64)
x=r64.x;env=x['env'];source_pose=r64.source_pose
O=Path('D:/CodexArt/shcde-mameluke-design/design_r65');O.mkdir(parents=True,exist_ok=True)

def params(f):
    return np.concatenate((env['clamp'](env['catmull'](x['CTRL'],f)),env['catmull'](x['TORSO'],f),env['catmull'](x['HEAD'],f))).astype(float)

def derivative(f):return (params(f+.25)-params(f-.25))/.5

def hermite(a,b,va,vb,t,span):
    return (2*t**3-3*t*t+1)*a+(t**3-2*t*t+t)*span*va+(-2*t**3+3*t*t)*b+(t**3-t*t)*span*vb

p28=params(28);p42=params(42);p57=params(57);p0=params(0)
# The first stroke's real pre-contact direction, not its post-contact rebound.
v28=(params(28)-params(27.5))/.5
v42=derivative(42);v0=derivative(0)

def curve(f):
    f=f%72
    if f<=28:return params(f),f,'original preparation and descending entry'
    if f<34:
        t=(f-28)/6;w=t*t*(3-2*t)
        # Convex complete-pose blend replaces the rejected extrapolation.
        # Finish beyond the earlier front drop, at the actual low draw pose.
        return (1-w)*params(f)+w*params(44),None,'continuous cut past impact'
    if f<52:
        t=(f-34)/18;s=44+13*(t*t*(3-2*t))
        return params(s),s,'low draw-through into bottom of upswing'
    return hermite(p57,p0,np.zeros_like(p57),v0,(f-52)/20,20),None,'bend elbow and return to ready guard'

def pose(f):
    f=f%72
    if f<=28:return source_pose(f)
    p,_,_=curve(f)
    seat=env['apply_body'](f,list(p[7:12]),list(p[12:]))
    env['set_arm'](env['clamp'](list(p[:7])))
    x['sabre'].matrix_world=(x['rig'].matrix_world@x['rig'].pose.bones['hand_r'].matrix)@x['sabre_rel']
    x['update_patch']();bpy.context.view_layer.update();return seat

x['pose']=pose;x['O']=O
capture=r64.capture

def main():
    rows=[];motion=[]
    tip=max(x['sabre'].data.vertices,key=lambda v:v.co.x).co.copy()
    frames=sorted(set(list(range(73))+[f+.5 for f in range(24,54)]))
    for f in frames:
        pose(f);row=x['checks'](f);rows.append(row)
        _,s,phase=curve(f)
        motion.append(dict(frame=f,tip=list(x['sabre'].matrix_world@tip),source_phase=s,phase=phase))
        if f%12==0:print('## R65 checked',f,flush=True)
    fail=[r for r in rows if r['native_arm_guard_failures'] or r['sabre_surface_intersections']]
    integer={r['frame']:r for r in motion if int(r['frame'])==r['frame']}
    up_steps=[dict(frame=f,delta_z=integer[f]['tip'][2]-integer[f-1]['tip'][2]) for f in range(29,53) if integer[f]['tip'][2]>integer[f-1]['tip'][2]+.025]
    lowest=integer[28]['tip'][2];rebound=0.
    for f in range(29,53):
        z=integer[f]['tip'][2];lowest=min(lowest,z);rebound=max(rebound,z-lowest)
    result=dict(source='Native R63b full-body preparation, complete low positions and low backswing path; independent R65 single downward action/recovery.',
        recipe_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        checks=rows,motion=motion,failed_samples=fail,upward_steps_over_25mm=up_steps,
        down_travel_m=integer[28]['tip'][2]-integer[52]['tip'][2],max_premature_rise_m=rebound,
        source_files_modified=False,approved_upswing='Original R63b unchanged separate action',
        author_review='pending',installed=False,
        limitations='Discrete actual geometry crossings and native local arm guard; no continuous or universal anatomy guarantee.')
    (H/'checks.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('## R65 checks complete',len(rows),'failed',len(fail),'upward steps',up_steps,flush=True)
    assert not fail,fail
    # The approved low backswing itself has a 120 mm tip arc reversal.
    # Reject a larger rebound rather than requiring a literally monotone tip.
    assert rebound<.15,rebound
    assert result['down_travel_m']>.75,result['down_travel_m']
    for n,digest in x['protected'].items():assert x['c'].mesh_hash(bpy.data.objects[n])==digest,n
    if x['MODE']=='check':return
    render(x['MODE'])

def render(mode):
    cfg=json.loads((x['R']/'art/hoplite/sprites/sprite_config.json').read_text(encoding='utf-8'))
    x['rs'].setup_render(cfg,8);x['rs'].setup_lights(cfg,'hoplite-b')
    scene=x['scene'];scene.render.threads=2;scene.render.use_motion_blur=False;scene.render.use_border=False
    cam=x['gk'].ensure_camera('Mameluke_R65_Downward_Cut')
    views={'right':((0,-.02,1.35),(1,0,-.16),3.9),'front_right':((0,-.02,1.35),(.72,.7,-.24),3.9)}
    frames=[int(s) for s in x['OPT'].get('frames','24+28+32+36+44+52+60+68').split('+')] if mode=='probe' else list(range(0,72,2))
    bow=bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow'];saved=bow.data
    pre={k:set(b.name for b in getattr(bpy.data,k)) for k in ('meshes','materials','images')}
    x['rb'].use_model(bow,'bow','cavalry')
    for f in frames:
        pose(f)
        for v,(target,d,ortho) in views.items():
            x['gk'].aim_camera(cam,Vector(target),d,ortho)
            folder=O/mode/v;folder.mkdir(parents=True,exist_ok=True)
            x['gk'].render_png(cam,folder/f'p{f:03d}.png',(640,640))
        print('## R65 rendered',f,flush=True)
    bow.data=saved
    for kind in pre:
        blocks=getattr(bpy.data,kind)
        for b in [b for b in blocks if b.name not in pre[kind] and 'gear_model' in b]:blocks.remove(b)
    assert bow.data==saved
    print('## R65 render finished',mode,flush=True)

if __name__=='__main__':main()
