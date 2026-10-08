"""Identify actual first-contact torso triangles and their source skin weights."""
import bpy,json,sys
from pathlib import Path
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_disease_r2';sys.path.insert(0,str(ROOT/'art/tools'));import anim_cookbook as ac
r=json.loads((OUT/'manifest.json').read_text());f=json.loads((OUT/'failed_contact_first_sample.json').read_text())['first_failed_sample']['frame']
bpy.ops.wm.open_mainfile(filepath=str(OUT/r['candidate']),load_ui=False);sc=bpy.context.scene;sc.frame_set(int(f));bpy.context.view_layer.update()
body=bpy.data.objects['Varangian_Armour_Torso'];a,at=ac.world_mesh(body);b,bt=ac.world_mesh(bpy.data.objects['Varangian_Core_sword_shield_Weapon']);pairs=BVHTree.FromPolygons(a.tolist(),at.tolist(),all_triangles=True).overlap(BVHTree.FromPolygons(b.tolist(),bt.tolist(),all_triangles=True))
ids=sorted({int(v) for i,j in pairs for v in at[i]});points=[]
for i in ids:
    v=body.data.vertices[i];points.append({'vertex':i,'world':a[i].tolist(),'weights':{body.vertex_groups[g.group].name:g.weight for g in v.groups}})
record={'frame':f,'pair_count':len(pairs),'torso_contact_vertices':points};(OUT/'contact_diagnosis.json').write_text(json.dumps(record,indent=2));print('CONTACT_DIAGNOSIS',record,flush=True)
