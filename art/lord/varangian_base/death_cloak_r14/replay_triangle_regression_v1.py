"""Actual newly triangulated surface on retained failing positions: no new solve claim."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
out=Path(sys.argv[-1]);assert not out.exists();out.mkdir(parents=True)
root=out.parent;raw=root/'self_clear_rest_v2/preview_140.npz';q=np.load(raw)['positions']
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth']
for ob in bpy.context.scene.objects:
    for modifier in ob.modifiers:
        if modifier.type=='CLOTH':modifier.show_viewport=False
bpy.context.scene.frame_set(140);bpy.context.view_layer.update()
mesh=cloth.data.copy();probe=bpy.data.objects.new('R14 retained-frame triangle regression',mesh);bpy.context.scene.collection.objects.link(probe);probe.shape_key_clear()
mesh.vertices.foreach_set('co',q.ravel());mesh.update();bpy.context.view_layer.update()
assert len(mesh.vertices)==2754 and all(len(p.vertices)==3 for p in mesh.polygons)
protected=[]
for ob in bpy.context.scene.objects:
    if ob.type!='MESH' or ob.hide_render or ob in [probe,cloth] or 'Cloak' in ob.name or 'Cloth' in ob.name:continue
    if len(gk.world_mesh(ob)[1]):protected.append(ob)
raw_tree=gk.world_bvh(probe);raw_contacts={o.name:len(pairs) for o in protected if (pairs:=raw_tree.overlap(gk.world_bvh(o)))}
solid=probe.modifiers.new('Actual2mm retained-frame shell','SOLIDIFY');solid.thickness=.002;solid.offset=0;bpy.context.view_layer.update()
shell_tree=gk.world_bvh(probe);shell_contacts={o.name:len(pairs) for o in protected if (pairs:=shell_tree.overlap(gk.world_bvh(o)))}
baseline=json.loads((root/'self_clear_rest_v2/tessellation_140.json').read_text());assert baseline['rows']['deformed']['helmet_pairs']==4
record=dict(frame=140,baseline_raw_helmet_pairs=4,new_explicit_raw_contacts=raw_contacts,new_explicit_2mm_shell_contacts=shell_contacts,
    raw_sha256=hashlib.sha256(raw.read_bytes()).hexdigest(),setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
    pass_same_frame_surface=not raw_contacts and not shell_contacts,
    scope='Actual fixed-triangle rendered geometry on old failing raw140 positions, actual unchanged body/gear and full2mm shell. Tests surface mismatch only; not a new simulated frame, complete death action or author acceptance.')
(out/'retained_frame_regression.json').write_text(json.dumps(record,indent=2));print('## Same failing-frame surface regression',record['pass_same_frame_surface'],raw_contacts,shell_contacts,flush=True)
assert record['pass_same_frame_surface']
