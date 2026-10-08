"""Bounded closer R32 start: native shoulder accommodation, original grips/caps."""
import bpy,json,sys,time,math,hashlib,itertools
from pathlib import Path
from mathutils import Vector,Matrix
H=Path(__file__).resolve().parent.parent;REPO=H.parents[3];PREV=H.parent/'dig_pose_r31'
sys.path.insert(0,str(H.parent/'dig_arm_push_r26'))
import build_cycle as d
import validate_cycle as checks
from arm_solver import wrist_decomp
SOURCE=H.parent/'dig_r20/out/key/p14.blend';EXPECTED='98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def vec(v):return [float(q) for q in v]
if Path(bpy.data.filepath).resolve()!=SOURCE.resolve() or sha(SOURCE)!=EXPECTED:raise ValueError('Unchanged p14 required')
seedpath=PREV/'out/start_probe.json';native=PREV/'out/start_probe.blend';pinned='c107797e35e94d50a381d8f0b09d8fdcae14129a38c1ae29f37b37171c0cff4f'
if sha(native)!=pinned:raise ValueError('R31 seed changed')
seed=json.loads(seedpath.read_text(encoding='utf-8'));pb,W,solver=d.pb,d.W,d.solver
for n,rows in seed['basis'].items():pb[n].matrix_basis=Matrix(rows)
bpy.context.view_layer.update();oldT=Matrix(seed['shovel_world']);oldTip=oldT@Vector((0,0,1.3));pelvis=(W@pb['pelvis'].matrix).translation.copy();inward=pelvis-oldTip;inward.z=0;inward.normalize()
guide={s:(W@pb['lowerarm_'+s].matrix).translation.copy() for s in 'lr'}
START=time.monotonic();counts={};rejections=[];mesh_tests=0;selected=None;known_left_rejects=set()
def count(n):counts[n]=counts.get(n,0)+1
def circle(s,target,T,proxy):
    S=(W@pb['upperarm_'+s].matrix).translation
    try:C,r,u=solver._circle(s,S,target.translation)
    except ValueError:return []
    g=Vector((0,0,-1));g-=u*g.dot(u);g.normalize();w=u.cross(g).normalized();out=[]
    for phi in range(-180,180,3):
        E=C+r*(g*math.cos(math.radians(phi))+w*math.sin(math.radians(phi)))
        a=wrist_decomp(s,S,E,target.translation,target.to_3x3(),solver.axes[s],T.to_3x3().col[2])
        if a is None:continue
        a['elbow_flexion']=180-math.degrees((S-E).angle(target.translation-E))
        margin=min(min(a[n]-solver.bounds[s][n][0],solver.bounds[s][n][1]-a[n]) for n in ['supination','extension','deviation_radial'])
        if margin<.5 or not solver.bounds[s]['elbow_flexion'][0]<=a['elbow_flexion']<=solver.bounds[s]['elbow_flexion'][1]:continue
        diagnostic=proxy(s,S,E,target.translation)
        score=(E-guide[s]).length+max(0,.02-diagnostic['torso'])*5+max(0,.05-diagnostic['shield'])*5
        out.append((score,E,a,diagnostic,margin))
    return sorted(out,key=lambda q:q[0])
def meshes():
    torso=checks.evaluated_triangles(['Byzantine_Quilted_Cuirass'],d.rig);shield=checks.evaluated_triangles(['Byzantine_Left_Forearm_Shield'],d.rig)
    return {s+'_'+n:checks.overlap_report(checks.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+s.upper()],d.rig,s,distal=True),o)['narrow_phase'] for s in 'lr' for n,o in [('cuirass',torso),('shield',shield)]}
for distance in (.15,.12,.18):
    T=oldT@Matrix.Rotation(math.radians(-10),4,'Z');T.translation+=inward*distance;tip=T@Vector((0,0,1.3));target={s:T@d.G[s] for s in 'lr'};G=d.G['l'].copy();G.translation.z-=.255;target['l']=T@G
    for lp,ld in [(15,15),(0,25),(0,35),(-15,25),(15,35),(30,25),(-15,35),(30,35),(0,15),(-15,15),(15,25),(30,15)]:
        if time.monotonic()-START>55 or selected:break
        p={**seed['params'],'shoulder_l':lp,'shoulder_drop_l':ld,'roll':-10,'tip':vec(tip)};d.body(p,legs=True);proxy=d.clearance_factory();choices={s:circle(s,target[s],T,proxy) for s in 'lr'}
        if not all(choices.values()):count('original_wrist_branch');continue
        for lc,rc in itertools.product(choices['l'][:6],choices['r'][:4]):
            if time.monotonic()-START>55:break
            left_signature=(lp,ld,distance,*[round(q,5) for q in lc[1]])
            if left_signature in known_left_rejects:continue
            d.body(p,legs=True);solver.previous_applied_twist={}
            try:
                for s,c in [('l',lc),('r',rc)]:solver.apply(s,target[s],c[1])
            except ValueError as ex:count('native_apply');continue
            d.shovel.matrix_world=T;bpy.context.view_layer.update();mesh=meshes();mesh_tests+=1
            if any(any(q[n] for n in ['crossing','coplanar_overlap','touching']) for q in mesh.values()):
                count('actual_mesh_contact')
                if any(mesh['l_'+n][k] for n in ['cuirass','shield'] for k in ['crossing','coplanar_overlap','touching']):known_left_rejects.add(left_signature)
                if len(rejections)<12:rejections.append({'params':p,'mesh':mesh,'elbows':{'l':vec(lc[1]),'r':vec(rc[1])}})
                continue
            gaze=d.look_at({'tip':tip},T);arms={}
            for s,c in [('l',lc),('r',rc)]:
                S=(W@pb['upperarm_'+s].matrix).translation;E=(W@pb['lowerarm_'+s].matrix).translation;Hm=W@pb['hand_'+s].matrix
                a=wrist_decomp(s,S,E,Hm.translation,Hm.to_3x3(),solver.axes[s],T.to_3x3().col[2]);a.update(elbow_flexion=180-math.degrees((S-E).angle(Hm.translation-E)),full_contact_error=checks.matrix_error(Hm,target[s]),wrist_margin_deg=c[4]);arms[s]=a
            selected={'params':p,'arms':arms,'gaze_error_deg':gaze,'combined_skin_sleeve_pairs':mesh,'point_volume_diagnostic':{'l':lc[3],'r':rc[3]},'translation_world_m':vec(inward*distance),'inward_translation_m':distance,'source_tip_m':vec(oldTip),'actual_tip_m':vec(tip),'pelvis_world_m':vec(pelvis),'hip_tip_distance_before_m':Vector((oldTip.x-pelvis.x,oldTip.y-pelvis.y,0)).length,'hip_tip_distance_after_m':Vector((tip.x-pelvis.x,tip.y-pelvis.y,0)).length,'source_scene':native.relative_to(REPO).as_posix(),'source_scene_sha256':pinned,'source_seed_sha256':sha(seedpath),'basis':{n:[vec(q) for q in pb[n].matrix_basis] for n in d.BASE},'shovel_world':[vec(q) for q in T],'shield_world':[vec(q) for q in d.shield.matrix_world]}
            for o in (d.rig,d.shovel,d.soil,d.shield):o.animation_data_clear()
            d.soil.hide_render=True;bpy.context.scene.frame_start=bpy.context.scene.frame_end=1;bpy.context.preferences.filepaths.save_version=0;out=H/'out/closer_start.blend'
            if out.exists():raise RuntimeError('Fresh output required')
            bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True);selected.update(scene=out.relative_to(REPO).as_posix(),sha256=sha(out))
            (H/'out/closer_start.json').write_text(json.dumps(selected,indent=2)+'\n',encoding='utf-8');break
    if selected:break
summary={'pass':selected is not None,'seconds':time.monotonic()-START,'counts':counts,'native_mesh_tests':mesh_tests,'selected':None if selected is None else {n:selected[n] for n in ['params','scene','sha256','arms','inward_translation_m']},'first_mesh_rejections':rejections}
(H/'out/start_fit_summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8');print('R32_START_DONE',json.dumps({k:v for k,v in summary.items() if k!='first_mesh_rejections'}),flush=True)
if not selected or sha(SOURCE)!=EXPECTED:raise ValueError('Start incomplete or source changed')
