"""Read-only audition: held shaft directions/contacts during existing extension."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/vanguard/relaxed_sword_candidate'),str(REPO/'art/tools')];import common as h,gear_kit as gk
m=json.loads((HERE.parent/'javelin_acceleration_r83/manifest.json').read_text());rig=bpy.data.objects[m['rig']];h.c.ac.play(rig,bpy.data.actions[m['action']]);socket=Matrix(m['overhand_socket_hand_local']);aim=Vector(m['trajectory']);jav=bpy.data.objects['Vanguard_Javelin_Throw'];jav.animation_data_clear();jav.hide_render=False;rows=[]
def tree(n):
 v,t=gk.world_mesh(bpy.data.objects[n]);return BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
for f in range(57,70):
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update();palm=rig.matrix_world@rig.pose.bones['hand_r'].matrix@socket;jav.matrix_world=palm;bpy.context.view_layer.update()
 tr=tree(jav.name);hits={n:len(tr.overlap(tree(n))) for n in ('Vanguard_Kite_Shield','Vanguard_Javelin_Left_B','Vanguard_Javelin_Left_C','Vanguard_War_Helmet','Vanguard_Fantasy_Scale_Torso_Skirt_R17')};hits={n:v for n,v in hits.items() if v}
 r={'frame':f,'aim_error_deg':math.degrees(palm.to_3x3().col[2].normalized().angle(aim)),'contacts':hits};rows.append(r);print('##',r,flush=True)
(HERE/'release_probe.json').write_text(json.dumps(rows,indent=2)+'\n')
