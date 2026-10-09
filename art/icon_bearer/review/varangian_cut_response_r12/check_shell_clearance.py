"""Diagnose rendered thickness at known body and scabbard intervals, native unchanged."""
import bpy,json,math,hashlib,sys
from pathlib import Path
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;p=Path(bpy.data.filepath);rep=json.loads((p.parent/'receipt.json').read_text())
assert hashlib.sha256(p.read_bytes()).hexdigest()==rep['candidate_sha256']
cape=bpy.data.objects[rep['native_cloths'][0]['object']];solid=next(m for m in cape.modifiers if m.type=='SOLIDIFY')
parts=[bpy.data.objects[n] for n in ('Male_Peasant_Body','IB_Scabbard')]
for o in [cape]+parts:o.hide_viewport=False;o.hide_set(False)
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type=='CLOTH':m.show_viewport=False
def tree(o):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles()
    t=BVHTree.FromPolygons([ev.matrix_world @ v.co for v in me.vertices],[tuple(f.vertices) for f in me.loop_triangles],all_triangles=True);ev.to_mesh_clear();return t
frames=[451+i/4 for i in range(49)]+[500+i/4 for i in range(25)]
rows=[]
for thickness in (0,.001,.0015,.002):
    solid.thickness=thickness;solid.offset=1;solid.show_viewport=thickness!=0;values=[]
    for f in frames:
        bpy.context.scene.frame_set(math.floor(f),subframe=f%1);bpy.context.view_layer.update();ct=tree(cape)
        values.append({'frame':f,'contacts':{o.name:len(ct.overlap(tree(o))) for o in parts}})
    rows.append({'thickness':thickness,'max_contacts':{o.name:max(r['contacts'][o.name] for r in values) for o in parts},'rows':values})
out={'scene_sha256':rep['candidate_sha256'],'trials':rows,'limits':'74 quarter-frame body/scabbard neighborhood checks per shell thickness, no scene save or native vertex changes. Whole-action proof still required.'}
(HERE/'shell_clearance_diagnosis.json').write_text(json.dumps(out,indent=2)+'\n');print('## shell clearance',[(r['thickness'],r['max_contacts']) for r in rows],flush=True)
