"""Read-only all-native-frame R26 audit, same immutable R23 mesh selection.

Run headlessly on the pinned saved candidate; no scene or core file is saved.
Topology adjacency and bone weights do not establish rendered visibility.
"""
import bpy,json,math,sys,hashlib,argparse
from pathlib import Path
from mathutils import Matrix,Vector
REPO=Path(__file__).resolve().parents[5];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import validate_cycle as checks
from contact_path import contact_matrix,scalar_at
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];scene=bpy.context.scene
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--candidate',required=True)
parser.add_argument('--recipe',required=True)
parser.add_argument('--checks','--check-report',dest='checks',required=True)
parser.add_argument('--out',required=True)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
def owned_path(value):
    path=Path(value)
    path=(REPO/path).resolve() if not path.is_absolute() else path.resolve()
    if not path.is_relative_to((HERE.parent/'out').resolve()):
        raise ValueError('Candidate and frozen inputs must be in R26 out/')
    return path
candidate=owned_path(args.candidate);recipe_path=owned_path(args.recipe)
receipt_path=owned_path(args.checks)
output_path=Path(args.out)
output_path=(REPO/output_path).resolve() if not output_path.is_absolute() else output_path.resolve()
if output_path not in {(HERE/'native_mesh_audit_r26.json').resolve(),
                       (HERE.parent/'out'/'native_mesh_c.json').resolve(),
                       (HERE.parent/'out'/'native_mesh_d.json').resolve()}:
    raise ValueError('R26 audit owns only its isolated reference report or scoped C/D out report')
if candidate!=Path(bpy.data.filepath).resolve():raise ValueError('CLI candidate is not the loaded Blender scene')
if output_path.exists():raise ValueError('Preserve the previous report before repeating an audit')
recipe_bytes=recipe_path.read_bytes();recipe=json.loads(recipe_bytes)
receipt_bytes=receipt_path.read_bytes();receipt=json.loads(receipt_bytes)
protected_paths=[HERE.parent/'contact_path.py',HERE.parent/'validate_cycle.py',HERE.parent/'arm_solver.py']
protected_bytes={p:p.read_bytes() for p in protected_paths}
source_path=(HERE.parent/recipe['baseline']).resolve()
source_key_path=(HERE.parent/recipe['baseline_dump']).resolve()
source_hash=hashlib.sha256(source_path.read_bytes()).hexdigest()
key_bytes=source_key_path.read_bytes();key_hash=hashlib.sha256(key_bytes).hexdigest()
source_key=json.loads(key_bytes)
fps=scene.render.fps/scene.render.fps_base
start,end=int(scene.frame_start),int(scene.frame_end)
candidate_hash=hashlib.sha256(candidate.read_bytes()).hexdigest()
expected_frames=round(float(recipe['duration'])*fps)+1
if start!=1 or end!=expected_frames or abs(fps-float(recipe['fps']))>1e-8:
    raise ValueError('Loaded action coverage does not match the frozen recipe')
if (receipt['candidate_sha256']!=candidate_hash
        or not receipt['mechanical_checks_passed'] or receipt['failures']
        or not receipt['protected_assets']['passed'] or receipt['sample_count']!=2*expected_frames-1
        or receipt['source_sha256']!='98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4'
        or receipt['source_key_sha256']!='ed9d8f1e6946272c1230e3b117bb00da70a01df418c56f7c333e7ed8bb34cac6'):
    raise ValueError('Missing matching full/half saved-scene source-preservation receipt')
if source_hash!=receipt['source_sha256'] or key_hash!=receipt['source_key_sha256']:
    raise ValueError('Protected source or key does not match mechanical receipt')
if not recipe.get('body_locked_cycle'):
    raise ValueError('This audit expects the requested whole-cycle locked R26 body')
if len(receipt['samples'])!=2*expected_frames-1:
    raise ValueError('Mechanical receipt is missing individual contact-travel samples')
for sample in receipt['samples']:
    target_slide=scalar_at(recipe['knots'],sample['time_seconds'],'slide_l')
    if abs(sample['left_slide_m']-target_slide)>1e-10:
        raise ValueError('Frozen recipe and saved full/half left-contact travel disagree')
# Preserve the mechanical result separately from mesh/visual acceptance.
# Native mesh measurement never turns a failed motion into an accepted action.
if receipt['maxima']['endpoint_basis_matrix_error']['value']>receipt['tolerances']['endpoint_matrix']:
    raise ValueError('Source first/last pose was not preserved by matching receipt')
if receipt['maxima']['endpoint_shovel_matrix_error']['value']>receipt['tolerances']['endpoint_matrix']:
    raise ValueError('Source first/last tool was not preserved by matching receipt')
def file_receipt(path):
    return {'path':path.resolve().relative_to(REPO).as_posix(),
            'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}

fingers=[n for n in source_key['basis'] if n.startswith(('thumb','index','middle','ring','pinky'))]
body_names=['root','pelvis','spine_01','spine_02','spine_03']
if not fingers or any(n not in rig.pose.bones for n in fingers+body_names):
    raise ValueError('Missing or empty protected finger/body bone selection')
shovel=bpy.data.objects['B3_Shovel']
native_invariants=checks.Metrics()
native_slide_rows=[]
W=rig.matrix_world.copy()

def measure_native_invariants(frame,t):
    """Independently remeasure the planned contact travel and exact body/fingers."""
    slide=scalar_at(recipe['knots'],t,'slide_l')
    row={'frame':frame,'t':t,'left_slide_m':slide,'hands':{}}
    for side in 'lr':
        actual=shovel.matrix_world.inverted() @ (W @ rig.pose.bones['hand_'+side].matrix)
        expected=contact_matrix(Matrix(source_key['hand_rel'][side]),side,slide)
        pos,rotation,matrix=checks.matrix_error(actual,expected)
        native_invariants.upper('hand_position_error_m',pos,2e-5,frame,side)
        native_invariants.upper('hand_rotation_error_deg',rotation,.02,frame,side)
        native_invariants.maximum('hand_matrix_error',matrix,frame,side)
        row['hands'][side]={'position_error_m':pos,'rotation_error_deg':rotation,
                            'relative_wrist_translation_m':list(actual.translation)}
    for name in fingers:
        _,_,error=checks.matrix_error(rig.pose.bones[name].matrix_basis,Matrix(source_key['basis'][name]))
        native_invariants.upper('finger_local_basis_error',error,2e-6,frame,name)
    for name in body_names:
        _,_,error=checks.matrix_error(rig.pose.bones[name].matrix_basis,Matrix(source_key['basis'][name]))
        native_invariants.upper('locked_body_local_basis_error',error,2e-5,frame,name)
    native_slide_rows.append(row)

def triangle_metadata(names,side):
    """Mirror helper face order, retaining evaluated native triangle identities."""
    dg=bpy.context.evaluated_depsgraph_get();W=rig.matrix_world
    S=(W @ rig.pose.bones['upperarm_'+side].matrix).translation
    E=(W @ rig.pose.bones['lowerarm_'+side].matrix).translation
    axis=(E-S).normalized();length=(E-S).length;meta=[]
    for name in names:
        o=bpy.data.objects[name];eo=o.evaluated_get(dg);me=eo.to_mesh()
        try:
            me.calc_loop_triangles();world=[eo.matrix_world @ v.co for v in me.vertices]
            groups={g.name:g.index for g in o.vertex_groups};required=['upperarm_'+side,'lowerarm_'+side,'hand_'+side]
            ids={groups[n] for n in required if n in groups};lower={groups[n] for n in required[1:] if n in groups}
            keep=set()
            for v,co in zip(me.vertices,world):
                arm_weight=sum(g.weight for g in v.groups if g.group in ids);lower_weight=sum(g.weight for g in v.groups if g.group in lower)
                distal=lower_weight>.35 or (co-S).dot(axis)>length*.65
                if arm_weight>.8 and distal:keep.add(v.index)
            for t in me.loop_triangles:
                if all(i in keep for i in t.vertices):
                    mean_weights={n:sum(next((g.weight for g in me.vertices[i].groups if g.group==groups[n]),0)
                                        for i in t.vertices)/3 for n in required if n in groups}
                    lower_vertices=sum(sum(g.weight for g in me.vertices[i].groups if g.group in lower)>.35
                                       for i in t.vertices)
                    meta.append({'object':name,'loop_triangle_id':t.index,'polygon_id':t.polygon_index,'vertices':list(t.vertices),
                                 'mean_arm_bone_weights':mean_weights,
                                 'forearm_or_hand_weighted_vertex_count_gt_035':lower_vertices,
                                 'dominant_arm_bone':max(mean_weights,key=mean_weights.get)})
        finally:eo.to_mesh_clear()
    return meta

def key(meta):return meta['object']+':'+','.join(str(x) for x in sorted(meta['vertices']))
prior_path=HERE.parent.parent/'dig_deep_drive_r23'/'reference'/'r23_native_mesh_audit.json'
prior=json.loads(prior_path.read_text())
prior_skin={label:{key(e['triangle']):e['triangle'] for e in record['triangles']}
            for label,record in prior['skin_identity_receipt'].items()}
previous_path=HERE.parent.parent/'dig_lever_r24'/'reference'/'r24_native_mesh_audit.json';previous=json.loads(previous_path.read_text())
if previous['candidate_sha256']!='33b6e8f6c3547f1290d8f71758a582770917ab9358e6abcf2f077fc6e3f532aa':
    raise ValueError('Recovery comparison receipt is not pinned R24 G')
previous_skin={label:{key(e['triangle']):e for e in record['triangles']}
               for label,record in previous['skin_identity_receipt'].items()}
def crossing_details(arm,other,meta):
    ids={};counts={};bounds={}
    for ia,ib in arm['tree'].overlap(other['tree']):
        aa=[arm['verts'][i] for i in arm['faces'][ia]];bb=[other['verts'][i] for i in other['faces'][ib]]
        if checks.triangle_pair_kind(aa,bb)!='crossing':continue
        m=meta[ia];name=m['object'];counts[name]=counts.get(name,0)+1
        if name=='Male_Peasant_Arms':ids[key(m)]=m
        if name not in bounds:bounds[name]={'minimum':[math.inf]*3,'maximum':[-math.inf]*3}
        for p in aa:
            for j in range(3):bounds[name]['minimum'][j]=min(bounds[name]['minimum'][j],p[j]);bounds[name]['maximum'][j]=max(bounds[name]['maximum'][j],p[j])
    return ids,counts,bounds

aggregates={};frames=[];source_skin={};skin_seen={};pair_first_last={};new_skin_first_last={};peak_evidence={}
for frame in range(start,end+1):
    scene.frame_set(frame);bpy.context.view_layer.update()
    measure_native_invariants(frame,(frame-start)/fps)
    torso=checks.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig)
    shield=checks.evaluated_triangles(['Byzantine_Left_Forearm_Shield'],rig)
    row={'frame':frame,'t':(frame-start)/fps,'pairs':{}}
    for side in 'lr':
        names=['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+side.upper()]
        arm=checks.evaluated_triangles(names,rig,side,distal=True);meta=triangle_metadata(names,side)
        if len(meta)!=len(arm['faces']):raise ValueError('metadata/helper order mismatch')
        for pair,other in [('cuirass',torso),('shield',shield)]:
            label=side+'_'+pair;report=checks.overlap_report(arm,other);ids,counts,bounds=crossing_details(arm,other,meta)
            if sum(counts.values())!=report['narrow_phase']['crossing']:raise ValueError('crossing audit mismatch')
            if frame==start:source_skin[label]=ids.copy()
            a=aggregates.setdefault(label,{'crossing_pairs_total':0,'frames_with_crossings':0,'maximum_pairs':0,'maximum_frame':None,'mesh_pair_counts_total':{}})
            crossing=report['narrow_phase']['crossing'];a['crossing_pairs_total']+=crossing
            if crossing:a['frames_with_crossings']+=1
            if crossing>a['maximum_pairs']:a['maximum_pairs']=crossing;a['maximum_frame']=frame
            for n,c in counts.items():a['mesh_pair_counts_total'][n]=a['mesh_pair_counts_total'].get(n,0)+c
            source_vertices=set(v for m in source_skin.get(label,{}).values() for v in m['vertices'])
            new_ids={identity:m for identity,m in ids.items() if identity not in source_skin.get(label,{})}
            compact={'crossing_pairs':crossing,'skin_crossing_triangles':len(ids),'mesh_pair_counts':counts,
                     'new_skin_triangles':len(new_ids),
                     'new_nonadjacent_skin_triangles':sum(not source_vertices.intersection(m['vertices']) for m in new_ids.values()),
                     'new_forearm_or_hand_weighted_skin_triangles':sum(m['forearm_or_hand_weighted_vertex_count_gt_035']>0 for m in new_ids.values()),
                     'narrow_phase':report['narrow_phase']}
            row['pairs'][label]=compact
            if crossing:
                evidence={'frame':frame,'t':row['t'],'mesh_crossing_bounds_world_m':bounds,'mesh_pair_counts':counts}
                if label not in pair_first_last:pair_first_last[label]={'first':evidence}
                pair_first_last[label]['last']=evidence
                if label not in peak_evidence or crossing>peak_evidence[label]['crossing_pairs']:
                    peak_evidence[label]={'crossing_pairs':crossing,**evidence}
            for identity,m in ids.items():
                entry=skin_seen.setdefault(label,{}).setdefault(identity,{'triangle':m,'first_frame':frame,'last_frame':frame,'frames':0})
                entry['last_frame']=frame;entry['frames']+=1
                if identity not in source_skin.get(label,{}):
                    evidence={'frame':frame,'t':row['t'],'skin_crossing_bounds_world_m':bounds.get('Male_Peasant_Arms')}
                    if label not in new_skin_first_last:new_skin_first_last[label]={'first':evidence}
                    new_skin_first_last[label]['last']=evidence
    frames.append(row)
    if (frame-start)%30==0:print('MESH_PROGRESS',frame,end,flush=True)

skin_receipt={}
for label in aggregates:
    entries=skin_seen.get(label,{})
    source_vertices=set(v for m in source_skin.get(label,{}).values() for v in m['vertices'])
    classified=[]
    for identity,e in entries.items():
        e['in_source_crossing_set']=identity in source_skin.get(label,{})
        e['shares_vertex_with_source_crossing_skin']=bool(source_vertices.intersection(e['triangle']['vertices']))
        e['in_prior_r23_crossing_set']=identity in prior_skin.get(label,{})
        e['in_prior_r24_G_crossing_set']=identity in previous_skin.get(label,{})
        classified.append(e)
    skin_receipt[label]={'source_skin_triangles':list(source_skin.get(label,{}).values()),'unique_crossing_skin_triangles':len(entries),
        'new_skin_triangle_count':sum(not e['in_source_crossing_set'] for e in classified),
        'new_nonadjacent_skin_triangle_count':sum(not e['in_source_crossing_set'] and not e['shares_vertex_with_source_crossing_skin'] for e in classified),
        'new_forearm_or_hand_weighted_skin_triangle_count':sum(not e['in_source_crossing_set'] and e['triangle']['forearm_or_hand_weighted_vertex_count_gt_035']>0 for e in classified),
        'new_since_r23_skin_triangle_count':sum(not e['in_prior_r23_crossing_set'] for e in classified),
        'new_since_r24_G_skin_triangle_count':sum(not e['in_prior_r24_G_crossing_set'] for e in classified),
        'triangles':classified}
comparison={}
for label in aggregates:
    old=previous_skin.get(label,{})
    old_new={identity:e for identity,e in old.items() if not e['in_prior_r23_crossing_set']}
    seen=skin_seen.get(label,{})
    removed=[e['triangle'] for identity,e in old_new.items() if identity not in seen]
    retained=[e['triangle'] for identity,e in old_new.items() if identity in seen]
    comparison[label]={'G_new_since_R23_triangles':len(old_new),
                       'removed_G_new_triangles':removed,'removed_G_new_triangle_count':len(removed),
                       'retained_G_new_triangles':retained,'retained_G_new_triangle_count':len(retained)}
def windows(label,field):
    result=[];current=None
    for row in frames:
        count=row['pairs'][label][field]
        if count:
            if current is None:current={'first_frame':row['frame'],'last_frame':row['frame'],'start_t':row['t'],'end_t':row['t'],'maximum':count,'peak_frame':row['frame'],'peak_t':row['t']}
            else:
                current['last_frame']=row['frame'];current['end_t']=row['t']
                if count>current['maximum']:current.update({'maximum':count,'peak_frame':row['frame'],'peak_t':row['t']})
        elif current is not None:result.append(current);current=None
    if current is not None:result.append(current)
    return result
if len(frames)!=expected_frames or hashlib.sha256(candidate.read_bytes()).hexdigest()!=candidate_hash:
    raise ValueError('Missing native coverage or candidate changed during audit')
if recipe_path.read_bytes()!=recipe_bytes or receipt_path.read_bytes()!=receipt_bytes:
    raise ValueError('Frozen recipe/check receipt changed during audit')
if any(p.read_bytes()!=content for p,content in protected_bytes.items()):
    raise ValueError('Contact path or anatomy/triangle helpers changed during audit')
if source_key_path.read_bytes()!=key_bytes or hashlib.sha256(source_path.read_bytes()).hexdigest()!=source_hash:
    raise ValueError('Protected source/key changed during audit')
new_skin_failures=[{'pair':label,'new_skin_triangle_count':r['new_since_r24_G_skin_triangle_count'],
                    'triangles':[e for e in r['triangles'] if not e['in_prior_r24_G_crossing_set']]}
                   for label,r in skin_receipt.items() if r['new_since_r24_G_skin_triangle_count']]
out={'schema':'hoplite_r26_native_mesh_audit/1',
    'scope':f'All {expected_frames} native integer frames using unchanged R23 distal selection and R26 validate_cycle triangle narrow phase. No scene saved.',
    'candidate':candidate.resolve().relative_to(REPO).as_posix(),'candidate_sha256':candidate_hash,'frame_start':start,'frame_end':end,'frames_checked':len(frames),'fps':fps,
    'receipts':{'matching_reopened_full_half_checks':file_receipt(receipt_path),
                'derived_from_immutable_r23_audit':file_receipt(HERE.parent.parent/'dig_deep_drive_r23'/'reference'/'audit_native_mesh.py'),
                'immutable_r23_skin_history':file_receipt(prior_path),
                'previous_r24_G_mesh_audit':file_receipt(previous_path),
                'frozen_candidate_recipe':file_receipt(recipe_path),
                'audit_script':file_receipt(Path(__file__)),
                'triangle_helpers':file_receipt(HERE.parent/'validate_cycle.py'),
                'contact_path':file_receipt(HERE.parent/'contact_path.py'),
                'frozen_anatomy_solver':file_receipt(HERE.parent/'arm_solver.py')},
    'baseline_skin_set':'Candidate first-frame topology; matching pinned reopened receipt establishes exact approved p14 first/last poses and protected meshes/rests. Mechanical and visual acceptance remain separate.',
    'matching_reopened_mechanical_checks_passed':receipt['mechanical_checks_passed'],
    'matching_reopened_failures':receipt['failures'],
    'no_new_skin_beyond_R24_G':not new_skin_failures,'new_skin_gate_failures':new_skin_failures,
    'native_protected_invariants':{'passed':not native_invariants.failures,
        'maxima':native_invariants.maxima,'failures':native_invariants.failures,
        'finger_bone_count':len(fingers),'locked_body_bones':body_names,
        'coverage':'Original full right contact; left source orientation/radial offset with only the frozen scalar axial travel; all source finger local bases and root/pelvis/spine local bases at every native frame.',
        'samples':native_slide_rows},
    'ready_for_review':False,
    'source_asset':{'path':'art/hoplite/actions/dig_r20/out/key/p14.blend','sha256':receipt['source_sha256']},
    'source_key':{'path':'art/hoplite/review/dig_motion_r21/protected_baseline_key.json','sha256':receipt['source_key_sha256']},
    'aggregates':aggregates,'skin_identity_receipt':skin_receipt,'first_last_crossing_coordinates':pair_first_last,'first_last_new_skin_coordinates':new_skin_first_last,
    'comparison_to_R24_G':comparison,
    'peak_crossing_coordinates':peak_evidence,
    'crossing_windows':{label:windows(label,'crossing_pairs') for label in aggregates},
    'new_skin_windows':{label:windows(label,'new_skin_triangles') for label in aggregates},
    'new_nonadjacent_skin_windows':{label:windows(label,'new_nonadjacent_skin_triangles') for label in aggregates},
    'new_forearm_or_hand_weighted_skin_windows':{label:windows(label,'new_forearm_or_hand_weighted_skin_triangles') for label in aggregates},
    'frames':frames,
    'limitations':['Proximal65percent upper-arm surfaces and intended shoulder/tunic joins excluded exactly as immutable R23 selector.',
                   'All integer poses sampled; no half-frame mesh audit or intersample collision certification.',
                   'Crossing pairs use actual evaluated triangle edge tests after BVH candidates; coplanar/touching are separately recorded.',
                   'No penetration depth, complete nesting, garment thickness or rendered visibility test.',
                   'Shared source vertices establish topology adjacency only; forearm/hand labels use original bone weights, not visual exposure.',
                   'No universal collision-free, human-motion quality, author approval or game installation claim.']}
output_path.write_text(json.dumps(out,indent=2))
print('MESH_TOTALS',json.dumps(aggregates),flush=True)
print('SKIN_ID_TOTALS',json.dumps({k:{n:v for n,v in r.items() if n!='triangles'} for k,r in skin_receipt.items()}),flush=True)
print('FIRST_LAST_NEW_SKIN',json.dumps(new_skin_first_last),flush=True)
if native_invariants.failures:raise ValueError('Protected native contact/body/finger invariants failed; details preserved in report')
if new_skin_failures:raise ValueError('New evaluated skin crossings beyond pinned R24 G; details preserved in report')
print('NATIVE_MESH_NEW_SKIN_GATE_PASSED',flush=True)
