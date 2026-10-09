"""Freeze already audited120 targets/rest/controller; identify seam self pairs."""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import anim_cookbook as ac
folder=Path(bpy.data.filepath).parent;receipt=json.loads((folder/'shoulder_saved_target_audit.json').read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert receipt['setup_sha256']==sha(bpy.data.filepath) and receipt['pass_targets'] and receipt['samples']==649
ob=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in ob.modifiers if m.type=='CLOTH');group=ob.vertex_groups[cl.settings.vertex_group_mass]
pins=sorted(v.index for v in ob.data.vertices for g in v.groups if g.group==group.index and g.weight>0);assert len(pins)==120
keys=ob.data.shape_keys.key_blocks
positions=np.array([[tuple(keys[f'Neckline target {f:03d}'].data[i].co) for i in pins] for f in range(1,445)],dtype=np.float32)
rest=np.array([tuple(v.co) for v in keys['Fixed connected fabric rest'].data],dtype=np.float32)
def curves(action):
 return [dict(path=f.data_path,index=f.array_index,keys=[dict(co=list(k.co),interpolation=k.interpolation) for k in f.keyframe_points]) for f in ac.channelbag(action).fcurves]
controller=curves(ob.data.shape_keys.animation_data.action)
aliases={0,735,1470};junction=sorted({i for p in ob.data.polygons if aliases.intersection(p.vertices) for i in p.vertices})
ob.data.calc_loop_triangles();tri=[tuple(t.vertices) for t in ob.data.loop_triangles]
eligible=[]
for ia,a in enumerate(tri):
 if 0 not in a:continue
 for ib,b in enumerate(tri):
  if 735 not in b or set(a)&set(b) or (set(a)<=set(pins) and set(b)<=set(pins)):continue
  distance=float(np.linalg.norm(rest[0]-rest[735]))
  if distance<=2*cl.collision_settings.self_distance_min:eligible.append(dict(triangles=[ia,ib],vertices=[list(a),list(b)],distance_upper_bound_m=distance))
assert eligible and len(junction)<=16 and not cl.collision_settings.vertex_group_self_collisions
np.savez_compressed(folder/'audited_target_fixture.npz',positions=positions,pins=np.array(pins),rest=rest,world_matrix=np.array(ob.matrix_world))
data=dict(setup_sha256=sha(bpy.data.filepath),target_audit_sha256=sha(folder/'shoulder_saved_target_audit.json'),fixture_sha256=sha(folder/'audited_target_fixture.npz'),source_sha256='8cea75634fee72e62c3dadd13c5fb3168cc9a1b3f52195f994e608f8f38c41d9',samples_audited=649,controller=controller,seam_vertices=junction,eligible_seam_self_pairs=eligible,
 scope='Actual120 saved targets/rest/controller tied to649-time accepted target audit; tiny seam triangle pairs are eligible under Blender4.4 shared-vertex/fully-pinned rules, with sub4mm distance upper bound. Does not prove the cause of native body contacts.')
(folder/'audited_target_fixture.json').write_text(json.dumps(data,indent=2))
print('## Audited target fixture; seam',junction,'eligible pairs',len(eligible),flush=True)
