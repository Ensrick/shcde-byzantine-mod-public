"""R64: extend only the descending stroke of the approved R63b full action.

Complete source clip plus a bounded complete-pose blend, not a new hand pose.
The original source keys and all upswing samples from 42 onward are unchanged.
"""
from pathlib import Path
import sys, json, math, hashlib
import bpy, numpy as np
from mathutils import Vector

H = Path(__file__).resolve().parent
P = H.parent/'design_r63'
sys.path.insert(0, str(P))
import clearance
marker = "cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())"
assert clearance.code.count(marker) == 1
x = {'__file__':str(P/'melee.py'), '__name__':'r64_source_replay'}
exec(compile(clearance.code.split(marker)[0],str(P/'melee.py'),'exec'),x)
assert x['ACTION']=='uppercut'
O=Path('D:/CodexArt/shcde-mameluke-design/design_r64');O.mkdir(parents=True,exist_ok=True)
source_pose=x['pose'];env=x['env']
target=next(k for k in x['keys'] if k['frame']==42)
target_torso=list(target['torso'])+[0]*(5-len(target['torso']))

def weight(f):
    # Existing contact at 28. Complete low finish at 34, smoothly rejoin the
    # unmodified source before its approved drop-to-upswing segment at 42.
    if not 28 < f < 42:return 0.
    u=(f-28)/6 if f<=34 else (42-f)/8
    return u*u*(3-2*u)

def pose(f):
    w=weight(f)
    if not w:return source_pose(f)
    blend=lambda a,b:[v*(1-w)+t*w for v,t in zip(a,b)]
    torso=blend(env['catmull'](x['TORSO'],f),target_torso)
    head=blend(env['catmull'](x['HEAD'],f),target['head'])
    controls=blend(env['clamp'](env['catmull'](x['CTRL'],f)),target['controls'])
    seat=env['apply_body'](f,torso,head)
    env['set_arm'](env['clamp'](controls))
    x['sabre'].matrix_world=(x['rig'].matrix_world@x['rig'].pose.bones['hand_r'].matrix)@x['sabre_rel']
    x['update_patch']();bpy.context.view_layer.update();return seat

x['pose']=pose

def capture():
    rig=x['rig'];sabre=x['sabre'];horse=x['horse']
    return dict(rig=[list(r) for r in rig.matrix_world],sabre=[list(r) for r in sabre.matrix_world],
        rider={b.name:[list(r) for r in b.matrix_basis] for b in rig.pose.bones},
        horse={b.name:[list(r) for r in b.matrix_basis] for b in horse.pose.bones},
        hand=[list(r) for r in rig.matrix_world@rig.pose.bones['hand_r'].matrix],
        patch=np.array([v.co[:] for v in x['patch'].data.vertices]),evaluated_patch=x['surface'](x['patch'])[0])

def main():
    rows=[];motion=[];preserved=[]
    tip=max(x['sabre'].data.vertices,key=lambda v:v.co.x).co.copy()
    for f in range(72):
        source_pose(f);base=capture();base_tip=x['sabre'].matrix_world@tip
        pose(f);actual=capture();row=x['checks'](f);rows.append(row)
        assert not row['native_arm_guard_failures'] and not row['sabre_surface_intersections'],row
        if f<=28 or f>=42:
            diff=max(float(np.max(np.abs(np.array(actual[k])-np.array(base[k])))) for k in ('rig','sabre','hand','patch'))
            diff=max(diff,max(float(np.max(np.abs(np.array(actual['rider'][n])-np.array(v)))) for n,v in base['rider'].items()))
            assert diff<1e-6,(f,diff)
            preserved.append(dict(frame=f,max_error=diff))
        actual_tip=x['sabre'].matrix_world@tip
        motion.append(dict(frame=f,blend=weight(f),original_tip=list(base_tip),candidate_tip=list(actual_tip)))
        if f%12==0:print('## R64 checks',f,flush=True)
    result=dict(source='R63b complete downward blow + author-approved uppercut',
        modification='Smooth complete-pose blend toward the existing frame-42 low drop only between frames 28 and 42; includes native torso, clavicle/pelvis travel and seated-leg compensation.',
        unchanged_upswing_frames=[42,71],checks=rows,unchanged_source_samples=preserved,tip_samples=motion,
        author_review='pending downswing; upswing approved separately',installed=False)
    (H/'checks.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    mode=x['MODE']
    if mode=='check':return
    cfg=json.loads((x['R']/'art/hoplite/sprites/sprite_config.json').read_text(encoding='utf-8'))
    x['rs'].setup_render(cfg,8);x['rs'].setup_lights(cfg,'hoplite-b')
    scene=x['scene'];scene.render.threads=2;scene.render.use_motion_blur=False;scene.render.use_border=False
    cam=x['gk'].ensure_camera('Mameluke_R64_Downswing')
    views={'right':((0,-.02,1.35),(1,0,-.16),3.9),'front_right':((0,-.02,1.35),(.72,.7,-.24),3.9)}
    frames=[int(s) for s in x['OPT'].get('frames','28+34+38+42').split('+')] if mode=='probe' else list(range(0,72,2))
    bow=bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow'];saved=bow.data
    pre={k:set(b.name for b in getattr(bpy.data,k)) for k in ('meshes','materials','images')}
    x['rb'].use_model(bow,'bow','cavalry')
    for f in frames:
        pose(f)
        for v,(target,d,ortho) in views.items():
            x['gk'].aim_camera(cam,Vector(target),d,ortho)
            folder=O/mode/v;folder.mkdir(parents=True,exist_ok=True)
            x['gk'].render_png(cam,folder/f'p{f:03d}.png',(640,640))
        print('## R64 render',f,flush=True)
    bow.data=saved
    for kind in pre:
        blocks=getattr(bpy.data,kind)
        for b in [b for b in blocks if b.name not in pre[kind] and 'gear_model' in b]:blocks.remove(b)
    assert bow.data==saved
    for n,digest in x['protected'].items():assert x['c'].mesh_hash(bpy.data.objects[n])==digest,n
    print('## R64 finished',mode,flush=True)

if __name__=='__main__':main()
