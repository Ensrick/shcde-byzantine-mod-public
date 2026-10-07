"""Deformation check of the left foot and ankle on the real model (author 2026-10-07: "as long as the left foot and
anklets aren't mangled on the real model"). For the boots (Male_Peasant_Feet) and trousers (Male_Peasant_Legs), every
edge and face of the left boot and lower left trouser leg (vertices weighted over 0.05 to calf_l, foot_l or ball_l): deformed length / bind length and deformed area / bind area, per frame.
Args after --: label, first frame, last frame, step. Prints per-frame extremes and the overall worst."""
import bpy,sys,json
import numpy as np
from pathlib import Path
args=sys.argv[sys.argv.index('--')+1:];label=args[0];f0,f1,st=float(args[1]),float(args[2]),float(args[3])
scene=bpy.context.scene;rig=bpy.data.objects['Vanguard_R73_Original_Motion_Review_Rig'];REGION=.16
MESHES=('Male_Peasant_Feet','Male_Peasant_Legs');rest={}
for n in MESHES:
    o=bpy.data.objects[n];me=o.data;co=np.array([list(v.co) for v in me.vertices]);M=np.array(o.matrix_world)
    ed=np.array([list(e.vertices) for e in me.edges]);tri=[list(p.vertices)[:3] for p in me.polygons]
    rest[n]=dict(co=co,ed=ed,tri=np.array(tri),el=np.linalg.norm(co[ed[:,0]]-co[ed[:,1]],axis=1))
    t=rest[n]['tri'];rest[n]['ar']=np.linalg.norm(np.cross(co[t[:,1]]-co[t[:,0]],co[t[:,2]]-co[t[:,0]]),axis=1)
    gi={o.vertex_groups[g].index for g in ('calf_l','foot_l','ball_l') if g in o.vertex_groups}
    rest[n]['sel']=np.array([any(g.group in gi and g.weight>.05 for g in v.groups) for v in me.vertices])
    print('## region',n,int(rest[n]['sel'].sum()),'of',len(me.vertices),flush=True)
rows=[];worst={n:dict(stretch=1.,squash=1.,area_min=1.,frame_s=None,frame_q=None,frame_a=None) for n in MESHES}
f=f0
while f<=f1+1e-6:
    scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    ank=np.array(list(rig.matrix_world@rig.pose.bones['foot_l'].head));row={'frame':f}
    for n in MESHES:
        o=bpy.data.objects[n];e=o.evaluated_get(dg);me=e.to_mesh();M=np.array(e.matrix_world)
        co=np.array([list(v.co) for v in me.vertices]);e.to_mesh_clear()
        if len(co)!=len(rest[n]['co']):row[n]='vertex count differs';continue
        R=rest[n];near=R['sel']
        if not near.any():row[n]='no left-leg vertices';continue
        em=near[R['ed'][:,0]]&near[R['ed'][:,1]];r=np.linalg.norm(co[R['ed'][:,0]]-co[R['ed'][:,1]],axis=1)[em]/np.maximum(R['el'][em],1e-9)
        t=R['tri'];tm=near[t[:,0]]&near[t[:,1]]&near[t[:,2]]
        ar=np.linalg.norm(np.cross(co[t[:,1]]-co[t[:,0]],co[t[:,2]]-co[t[:,0]]),axis=1)[tm]/np.maximum(R['ar'][tm],1e-12)
        row[n]=dict(edges=int(em.sum()),stretch_max=round(float(r.max()),3),squash_min=round(float(r.min()),3),p99=round(float(np.percentile(r,99)),3),p1=round(float(np.percentile(r,1)),3),area_min=round(float(ar.min()),3))
        W_=worst[n]
        if r.max()>W_['stretch']:W_['stretch'],W_['frame_s']=float(r.max()),f
        if r.min()<W_['squash']:W_['squash'],W_['frame_q']=float(r.min()),f
        if ar.min()<W_['area_min']:W_['area_min'],W_['frame_a']=float(ar.min()),f
    rows.append(row);f+=st
print('## ankle',label,'worst',json.dumps(worst),flush=True)
out=Path(bpy.data.filepath).parent/f'ankle_deform_{label}.json';out.write_text(json.dumps(dict(label=label,region='vertices weighted >0.05 to calf_l/foot_l/ball_l',worst=worst,rows=rows),indent=1)+'\n')
print('## ankle rows',label,json.dumps([dict(frame=r['frame'],**{k[13:]:(v['stretch_max'],v['squash_min'],v['area_min']) for k,v in r.items() if k!='frame' and isinstance(v,dict)}) for r in rows[::max(1,len(rows)//14)]]),flush=True)
