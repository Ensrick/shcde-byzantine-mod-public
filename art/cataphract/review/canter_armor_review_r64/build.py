"""Separate R54-derived head-armor fitting; every other visible surface and both rigs protected."""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import common_r57 as C
args=dict(a.split('=',1) for a in (sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []))
factor=float(args.get('factor','1.10'));assert 1<=factor<=1.10
G=C.GAITS['canter'];assert C.sha(G['preview'])==G['preview_sha256']
bpy.ops.wm.open_mainfile(filepath=str(G['preview']));scene=bpy.context.scene
head=bpy.data.objects[C.R9];rigs=[bpy.data.objects[n] for n in ['Shared_Humanoid_CC0_Rig','AnimalArmature']]
protected=[o for o in scene.objects if o.type in ['MESH','CURVE'] and not o.hide_render and o!=head]
def state():
    rows=[]
    for f in range(129):
        scene.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();row={}
        for o in protected:
            e=o.evaluated_get(dg);me=e.to_mesh();q=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',q);M=np.array(e.matrix_world,np.float32);e.to_mesh_clear()
            row[o.name]=hashlib.sha256(q.tobytes()+M.tobytes()).hexdigest()
        for o in rigs:
            q=np.array([np.array(o.matrix_world@b.matrix,np.float32) for b in o.pose.bones]);row['pose|'+o.name]=hashlib.sha256(q.tobytes()).hexdigest()
        rows.append(row)
    return rows
before=state();print('## R64 protected state',len(protected),'surfaces',flush=True)
path=H/'inputs/poll_fix.npz';assert C.sha(path)=='e2c114551840282a78c7d2dd2f1036a923bd7a0f924d101abeb8d75b57eff59f'
off=np.load(path)['offset']*factor;assert off.shape==(len(head.data.vertices),) and np.isfinite(off).all() and off.min()>=0 and off.max()<.040
assert not any(m.name.startswith('R57_Poll') or m.name.startswith('R64_Poll') for m in head.modifiers)
vg=head.vertex_groups.new(name='R64_Poll_Clearance');maximum=float(off.max())
for i in np.where(off>1e-7)[0]:vg.add([int(i)],float(off[i]/maximum),'REPLACE')
mod=head.modifiers.new('R64_Poll_Clearance_Offset','DISPLACE');mod.direction='NORMAL';mod.space='LOCAL';mod.mid_level=0;mod.strength=maximum;mod.vertex_group=vg.name
with bpy.context.temp_override(object=head,active_object=head):bpy.ops.object.modifier_move_to_index(modifier=mod.name,index=0)
assert head.modifiers[0]==mod and head.modifiers[1].type=='ARMATURE'
np.savez_compressed(C.W/'head_fit.npz',offset=off)
after=state();changed=sorted({k for a,b in zip(before,after) for k in a if a[k]!=b[k]});assert not changed,changed
scene.frame_set(0);bpy.context.preferences.filepaths.save_version=0;out=C.W/'Cataphract_Canter_R64_Preview.blend';assert out.resolve()!=G['preview'].resolve()
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
report={'gait':'canter','source':{'scene':str(G['preview']),'sha256':G['preview_sha256']},'scene':str(out),'sha256':C.sha(out),'loop_sha256':C.sha(C.W/'native_physics_loop_canter.npz'),'protected_objects':len(protected),'protected_frames_checked':129,'protected_changed':changed,'r9':{'operation':'Constant smooth rest-normal offset before original armature; original mesh/UV/weights unchanged','offset_source':str(path),'offset_source_sha256':C.sha(path),'factor':factor,'raised_vertices':int((off>1e-7).sum()),'max_offset_mm':maximum*1000,'max_addition_vs_prior_unapproved_field_mm':float(np.max(off-np.load(path)['offset']))*1000},'scope':'Only horse head armor fitting. Native R53 armor, R54 cape/plume, rider/horse and every other visible surface unchanged. Fresh completed contact and appearance review required.'}
(H/'build_canter.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print('## R64 saved',json.dumps(report),flush=True)
