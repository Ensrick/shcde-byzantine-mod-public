"""Actual remaining V1 cloth overlays: first scene hit and nearby metal witness."""
import bpy
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

OWN=Path(__file__).resolve().parent
ROOT=Path('D:/CodexArtWork/Lord_Cape_Arms_R38/arm_diagnosis')
SOURCE=Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v1/Lord_R38_Arm_Cloth_Fit.blend')
EXPECTED='6ecc5e6ef1ba740b3ab77dceabb9b80d535e27e0431c1604029a8509a8dd0caf'
sys.path.insert(0,str(OWN));from capture import capture_mesh
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def tree_from(worlds,names):
    verts=[];tris=[];labels=[]
    for name in names:
        world,tri,poly=worlds[name];offset=len(verts)
        verts.extend(world.tolist());tris.extend((tri+offset).tolist())
        labels.extend((name,int(i),int(p)) for i,p in enumerate(poly))
    assert verts and tris
    return BVHTree.FromPolygons(verts,tris,all_triangles=True,epsilon=0),labels

def main():
    assert Path(bpy.data.filepath).resolve()==SOURCE.resolve() and sha(SOURCE)==EXPECTED
    out=ROOT/'remaining_overlay_v1';out.mkdir(parents=True,exist_ok=False)
    names=[f'Lord_R30_Proximal_Shoulder_Underlay_{s}' for s in ('l','r')]+[f'Lord_R32_Elbow_Underlay_{s}' for s in ('l','r')]
    witnesses=[];seeds={name:set() for name in names}
    for frame in (240,266,285,301,330,344):
        bpy.context.scene.frame_set(frame);bpy.context.view_layer.update();worlds={}
        for ob in bpy.data.objects:
            if ob.type!='MESH' or ob.hide_render or ob.hide_viewport or ob.name=='Ground':continue
            world,tri,poly,mats=capture_mesh(ob)
            if len(tri):worlds[ob.name]=(world,tri,poly)
        scene_tree,scene_labels=tree_from(worlds,sorted(worlds))
        for name in names:
            side=name[-1];world,tri,poly=worlds[name]
            target_names=[f'Lord_R30_Scale_{role}_{side}' for role in ('shoulder','upper','lower')]
            target_names+=[f'Lord_R26_Rigid_Bracer_{side}','Lord_R17_Neck_and_Upper_Chest_Guard','Lord_R14_Lamellar_Torso']
            metal,labels=tree_from(worlds,target_names)
            directions={'front':(0,-4,.08),'quarter':(3,-4,.08),'right_quarter':(-3,-4,.08),
                        'same_side':(4 if side=='l' else -4,0,.08)}
            for view,direction in directions.items():
                d=Vector(direction).normalized()
                for vid,p in enumerate(world):
                    P=Vector(p);hit,normal,index,distance=scene_tree.ray_cast(P+d*4,-d,4.01)
                    if index is None or scene_labels[index][0]!=name or abs(distance-4)>.00025:continue
                    covered,n,ti,dist=metal.ray_cast(P+d*.0003,-d,.0253)
                    if ti is None or dist<=.0005 or n.dot(d)<.04:continue
                    # Small actual depth behind visible support; distant armor
                    # or back-of-limb hits cannot classify a deliberate opening.
                    depth=float(dist-.0003)
                    if depth>.020:continue
                    seeds[name].add(vid)
                    witnesses.append({'frame':frame,'cloth_object':name,'native_vertex_id':vid,'view':view,
                        'cloth_world':list(P),'metal_world':list(covered),'metal_normal':list(n),
                        'projection_depth_m':depth,'metal_object':labels[ti][0],
                        'metal_native_triangle_id':labels[ti][1],'metal_native_polygon_id':labels[ti][2]})
        print('## R38 remaining cloth overlay witnesses',frame,flush=True)
    report={'status':'V1 ACTUAL EXPOSED CLOTH WITH NEARBY FORWARD METAL BEHIND IT; FIT PROPOSAL INPUT ONLY',
            'source_sha256':EXPECTED,'recipe_sha256':sha(__file__),'capture_sha256':sha(OWN/'capture.py'),
            'seeds':{name:sorted(ids) for name,ids in seeds.items()},'witnesses':witnesses,'native_saves':0,
            'limits':'Actual native vertex first-hit visibility from four forward/side directions over six phases. Metal targets explicitly include neckguard. Positive depth.2mm..20mm with outward face normal is a nearby overlay witness, not a closed-volume proof. Triangles partially visible between vertices can be missed. Rear connection cloth is not sampled; no edit or source save.'}
    (out/'WITNESSES.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({name:len(ids) for name,ids in seeds.items()},indent=2),flush=True)

if __name__=='__main__':main()
