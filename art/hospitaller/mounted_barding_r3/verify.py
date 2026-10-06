"""Reopen R3: protected surfaces/rigs, new cloth contacts and eye sightlines."""
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


source,folder = [Path(p).resolve() for p in sys.argv[sys.argv.index("--")+1:][:2]]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def open_scene(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    bpy.context.scene.frame_set(bpy.context.scene.frame_current)
    for obj in bpy.context.scene.objects:
        if not obj.hide_render:
            obj.hide_viewport = False
            obj.hide_set(False)
    bpy.context.view_layer.update()


def snapshot():
    meshes,rigs,worlds = {},{},{}
    for obj in bpy.context.scene.objects:
        if obj.type=="MESH":
            chunks = [np.array([v.co[:] for v in obj.data.vertices],dtype=np.float32).tobytes(),
                      np.array([l.vertex_index for l in obj.data.loops],dtype=np.int32).tobytes()]
            for uv in obj.data.uv_layers:
                chunks.extend((uv.name.encode(),np.array([v.uv[:] for v in uv.data],dtype=np.float32).tobytes()))
            for attr in obj.data.color_attributes:
                chunks.extend((attr.name.encode(),np.array([v.color[:] for v in attr.data],dtype=np.float32).tobytes()))
            chunks.append(json.dumps([[g.group,g.weight] for v in obj.data.vertices for g in v.groups]).encode())
            meshes[obj.name] = hashlib.sha256(b"".join(chunks)).hexdigest()
            worlds[obj.name] = np.array(obj.matrix_world)
        elif obj.type=="ARMATURE":
            rigs[obj.name] = {b.name: (np.array(b.matrix),np.array(b.bone.matrix_local),np.array(b.scale)) for b in obj.pose.bones}
    return meshes,rigs,worlds


def geometry(obj):
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = ev.to_mesh()
    mesh.calc_loop_triangles()
    points = [ev.matrix_world@v.co for v in mesh.vertices]
    triangles = [tuple(t.vertices) for t in mesh.loop_triangles]
    ev.to_mesh_clear()
    return points,triangles


def tree(obj):
    points,triangles = geometry(obj)
    return BVHTree.FromPolygons(points,triangles,all_triangles=True)


open_scene(source)
protected,rigs,worlds = snapshot()
rows = []
for style in ("jerusalem","templar"):
    path = folder/(style+"_head_neck_barding_r3.blend")
    open_scene(path)
    meshes,new_rigs,new_worlds = snapshot()
    assert all(meshes[n]==v for n,v in protected.items())
    rig_delta = max(float(np.max(np.abs(a-b))) for n,bones in rigs.items() for bone,values in bones.items()
                    for a,b in zip(values,new_rigs[n][bone]))
    world_delta = max(float(np.max(np.abs(m-new_worlds[n]))) for n,m in worlds.items())
    assert rig_delta==0 and world_delta==0
    hood = bpy.data.objects["Crusader R3 | poll brow cheek cloth hood"]
    neck = bpy.data.objects["Crusader R3 | full neck cloth drape"]
    cloth_trees = {o.name:tree(o) for o in (hood,neck)}
    contacts = {}
    for name in ("Kenchoo_Body_CC0_Gaits_PROOF","Kenchoo_Sphere","Kenchoo_Sphere.001",
                 "Mounted front cloth caparison","Naminoff_Gear_02"):
        other = tree(bpy.data.objects[name])
        contacts[name] = {n:len(t.overlap(other)) for n,t in cloth_trees.items()}
    for obj in bpy.context.scene.objects:
        if "cloth-cleared bridle" in obj.name and not obj.hide_render:
            other = tree(obj)
            contacts[obj.name] = {n:len(t.overlap(other)) for n,t in cloth_trees.items()}
    head_neck = len(cloth_trees[hood.name].overlap(cloth_trees[neck.name]))
    rays = []
    for name,sign in (("Kenchoo_Sphere",1),("Kenchoo_Sphere.001",-1)):
        points,_ = geometry(bpy.data.objects[name])
        center = sum(points,Vector())/len(points)
        for y in (-.008,0,.008):
            for direction in (Vector((sign,0,0)),Vector((sign,-.20,0)).normalized()):
                origin = center+Vector((0,y,0))
                hits = [n for n,t in cloth_trees.items() if t.ray_cast(origin,direction,.35)[0] is not None]
                rays.append({"eye":name,"origin":list(origin),"direction":list(direction),"cloth_hits":hits})
    assert len(rays)==12
    weights = {}
    for obj in (hood,neck):
        bone_ids = {g.index for g in obj.vertex_groups if g.name in bpy.data.objects["AnimalArmature"].pose.bones}
        sums = [sum(g.weight for g in v.groups if g.group in bone_ids) for v in obj.data.vertices]
        weights[obj.name] = {"vertices":len(sums),"minimum":min(sums),"maximum":max(sums),"unweighted":sum(v<.99 for v in sums)}
        assert weights[obj.name]["unweighted"]==0
    rows.append({"style":style,"candidate_sha256":sha(path),"protected_meshes":len(protected),
                 "coordinates_indices_uvs_colours_weights_exact":True,"rig_rest_pose_scale_max_delta":rig_delta,
                 "original_object_world_matrix_max_delta":world_delta,"contact_triangle_pairs":contacts,
                 "head_neck_seam_triangle_pairs":head_neck,"eye_rays":rays,
                 "blocked_eye_rays":sum(bool(r["cloth_hits"]) for r in rays),"weights":weights})
(folder/"verify_receipt.json").write_text(json.dumps({"state":"PROPOSED","source_sha256":sha(source),
    "coverage":"Reopened static scenes only; no motion, cloth simulation or anatomical pose certification", "candidates":rows},indent=2),encoding="utf-8")
print(json.dumps([{k:v for k,v in r.items() if k not in {"eye_rays","weights"}} for r in rows]),flush=True)
