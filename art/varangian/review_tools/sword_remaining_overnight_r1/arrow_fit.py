"""Fit a new torso entry using actual arrow/gear triangles, preserving the approved fall."""
import bpy,sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import *
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
assert ACTION=='arrow' and ROUND=='r2'
old=OUT.parent/'arrow';r=json.loads((old/'manifest.json').read_text());assert sha(old/r['candidate'])==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(old/r['candidate']),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];arrow=bpy.data.objects['Overnight arrow shaft'];wing=bpy.data.objects['Overnight arrow fletching'];torso=bpy.data.objects['Varangian_Armour_Torso']
def surface(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(p.vertices) for p in m.loop_triangles];e.to_mesh_clear();assert v and t
 return dict(v=v,t=t,lo=[min(p[i] for p in v) for i in range(3)],hi=[max(p[i] for p in v) for i in range(3)],tree=None)
def hit(a,b):
 if any(a['hi'][i]<b['lo'][i] or b['hi'][i]<a['lo'][i] for i in range(3)):return False
 for x in (a,b):
  if x['tree'] is None:x['tree']=BVHTree.FromPolygons(x['v'],x['t'],all_triangles=True)
 return bool(a['tree'].overlap(b['tree']))
names=['Varangian_Core_sword_shield_Weapon','Varangian_Core_sword_shield_Shield','Male_Peasant_Arms','CC0_Head_Only','Varangian_Helmet_Steel','Varangian_Helmet_Silver','Varangian_Helmet_Gold','Varangian_Helmet_Mail','Varangian_Helmet_Coif']
candidates=[]
for dz in (-.12,-.06,.02):
 for dx in (-.08,0,.08):
  for side in (1,-1):
   for tilt in (.35,.75):
    sc.frame_set(2);bpy.context.view_layer.update();bone=rig.pose.bones['spine_03'];e=torso.evaluated_get(bpy.context.evaluated_depsgraph_get());inv=e.matrix_world.inverted()
    inside=rig.matrix_world@(bone.head+Vector((dx,0,dz)));axis=Vector((side,-.45,tilt)).normalized()
    found,loc,normal,index=e.ray_cast(inv@inside,(inv.to_3x3()@axis).normalized())
    if not found:continue
    world=Matrix.Translation(e.matrix_world@loc)@axis.to_track_quat('Z','Y').to_matrix().to_4x4()
    # Refresh the bone-parent dependency before assigning world space, as for climb.
    bpy.context.view_layer.update();arrow.matrix_world=world;bpy.context.view_layer.update()
    assert max(abs(x-y) for a,b in zip(arrow.matrix_world,world) for x,y in zip(a,b))<1e-5
    candidates.append(dict(basis=arrow.matrix_basis.copy(),entry_dx=dx,entry_dz=dz,side=side,tilt=tilt,hits=0,floor=0))
assert candidates
frames=sorted(set(range(2,163,12))|{25,26,27,28,48,49,54,62,134,135,162})
for f in frames:
 sc.frame_set(f);bank={n:surface(bpy.data.objects[n]) for n in names}
 for c in candidates:
  arrow.matrix_basis=c['basis'];bpy.context.view_layer.update()
  for obj in (arrow,wing):
   a=surface(obj);c['floor']+=int(a['lo'][2]<-.008)
   c['hits']+=sum(hit(a,b) for b in bank.values())
 print('ARROW_TRIANGLE_SEARCH',f,flush=True)
ranked=sorted(candidates,key=lambda c:(c['floor'],c['hits']));winner=None;trials=[]
for c in ranked[:6]:
 if c['floor'] or c['hits']:continue
 arrow.matrix_basis=c['basis'];issues=[]
 for f in range(2,163):
  sc.frame_set(f);bank={n:surface(bpy.data.objects[n]) for n in names}
  for obj in (arrow,wing):
   a=surface(obj)
   if a['lo'][2]<-.008:issues.append(dict(frame=f,arrow=obj.name,floor_z=a['lo'][2]))
   for n,b in bank.items():
    if hit(a,b):issues.append(dict(frame=f,arrow=obj.name,body=n))
  if issues:break
 trials.append(dict(entry_dx=c['entry_dx'],entry_dz=c['entry_dz'],side=c['side'],tilt=c['tilt'],first_issues=issues))
 if not issues:winner=c;break
record('arrow_fit.json',dict(failed_source_sha256=r['candidate_sha256'],coarse_frames=frames,scores=[{k:v for k,v in c.items() if k!='basis'} for c in candidates],full_native_trials=trials,clear=winner is not None,limits='Actual shaft/fletching triangles vs sword/shield, bare arms, head/helmet and floor. Body/cloak puncture intentional; clothed sleeves in BG require separate visual review. Approved original fall/cloth/release untouched.'))
assert winner is not None,'No arrow entry cleared the full native gear/floor gate'
arrow.matrix_basis=winner['basis'];sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0
finish(DEATH,DEATH_SHA,162,r['method']+'; refreshed torso entry selected by actual full-frame gear/floor triangles',dict(previous_failed_candidate_sha256=r['candidate_sha256'],arrow_entry={k:v for k,v in winner.items() if k!='basis'}))
