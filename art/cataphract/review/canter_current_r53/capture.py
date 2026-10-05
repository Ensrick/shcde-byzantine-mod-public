"""Capture current complete walk into native physics input, not raw joint invention."""
import bpy,bmesh,sys,json,re,numpy as np
from pathlib import Path
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=H.parents[3]
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_current_r53');W.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(H));import driver
d=driver.load();scene=bpy.context.scene
armor=['Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor']
cloth=['Cataphract_Native_Cloth_Cloak_R1','Cataphract_Plume']
# Native upper attachment labels use the original 33-row garment topology.
# Sew crown rows only; the free curtains must clear moving limbs.
for name in armor:
 ob=bpy.data.objects[name];group=ob.vertex_groups.new(name='R50_Upper_Sewn_Attachment')
 for i,v in enumerate(ob.data.vertices):
  row=i//129 if i<4257 else 16+(i-4257)
  weight=1. if row<3 else .20 if row==3 else .025 if row==4 else 0.
  if weight:group.add([i],weight,'REPLACE')
 for m in ob.modifiers:
  if m.type in ['SUBSURF','SOLIDIFY']:m.show_viewport=m.show_render=False
for name in cloth:
 for m in bpy.data.objects[name].modifiers:m.show_viewport=m.show_render=False

def evaluated(ob):
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh(preserve_all_data_layers=True,depsgraph=bpy.context.evaluated_depsgraph_get())
 q=np.array([list(e.matrix_world@v.co) for v in me.vertices]);faces=[tuple(p.vertices) for p in me.polygons]
 e.to_mesh_clear();return q,faces

samples={n:[] for n in armor+cloth};topology={};templates={}
colliders={
 'Horse': ['Kenchoo_Body_CC0_Gaits_PROOF'],
 'Rider':['Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Cataphract_Varangian_Gloved_Hands_R2'],
 'Helmet':[o.name for o in scene.objects if o.type=='MESH' and not o.hide_render and ('Helmet' in o.name or 'helmet' in o.name)],
 'Saddle':['Cataphract_R6_Curved_Saddle_Seat','Cataphract_R6_Curved_Pommel','Cataphract_R6_Curved_Cantle']}
assert colliders['Helmet'],'Empty actual helmet selection'
collider_samples={n:[] for n in colliders};collider_faces={}
for phase in range(32):
 d['apply'](phase)
 for name in samples:
  ob=bpy.data.objects[name];q,f=evaluated(ob);samples[name].append(q)
  if phase==0:
   topology[name]=f
   e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
   me=bpy.data.meshes.new_from_object(e,preserve_all_data_layers=True,depsgraph=bpy.context.evaluated_depsgraph_get());me.transform(e.matrix_world)
   obj=bpy.data.objects.new('R50_Template_'+name,me);scene.collection.objects.link(obj);obj.hide_render=True
   # new_from_object preserves mesh DATA slots, but source OBJECT-linked
   # overrides can carry the approved shader. Copy effective assignments.
   for i,slot in enumerate(ob.material_slots):
    if i<len(obj.material_slots):obj.material_slots[i].link='DATA';obj.material_slots[i].material=slot.material
   for g in ob.vertex_groups:
    if obj.vertex_groups.get(g.name) is None:obj.vertex_groups.new(name=g.name)
   if name==cloth[1]:
    vg=obj.vertex_groups.new(name='R50_Plume_Root');vg.add(list(range(10))+[50],1.,'REPLACE')
   templates[name]=obj.name
  assert q.shape==samples[name][0].shape and f==topology[name],('Changing cloth topology',name,phase)
 for label,names in colliders.items():
  qs=[];fs=[];offset=0
  for n in names:
   q,f=evaluated(bpy.data.objects[n]);qs.append(q);fs.extend(tuple(i+offset for i in row) for row in f);offset+=len(q)
  collider_samples[label].append(np.concatenate(qs))
  if phase==0:collider_faces[label]=fs
  assert np.concatenate(qs).shape==collider_samples[label][0].shape
 print('## native physics capture',phase+1,'of 32',flush=True)
d['apply'](0)
out={};out.update({'cloth_'+n:np.array(v) for n,v in samples.items()});out.update({'collider_'+n:np.array(v) for n,v in collider_samples.items()})
np.savez_compressed(W/'capture.npz',**out)
meta={'source':d['ref'],'donor':d['donor']['proof'],'horse_action':d['donor']['action'],'donor_sha256':d['donor']['proof_sha256'],'gait_recipe_sha256':d['driver_recipe_sha256'],'samples':32,'fps':40,'period_seconds':.8,'armor':armor,'cloth':cloth,'templates':templates,'topology':topology,'collider_faces':collider_faces,'collider_sources':colliders,'protected_pose_checks':d['checks'],'physics_cache_root':str(W)}
receipt_text=json.dumps(meta,indent=2)
receipt_text=re.sub(r'\[\n\s+(\d+(?:,\n\s+\d+){2,})\n\s+\]',lambda m:'['+re.sub(r',\n\s*',', ',m[1])+']',receipt_text)
(H/'capture_receipt.json').write_text(receipt_text,encoding='utf-8')
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(W/'Captured_Canter_R53.blend'),compress=True)
assert d['c'].sha(d['source'])==d['ref']['scene_sha256']
print('## native physics inputs saved',str(W/'Captured_Canter_R53.blend'),flush=True)
