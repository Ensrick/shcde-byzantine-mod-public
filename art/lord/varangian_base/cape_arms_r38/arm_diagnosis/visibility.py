"""Read-only identification of exposed support faces against actual metal covers."""
import bpy
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

OWN=Path(__file__).resolve().parent
REPO=OWN.parents[4]
ROOT=Path('D:/CodexArtWork/Lord_Cape_Arms_R38/arm_diagnosis')
SOURCE=Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r37/uniform_v1/Lord_R37_Cloaked_Walk.blend')
HASH='cf2dbb7905a9c83be2d3a02f9ea6a91116cf0ad6ae6500388718d7589be1a092'
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
sys.path.insert(0,str(OWN))
from capture import capture_mesh

def main():
    assert Path(bpy.data.filepath).resolve()==SOURCE.resolve() and sha(SOURCE)==HASH
    out=ROOT/'visibility_v1'; out.mkdir(parents=True,exist_ok=False)
    names=[f'Lord_R30_Proximal_Shoulder_Underlay_{s}' for s in ('l','r')]+[f'Lord_R32_Elbow_Underlay_{s}' for s in ('l','r')]
    views={'front':(0,-4,.08),'quarter':(3,-4,.08),'right_quarter':(-3,-4,.08),
           'left_side':(4,0,.08),'right_side':(-4,0,.08),'rear':(0,4,.08)}
    source_rows={}
    for name in names:
        ob=bpy.data.objects[name]
        attr='R30_original_source_vertex' if 'R30' in name else 'R32_original_arm_source_vertex'
        ids=[int(d.value) for d in ob.data.attributes[attr].data]
        groups={g.index:g.name for g in ob.vertex_groups}
        source_rows[name]={'vertices': [{'id':v.index,'persistent_source_id':ids[v.index],
                           'raw_co':list(v.co),'weights':{groups[g.group]:g.weight for g in v.groups}}
                          for v in ob.data.vertices],
                          'raw_polygons':[list(p.vertices) for p in ob.data.polygons],
                          'matrix_world':[list(row) for row in ob.matrix_world]}
    all_rows=[]
    for frame in (240,266,285,301,330,344):
        bpy.context.scene.frame_set(frame); bpy.context.view_layer.update()
        worlds={}; verts=[]; tris=[]; labels=[]
        for ob in sorted(bpy.data.objects,key=lambda o:o.name):
            if ob.type!='MESH' or ob.hide_render or ob.hide_viewport or ob.name in ('Ground','Lord_R37_Native_Cape_Replay'):
                continue
            world,tri,poly,mats=capture_mesh(ob)
            if len(tri)==0: continue
            worlds[ob.name]=(world,tri,poly)
            offset=len(verts); verts.extend(world.tolist()); tris.extend((tri+offset).tolist())
            labels.extend((ob.name,int(i),int(p)) for i,p in enumerate(poly))
        tree=BVHTree.FromPolygons(verts,tris,all_triangles=True,epsilon=0)
        for name in names:
            world,tri,poly=worlds[name]; points=world[tri]
            assert len(points)>0
            for view,direction in views.items():
                d=Vector(direction).normalized(); visible=set(); samples={}
                for tid,T in enumerate(points):
                    locations=[T.mean(0),T[0]*.7+T[1]*.15+T[2]*.15,
                               T[1]*.7+T[2]*.15+T[0]*.15,T[2]*.7+T[0]*.15+T[1]*.15]
                    for P in locations:
                        hit,norm,index,distance=tree.ray_cast(Vector(P)+d*4,-d,4.01)
                        if index is not None and labels[index][0]==name and abs(distance-4)<.0001:
                            visible.add(tid); samples[tid]=list(hit); break
                all_rows.append({'frame':frame,'object':name,'view':view,'visible_native_triangles':sorted(visible),
                                 'visible_raw_polygons':sorted({int(poly[i]) for i in visible}),
                                 'visible_native_vertices':sorted({int(v) for i in visible for v in tri[i]}),
                                 'example_points':{str(k):v for k,v in list(samples.items())[:8]}})
        print('## R38 actual cloth visibility',frame,flush=True)
    assert sha(SOURCE)==HASH
    report={'source_sha256':HASH,'recipe_sha256':sha(__file__),'capture_helper_sha256':sha(OWN/'capture.py'),
            'status':'ACTUAL SOURCE EXPOSED SUPPORT FACE IDENTIFICATION; NOT A VISUAL ACCEPTANCE RULE',
            'source_rows':source_rows,'rows':all_rows,'native_saves':0,
            'limits':'Orthographic first-hit ray tests use actual saved equipped scene with cape/ground excluded only in the query, no model changes. Four interior samples per actual support triangle, six views/six cited phases. Partially visible triangles can be missed; intentional exposed connection cloth is not automatically clipping. Raw IDs are exact source attributes, not guessed anatomy.'}
    (out/'visibility.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('## R38 visibility completed',out,flush=True)

if __name__=='__main__':main()
