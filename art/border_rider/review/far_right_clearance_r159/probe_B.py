"""One continuous turn-driven clearance control; actual rigid shaft, fixed rider."""
import sys,json,math,time
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent; R=O.parents[3]
S=R/'art/border_rider/review/directional_back_slide_r158'
sys.path[:0]=[str(R/'art/border_rider/review/soft_sling_shot_r156'),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/shoulder_sling_r146')]
import inspect_fitting as read,geometry_reader as geo,rigid_lance
from streaming_hash import install_streaming_sha
install_streaming_sha(read)
row=json.loads((S/'build_standing_aim_3_J_portable.json').read_bytes())
source=R/row['candidate']; assert read.sha(source)==row['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source)); scene=bpy.context.scene
base=np.load(S/'_work/captured_gear_standing_aim_3_J.npz')['guide']
motion=row['motion']; assert base.shape==(239,2,3) and len(motion)==239
def trajectory(amount,lateral):
    guides=[]
    for guide,m in zip(base,motion):
        axis=guide[1]-guide[0]; axis/=np.linalg.norm(axis)
        bearing=np.array(m['saddle_side_contact']); z=guide[0,2]
        upper=guide[0]+axis*((1.965-z)/axis[2])
        weight=math.sin(min(abs(math.radians(m['torso_yaw_deg'])),math.pi)/2)**2
        upper+=np.array([lateral*weight,(amount-.15)*weight,0])
        axis=upper-bearing;axis/=np.linalg.norm(axis)
        bottom=bearing-axis*((bearing[2]-z)/axis[2])
        guides.append([bottom,bottom+axis])
    return np.array(guides,dtype=np.float32)
hard=('BR_R89_Display_Kenchoo_Body_CC0_Gaits_PROOF','BR_R89_Display_Kenchoo_Sphere','BR_R89_Display_Kenchoo_Sphere.001','BR_R89_Display_Warrior_Part_Upper','BR_R89_Display_Warrior_Part_Skirt_L','BR_R89_Display_Warrior_Part_Skirt_R','BR_R89_Display_Warrior_Part_Leg_L','BR_R89_Display_Warrior_Part_Leg_R','BR_R89_Display_Male_Peasant_Arms','BR_R89_Display_BR_Bow')
old=json.loads((S/'saved_audit_standing_aim_3_J.json').read_bytes())
failed=sorted({h['frame'] for h in old['hard_lance_body_horse_hits']}|{p['frame'] for p in json.loads((O/'saved_audit_A.json').read_bytes())['contacts']['R159_Carried_Lance'] for h in p['hits'] if h['name']=='BR_R89_Display_BR_Bow'})
phases=sorted(set([691+2*i for i in range(60)]+[810]+[f+d for f in failed for d in (-.25,0,.25)]))
cache={}
for i,f in enumerate(phases):
    read.frame(f); cache[f]={}
    for name in hard:
        p,t=geo.world(bpy.data.objects[name]);cache[f][name]=BVHTree.FromPolygons(p,t,all_triangles=True)
print('## R159 CACHED',len(phases),'phases including all prior rider and bow crossing quarters',flush=True)
me=bpy.data.meshes.new('R159_probe_guide');me.from_pydata([[0,0,0],[0,0,1]],[],[])
guide=bpy.data.objects.new('R159_probe_guide',me);scene.collection.objects.link(guide);guide.hide_render=True
pole=bpy.data.objects['R158_Carried_Lance'].copy();pole.data=pole.data.copy();scene.collection.objects.link(pole);pole.name='R159_probe_pole'
for mod in list(pole.modifiers):pole.modifiers.remove(mod)
rigid_lance.attach(pole,guide,np.load(R/'art/border_rider/review/shoulder_sling_r146/_work/canonical_lance.npz')['points'])
results=[]
for amount,lateral in ((.15,0),(.34,0),(.24,-.10),(.24,.10),(.34,-.10),(.34,.10),(.34,-.20),(.34,.20),(.44,-.10),(.44,.10)):
    path=trajectory(amount,lateral);hits=[]
    for f in phases:
        read.frame(f);u=(f-691)*2;i=min(int(u),238);w=u-i
        value=path[i] if i==238 else path[i]*(1-w)+path[i+1]*w
        guide.data.vertices.foreach_set('co',value.ravel());guide.data.update();bpy.context.view_layer.update()
        p,t=geo.world(pole);tree=BVHTree.FromPolygons(p,t,all_triangles=True)
        for name,other in cache[f].items():
            overlap=tree.overlap(other)
            if overlap:hits.append({'frame':f,'mesh':name,'triangle_pairs':len(overlap)})
    results.append({'rearward_slide_m':amount,'lateral_slide_m':lateral,'hard_hits':hits})
    print('## R159 B CONTROL',amount,lateral,'hits',len(hits),'phases',sorted({h['frame'] for h in hits}),flush=True)
out={'source':row['candidate'],'source_sha256':row['candidate_sha256'],'coverage':'Actual production rigid GeometryNodes shaft at all previous failed quarter phases and neighbors plus every2frames; full saved audit required.','phases':phases,'trials':results,'preserved':'All original rider/horse/hand poses. One global turn-driven rearward slide amplitude; fixed saddle-side bearing.'}
(O/'probe_B.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
assert results[0]['hard_hits'],'Known failed J must remain RED'
passing=next((v for v in results[1:] if not v['hard_hits']),None); assert passing,'No sampled passing candidate'
(O/'selection_B.json').write_text(json.dumps({'amount':passing['rearward_slide_m'],'lateral':passing['lateral_slide_m'],'scope':'Probe only; full saved clearance and visual review pending'},indent=2)+'\n')
print('## R159 B SELECTED',passing['rearward_slide_m'],passing['lateral_slide_m'],flush=True)
