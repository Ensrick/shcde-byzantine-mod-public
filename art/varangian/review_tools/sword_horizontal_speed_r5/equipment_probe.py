"""Early actual equipped head/helmet clearance at motion phases."""
import bpy,json,hashlib
from pathlib import Path
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_horizontal_speed_r5'
r=json.loads((OUT/'manifest.json').read_text());candidate=OUT/r['candidate']
assert hashlib.sha256(candidate.read_bytes()).hexdigest()==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False);sc=bpy.context.scene
surfaces=[o for o in sc.objects if o.type=='MESH' and not o.hide_render and (o.name=='CC0_Head_Only' or o.name.startswith('Varangian_Helmet_'))]
assert surfaces
def tree(o):
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles()
    verts=[e.matrix_world@v.co for v in m.vertices];tris=[tuple(t.vertices) for t in m.loop_triangles];e.to_mesh_clear()
    return BVHTree.FromPolygons(verts,tris,all_triangles=True)
rows=[]
for f in sorted(set([25,r['frames'][1]]+[round(x) for v in r['phase_frames'].values() for x in v])):
    sc.frame_set(f);heads={o.name:tree(o) for o in surfaces}
    props={n:tree(bpy.data.objects['Varangian_Core_sword_shield_'+n]) for n in ('Weapon','Shield')}
    rows.append({'frame':f,'head_helmet_crossings':{n:{s:len(t.overlap(h)) for s,h in heads.items()} for n,t in props.items()},'weapon_shield_crossings':len(props['Weapon'].overlap(props['Shield']))})
report={'candidate_sha256':r['candidate_sha256'],'rows':rows,'limits':'Selected phase surface crossings, not continuous collision or containment proof.'}
(OUT/'equipment_probe.json').write_text(json.dumps(report,indent=2));print('EQUIPMENT_PROBE',json.dumps(rows),flush=True)
assert not any(v for x in rows for p in x['head_helmet_crossings'].values() for v in p.values())
assert not any(x['weapon_shield_crossings'] for x in rows)
