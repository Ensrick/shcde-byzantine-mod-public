"""Freeze actual evaluated R164-selected surfaces, not the dormant donor rig."""
from pathlib import Path
import bpy,numpy as np,json,hashlib,sys
H=Path(__file__).resolve().parent;task=json.loads((H/'TASK.json').read_text());O=Path(task['output']);R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');(O/'donor').mkdir(exist_ok=True)
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def surface(ob):
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
    try:
        co=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',co);m=np.asarray(ev.matrix_world);co=co.reshape(-1,3)@m[:3,:3].T+m[:3,3]
        me.calc_loop_triangles();tr=np.empty(len(me.loop_triangles)*3,np.int32);me.loop_triangles.foreach_get('vertices',tr)
        return co,tr.reshape(-1,3)
    finally:ev.to_mesh_clear()
records=[]
for row in task['sources']:
    ident=row['id'];dest=O/'donor'/(ident+'.npz');assert not dest.exists();assert sha(R/row['candidate'])==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(R/row['candidate']));bpy.context.scene.frame_set(691);bpy.context.view_layer.update()
    candidates=[ob for ob in bpy.data.objects if ob.name.endswith('_Carried_Lance') and not ob.hide_render]
    print('## active lance candidates',ident,[(o.name,o.get('R146_rigid_guide')) for o in candidates],flush=True);assert len(candidates)==1
    lance=candidates[0];guide=bpy.data.objects[lance['R146_rigid_guide']];prefix=lance.name.removesuffix('_Carried_Lance')
    names={'guide':guide.name,'sling':prefix+'_Soft_Rifle_Sling','cuffs':prefix+'_Shaft_Cuffs','bow':'BR_R89_Display_BR_Bow'};assert all(n in bpy.data.objects for n in names.values()),names
    arrays={'indices':np.array(task['indices'])};topology={}
    for j,i in enumerate(task['indices']):
        bpy.context.scene.frame_set(691+int(i)%120);bpy.context.view_layer.update()
        for role,name in names.items():
            co,tr=surface(bpy.data.objects[name]);arrays.setdefault(role,[]).append(co)
            if j==0:arrays[role+'_triangles']=tr;topology[role]=(len(co),len(tr))
            else:assert topology[role]==(len(co),len(tr)) and np.array_equal(tr,arrays[role+'_triangles'])
    np.savez_compressed(dest,**{k:np.asarray(v) for k,v in arrays.items()});records.append({'id':ident,'source':row,'cache':str(dest),'sha256':sha(dest),'objects':names,'topology':topology,'samples':len(task['indices'])});(H/'donor_receipt.json').write_text(json.dumps(records,indent=2)+'\n');print('## captured actual donor',ident,flush=True)
print('## all14 current carry sources captured',flush=True)
