"""R65 mounted adaptation of KayKit's complete CC0 1H stab.

Uses measured donor shoulder/elbow/hand and chest-turn trajectory, with mounted
seat support and bounded native controls. It is an adaptation, not a direct
retarget or a certified historical technique. Original fist geometry retained.
The older mace recipe supplies seat following, native controls and collision
capture only; no mace motion keys are used.
"""
from pathlib import Path
import json,sys
H=Path(__file__).resolve().parent;R=H.parents[3]
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/lance_thrust_r65');W.mkdir(parents=True,exist_ok=True)
driver=R/'art/cataphract/review/mace_swing_r55/melee.py'
code=driver.read_text(encoding='utf-8')
code=code[:code.index("if MODE == 'axes':")]
code=code.replace("H = Path(__file__).resolve().parent; R = H.parents[3]",'H = R65_H; R = R65_R')
code=code.replace("W = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/mace_swing_r55'); W.mkdir(parents=True, exist_ok=True)",'W=R65_W')
ns={'__file__':str(driver),'R65_H':H,'R65_R':R,'R65_W':W}
exec(compile(code,str(driver),'exec'),ns)
globals().update({k:v for k,v in ns.items() if k not in ['__file__','H','R','W','code','ns']})
MATERIALS={m.name:c.material_hash(m) for m in bpy.data.materials}
REST_BONES={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in [rig,horse]}
# Preserve the old mace socket and hidden mace for the native socket validator.
lance=bpy.data.objects['Cataphract_Lance'];mace.hide_render=True;mace.hide_set(True)
lance.hide_render=False;lance.hide_set(False)
grip=mace.matrix_basis@Vector((0,0,.12))
rotation=Vector((0,0,1)).rotation_difference(MACE_AXIS).to_matrix().to_4x4()
rotation.translation=grip-rotation.to_3x3()@Vector((0,0,.8))
lance.parent=socket;lance.matrix_parent_inverse=Matrix.Identity(4);lance.matrix_basis=rotation
bpy.context.view_layer.update()
LANCE_MOUNT=lance.matrix_basis.copy()
FINGERS=[n for n in base if any(t in n.lower() for t in ['thumb','index','middle','ring','pinky'])]
assert FINGERS, 'No original finger bones found for preservation check'
donor=json.loads((H/'donor_samples.json').read_text())
KEYS=[]
for row in donor['samples']:
 b=row['bones'];shoulder=np.array(b['upperarm.r']['head']);hand=np.array(b['hand.r']['head']);elbow=np.array(b['lowerarm.r']['head'])
 # Stylized donor limbs become measured targets; mounted elbow stays outside
 # torso and low. Short sword grip orientation is replaced by a long-shaft aim.
 ho=(hand-shoulder)*.80;eo=(elbow-shoulder)*.80
 ho[0]=min(ho[0],-.12);eo[0]=min(eo[0],-.075)
 reach=max(0,min(1,(-ho[1]-.04)/.18))
 ho[2]-=.17*reach;eo[2]-=.04*reach
 # Donor chest shift becomes a supported lean; no foot lunge, pelvis translation
 # or frozen foot retarget. Donor turn is read from shoulder displacement.
 chest=np.array(b['chest']['head']);spine=np.array(b['spine']['head'])
 pitch=float(np.degrees(np.arctan2(-(chest-spine)[1],(chest-spine)[2])))
 yaw=-float(np.degrees(np.arctan2(shoulder[1]-chest[1],-(shoulder[0]-chest[0]))))*.4
 # R65 trial 3 collar stretched during the stylized donor's rapid turn.
 # Retain every donor phase, allocate more time to the whole windup/drive and
 # reduce mounted torso excursion; do not stiffen cloth or relax its gates.
 frame=float(np.interp(row['frame'],[0,7.2,12,19.2,38.4],[0,16,32,38,72]))
 KEYS.append({'frame':frame,'hand':ho.tolist(),'elbow':eo.tolist(),'direction':[.12,1,-.13], 'torso':[yaw,2,pitch*.85],'head':[0,-5]})

def solve_target(key,start):
 seat=apply_body(key['frame'],key['torso'],key['head'])
 S=rig.matrix_world@rig.pose.bones['upperarm_r'].head
 target=S+seat.to_3x3()@Vector(key['hand']);etarget=S+seat.to_3x3()@Vector(key['elbow']);tdir=(seat.to_3x3()@seat_vec(*key['direction'])).normalized()
 # All 7 values stay within existing native limits, with continuity regularizer.
 def cost(v):
  set_arm(clamp(v));p,d=hand_state();e=rig.matrix_world@rig.pose.bones['lowerarm_r'].head
  return ((p-target).length/.04)**2+((e-etarget).length/.07)**2+(math.degrees(d.angle(tdir))/2)**2+1e-5*float(((v-start)**2).sum())
 candidates=[start,start+np.array([20,0,20,-15,0,0,0]),start+np.array([-20,0,-20,15,0,0,0])]
 results=[]
 for candidate in candidates:
  simplex=[clamp(candidate)]+[clamp(candidate+np.eye(7)[i]*10) for i in range(7)];values=[cost(v) for v in simplex]
  for iteration in range(650):
   order=np.argsort(values);simplex=[simplex[i] for i in order];values=[values[i] for i in order]
   if values[-1]-values[0]<.001:break
   center=np.mean(simplex[:-1],axis=0);xr=clamp(center+(center-simplex[-1]));fr=cost(xr)
   if fr<values[0]:
    xe=clamp(center+2*(xr-center));fe=cost(xe);simplex[-1],values[-1]=(xe,fe) if fe<fr else (xr,fr)
   elif fr<values[-2]:simplex[-1],values[-1]=xr,fr
   else:
    xc=clamp(center+.5*((xr if fr<values[-1] else simplex[-1])-center));fc=cost(xc)
    if fc<min(fr,values[-1]):simplex[-1],values[-1]=xc,fc
    else:
     simplex=[simplex[0]]+[clamp(simplex[0]+.5*(v-simplex[0])) for v in simplex[1:]];values=[cost(v) for v in simplex]
  best=int(np.argmin(values));results.append((simplex[best],values[best]))
 v,value=min(results,key=lambda x:x[1]);v=clamp(v);set_arm(v);p,d=hand_state()
 return v,{'hand_error_m':(p-target).length,'shaft_aim_error_deg':math.degrees(d.angle(tdir)),'cost':float(value)}
if MODE=='solve':
 fast(True);start=rest_controls();solved=[]
 for key in KEYS:
  v,err=solve_target(key,start);start=v
  solved.append({**key,'controls':v.tolist(),'fit':err});print('## lance key',key['frame'],err,flush=True)
 # Explicit duplicate endpoint: prevent an independently solved identical pose
 # from introducing a different control branch at the repeat boundary.
 solved[-1]['controls']=solved[0]['controls'].copy()
 fast(False);(H/'keys.json').write_text(json.dumps({'donor':{k:donor[k] for k in ['path','sha256','license','action','range']},'source_scene_sha256':ref['scene_sha256'],'mount':list(map(list,LANCE_MOUNT)),'keys':solved},indent=2));sys.exit(0)
keys=json.loads((H/'keys.json').read_text())['keys']
CTRL=[(k['frame'],k['controls']) for k in keys[:-1]];TORSO=[(k['frame'],k['torso']) for k in keys[:-1]];HEAD=[(k['frame'],k['head']) for k in keys[:-1]]
# Use the existing driver's checked full capture/render machinery; change only
# weapon contacts to the lance and output names. Its helpers reference globals.
tail=driver.read_text(encoding='utf-8');tail=tail[tail.index('CLOTH = None'):]
tail=tail.replace('mt = tri_tree(mace)','mt = tri_tree(lance)').replace('mace_triangle_pairs','lance_triangle_pairs')
tail=tail.replace("head_w = socket.matrix_world @ MACE_HEAD","head_w = lance.matrix_world @ Vector((0,0,3.3))")
tail=tail.replace("'Cataphract_Mace_Swing_R55'","'Cataphract_Lance_Thrust_R65'")
tail=tail.replace("((0, -.02, 1.35), (1, 0, -.16), 3.6)","((-.10, -.90, 1.45), (1, 0, -.12), 5.2)")
tail=tail.replace("((0, -.02, 1.35), (.72, .7, -.24), 3.6)","((-.10, -.80, 1.45), (.72, .7, -.24), 5.2)")
tail=tail.replace("(640, 640)","(540, 540)")
tail=tail.replace("frames = [int(x) for x in OPT['frames'].split('+')]", "VIEWS['arm']=((-.38,-.35,1.84),(1,.15,-.14),1.45)\nframes = [int(x) for x in OPT['frames'].split('+')]")
tail=tail.replace("pose(f); checks.append(attack_checks(f))", "pose(f); checks.append(attack_checks(f))\n    safe_pose.controls.validate(rig, setup)\n    assert lance.parent==socket and max(abs(a-b) for x,y in zip(lance.matrix_basis,LANCE_MOUNT) for a,b in zip(x,y))<1e-6\n    finger_error=max(abs(a-b) for n in FINGERS for x,y in zip(rig.pose.bones[n].matrix_basis,base[n]) for a,b in zip(x,y))\n    checks[-1]['original_finger_local_matrix_max_error']=finger_error\n    assert finger_error<1e-6, 'Original fingers changed'")
tail=tail.replace("HANDS = [n", "CLEAR['saddle']=[o.name for o in scene.objects if o.type=='MESH' and 'Curved_' in o.name and not o.hide_render]\nCLEAR['horse head armor']=['Cataphract_R9_Joined_Poll_Face_Armor']\nassert all(bpy.data.objects.get(n) is not None for names in CLEAR.values() for n in names), 'Missing contact surface'\nHANDS = [n")
tail=tail.replace("if MODE == 'capture':","if MODE == 'capture':")
exec(compile(tail,str(driver),'exec'),globals())
if MODE=='review' and OPT.get('persist')=='1':
 assert not bad, 'Unresolved equipped contact/arm failures'
 assert all(c.material_hash(bpy.data.materials[n])==value for n,value in MATERIALS.items()),'Protected material changed'
 assert all(max(abs(a-b) for x,y in zip(bpy.data.objects[n].data.bones[bone].matrix_local,matrix) for a,b in zip(x,y))<1e-6 for n,bones in REST_BONES.items() for bone,matrix in bones.items()),'Rest bone changed'
 save_source=R/'art/cataphract/review/soft_melee_cape_r58/save_scene.py'
 save_ns={'__file__':str(save_source)}
 save_code=save_source.read_text(encoding='utf-8').replace('R58','R65').replace('Protected R55b attack, original grips/modes, original plume cache','Adapted KayKit complete 1H stab, original guarded grip, freshly solved cape/plume')
 exec(compile(save_code,str(save_source),'exec'),save_ns)
 save_ns['save'](globals(),W/'Cataphract_Lance_R65_Preview.blend')
 (H/'preservation.json').write_text(json.dumps({'protected_materials':MATERIALS,'protected_rest_bones':REST_BONES,'finger_bones':FINGERS,'original_finger_basis':{n:list(map(list,base[n])) for n in FINGERS},'lance_fixed_mount':list(map(list,LANCE_MOUNT)),'status':'Unchanged material graphs/rest matrices; original fingers unchanged at all source frames; source mesh hashes checked by save recipe'},indent=2))
