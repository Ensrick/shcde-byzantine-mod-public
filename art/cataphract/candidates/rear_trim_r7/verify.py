import bpy,sys,json,numpy as np
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path[:0]=[str(HERE),str(HERE.parents[3]/'art/tools')]
import common as c,gear_kit as gk
rec=json.loads((c.OUT/'manifest.json').read_text());spec=rec['contract']
assert c.sha(c.R/rec['scene'])==rec['sha256'] and c.sha(c.R/spec['source'])==spec['source_sha256']
for n,h in rec['protected_meshes'].items():assert c.mesh_hash(bpy.data.objects[n])==h,n
for n,s in rec['protected_states'].items():
 expected=dict(s)
 if n==c.OLD_HIND:expected['hide_render']=True;expected['hide_viewport']=True
 assert c.digest(c.state(bpy.data.objects[n]))==c.digest(expected),n
for n,h in rec['protected_rigs'].items():assert c.rig_hash(bpy.data.objects[n])==h,n
for n,h in rec['protected_materials'].items():assert c.material_hash(bpy.data.materials[n])==h,n
new=bpy.data.objects[c.HIND];old=bpy.data.objects[c.OLD_HIND]
assert c.mesh_hash(new,c.GROUP)==c.mesh_hash(old,c.GROUP)
assert not new.hide_render and not new.hide_viewport
after,regions=c.gap(gk,c.HIND);assert abs(after/rec['before_gap_m']-1.15)<.01
tree=gk.world_bvh(new);contacts={n:len(tree.overlap(gk.world_bvh(bpy.data.objects[n]))) for n in c.BLOCKERS}
assert all(v==0 for v in contacts.values()),contacts
protected={o.name:gk.world_mesh(o)[0] for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o.name in rec['protected_meshes']}
newco,newtr=gk.world_mesh(new)
bpy.ops.wm.open_mainfile(filepath=str(c.R/spec['source']));drifts={}
for n,co in protected.items():
 before=gk.world_mesh(bpy.data.objects[n])[0];assert before.shape==co.shape
 delta=float(np.max(abs(before-co)));assert delta==0.,(n,delta);drifts[n]=delta
before,_=c.gap(gk,c.OLD_HIND);assert before==rec['before_gap_m']
oldco,oldtr=gk.world_mesh(bpy.data.objects[c.OLD_HIND])
# Explicit rear/tail hem preservation: source and candidate extrema on the used rear surface.
rear_a=oldco[np.unique(oldtr)];rear_b=newco[np.unique(newtr)]
rear_a=rear_a[rear_a[:,1]>.40];rear_b=rear_b[rear_b[:,1]>.40]
assert len(rear_a)>1000 and len(rear_b)>1000
rear_bounds_a=np.stack([rear_a.min(0),rear_a.max(0)])
rear_bounds_b=np.stack([rear_b.min(0),rear_b.max(0)])
assert np.array_equal(rear_bounds_a,rear_bounds_b),'Rear/tail/hem extrema changed'
report={'before_gap_m':before,'after_gap_m':after,'gap_increase_percent':100*(after/before-1),
 'rear_edge_trim_m':rec['rear_edge_offset_m'],'regions':regions,
 'source_meshes_preserved':len(rec['protected_meshes']),'source_rigs_materials_assignments_preserved':True,
 'unchanged_visible_meshes':len(drifts),'maximum_coordinate_drift_m':max(drifts.values()),
 'front_armor_coordinate_drift_m':drifts[c.FRONT], 'changed_hind_contacts':contacts,
 'rear_tail_hem_bounds_unchanged':True,'coverage':spec['coverage'],
 'inherited_limits':'R6 seat/rider and blanket/rider intersections remain; older cloak collider must be updated before a rebake. This rear-edge check does not validate the complete seated assembly or any motion.',
 'author_review':'pending','installed':False}
assert c.sha(c.R/rec['scene'])==rec['sha256'] and c.sha(c.R/spec['source'])==spec['source_sha256']
(c.OUT/'saved_checks.json').write_text(json.dumps(report,indent=2));print('## rear trim verified',json.dumps(report),flush=True)
