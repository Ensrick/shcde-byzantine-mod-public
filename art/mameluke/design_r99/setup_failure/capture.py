"""Capture complete saved motion, never recreate a library clip bone by bone."""
from pathlib import Path
import json,sys,hashlib
import bpy,numpy as np
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'design_r88'));import guard as g
OUT=H/'_work';OUT.mkdir(exist_ok=True)
HORSE='Kenchoo_Body_CC0_Gaits_PROOF'
def frame(f):bpy.context.scene.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update()
def surface(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
 try:
  a=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',a)
  w=np.array(e.matrix_world);a=a.reshape(-1,3)
  return a@w[:3,:3].T+w[:3,3]
 finally:e.to_mesh_clear()
receipts={}
for kind,folder,name in [('idle','design_r78','AUTHOR_APPROVAL_2026-10-10.json')]:
 source=json.loads((H.parent/folder/name).read_text());assert g.sha(source['scene'])==source['scene_sha256']
 bpy.ops.wm.open_mainfile(filepath=source['scene']);frame(1)
 r=bpy.data.objects['Shared_Humanoid_CC0_Rig'];h=bpy.data.objects['AnimalArmature']
 rb=list(r.pose.bones.keys());hb=list(h.pose.bones.keys())
 phases=np.arange(1,bpy.context.scene.frame_end+.25,.5)
 data={k:[] for k in ['rider','rider_world','horse','horse_world','horse_surface']}
 for f in phases:
  frame(float(f));data['rider'].append(np.array([r.pose.bones[n].matrix_basis for n in rb]))
  data['rider_world'].append(np.array(r.matrix_world));data['horse'].append(np.array([h.pose.bones[n].matrix_basis for n in hb]))
  data['horse_world'].append(np.array(h.matrix_world));data['horse_surface'].append(surface(bpy.data.objects[HORSE]))
  if (f-1)%32==0:print('## source complete native phase',kind,f,flush=True)
 path=OUT/(kind+'_source.npz');assert not path.exists()
 np.savez_compressed(path,phases=phases,rider_names=np.array(rb),horse_names=np.array(hb),rider_rest=np.array([r.data.bones[n].matrix_local for n in rb]),horse_rest=np.array([h.data.bones[n].matrix_local for n in hb]),**{k:np.array(v) for k,v in data.items()})
 moving={n:float(np.max(np.abs(np.array(data['rider'])[:,i]-np.array(data['rider'])[0,i]))) for i,n in enumerate(rb)}
 moving={n:v for n,v in moving.items() if v>2e-5}
 receipts[kind]={'source':source['scene'],'sha256':source['scene_sha256'],'frames':[float(phases[0]),float(phases[-1])],'sample_count':len(phases),'fps':40,'moving_rider_bones':moving,'cache':str(path),'cache_sha256':g.sha(path),'horse_geometry_signature':g.geo(bpy.data.objects[HORSE]),'rider_actions':[r.animation_data.action.name,h.animation_data.action.name]}
(H/'capture_receipt.json').write_text(json.dumps(receipts,indent=2))
print('## source motion captured without edits',flush=True)
