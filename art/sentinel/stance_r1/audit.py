import sys,json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'hoplite_body_candidate')]
import common as c,carry,review as r
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
manifest=json.loads((HERE/'manifest.json').read_text())
def curves(a):
    out={}
    for layer in a.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for f in bag.fcurves:
                    h=hashlib.sha256()
                    for attr in ['co','handle_left','handle_right']:
                        x=np.empty(len(f.keyframe_points)*2,dtype=np.float32);f.keyframe_points.foreach_get(attr,x);h.update(x.tobytes())
                    h.update(json.dumps([k.interpolation for k in f.keyframe_points]).encode());out[(f.data_path,f.array_index)]=h.hexdigest()
    return out
bpy.ops.wm.open_mainfile(filepath=str(c.CANDIDATE));base_geom={o.name:c.digest(c.mesh_state(o)) for o in bpy.data.objects if o.type=='MESH'}
base_curves={a.name:curves(a) for a in bpy.data.actions}
bpy.ops.wm.open_mainfile(filepath=str(HERE/'Sentinel_Carry_R1.blend'))
checks={'candidate_hash_matches':c.sha(HERE/'Sentinel_Carry_R1.blend')==manifest['candidate_sha256'],'all_mesh_data_and_mounts_unchanged':all(c.digest(c.mesh_state(bpy.data.objects[n]))==v for n,v in base_geom.items()),'original_actions_unchanged':all(curves(bpy.data.actions[n])==v for n,v in base_curves.items())}
allowed={(f'pose.bones["{n}"].rotation_quaternion',j) for n in carry.ARMS for j in range(4)}
for block in ['walk','run']:
    candidate=bpy.data.actions[manifest['actions'][block]]
    if block=='walk':original=bpy.data.actions['Sentinel_Walk']
    else:
        pin=json.loads((c.ART/'sentinel/gear/data/look2_run.json').read_text())
        with bpy.data.libraries.load(str(c.REPO/pin['source']),link=False) as (src,dst):dst.actions=['Sentinel_Run']
        original=dst.actions[0]
    old,new=curves(original),curves(candidate)
    changed={key for key in old.keys()|new.keys() if old.get(key)!=new.get(key)}
    checks[block+'_only_allowed_channels_changed']=changed<=allowed and bool(changed)
    checks[block+'_timing_unchanged']=list(original.frame_range)==list(candidate.frame_range)
assert all(checks.values()),checks
def tree(name,vertices=None):
    o=bpy.data.objects[name];ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles()
    if vertices is not None:assert len(me.vertices)==len(o.data.vertices)
    points=[ev.matrix_world@v.co for v in me.vertices]
    tris=[tuple(t.vertices) for t in me.loop_triangles if vertices is None or all(v in vertices for v in t.vertices)]
    assert tris,(name,len(vertices) if vertices else None)
    result=BVHTree.FromPolygons(points,tris,all_triangles=True);ev.to_mesh_clear();return result,len(tris)
arm=bpy.data.objects['Male_Peasant_Arms'];names={g.index:g.name for g in arm.vertex_groups}
selection={}
for side in 'lr':
    groups={'lowerarm_'+side,'hand_'+side}|{n for n in names.values() if n.endswith('_'+side) and any(n.startswith(p) for p in ['index','middle','ring','pinky','thumb'])}
    selection[side]={v.index for v in arm.data.vertices if len(v.groups) and names[max(v.groups,key=lambda g:g.weight).group] in groups}
    assert len(selection[side])>100
posing=r.unit.Posing();rows={}
for label,action_name in [('before','Sentinel_Walk'),('walk',manifest['actions']['walk']),('run',manifest['actions']['run'])]:
    action=bpy.data.actions[action_name];out=[]
    for i in (range(1) if label=='before' else range(64)):
        t=1+i*.5;carry.b1.ac.play(posing.rig,action);bpy.context.scene.frame_set(int(t),subframe=t%1)
        torso=[tree(n)[0] for n in ['Male_Peasant_Body','Byzantine_Quilted_Cuirass']]
        quiver=tree('Sentinel_Hip_Quiver')[0]
        row={'frame':t}
        for side in 'lr':
            arm_tree,count=tree('Male_Peasant_Arms',selection[side]);row[side]={'triangles':count,'torso_intersection_pairs':sum(len(arm_tree.overlap(tr)) for tr in torso),'quiver_intersection_pairs':len(arm_tree.overlap(quiver))}
        bow=bpy.data.objects['Sentinel_Bow_Low_Carry'];sock=posing.rig.matrix_world@posing.rig.pose.bones['hand_l'].matrix@carry.sg.fist_socket()
        row['bow_grip_miss_mm']=(bow.matrix_world@carry.sg.GRIP_CENTRE-sock.translation).length*1000
        out.append(row)
    rows[label]=out
audit={'saved_checks':checks,'selection_vertices':{s:len(v) for s,v in selection.items()},'sampled_intersections':rows,'scope':'Forearm/hand skin surfaces versus torso and quiver, 64 samples per candidate cycle. Upper-arm garment seams and intentional hand/bow contact excluded. Surface intersections do not prove continuous clearance or absence of containment.'}
(HERE/'audit.json').write_text(json.dumps(audit,indent=2))
for label,data in rows.items():print('##',label,'torso pairs max',max(sum(r[s]['torso_intersection_pairs'] for s in 'lr') for r in data),'quiver pairs max',max(sum(r[s]['quiver_intersection_pairs'] for s in 'lr') for r in data),'grip miss mm',max(r['bow_grip_miss_mm'] for r in data),flush=True)
print('## saved checks',checks,flush=True)
