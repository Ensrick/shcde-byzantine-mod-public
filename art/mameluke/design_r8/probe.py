import bpy, sys, json, hashlib, numpy as np
from pathlib import Path
from mathutils import Matrix
HERE=Path(__file__).resolve().parent;R=HERE.parents[2]
sys.path.insert(0,str(R/'art/tools'));import gear_kit as gk
m=json.loads((HERE.parent/'design_r7/manifest.json').read_text());p=Path(m['candidate'])
assert hashlib.sha256(p.read_bytes()).hexdigest()==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.view_layer.update()
out={'objects':[], 'helmet_materials':[]}
F=Matrix(json.loads((HERE.parent/'design_r6/measurements.json').read_text())['anatomical_head_frame']);inv=np.array(F.inverted())
for o in bpy.context.scene.objects:
 if o.type!='MESH' or o.hide_render:continue
 co,tris=gk.world_mesh(o)
 if len(co)==0:continue
 row={'name':o.name,'vertices':len(co),'bounds':[co.min(0).tolist(),co.max(0).tolist()], 'materials':[mat.name for mat in o.data.materials if mat]}
 if co[:,2].max()>1.98 or 'plate' in o.name.lower() or 'armor' in o.name.lower():out['objects'].append(row)
helm=bpy.data.objects[m['active_helmet']]
for mat in helm.data.materials:
 nt=mat.node_tree
 out['helmet_materials'].append({'name':mat.name,'nodes':[{'name':n.name,'type':n.type,'image':n.image.name if n.type=='TEX_IMAGE' and n.image else None} for n in nt.nodes], 'links':[[l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name] for l in nt.links]})
 co,_=gk.world_mesh(helm);local=co@inv[:3,:3].T+inv[:3,3]
 top=local[local[:,2]>.28];out['point_center_head_local']=np.median(top,axis=0).tolist()
# Actual source nongold crown material samples in evaluated face centroids.
mat=helm.data.materials[0];imgs=[n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image]
for n in imgs:
 im=n.image; a=np.array(im.pixels[:]).reshape(im.size[1],im.size[0],4)
 (HERE/'_work').mkdir(exist_ok=True)
 np.save(HERE/'_work'/f'{n.name}.npy',a)
 print('## IMAGE',n.name,im.name,im.size[:],im.colorspace_settings.name,flush=True)
uv=helm.data.uv_layers.active
co,_=gk.world_mesh(bpy.data.objects['CC0_Head_Only']);lc=co@inv[:3,:3].T+inv[:3,3]
out['head_band_centers']=[]
for z in (.08,.12,.16):
 a=lc[np.abs(lc[:,2]-z)<.015]
 out['head_band_centers'].append({'z':z,'count':len(a),'bounds':[a.min(0).tolist(),a.max(0).tolist()], 'bounds_center':((a.min(0)+a.max(0))/2).tolist()})
base=next(n.image for n in imgs if 'Base Color' in n.image.name)
rough=next(n.image for n in imgs if 'Roughness' in n.image.name)
bp=np.array(base.pixels[:]).reshape(base.size[1],base.size[0],4)
rp=np.array(rough.pixels[:]).reshape(rough.size[1],rough.size[0],4)
world,_=gk.world_mesh(helm);lc=world@inv[:3,:3].T+inv[:3,3]
samples=[];rs=[]
for face in helm.data.polygons:
 if np.mean(lc[list(face.vertices),2])<.15:continue
 uvs=np.mean([uv.data[i].uv[:] for i in face.loop_indices],axis=0)
 ix=int(uvs[0]*base.size[0])%base.size[0];iy=int(uvs[1]*base.size[1])%base.size[1]
 rgb=bp[iy,ix,:3]
 # Gold albedo island is bright ochre (~.63 R), dark shell ~.15-.22 R.
 if max(rgb)<.03 or max(rgb)>.32:continue
 samples.append(rgb.tolist());rs.append(float(rp[iy,ix,:3].mean()))
assert len(samples)>100
out['nongold_crown_samples']={'count':len(samples),'rgb_quantiles':np.quantile(samples,[.15,.5,.85],axis=0).tolist(),'roughness_quantiles':np.quantile(rs,[.15,.5,.85]).tolist()}
out['helmet_shader_values']={s.name:list(s.default_value) if hasattr(s.default_value,'__len__') else s.default_value for s in next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs if hasattr(s,'default_value') and not s.is_linked}
(HERE/'probe.json').write_text(json.dumps(out,indent=2));print('## probe',json.dumps(out),flush=True)
