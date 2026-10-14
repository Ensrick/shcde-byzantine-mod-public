from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from adopt import *
out=[]
for kind in ['attentive','relaxed','look']:
    opened('scale');r=bpy.data.objects[a.ACTOR];cap=CAP[kind]
    with bpy.data.libraries.load(cap['source'],link=False) as (src,dst):dst.actions=list(cap['actions'].values())
    for n,act in zip(cap['actions'],dst.actions):bpy.data.objects[n].animation_data.action=act
    scope=cuff_scope('scale')
    for phase in ([1,73,145] if kind!='look' else [1,69,193,289]):
        a.frame(phase);hits=cuff_contacts(scope);q,u=skin_mesh(bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']);metal='Mameluke_R88_Cataphract_R83_Full_Original_boots';v,t=skin_mesh(bpy.data.objects[metal]);pairs=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True).overlap(BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True))
        points=grip_geometry.points(v,t,q,u,pairs);w=(r.matrix_world@r.pose.bones['hand_r'].matrix).translation
        row={'kind':kind,'frame':phase,'fixed_cuff':hits,'all_metal_hand_contact_points':points.tolist(),'wrist_world':list(w),'contact_wrist_distances_m':np.linalg.norm(points-np.array(w),axis=1).tolist()}
        out.append(row);write('contact_probe.json',out);print('## actual baseline/transfer cuff',kind,phase,hits,'contact points',len(points),flush=True)
