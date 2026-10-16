"""Read exact current Border Rider evaluated bow/carry surfaces; never save donors."""
from pathlib import Path
import bpy,numpy as np,json,hashlib
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');O=Path(json.loads((H/'TASK.json').read_text())['output']);P=H.parent/'design_r112'
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def surface(ob):
    dg=bpy.context.evaluated_depsgraph_get();ev=ob.evaluated_get(dg);me=ev.to_mesh()
    try:
        co=np.empty(len(me.vertices)*3,dtype=np.float32);me.vertices.foreach_get('co',co);m=np.array(ev.matrix_world);co=co.reshape(-1,3)@m[:3,:3].T+m[:3,3];me.calc_loop_triangles();tri=np.array([t.vertices[:] for t in me.loop_triangles],dtype=np.int32)
        return co,tri
    finally:ev.to_mesh_clear()
def rigid(a,b):
    ac=a.mean(0);bc=b.mean(0);u,_,vt=np.linalg.svd((a-ac).T@(b-bc));r=vt.T@u.T
    if np.linalg.det(r)<0:vt[-1]*=-1;r=vt.T@u.T
    t=bc-r@ac;d=np.linalg.norm(a@r.T+t-b,axis=1);return r,t,float(d.max()),float(np.sqrt((d*d).mean()))
records=[]
for row in json.loads((H/'TASK.json').read_text())['sources']:
    mode='stationary' if row['id'].startswith('standing') else 'riding';oldrow=next(a for a in json.loads((P/'CURRENT_REVIEW.json').read_text())['native_setups'] if a['mode']==mode)
    with np.load(oldrow['cache']) as z:old={k:z[k] for k in z.files}
    assert sha(R/row['candidate'])==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(R/row['candidate']));scene=bpy.context.scene;prefix='R157' if mode=='stationary' else 'R161'
    names={'bow':'BR_R89_Display_BR_Bow','torso_frame':'BR_R89_Chest_Clasp','tack':'BR_R89_Display_BR_Tack','horse':'BR_R89_Display_Kenchoo_Body_CC0_Gaits_PROOF','guide':prefix+'_Right_Side_Guide','sling':prefix+'_Soft_Rifle_Sling','cuffs':prefix+'_Shaft_Cuffs','lance':prefix+'_Carried_Lance','arms':'BR_R89_Display_Male_Peasant_Arms'}
    assert all(n in bpy.data.objects for n in names.values()),names
    arrays={'indices':old['indices']};stats=[]
    for j,i in enumerate(old['indices']):
        # Source811 is a reset sentinel, not a valid motion sample.
        f=691+(int(i)%120);scene.frame_set(f);bpy.context.view_layer.update()
        for role,n in names.items():
            co,tr=surface(bpy.data.objects[n]);arrays.setdefault(role,[]).append(co)
            if j==0:arrays[role+'_triangles']=tr
        r,t,mx,rms=rigid(arrays['bow'][-1],old['bow_vertices'][j]);stats.append({'index':int(i),'frame':f,'source_to_mameluke_bow_rotation':r.tolist(),'translation':t.tolist(),'max_bow_shape_residual_m':mx,'rms_bow_shape_residual_m':rms})
    dest=O/(mode+'_border_rider.npz');assert not dest.exists();np.savez_compressed(dest,**{k:np.array(v) for k,v in arrays.items()});rec={'mode':mode,'source':row,'cache':str(dest),'sha256':sha(dest),'objects':names,'samples':len(old['indices']),'bow_comparison':stats,'max_bow_shape_residual_m':max(a['max_bow_shape_residual_m'] for a in stats)};records.append(rec)
    print('## selected source capture',mode,'max bow shape residual',rec['max_bow_shape_residual_m'],flush=True)
(H/'capture_receipt.json').write_text(json.dumps(records,indent=2)+'\n')
