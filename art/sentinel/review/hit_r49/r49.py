"""Complete supported chest hit using original Quaternius recoil on accepted carry."""
import importlib.util,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];MEDIA=Path('D:/CodexArtReviews/sentinel_hit_r49');OUT=MEDIA/'out';OUT.mkdir(parents=True,exist_ok=True)
sp=importlib.util.spec_from_file_location('r49_checkpoint',HERE.parent/'walk_free_swing_r48/r48.py');r=importlib.util.module_from_spec(sp);sp.loader.exec_module(r)
a=r.a;n=r.n;review=r.review;SOURCE=r.CANDIDATE;CANDIDATE=MEDIA/'Sentinel_Hit_R49.blend';DURATION=.6;CORE=('pelvis','spine_01','spine_02','spine_03','neck_01','Head');ALLOWED=CORE+('thigh_l','calf_l','foot_l','thigh_r','calf_r','foot_r','upperarm_r')
assert a.c.shot.sha(SOURCE)=='279b0708601ddc10169d312066ceac857ecc4a3bfa7eaa5f51bb9c12dd06a429'
n.HERE=HERE;review.HERE=HERE;a.SOURCE=SOURCE;a.CANDIDATE=CANDIDATE;a.MEDIA=MEDIA;a.OUT=OUT;a.CLIPS={'hit':'Hit_Chest'};a.ACTIONS={'hit':'Sentinel_Hit_R49'};a.DURATIONS={'hit':DURATION}
def write(name,data):(HERE/name).write_text(json.dumps(a.c.shot.plain(data),indent=2)+'\n',encoding='utf-8',newline='\r\n')
a.write=write
pose=r.pose

def frame(sen,p,kind,j):
 bow=p.m['hand_l']@Matrix(a.MOUNT['bow_mount']);return {'pose':p,'bow':bow,'nock':bow@Vector(a.MOUNT['rest_nock']),'arrow':None,'source_phase':j,'phase':j+1,'time_s':j/64*DURATION}
a.frame=frame

def contacts(sen,p,j,sel,allowed):
 f=frame(sen,p,'hit',j);sen.tt.rotation_euler.z=0;a.m.old.show(sen,f);hits,regions=a.a.totals(sen,sel,allowed);q={s:a.a.quiver_contacts(sen,sel,s) for s in 'lr'};grip=sen.H@f['bow'].translation
 props={name:sum(a.c.bs.crossings_away(obj,[o],[grip],.12) for o in sen.body+sen.review_shield+[sen.quiver]) for name,obj in [('bow',sen.bow),('string',sen.string)]}
 return {'key':j,'body':hits,'regions':regions,'quiver':q,'props':props}

def prepare():
 sen=a.setup();rig=sen.rig;rig.animation_data.action=bpy.data.actions['Sentinel_Alert_Idle_R39'];bpy.context.scene.frame_set(1);bpy.context.view_layer.update();base={b.name:Matrix.LocRotScale(b.matrix_basis.translation,b.matrix_basis.to_quaternion().normalized(),Vector((1,1,1))) for b in rig.pose.bones};before=pose(sen,base);rig.animation_data.action=None
 selected=a.v.c.regions(sen);allowed=a.v.seam_permissions(sen);old=set(bpy.data.objects);oldactions=set(bpy.data.actions);bpy.context.scene.render.fps=30;bpy.ops.import_scene.gltf(filepath=str(a.DONOR));src=next(o for o in set(bpy.data.objects)-old if o.type=='ARMATURE')
 for ob in set(bpy.data.objects)-old:
  if ob.type=='MESH':ob.hide_render=True;ob.hide_viewport=True
 action=next(x for x in set(bpy.data.actions)-oldactions if x.name.split('.')[0]=='Hit_Chest');a.ac.play(src,action);lo,hi=action.frame_range
 for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
 retarget=a.ac.retarget_action(src,rig,range(math.floor(lo),math.ceil(hi)+1),'R49_RAW_Hit_Chest');a.ac.play(rig,retarget)
 def sample_donor(t):
  f=lo+(hi-lo)*t;bpy.context.scene.frame_set(math.floor(f),subframe=f-math.floor(f));bpy.context.view_layer.update();return {name:rig.pose.bones[name].matrix_basis.copy() for name in CORE}
 donor_rows=[sample_donor(i/64) for i in range(65)];rig.animation_data.action=None
 def donor(t):
  f=t*64;i=min(63,math.floor(f));w=f-i
  return {name:Matrix.LocRotScale(donor_rows[i][name].translation.lerp(donor_rows[i+1][name].translation,w),donor_rows[i][name].to_quaternion().slerp(donor_rows[i+1][name].to_quaternion(),w),Vector((1,1,1))) for name in CORE}
 end=donor(1);peak=donor(0);rows=[];checks=[];records=[];root=a.m.prior.prior.source;root.OUT=OUT
 for j in range(65):
  seconds=j/64*DURATION
  if seconds<.1:
   u=seconds/.1;weight=u*u*(3-2*u);raw={name:Matrix.LocRotScale(end[name].translation.lerp(peak[name].translation,weight),end[name].to_quaternion().slerp(peak[name].to_quaternion(),weight),Vector((1,1,1))) for name in CORE}
  else:raw=donor(min(1,(seconds-.1)/.4))
  basis={name:mat.copy() for name,mat in base.items()}
  for name in CORE:
   loc,q,scale=base[name].decompose();delta=end[name].to_quaternion().inverted()@raw[name].to_quaternion();loc+=raw[name].translation-end[name].translation;basis[name]=Matrix.LocRotScale(loc,q@delta,Vector((1,1,1)))
  p=pose(sen,basis)
  peak_angle=math.sqrt(sum(end[name].to_quaternion().rotation_difference(peak[name].to_quaternion()).angle**2 for name in CORE));angle=math.sqrt(sum(end[name].to_quaternion().rotation_difference(raw[name].to_quaternion()).angle**2 for name in CORE));intensity=min(1,angle/max(peak_angle,1e-6));p.rotate('upperarm_r',Quaternion(Vector((0,1,0)),math.radians(4*intensity)));p.rotate('upperarm_r',Quaternion(Vector((1,0,0)),math.radians(-8*intensity)))
  for _ in range(3):
   for side in 'lr':
    distance=before.head('foot_'+side)-p.head('thigh_'+side);maximum=p.length['thigh_'+side]+p.length['calf_'+side]-.0021
    if distance.length>maximum:p.apply('pelvis',Matrix.Translation(Vector((0,0,-(distance.length-maximum)/max(.5,abs(distance.normalized().z))-.0001))))
  for side in 'lr':
   pole=before.head('calf_'+side)-(before.head('thigh_'+side)+before.head('foot_'+side))/2;short,knee=a.c.br.hinge_limb(p,'thigh_'+side,'calf_'+side,before.head('foot_'+side),pole,sen.signs['thigh_'+side]);assert short<1e-5;p.set('foot_'+side,before.m['foot_'+side].copy())
  clean={name:Matrix.LocRotScale(mat.translation,mat.to_quaternion().normalized(),Vector((1,1,1))) for name,mat in p.basis().items()};p=pose(sen,clean);rows.append(clean)
  local=max(abs(clean[name][i][k]-base[name][i][k]) for name in clean if name not in ALLOWED for i in range(4) for k in range(4));foot=max(abs(p.m[name][i][k]-before.m[name][i][k]) for name in before.subtree('foot_l')+before.subtree('foot_r') for i in range(4) for k in range(4));assert local<2e-5 and foot<2e-5,(j,local,foot,sorted([(max(abs(clean[name][i][k]-base[name][i][k]) for i in range(4) for k in range(4)),name) for name in clean if name not in ALLOWED],reverse=True)[:4])
  records.append({'phase':j/64,'recoil_intensity':intensity,'protected_local_error':local,'foot_world_error':foot,'pelvis':list(p.head('pelvis')),'head':list(p.head('Head')),'trunk_pitch_deg':r.prior.prior.angles(p)['trunk_pitch_deg'],'left_elbow_deg':a.a.left_signed(p),'right_elbow_deg':a.a.signed_bend(p),'right_wrist_deg':a.c.br.wrist_bend(p,'r',sen.grip['r']['straight'])})
  if j%4==0:
   c=contacts(sen,p,j,selected,allowed);checks.append(c);print('R49 RECIPE',j,c['body'],c['quiver'],c['props'],records[-1],flush=True)
  if j in (0,8,24,40,64):
   f=frame(sen,p,'hit',j)
   for view,angle in [('front',0),('right',90),('quarter',45)]:root.render(sen,f,'recipe_'+view,angle)
 rig.animation_data.action=None
 write('fitted.json',{'basis':{'hit':rows},'mount':a.MOUNT['bow_mount'],'rest_nock':a.MOUNT['rest_nock'],'source_sha256':a.c.shot.sha(SOURCE),'entry_action':'Sentinel_Alert_Idle_R39','reference':'Quaternius CC0-1.0 Hit_Chest; original1/3second recoil recovery, rest-aware target transfer','timing':'0.1s source-derived recoil entry;0.4s original recovery mapped from source0..1/3s;0.1s neutral settle','allowed':ALLOWED});write('scope_recipe.json',{'source_sha256':a.c.shot.sha(SOURCE),'rows':records});write('recipe_contacts.json',{'rows':checks});write('fit_metrics.json',{'hit':{'stride_m':0,'plants':{'l':[0,64],'r':[0,64]}}})

def build():
 checks=json.loads((HERE/'recipe_contacts.json').read_text())['rows'];assert len(checks)==17 and all(x['body']==0 and not sum(x['quiver'].values()) and not sum(x['props'].values()) for x in checks);n.build();bpy.data.actions['Sentinel_Hit_R49']['review']='Complete chest recoil and return; current approved carry and192old actions protected; pending author';bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE),compress=True,check_existing=False);data=json.loads((HERE/'preservation.json').read_text());data['candidate_sha256']=a.c.shot.sha(CANDIDATE);write('preservation.json',data)
def clips():
 sen=a.setup(True);root=a.m.prior.prior.source;root.OUT=OUT
 for j in range(31):
  f=n.native(sen,'hit',j/30);f['phase']=j+1
  for view,angle in [('front',0),('left',-90),('right',90),('rear',180),('quarter',45)]:root.render(sen,f,'hit_'+view,angle)
  root.render(sen,f,'hit_game',45,True)
 write('review_inputs.json',{'candidate_sha256':a.c.shot.sha(CANDIDATE),'source_sha256':a.c.shot.sha(SOURCE),'donor_sha256':a.c.shot.sha(a.DONOR),'views':['front','left','right','rear','quarter','game'],'samples_per_view':31,'production_materials':True,'duration_s':DURATION,'author_review':'pending'})
def audit():
 review.audit();data=json.loads((HERE/'audit.json').read_text());data['limitations']=data['limitations'].replace('across both complete reopened loops','across the complete hit reaction').replace('Run includes deliberate flight.','');write('audit.json',data)
def scope():
 sen=a.setup(True);rig=sen.rig;rig.animation_data.action=bpy.data.actions['Sentinel_Alert_Idle_R39'];bpy.context.scene.frame_set(1);bpy.context.view_layer.update();base={b.name:Matrix.LocRotScale(b.matrix_basis.translation,b.matrix_basis.to_quaternion().normalized(),Vector((1,1,1))) for b in rig.pose.bones};before=pose(sen,base);rows=[]
 for j in range(129):
  f=n.native(sen,'hit',j/128);p=f['pose'];basis=p.basis();local=max(abs(basis[name][i][k]-base[name][i][k]) for name in basis if name not in ALLOWED for i in range(4) for k in range(4));foot=max(abs(p.m[name][i][k]-before.m[name][i][k]) for name in before.subtree('foot_l')+before.subtree('foot_r') for i in range(4) for k in range(4));assert local<2e-5 and (j%2 or foot<2e-5),(j,local,foot)
  rows.append({'phase':j/128,'protected_local_error':local,'foot_world_error':foot,'foot_position_error_m':max((p.head('foot_'+side)-before.head('foot_'+side)).length for side in 'lr'),'foot_rotation_error_deg':max(math.degrees(p.m['foot_'+side].to_quaternion().rotation_difference(before.m['foot_'+side].to_quaternion()).angle) for side in 'lr'),'head':list(p.head('Head')),'pelvis':list(p.head('pelvis')),'trunk_pitch_deg':r.prior.prior.angles(p)['trunk_pitch_deg'],'right_elbow_deg':a.a.signed_bend(p),'left_elbow_deg':a.a.left_signed(p),'right_wrist_deg':a.c.br.wrist_bend(p,'r',sen.grip['r']['straight'])})
 spans={'head_backward_m':max(x['head'][1] for x in rows)-min(x['head'][1] for x in rows),'pelvis_bob_m':max(x['pelvis'][2] for x in rows)-min(x['pelvis'][2] for x in rows),'trunk_pitch_span_deg':max(x['trunk_pitch_deg'] for x in rows)-min(x['trunk_pitch_deg'] for x in rows)};assert spans['head_backward_m']>.10 and spans['trunk_pitch_span_deg']>10
 assert max(row['foot_position_error_m'] for row in rows)<.0005 and max(row['foot_rotation_error_deg'] for row in rows)<.1
 write('native_scope.json',{'candidate_sha256':a.c.shot.sha(CANDIDATE),'samples':129,'allowed_local_joints':ALLOWED,'actual_motion_spans':spans,'rows':rows,'coverage':'Saved129keys/midpoints against canonical accepted R39 entry controls: all unlisted locals preserved; Exact fitted-key foot world targets; native interpolated midpoints measured against0.5mm positional/0.1degree orientation support bounds. Separate actual sole/contact/plant checks remain. Original fingers, soft elbows/wrists and left bow carry protected. Source R39 unit-quaternion normalization differs only at floating-point noise; original192source actions/assets unchanged.'})
if __name__=='__main__':{'prepare':prepare,'build':build,'fresh':n.fresh,'audit':audit,'clips':clips,'scope':scope}[sys.argv[sys.argv.index('--')+1]]()
