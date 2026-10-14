"""Native measured small direction search for single residual M sleeve contact."""
import bpy,json,sys,hashlib,math,shutil
import numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_overhead_r1';sys.path.insert(0,str(H));import geometry
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();b=json.loads((O/'build_receipt_m.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(O/b['candidate']),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];ob=bpy.data.objects['Varangian_Armour_Torso'];key=ob.data.shape_keys.key_blocks[b['new_shape_key']];base=ob.data.shape_keys.key_blocks[0];initial=json.loads((O/b['fitting_report']).read_text());deltas={int(i):Vector(v) for i,v in initial['local_delta'].items()};trace=[]
def contacts(f):
 sc.frame_set(int(f),subframe=f%1);turn.rotation_euler.z=0;bpy.context.view_layer.update();v,t,w=geometry.surface(ob.name);body=[tri for tri in t if max(geometry.deform_armweight(w[i],'r')+geometry.deform_armweight(w[i],'l') for i in tri)<=.01];e=rig.matrix_world@rig.pose.bones['lowerarm_r'].head;ids={i for i,a in enumerate(w) if a.get('upperarm_r',0)+a.get('lowerarm_r',0)>.02 and (v[i]-e).length<.15};arm=[tri for tri in t if all(geometry.armweight(w[i],'r')>.02 for i in tri) and any(i in ids for i in tri)];pairs=BVHTree.FromPolygons(v,arm,all_triangles=True).overlap(BVHTree.FromPolygons(v,body,all_triangles=True));return len(pairs),sorted({i for a,z in pairs for i in arm[a]})
count,ids=contacts(35);original={i:key.data[i].co.copy() for i in ids};transforms={}
for i in ids:
 gs=[(ob.vertex_groups[g.group].name,g.weight) for g in ob.data.vertices[i].groups if ob.vertex_groups[g.group].name in rig.data.bones and rig.data.bones[ob.vertex_groups[g.group].name].use_deform];total=sum(w for n,w in gs);m=Matrix(np.sum([w/total*np.array(rig.pose.bones[n].matrix@rig.data.bones[n].matrix_local.inverted()) for n,w in gs],axis=0).tolist());transforms[i]=(rig.matrix_world@m@rig.matrix_world.inverted()@ob.matrix_world).to_3x3().inverted()
directions=[Vector(v).normalized() for v in [(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1),(-1,-1,0),(-1,1,0),(-1,0,1),(-1,0,-1),(0,-1,1),(0,1,1)]]
score=lambda:sum(contacts(f)[0] for f in [34,34.5,35,35.5,36])
current=score();selected=[]
for iteration in range(8):
 if current==0:break
 snapshot={i:key.data[i].co.copy() for i in ids};choice=None;bestscore=current
 for amount in [.00025,.0005,.001,.002,.003,.004,.006,.008]:
  for i in ids:
   for direction in directions:
    for k in ids:key.data[k].co=snapshot[k]
    key.data[i].co=snapshot[i]+transforms[i]@(direction*amount);ob.data.update();value=score();trace.append({'iteration':iteration,'vertex':i,'amount':amount,'direction':list(direction),'pairs_at_neighbor_phases':value})
    if value<bestscore:choice=(i,key.data[i].co.copy(),amount,direction.copy());bestscore=value
    if value==0:break
   if bestscore==0:break
  if bestscore==0:break
 for k in ids:key.data[k].co=snapshot[k]
 assert choice,('No improving native vertex correction',current)
 i,position,amount,direction=choice;key.data[i].co=position;ob.data.update();current=bestscore;selected.append({'vertex':i,'amount':amount,'direction':list(direction),'remaining_pairs':current});print('NATIVE_VERTEX_CLEARANCE',iteration,current,i,amount,flush=True)
else:raise RuntimeError('Native vertex correction did not converge')
for i in ids:deltas[i]=key.data[i].co-base.data[i].co
assert len(deltas)<=150;rows=[];maxdisp=0
for j in range(129):
 f=j/2;sc.frame_set(int(f),subframe=f%1);turn.rotation_euler.z=0;bpy.context.view_layer.update();value=key.value;key.value=0;bpy.context.view_layer.update();before=geometry.surface(ob.name)[0];key.value=value;bpy.context.view_layer.update();after=geometry.surface(ob.name)[0];disp=max((after[i]-before[i]).length for i in deltas);maxdisp=max(maxdisp,disp);assert disp<=.025;g=geometry.elbow_report(rig);assert not any(p['disjoint_chest_pairs'] for p in g['parts'].values()),f;rows.append({'frame':f,'key_value':value,'maximum_world_displacement_m':disp,'geometry':g})
sc.frame_set(0);bpy.context.view_layer.update();C=O/'candidate_p.blend';assert not C.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(C),compress=True);report={'state':'BOUNDED_NATIVE_MEASURED_CLEARANCE_SAVED','mesh':ob.name,'new_shape_key':key.name,'support_vertices':len(deltas),'maximum_world_displacement_m':maxdisp,'local_delta':{str(i):list(v) for i,v in deltas.items()},'rows':rows,'native_direction_trials':trace,'selected_vertex_corrections':selected};(O/'fitting_p.json').write_text(json.dumps(report,indent=2)+'\n');b.update(candidate=C.name,candidate_sha256=sha(C),fitting_report='fitting_p.json',prekey_source='prekey_m.json');(O/'build_receipt_p.json').write_text(json.dumps(b,indent=2)+'\n');print('NATIVE_LOCAL_P_CLEARED',selected,len(deltas),maxdisp,flush=True)
