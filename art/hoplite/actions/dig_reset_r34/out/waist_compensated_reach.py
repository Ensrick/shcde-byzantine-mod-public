"""Two waist translations while exact v3 upper chest is held; no cap changes."""
import bpy,json,math,sys,importlib.util,time
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(H/'reference'))
import guard_upper_body as g
import validate_cycle as c
K=json.loads(g.KEY.read_text(encoding='utf-8'));rig=bpy.data.objects[g.RIG_NAME];guard=g.NativeGuard(rig,K)
foot={s:(rig.matrix_world@rig.pose.bones['foot_'+s].matrix).copy() for s in 'lr'}
sourceheads={n:(rig.matrix_world@rig.pose.bones[n].matrix).translation.copy() for n in ('spine_01','spine_02','spine_03')}
sourcebones={n:{'parent':rig.data.bones[n].parent.name if rig.data.bones[n].parent else None,'connected':rig.data.bones[n].use_connect,'restlength':rig.data.bones[n].length,'head_world':list(sourceheads[n])} for n in sourceheads}
sourceSkin=c.evaluated_triangles(['Male_Peasant_Arms'],rig,'l',distal=True);sourceCoat=c.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig)
def faces_cross(a,b):
 return {tuple(a['faces'][ia]) for ia,ib in a['tree'].overlap(b['tree']) if c.triangle_pair_kind([a['verts'][i] for i in a['faces'][ia]],[b['verts'][i] for i in b['faces'][ib]])=='crossing'}
allowedL=faces_cross(sourceSkin,sourceCoat)
forearmIDs={};obj=bpy.data.objects['Male_Peasant_Arms'];eo=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());me=eo.to_mesh();groups={q.name:q.index for q in obj.vertex_groups}
for s in 'lr':forearmIDs[s]=[v.index for v in me.vertices if sum(q.weight for q in v.groups if q.group==groups['lowerarm_'+s])>.5]
eo.to_mesh_clear()
import build_cycle as d
from inspect_initial import closed_convex_surface
scene=H/'out/initial_pose_v3.blend';params=H/'out/initial_pose_v3.json';case=H/'case.json';calpath=H.parent/'dig_grip_r14/surface_calibration.json'
shafthelper=H.parent/'dig_initial_pose_r33/reference/inspect_initial_pose.py';spec=importlib.util.spec_from_file_location('waist_exact_wood',shafthelper);shaft=importlib.util.module_from_spec(spec);spec.loader.exec_module(shaft);cal=json.loads(calpath.read_text(encoding='utf-8'))
pins={p:g._sha(p) for p in (g.SOURCE,g.KEY,Path(g.__file__),g.HELPERS/'arm_solver.py',g.HELPERS/'build_cycle.py',scene,params,case,calpath,shafthelper)}
if pins[scene]!='76c1315c225340ffb54aeb19f0bab51df9e4e3703539e928b577f3a54b91d44f':raise ValueError('Exactv3required')
bpy.ops.wm.open_mainfile(filepath=str(scene));rig=bpy.data.objects[g.RIG_NAME];obj=bpy.data.objects['Male_Peasant_Arms'];W=rig.matrix_world.copy();pb=rig.pose.bones;d.rig=rig;d.W=W;d.pb=pb;d.foot_M=foot;d.shield=bpy.data.objects['Byzantine_Left_Forearm_Shield'];d.shovel=bpy.data.objects['B3_Shovel']
BASE={n:p.matrix_basis.copy() for n,p in pb.items()};world={n:W@p.matrix for n,p in pb.items()};shieldMount=world['spine_02'].inverted()@d.shield.matrix_world;T=d.shovel.matrix_world.copy();fullhands={s:world['hand_'+s].copy() for s in 'lr'}
def vv(v):return [float(q) for q in v]
def mm(M):return [vv(q) for q in M]
def reset():
 for n,M in BASE.items():pb[n].matrix_basis=M
 bpy.context.view_layer.update();d.shield.matrix_world=world['spine_02']@shieldMount
def segments():return {n:vv((W@pb[n].matrix).translation) for n in ('pelvis','spine_01','spine_02','spine_03')}
oldA=world['spine_01'].translation.copy();oldB=world['spine_02'].translation.copy();target=world['spine_03'].translation.copy();la=(oldB-oldA).length;lb=(target-oldB).length;rows=[];clock=time.monotonic()
oldreach=(target-oldA).length
for dx,dy in [(-.02,-.03),(-.03,-.04)]:
 newh=target-oldA-Vector((dx,dy,0));rootterm=oldreach*oldreach-newh.x*newh.x-newh.y*newh.y
 if rootterm<=0:rows.append({'xy':[dx,dy],'reachable':False,'reason':'No distance-preserving vertical branch'});continue
 dz=target.z-oldA.z-math.sqrt(rootterm);xyz=(dx,dy,dz)
 reset();M=world['pelvis'].copy();M.translation+=Vector(xyz);pb['pelvis'].matrix=W.inverted()@M;bpy.context.view_layer.update();A=(W@pb['spine_01'].matrix).translation.copy();delta=target-A;dist=delta.length
 if not abs(la-lb)+1e-6<dist<la+lb-1e-6:rows.append({'delta':xyz,'reachable':False,'distance':dist,'la':la,'lb':lb});continue
 u=delta/dist;x=(la*la+dist*dist-lb*lb)/(2*dist);C=A+u*x;radius=math.sqrt(max(0,la*la-x*x));v=oldB-C;v-=u*v.dot(u)
 if v.length<1e-8:rows.append({'delta':xyz,'reachable':False,'reason':'circle singular'});continue
 B=C+radius*v.normalized()
 for n,head,oldvec,newvec in [('spine_01',A,oldB-oldA,B-A),('spine_02',B,target-oldB,target-B)]:
  R=oldvec.rotation_difference(newvec).to_matrix().to_4x4();M=R@world[n];M.translation=head;pb[n].matrix=W.inverted()@M;bpy.context.view_layer.update()
 pb['spine_03'].matrix=W.inverted()@world['spine_03'];bpy.context.view_layer.update();knees={s:d.plant_leg(s) for s in 'lr'};d.shield.matrix_world=W@pb['spine_02'].matrix@shieldMount;bpy.context.view_layer.update()
 audit=guard.audit(rig);proximity=shaft.shaft_body_geometry(cal);coat=c.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig);planes,_,hull=closed_convex_surface(coat);equipment={};skins={};inside={}
 for s in 'lr':
  arms=c.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+s.upper()],rig,s,distal=True)
  for tag,name in [('cuirass','Byzantine_Quilted_Cuirass'),('shield','Byzantine_Left_Forearm_Shield')]:equipment[s+'_'+tag]=c.overlap_report(arms,c.evaluated_triangles([name],rig))['narrow_phase']
  skin=faces_cross(c.evaluated_triangles(['Male_Peasant_Arms'],rig,s,distal=True),coat);skins[s]={'crossing_faces':len(skin),'new_faces':len(skin-allowedL) if s=='l' else len(skin)};E=(W@pb['lowerarm_'+s].matrix).translation;Hw=(W@pb['hand_'+s].matrix).translation;eo=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());me=eo.to_mesh();points=[eo.matrix_world@me.vertices[i].co for i in forearmIDs[s]];eo.to_mesh_clear();inside[s]={'centreline':sum(max((E.lerp(Hw,i/32)-center).dot(n) for center,n in planes)<-20e-6 for i in range(33)),'skin':sum(max((q-center).dot(n) for center,n in planes)<-20e-6 for q in points)}
 localerrors={n:c.matrix_error(pb[n].matrix_basis,BASE[n])[0] for n in ('spine_01','spine_02','spine_03')};headnow={n:(W@pb[n].matrix).translation for n in ('spine_01','spine_02','spine_03')}
 row={'delta':xyz,'reachable':True,'original_head_segment_lengths_m':[la,lb],'actual_head_segment_lengths_m':[(headnow['spine_02']-headnow['spine_01']).length,(headnow['spine_03']-headnow['spine_02']).length],'circle_radius_m':radius,'spine_rotational_delta_deg':{n:math.degrees(world[n].to_quaternion().rotation_difference((W@pb[n].matrix).to_quaternion()).angle) for n in ('spine_01','spine_02')},'source_preserved_local_head_translation_errors_m':localerrors,'spine03_full_matrix_error':c.matrix_error(W@pb['spine_03'].matrix,world['spine_03']),'hands_errors':{s:c.matrix_error(W@pb['hand_'+s].matrix,fullhands[s]) for s in 'lr'},'feet_errors':{s:c.matrix_error(W@pb['foot_'+s].matrix,foot[s]) for s in 'lr'},'knees':knees,'full_guard':audit,'shaft_min_gap_m':proximity['minimum_working_octagon_surface_gap_m'],'shaft_max_gap_m':proximity['maximum_working_octagon_surface_gap_m'],'shaft_crossings':proximity['shaft_cuirass_actual_triangle_test']['narrow_phase'],'shaft_inside':proximity['closed_hull_inside_sample_count'],'actual_equipment':equipment,'skin':skins,'forearm_inside':inside,'world_heads':segments(),'basis':{n:mm(p.matrix_basis) for n,p in pb.items()},'shovel_world':mm(T),'shield_world':mm(d.shield.matrix_world)};rows.append(row);print('WAIST_CASE',json.dumps({k:v for k,v in row.items() if k not in ('full_guard','world_heads','basis','shovel_world','shield_world')}),flush=True)
for p,digest in pins.items():
 if g._sha(p)!=digest:raise ValueError('Input changed '+p.name)
out=H/'out/waist_compensated_reach.json'
if out.exists():raise ValueError('Fresh only')
out.write_text(json.dumps({'scope':'DIAGNOSTIC_NOT_ACCEPTANCE.2 exact waist translations, native spine01+02 fixed-length circle; exactv3 spine03world/upperbody/tool held, sourcefeetreplanted, shield source02mount. No originalsource/helper/cap/case change.','inputs':[g._receipt(p) for p in pins],'script':g._receipt(Path(__file__)),'source_spine_bones':sourcebones,'elapsed_s':time.monotonic()-clock,'rows':rows,'scene_saved':False},indent=2)+'\n',encoding='utf-8',newline='\n');print('WAIST_DONE',json.dumps(g._receipt(out)),flush=True)
