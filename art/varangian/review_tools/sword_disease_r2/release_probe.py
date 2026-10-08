import bpy,json,sys
from pathlib import Path
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_disease_r2';sys.path.insert(0,str(ROOT/'art/tools'));import anim_cookbook as ac
bpy.ops.wm.open_mainfile(filepath=str(OUT/'Varangian_Sword_Disease_R2_body.blend'),load_ui=False);sc=bpy.context.scene
rows=[]
for t in range(31):
    sc.frame_set(t);bpy.context.view_layer.update();w,wt=ac.world_mesh(bpy.data.objects['Varangian_Core_sword_shield_Weapon']);v,tr=ac.world_mesh(bpy.data.objects['Varangian_Armour_Torso'])
    a=BVHTree.FromPolygons(w.tolist(),wt.tolist(),all_triangles=True);b=BVHTree.FromPolygons(v.tolist(),tr.tolist(),all_triangles=True)
    rows.append({'frame':t,'torso_contacts':len(a.overlap(b)),'sword_min_z':float(w[:,2].min()),'sword_origin':list(bpy.data.objects['Varangian_Core_sword_shield_Weapon'].matrix_world.translation)})
(OUT/'held_release_probe.json').write_text(json.dumps(rows,indent=2));print('HELD_RELEASE',[(r['frame'],r['torso_contacts'],round(r['sword_min_z'],3)) for r in rows],flush=True)
