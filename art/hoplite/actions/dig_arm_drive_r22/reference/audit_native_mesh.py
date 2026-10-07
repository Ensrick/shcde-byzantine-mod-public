"""Read-only all-native-frame R22 mesh crossing receipt, same scoped helpers."""
import bpy,json,math,sys,hashlib
from pathlib import Path
from mathutils import Vector
REPO=Path(__file__).resolve().parents[5];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import validate_cycle as checks
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];scene=bpy.context.scene
candidate=Path(bpy.data.filepath);fps=scene.render.fps/scene.render.fps_base
start,end=int(scene.frame_start),int(scene.frame_end)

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
                    meta.append({'object':name,'loop_triangle_id':t.index,'polygon_id':t.polygon_index,'vertices':list(t.vertices)})
        finally:eo.to_mesh_clear()
    return meta

def key(meta):return meta['object']+':'+','.join(str(x) for x in sorted(meta['vertices']))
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

aggregates={};frames=[];source_skin={};skin_seen={};pair_first_last={};new_skin_first_last={};last_progress=0
for frame in range(start,end+1):
    scene.frame_set(frame);bpy.context.view_layer.update()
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
            compact={'crossing_pairs':crossing,'skin_crossing_triangles':len(ids),'mesh_pair_counts':counts}
            row['pairs'][label]=compact
            if crossing:
                evidence={'frame':frame,'t':row['t'],'mesh_crossing_bounds_world_m':bounds,'mesh_pair_counts':counts}
                if label not in pair_first_last:pair_first_last[label]={'first':evidence}
                pair_first_last[label]['last']=evidence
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
for label,entries in skin_seen.items():
    source_vertices=set(v for m in source_skin.get(label,{}).values() for v in m['vertices'])
    classified=[]
    for identity,e in entries.items():
        e['in_source_crossing_set']=identity in source_skin.get(label,{})
        e['shares_vertex_with_source_crossing_skin']=bool(source_vertices.intersection(e['triangle']['vertices']))
        classified.append(e)
    skin_receipt[label]={'source_skin_triangles':list(source_skin.get(label,{}).values()),'unique_crossing_skin_triangles':len(entries),
        'new_skin_triangle_count':sum(not e['in_source_crossing_set'] for e in classified),
        'new_nonadjacent_skin_triangle_count':sum(not e['in_source_crossing_set'] and not e['shares_vertex_with_source_crossing_skin'] for e in classified),
        'triangles':classified}
out={'scope':'All native integer frames using R22 validate_cycle.evaluated_triangles distal=True selection and overlap_report narrow phase. Same source inherited sleeve/skin boundaries retained. Source-adjacent IDs do not certify concealment or appearance; surface crossings do not measure depth or detect nesting. No scene saved.',
    'candidate':candidate.resolve().relative_to(REPO).as_posix(),'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'frame_start':start,'frame_end':end,'frames_checked':len(frames),'fps':fps,
    'aggregates':aggregates,'skin_identity_receipt':skin_receipt,'first_last_crossing_coordinates':pair_first_last,'first_last_new_skin_coordinates':new_skin_first_last,'frames':frames}
(HERE/'r22_native_mesh_audit.json').write_text(json.dumps(out,indent=2))
print('MESH_TOTALS',json.dumps(aggregates),flush=True)
print('SKIN_ID_TOTALS',json.dumps({k:{n:v for n,v in r.items() if n!='triangles'} for k,r in skin_receipt.items()}),flush=True)
print('FIRST_LAST_NEW_SKIN',json.dumps(new_skin_first_last),flush=True)
