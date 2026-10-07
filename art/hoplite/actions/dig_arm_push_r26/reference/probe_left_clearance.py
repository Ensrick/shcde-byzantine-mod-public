"""Bounded read-only elbow-circle trials at pinned C skin-contact frames.

Run on approved p14, with no scene saves. Only the left elbow guide and its soft
weight vary. C body/girdle/tool/axial contact and every original hard bound stay.
"""
import bpy,json,hashlib,sys,time,math
from pathlib import Path
from mathutils import Matrix,Vector

HERE=Path(__file__).resolve().parent;H=HERE.parent;REPO=H.parents[3]
sys.path.insert(0,str(H))
import build_cycle as b
import validate_cycle as c
from contact_path import contact_matrix

recipe_path=H/'out'/'cycle_c.json';recipe_bytes=recipe_path.read_bytes()
b.P=json.loads(recipe_bytes)
motion_path=H/'out'/'probe_left_motion_c.json';motion_bytes=motion_path.read_bytes()
motion=json.loads(motion_bytes)
candidate=H/'out'/'hoplite_arm_push_r26_c.blend'
candidate_hash=hashlib.sha256(candidate.read_bytes()).hexdigest()
receipt_path=H/'out'/'reopened_checks_c.json';receipt_bytes=receipt_path.read_bytes()
receipt=json.loads(receipt_bytes)
if receipt['candidate_sha256']!=candidate_hash or not receipt['mechanical_checks_passed']:
    raise ValueError('Missing mechanically passing pinned C candidate')
if len(motion)!=109 or abs(motion[42]['t']-.7)>1e-8:
    raise ValueError('Captured motion rows are not full C timing')
immutable_paths=[H/'arm_solver.py',H/'contact_path.py',H/'validate_cycle.py',H/'build_cycle.py']
immutable_bytes={p:p.read_bytes() for p in immutable_paths}
if Path(bpy.data.filepath).resolve()!=(H/b.P['baseline']).resolve():
    raise ValueError('Probe must start on approved p14, never candidate-resave')
prior_path=H.parent/'dig_lever_r24'/'reference'/'r24_native_mesh_audit.json'
prior=json.loads(prior_path.read_text())
if prior['candidate_sha256']!='33b6e8f6c3547f1290d8f71758a582770917ab9358e6abcf2f077fc6e3f532aa':
    raise ValueError('Missing pinned R24 G crossing set')
allowed={tuple(sorted(e['triangle']['vertices'])) for e in prior['skin_identity_receipt']['l_cuirass']['triangles']}
native_triangles={tuple(sorted(t.vertices)):t.index for t in bpy.data.objects['Male_Peasant_Arms'].data.loop_triangles}
if not native_triangles:
    bpy.data.objects['Male_Peasant_Arms'].data.calc_loop_triangles()
    native_triangles={tuple(sorted(t.vertices)):t.index for t in bpy.data.objects['Male_Peasant_Arms'].data.loop_triangles}

def hash_receipt(p,data=None):
    return {'path':p.resolve().relative_to(REPO).as_posix(),
            'sha256':hashlib.sha256(data if data is not None else p.read_bytes()).hexdigest()}

def contacts(torso):
    arm=c.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_L'],b.rig,'l',distal=True)
    skin_count=arm['selection'][0]['selected_triangles'];skins={};counts={'skin_pairs':0,'sleeve_pairs':0}
    for ia,ib in arm['tree'].overlap(torso['tree']):
        a=[arm['verts'][i] for i in arm['faces'][ia]];d=[torso['verts'][i] for i in torso['faces'][ib]]
        if c.triangle_pair_kind(a,d)!='crossing':continue
        if ia<skin_count:
            ids=tuple(sorted(arm['faces'][ia]));skins[ids]=native_triangles[ids];counts['skin_pairs']+=1
        else:counts['sleeve_pairs']+=1
    return counts | {'skin_ids':sorted(skins.values()),
                     'new_skin_ids':sorted(v for ids,v in skins.items() if ids not in allowed)}

def restore_full_c(frame):
    t=(frame-1)/b.P['fps'];p=b.sample(t);b.body(p)
    T=b.tool_transform(p);b.shovel.matrix_world=T
    # Reapply both native elbow-circle solutions from the captured C generator
    # receipt. That guarantees each independent trial starts from the same rig.
    b.solver.previous_applied_twist={}
    for side in 'lr':
        row=motion[frame-1]['arms'][side]
        Mh=T @ contact_matrix(b.G[side],side,p['slide_l'])
        b.solver.apply(side,Mh,Vector(row['elbow']))
    b.look_at(p,T);bpy.context.view_layer.update()
    return p,T

def native_left_guide(p,T):
    # Read current source shoulder transform without permitting any shoulder edit.
    shoulder=(b.W @ b.pb['upperarm_l'].matrix).translation
    # Current upper rotation reflects C's fitted elbow. The base guide used by
    # the builder is the original body/clavicle FK before either arm fit.
    return shoulder

started=time.monotonic();rows=[];timed_out=False
frames=list(range(8,16))+list(range(86,91))
for frame in frames:
    p,T=restore_full_c(frame)
    baseline_basis={n:bone.matrix_basis.copy() for n,bone in b.pb.items()}
    original_R={n:bone.matrix_basis.copy() for n,bone in b.pb.items() if n.endswith('_r')}
    torso=c.evaluated_triangles(['Byzantine_Quilted_Cuirass'],b.rig)
    baseline_contacts=contacts(torso)
    # Recompute the exact original guide from untouched p14/body FK.
    b.body(p)
    current=b.W @ b.pb['upperarm_l'].matrix
    lift_weight=math.exp(-((p['t']-b.P.get('lift_time',1.75))/.45)**2)
    guide=current @ b.base_up['l'].inverted() @ b.base_E['l']
    guide+=Vector((0,-.04*lift_weight,0))
    for n,M in baseline_basis.items():b.pb[n].matrix_basis=M
    bpy.context.view_layer.update()
    b.solver.clearance=b.clearance_factory()
    b.solver.minimum_clearance={'torso':.02,'shield':.05}
    b.solver.preferred_clearance={'torso':.035,'shield':.075}
    Mh=T @ contact_matrix(b.G['l'],'l',p['slide_l'])
    previous=motion[frame-2]['arms']['l']
    native=motion[frame-1]['arms']['l']
    tangent=(Vector(native['wrist'])-Vector(native['shoulder'])).cross(Vector(native['elbow'])-Vector(native['shoulder'])).normalized()
    results=[]
    for offset in (-.03,-.02,-.01,.01,.02,.03):
        for weight in (10.,30.,60.,100.):
            if time.monotonic()-started>55:timed_out=True;break
            for n,M in baseline_basis.items():b.pb[n].matrix_basis=M
            bpy.context.view_layer.update()
            b.solver.guide_weight=weight
            trial={'offset_tangent_m':offset,'guide_weight':weight}
            try:
                E,anatomy=b.solver.solve('l',Mh,guide+tangent*offset,previous=previous)
                b.solver.previous_applied_twist={}
                b.solver.apply('l',Mh,E);bpy.context.view_layer.update()
                actual=b.shovel.matrix_world.inverted() @ (b.W @ b.pb['hand_l'].matrix)
                pos,rotation,_=c.matrix_error(actual,contact_matrix(b.G['l'],'l',p['slide_l']))
                if pos>2e-5 or rotation>.02:raise ValueError('Contact transform drift')
                Rerror=max(max(abs(b.pb[n].matrix_basis[r][q]-M[r][q]) for r in range(4) for q in range(4)) for n,M in original_R.items())
                if Rerror>2e-6:raise ValueError('Original right pose changed')
                trial.update({'feasible':True,'elbow':list(E),'anatomy':anatomy,
                    'hand_position_error_m':pos,'hand_rotation_error_deg':rotation,
                    'right_basis_error':Rerror,'contacts':contacts(torso)})
            except Exception as e:trial.update({'feasible':False,'error':str(e)})
            results.append(trial)
        if timed_out:break
    rows.append({'frame':frame,'t':p['t'],'circle_tangent_world':list(tangent),'baseline_contacts':baseline_contacts,'trials':results})
    print('LEFT_PROBE_FRAME',frame,len(results),flush=True)
    if timed_out:break
solutions=[]
for offset in (-.03,-.02,-.01,.01,.02,.03):
    for weight in (10.,30.,60.,100.):
        selection=[next((q for q in row['trials'] if q['offset_tangent_m']==offset and q['guide_weight']==weight),None) for row in rows]
        if len(rows)==len(frames) and all(q and q['feasible'] and not q['contacts']['new_skin_ids'] for q in selection):
            solutions.append({'offset_tangent_m':offset,'guide_weight':weight,
                'maximum_upperarm_rotation_step_deg':max(q['anatomy']['upperarm_rotation_step_deg'] for q in selection),
                'maximum_skin_pairs':max(q['contacts']['skin_pairs'] for q in selection),
                'maximum_sleeve_pairs':max(q['contacts']['sleeve_pairs'] for q in selection)})
if any(p.read_bytes()!=data for p,data in immutable_bytes.items()):
    raise ValueError('Core helper changed during captured probe; refuse stale recommendation')
if recipe_path.read_bytes()!=recipe_bytes or receipt_path.read_bytes()!=receipt_bytes:
    raise ValueError('Frozen C recipe/receipt changed')
out={'schema':'hoplite_r26_left_guide_probe/1','candidate':hash_receipt(candidate),
    'source':hash_receipt(Path(bpy.data.filepath)),'captured_motion':hash_receipt(motion_path,motion_bytes),
    'frozen_recipe':hash_receipt(recipe_path,recipe_bytes),'matching_checks':hash_receipt(receipt_path,receipt_bytes),
    'helpers':[hash_receipt(p,data) for p,data in immutable_bytes.items()],
    'elapsed_seconds':time.monotonic()-started,'timed_out':timed_out,'requested_frames':frames,
    'rows':rows,'viable_shared_guide_corrections':solutions,
    'scope':'Only left elbow guide signed local circle tangent offset and soft weight; original C shoulders/body/tool/full right pose/axial left contact and original solver hard bounds unchanged.',
    'limitations':['Independent trial previous orientation is captured C preceding frame; a connected rebuilt trajectory and full/half checks remain required.',
        'Actual evaluated skin/sleeve triangles use unchanged R23 distal selection; source/R24G contact identities are reported rather than discarded.',
        'Not a universal collision, visibility, garment join, human quality or author approval certificate.']}
(HERE/'probe_left_clearance.json').write_text(json.dumps(out,indent=2))
print('LEFT_PROBE_SHARED_SOLUTIONS',json.dumps(solutions),flush=True)
print('LEFT_PROBE_DONE',len(rows),time.monotonic()-started,flush=True)
