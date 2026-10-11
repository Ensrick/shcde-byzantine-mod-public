"""Read-only effective color graph and shield source comparison."""
from pathlib import Path
import bpy, json, sys, numpy as np
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H.parent/'design_r93'),str(H.parent/'design_r89')]
import fit,palettes
S=json.loads((H.parent/'design_r94/scene_receipt.json').read_text())
assert fit.g.sha(S['scene'])==S['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=S['scene'])
bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
names=[fit.TORSO,'Mameluke_R88_Cataphract_R83_Full_Original_boots','Cataphract_R7_Hind_Quarter_Armor',fit.HELMET,'Mameluke_Seljuk_Eagle_Shield_R28']
graphs={};images={}
for name in names:
 o=bpy.data.objects[name]
 for sl in o.material_slots:
  m=sl.material;nt=m.node_tree
  nodes=[]
  for n in nt.nodes:
   row=dict(name=n.name,type=n.type,inputs={})
   if hasattr(n,'operation'):row['operation']=n.operation
   if hasattr(n,'blend_type'):row['blend_type']=n.blend_type
   for inp in n.inputs:
    if inp.is_linked:row['inputs'][inp.name]=[[k.from_node.name,k.from_socket.name] for k in inp.links]
    elif hasattr(inp,'default_value'):
     v=inp.default_value
     row['inputs'][inp.name]=list(v) if hasattr(v,'__len__') and not isinstance(v,str) else v
   if n.type=='TEX_IMAGE' and n.image:
    im=n.image;row['image']=im.name
    if im.name not in images:
     a=np.empty(len(im.pixels),np.float32);im.pixels.foreach_get(a);a=a.reshape(-1,im.channels)
     images[im.name]=dict(path=im.filepath,size=list(im.size),colorspace=im.colorspace_settings.name,
       quantiles=np.quantile(a[:,:3],[0,.1,.5,.9,1],axis=0).tolist(),
       fraction_r_over_045=float(np.mean(a[:,0]>.45)), fraction_r_over_08=float(np.mean(a[:,0]>.8)))
   nodes.append(row)
  graphs[name]=dict(material=m.name,link=sl.link,nodes=nodes)

def shield():
 o=bpy.data.objects['Mameluke_Seljuk_Eagle_Shield_R28']
 p=np.array([tuple(v) for v in fit.face_points(o)])
 c=p.mean(0);evals,vec=np.linalg.eigh(np.cov((p-c).T));n=vec[:,0]
 if np.dot(n,c-np.array([0,c[1],c[2]]))<0:n=-n
 return dict(world=[list(x) for x in o.matrix_world],basis=[list(x) for x in o.matrix_basis],
    parent=o.parent.name if o.parent else None,parent_bone=o.parent_bone,
    center=c.tolist(),plane_normal=n.tolist(),plane_normal_elevation_deg=float(np.degrees(np.arcsin(n[2]))))
shields={'r94':shield()}
for rev in [93,89]:
 rec=json.loads((H.parent/f'design_r{rev}/scene_receipt.json').read_text())
 assert fit.g.sha(rec['scene'])==rec['scene_sha256']
 bpy.ops.wm.open_mainfile(filepath=rec['scene']);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
 shields['r'+str(rev)]=shield()
report=dict(source_scene=S['scene'],source_sha256=S['scene_sha256'],graphs=graphs,images=images,shields=shields,
    r94_r93_shield_world_exact=shields['r94']['world']==shields['r93']['world'],saved=False)
p=H/'diagnosis.json';assert not p.exists();p.write_text(json.dumps(report,indent=2))
print('## R95 read-only graph/shield probe complete; original native untouched',flush=True)
