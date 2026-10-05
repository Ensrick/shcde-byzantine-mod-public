"""Native geometry diagnosis of rejected cloth; no scene edits or reposing."""
import json, sys
from pathlib import Path
import bpy, bmesh, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
OUT=HERE.parents[1]/'review/mantle_motion_r89'

def main():
    scene=bpy.context.scene;scene.frame_set(1)
    cape=bpy.data.objects['BR_R89_Mantle_Native']
    raw=np.asarray([tuple(v.co) for v in cape.data.shape_keys.key_blocks[0].data])
    print('## R89 key0 pins',raw[:49].min(axis=0),raw[:49].max(axis=0),
        'clock',bpy.data.objects['BR_R89_Native_Clock']['sample'],'eval',cape.data.shape_keys.eval_time,
        'key frames',[(k.name,k.frame) for k in list(cape.data.shape_keys.key_blocks)[:3]],flush=True)
    collider=bpy.data.objects['BR_R89_Closed_Armor_Collider']
    evaluated=collider.evaluated_get(bpy.context.evaluated_depsgraph_get())
    bm=bmesh.new();bm.from_mesh(evaluated.data)
    signed=bm.calc_volume(signed=True);tree=BVHTree.FromBMesh(bm)
    depths=[]
    for index,point in enumerate(raw):
        near,normal,face,distance=tree.find_nearest(Vector(point))
        depths.append(dict(index=index,signed_gap=float((Vector(point)-near).dot(normal)),distance=distance))
    bm.free()
    cloth=next(m for m in cape.modifiers if m.type=='CLOTH')
    group=cape.vertex_groups.get(cloth.settings.vertex_group_mass)
    pins=[(v.index,g.weight) for v in cape.data.vertices for g in v.groups if g.group==group.index]
    r=dict(gravity=list(scene.gravity),cloth_pattern_bounds=[raw.min(axis=0).tolist(),raw.max(axis=0).tolist()],
        armor_bounds=[[min(v.co[i] for v in evaluated.data.vertices) for i in range(3)],
                      [max(v.co[i] for v in evaluated.data.vertices) for i in range(3)]],
        armor_signed_volume=signed,initial_signed_gaps=depths,pins=pins,
        negative_gaps=sum(x['signed_gap']<-.003 for x in depths),
        worst_gap=min(x['signed_gap'] for x in depths),
        collisions=dict(use_collision=cloth.collision_settings.use_collision,
            collection=cloth.collision_settings.collection.name),
        candidate=bpy.data.filepath)
    (OUT/'riding_initial_geometry_diagnosis.json').write_text(json.dumps(r,indent=2))
    print('## R89 initial geometry', {k:r[k] for k in ('armor_signed_volume','negative_gaps','worst_gap','cloth_pattern_bounds','armor_bounds')},flush=True)
    print('## R89 pin count',len(pins),'gravity',list(scene.gravity),flush=True)

if __name__=='__main__':main()
