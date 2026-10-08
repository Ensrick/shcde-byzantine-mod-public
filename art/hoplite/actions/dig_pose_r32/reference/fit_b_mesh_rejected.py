"""Translate the frozen R31 tool toward its hips; refit only arms and gaze.

Run on protected p14. The physical solver is calibrated only from original p14;
the R31 basis supplies the body workspace and nearby elbow guides, not new caps.
Only owned fresh R32 candidates are saved. No interpolated motion is authored.
"""
import bpy,json,sys,time,math,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
H=Path(__file__).resolve().parent;REPO=H.parents[3];PREV=H.parent/'dig_pose_r31'
sys.path.insert(0,str(H.parent/'dig_arm_push_r26'))
import build_cycle as d
import validate_cycle as checks
SOURCE=H.parent/'dig_r20/out/key/p14.blend'
EXPECTED='98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if Path(bpy.data.filepath).resolve()!=SOURCE.resolve() or sha(SOURCE)!=EXPECTED:raise ValueError('Use unchanged p14')
H.joinpath('out').mkdir(exist_ok=True)
START=time.monotonic();pb,W,solver=d.pb,d.W,d.solver
def vec(v):return [float(q) for q in v]
def reset(seed):
    for n,rows in seed['basis'].items():pb[n].matrix_basis=Matrix(rows)
    d.shovel.matrix_world=Matrix(seed['shovel_world']);d.shield.matrix_world=Matrix(seed['shield_world'])
    bpy.context.view_layer.update()
def meshes():
    torso=checks.evaluated_triangles(['Byzantine_Quilted_Cuirass'],d.rig)
    shield=checks.evaluated_triangles(['Byzantine_Left_Forearm_Shield'],d.rig)
    return {s+'_'+n:checks.overlap_report(checks.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+s.upper()],d.rig,s,distal=True),o)['narrow_phase'] for s in 'lr' for n,o in [('cuirass',torso),('shield',shield)]}
results={};failures=[]
for phase,basename,pinned in [('start','start_probe','c107797e35e94d50a381d8f0b09d8fdcae14129a38c1ae29f37b37171c0cff4f'),('finish','probe_finish_constant','7dc64d478e8ec0e51b8c7fb4e6d98eca7a13f37374705e000cf70342fe442a06')]:
    native=PREV/'out'/f'{basename}.blend';seedpath=PREV/'out'/f'{basename}.json'
    if sha(native)!=pinned:raise ValueError('R31 checkpoint changed')
    seed=json.loads(seedpath.read_text(encoding='utf-8'));reset(seed)
    oldT=Matrix(seed['shovel_world']);oldTip=(oldT@Vector((0,0,1.30)))
    pelvis=(W@pb['pelvis'].matrix).translation.copy();inward=pelvis-oldTip;inward.z=0;inward.normalize()
    guides={s:(W@pb['lowerarm_'+s].matrix).translation.copy() for s in 'lr'}
    chosen=None
    for distance in (.15,.18,.12):
        T=oldT.copy();T.translation += inward*distance
        for guide_delta in (Vector((0,0,0)),Vector((0,0,-.08)),Vector((0,.08,-.04)),Vector((-.06,0,-.04)),Vector((.06,0,-.04))):
            if time.monotonic()-START>55:break
            # The broad R26 torso point-volume rejects all original-cap branches
            # in attempt A. Keep original anatomy caps, but select by the actual
            # evaluated equipment surfaces below; report the proxy separately.
            reset(seed);solver.clearance=None;solver.guide_weight=100;solver.selection_interior_margin_deg=.5;solver.previous_applied_twist={}
            try:
                arms={}
                for s in 'lr':
                    G=d.G[s].copy()
                    if s=='l':G.translation.z-=.255
                    Mh=T@G;E,a=solver.solve(s,Mh,guides[s]+guide_delta,previous=None);solver.apply(s,Mh,E)
                    a['full_contact_error']=checks.matrix_error(W@pb['hand_'+s].matrix,Mh);arms[s]=a
                d.shovel.matrix_world=T;bpy.context.view_layer.update();mesh=meshes()
                if any(any(q[n] for n in ['crossing','coplanar_overlap','touching']) for q in mesh.values()):raise ValueError('actual selected mesh contact')
                tip=T@Vector((0,0,1.30));gaze=d.look_at({'tip':tip},T)
                p={**seed['params'],'tip':vec(tip)}
                proxy=d.clearance_factory()
                diagnostic_proxy={s:proxy(s,(W@pb['upperarm_'+s].matrix).translation,(W@pb['lowerarm_'+s].matrix).translation,(W@pb['hand_'+s].matrix).translation) for s in 'lr'}
                chosen={'params':p,'arms':arms,'gaze_error_deg':gaze,'combined_skin_sleeve_pairs':mesh,'point_volume_diagnostic':diagnostic_proxy,
                    'translation_world_m':vec(inward*distance),'inward_translation_m':distance,'source_tip_m':vec(oldTip),'actual_tip_m':vec(tip),
                    'pelvis_world_m':vec(pelvis),'hip_tip_distance_before_m':Vector((oldTip.x-pelvis.x,oldTip.y-pelvis.y,0)).length,
                    'hip_tip_distance_after_m':Vector((tip.x-pelvis.x,tip.y-pelvis.y,0)).length,
                    'source_scene':native.relative_to(REPO).as_posix(),'source_scene_sha256':pinned,'source_seed_sha256':sha(seedpath),
                    'basis':{n:[vec(q) for q in pb[n].matrix_basis] for n in d.BASE},'shovel_world':[vec(q) for q in T],'shield_world':[vec(q) for q in d.shield.matrix_world]}
                for o in (d.rig,d.shovel,d.soil,d.shield):o.animation_data_clear()
                d.soil.hide_render=True;bpy.context.scene.frame_start=bpy.context.scene.frame_end=1;bpy.context.preferences.filepaths.save_version=0
                out=H/'out'/f'closer_{phase}.blend'
                if out.exists():raise RuntimeError('Refuse overwrite of frozen candidate')
                bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
                chosen.update(scene=out.relative_to(REPO).as_posix(),sha256=sha(out))
                (H/'out'/f'closer_{phase}.json').write_text(json.dumps(chosen,indent=2)+'\n',encoding='utf-8')
                results[phase]={'scene':chosen['scene'],'sha256':chosen['sha256'],'inward_m':distance,'tip':vec(tip),'arms':arms}
                print('R32_CLOSER_POSE',json.dumps(results[phase]),flush=True);break
            except ValueError as ex:
                failures.append({'phase':phase,'inward_m':distance,'guide_delta_m':vec(guide_delta),'reason':str(ex)})
        if chosen:break
    if not chosen:break
summary={'pass':len(results)==2,'scope':'Two static closer-hip poses only. Original contacts/caps/fingers and R31 body support retained. No path or author acceptance.','results':results,'rejected_trials':failures,'seconds':time.monotonic()-START,'source_changed':sha(SOURCE)!=EXPECTED}
(H/'out/fit_summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
print('R32_FIT_DONE',json.dumps(summary),flush=True)
if not summary['pass'] or summary['source_changed']:raise ValueError('Pair incomplete; retained diagnostic')
