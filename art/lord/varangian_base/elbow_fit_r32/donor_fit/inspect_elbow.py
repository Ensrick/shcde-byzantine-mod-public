"""Read-only actual R31 source arm armor joints, raw IDs and saved phases."""
import bpy,sys,json,hashlib
from pathlib import Path
from collections import Counter
import numpy as np
from mathutils import Vector
REPO=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
SOURCE=Path('C:/CodexArtBackups/lord-varangian/waist_connection_r31/fit_v2/Lord_R31_Flexible_Waist.blend')
SHA='6257c32855b2f5b8ddc4f5329e38a24316e66ee1a600fd2b4bf032b50b7a2112'
OUT=Path(sys.argv[-1]);OUT.mkdir(parents=True,exist_ok=False)
sys.path.insert(0,str(REPO/'art/tools'));import gear_kit as gk
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==SHA
rig=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
names=[f'Lord_R30_Scale_{role}_{side}' for side in ['l','r'] for role in ['upper','lower']]+[f'Lord_R26_Rigid_Bracer_{side}' for side in ['l','r']]+['Lord_R30_Original_Closed_Hands']
report=dict(status='READ-ONLY BASELINE; NO MODEL SAVE',source=str(SOURCE),sha256=SHA,meshes={},bones={},phases=[])
arrays={}
for side in ['l','r']:
    report['bones'][side]={n:dict(head=rig.data.bones[n+'_'+side].head_local[:],tail=rig.data.bones[n+'_'+side].tail_local[:],matrix=[list(r) for r in rig.data.bones[n+'_'+side].matrix_local]) for n in ['upperarm','lowerarm','hand']}
for name in names:
    o=bpy.data.objects[name];m=o.data;q=np.array([v.co[:] for v in m.vertices]);m.calc_loop_triangles();tri=np.array([t.vertices[:] for t in m.loop_triangles]);ids=[d.value-1 for d in m.attributes['R30_original_source_vertex'].data] if 'R30_original_source_vertex' in m.attributes else list(range(len(q)))
    incidence=Counter(tuple(sorted((p.vertices[i],p.vertices[(i+1)%len(p.vertices)]))) for p in m.polygons for i in range(len(p.vertices)))
    boundary=[list(e) for e,n in incidence.items() if n==1]
    w=[{o.vertex_groups[g.group].name:g.weight for g in v.groups} for v in m.vertices]
    data=dict(vertices=len(q),faces=len(m.polygons),triangles=len(tri),raw_bounds=[q.min(0).tolist(),q.max(0).tolist()],source_vertex_ids=ids,raw=q.tolist(),triangles_by_id=tri.tolist(),weights=w,boundary_edges=boundary,materials=[m.name for m in m.materials],parent=o.parent.name if o.parent else None,parent_type=o.parent_type,parent_bone=o.parent_bone,matrix_world=[list(r) for r in o.matrix_world],modifiers=[dict(type=m.type,name=m.name,rig=m.object.name if m.type=='ARMATURE' and m.object else None,preserve_volume=m.use_deform_preserve_volume if m.type=='ARMATURE' else None) for m in o.modifiers],custom={k:str(o[k]) for k in o.keys()})
    if name.startswith('Lord_R30_Scale_'):
        side=name[-1];E=Vector(report['bones'][side]['lowerarm']['head']);S=Vector(report['bones'][side]['upperarm']['head']);W=Vector(report['bones'][side]['hand']['head']);axis=(W-E).normalized();p=np.asarray([(Vector(v)-E).dot(axis) for v in q]);radial=np.linalg.norm(q-np.asarray(E)-p[:,None]*np.asarray(axis),axis=1)
        data['lowerarm_frame']=dict(elbow=list(E),wrist=list(W),length=(W-E).length,axis=list(axis),along=p.tolist(),radial=radial.tolist(),range=[float(p.min()),float(p.max())])
    report['meshes'][name]=data;arrays[name+'_raw']=q;arrays[name+'_tri']=tri
for f in [240,260,280,284,300,320,340,360]:
    bpy.context.scene.frame_set(f);bpy.context.view_layer.update();phase=dict(frame=f,bones={},bounds={})
    for side in ['l','r']:
        phase['bones'][side]={n:dict(head=list(rig.matrix_world@rig.pose.bones[n+'_'+side].head),tail=list(rig.matrix_world@rig.pose.bones[n+'_'+side].tail),matrix=[list(r) for r in rig.matrix_world@rig.pose.bones[n+'_'+side].matrix]) for n in ['upperarm','lowerarm','hand']}
    for name in names:
        o=bpy.data.objects[name];p,t=gk.world_mesh(o);p=np.asarray(p);arrays[f'{name}_f{f}']=p;phase['bounds'][name]=[p.min(0).tolist(),p.max(0).tolist()]
    report['phases'].append(phase)
np.savez_compressed(OUT/'native_arm_phases.npz',**arrays)
(OUT/'baseline.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==SHA
for n,d in report['meshes'].items():print('## elbow baseline',n,d['vertices'],len(d['boundary_edges']),d.get('lowerarm_frame',{}).get('range'),d['modifiers'],flush=True)
print('## baseline saved',str(OUT/'baseline.json'),flush=True)
