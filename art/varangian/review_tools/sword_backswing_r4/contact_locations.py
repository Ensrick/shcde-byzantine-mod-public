"""Locate crossings in actual surfaces; handle/fist contact is not blade injury."""
import bpy,json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_backswing_r4'
manifest=json.loads((OUT/'manifest.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(OUT/manifest['candidate']),load_ui=False)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];sc=bpy.context.scene
def surface(n):
    o=bpy.data.objects[n];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles()
    vertices=[e.matrix_world@v.co for v in m.vertices];triangles=[tuple(t.vertices) for t in m.loop_triangles];e.to_mesh_clear()
    centers=[sum((vertices[i] for i in t),Vector())/3 for t in triangles]
    return BVHTree.FromPolygons(vertices,triangles,all_triangles=True),centers
records=[]
for f in range(25,74):
    sc.frame_set(f)
    bones={n:rig.matrix_world@rig.pose.bones[n].head for n in ('hand_r','lowerarm_r','upperarm_r','hand_l','lowerarm_l','upperarm_l','spine_03','thigh_r','thigh_l','neck_01')}
    surfaces={n:surface(n) for n in ('Male_Peasant_Arms','Varangian_Armour_BG','Varangian_Armour_Torso')}
    for prop in ('Weapon','Shield'):
        a,centers=surface('Varangian_Core_sword_shield_'+prop)
        for body in surfaces:
            b,_=surfaces[body];pairs=a.overlap(b);indices={i for i,_ in pairs}
            if not indices:continue
            nearest={};distances=[]
            for i in indices:
                p=centers[i];n=min(bones,key=lambda n:(p-bones[n]).length);nearest[n]=nearest.get(n,0)+1
                distances.append((p-bones['hand_r']).length)
            records.append({'frame':f,'prop':prop,'body':body,'triangle_pairs':len(pairs),'distinct_prop_triangles':len(indices),'nearest_bones':nearest,
                'prop_contact_distance_to_right_hand_m':[min(distances),max(distances)]})
    if f%10==0:print('CONTACT_FRAME',f,flush=True)
(OUT/'contact_locations.json').write_text(json.dumps(records,indent=2))
print('CONTACT_LOCATIONS',len(records),flush=True)

checks=json.loads((OUT/'saved_checks.json').read_text())
assert checks['candidate_sha256']==manifest['candidate_sha256']
assert not any(v for x in checks['contacts'] for n,v in x['weapon'].items() if 'Helmet' in n or 'Head' in n), 'Weapon crosses head/helmet'
