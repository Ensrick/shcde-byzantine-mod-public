import bpy,sys,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path[:0]=[str(HERE),str(HERE.parents[3]/'art/tools')]
import common as c,gear_kit as gk
spec=json.loads((HERE/'contract.json').read_text());assert c.sha(c.R/spec['source'])==spec['source_sha256']
protected={o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'}
states={o.name:c.state(o) for o in bpy.context.scene.objects}
rigs={o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'}
materials={m.name:c.material_hash(m) for m in bpy.data.materials}
before,regions=c.gap(gk,c.OLD_HIND);offset=before*.15
old=bpy.data.objects[c.OLD_HIND];ob=old.copy();ob.data=old.data.copy();ob.name=c.HIND
bpy.context.scene.collection.objects.link(ob);ob.hide_render=False;ob.hide_viewport=False
group=ob.vertex_groups[c.GROUP];group.remove([v.index for v in ob.data.vertices])
inside=0;transition=0
for v in ob.data.vertices:
 w=max(0.,min(1.,.5+(v.co.y-c.rear_limit(v.co.z,offset))/.14))
 if w>0:group.add([v.index],w,'REPLACE')
 if w>.5:inside+=1
 if 0<w<1:transition+=1
assert inside>1000 and transition>0,(inside,transition)
mask=ob.modifiers['R6_Curved_Saddle_Opening'];assert mask.type=='MASK' and mask.vertex_group==c.GROUP
mask.name='R7_Rear_Leading_Edge_Trim';assert mask.use_smooth and mask.threshold==.5
ob['opening_design']='R6 curved hind leading edge shifted toward rump; no front armor change'
ob['rear_edge_trim_m']=offset
old.hide_render=True;old.hide_viewport=True;bpy.context.view_layer.update()
after,newregions=c.gap(gk,c.HIND)
assert abs(after/before-1.15)<.01,(before,after)
assert c.mesh_hash(ob,c.GROUP)==c.mesh_hash(old,c.GROUP),'Unrequested base mesh/UV/weights changed'
file=c.OUT/'_work/cataphract_rear_edge_trim_r7.blend';file.parent.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True)
record={'contract':spec,'scene':str(file.relative_to(c.R)),'sha256':c.sha(file),
 'before_gap_m':before,'after_gap_m':after,'gap_increase_percent':100*(after/before-1),
 'rear_edge_offset_m':offset,'base_vertices_inside':inside,'transition_vertices':transition,
 'before_regions':regions,'after_regions':newregions,
 'protected_meshes':protected,'protected_states':states,'protected_rigs':rigs,'protected_materials':materials,
 'changed_visibility':[c.OLD_HIND],'coverage':spec['coverage'],'author_review':'pending','installed':False}
(c.OUT/'manifest.json').write_text(json.dumps(record,indent=2));assert c.sha(c.R/spec['source'])==spec['source_sha256']
print('## rear trim saved',json.dumps({k:record[k] for k in ['before_gap_m','after_gap_m','gap_increase_percent','rear_edge_offset_m','base_vertices_inside','transition_vertices']}),flush=True)
