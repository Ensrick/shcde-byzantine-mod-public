"""Same current actor: lamellar/scale, steel/gilded, neutral lit/model-mask views."""
from pathlib import Path
import bpy,sys,json,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(H),str(H.parent/'relaxed_idle_r109'),str(R/'art/hoplite/sprites')]
import native as n,render_sprites as rs
from materials import team_depth_copy,calibrated_gold,mask_copy
black = '--' in sys.argv and sys.argv[-1]=='black'
prefix='black_' if black else '' 
case=n.read(H/'case.json');cfg=n.read(R/'art/hoplite/sprites/sprite_config.json')
lam=n.read(H.parent/'border_lance_r66/author_approval.json');p=Path(lam['candidate_scene']);assert n.sha(p)==lam['candidate_sha256']
horse_names=['Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor','Cataphract_R8_Fitted_Throat_Neck_Armor','Cataphract_R9_Joined_Poll_Face_Armor','Cataphract_R13_Upper_Tail_Lamellar_Closure']
bpy.ops.wm.open_mainfile(filepath=str(p));lamellar_horse={name:(bpy.data.objects[name].material_slots[0].material.name,n.graph(bpy.data.objects[name].material_slots[0].material)) for name in horse_names}
actor=n.read(H/'fit_receipt.json');source=R/actor['scene'];assert n.sha(source)==actor['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(source));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
scale_names=['R97_Cataphract_R83_Full_Original_Torso','R97_Cataphract_R83_Full_Original_boots'];lamellar_names=['Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2']
scale_horse={name:bpy.data.objects[name].material_slots[0].material for name in horse_names};lamellar_mats={}
for name,(matname,graph) in lamellar_horse.items():
 existing=bpy.data.materials.get(matname)
 if existing and n.graph(existing)==graph:lamellar_mats[name]=existing
 else:
  with bpy.data.libraries.load(str(p),link=False) as (_,dst):dst.materials=[matname]
  m=dst.materials[0];assert n.graph(m)==graph
  for node in m.node_tree.nodes:
   if node.type=='TEX_COORD' and node.object:
    match=bpy.data.objects.get(node.object.name.rsplit('.00',1)[0]);assert match,('Missing source material coordinate frame',node.object.name);node.object=match
  lamellar_mats[name]=m
visible=[o for o in s.objects if o.type=='MESH' and not o.hide_render and not o.hide_get() and o.name!='Ground']
protected_objects={o.name:n.c.mesh_hash(o) for o in set(visible)|{bpy.data.objects[x] for x in scale_names+lamellar_names}}
rigs={o.name:n.c.rig_hash(o) for o in s.objects if o.type=='ARMATURE'}
materials={m.name:m for o in set(visible)|{bpy.data.objects[x] for x in scale_names+lamellar_names} for m in [slot.material for slot in o.material_slots] if m}
materials.update({m.name:m for m in lamellar_mats.values()});graphs={name:n.graph(m) for name,m in materials.items()};rows=[]
steel={name:team_depth_copy(m,black) for name,m in materials.items()};gold={}
original_slots={(o.name,i):slot.material for o in set(visible)|{bpy.data.objects[x] for x in scale_names+lamellar_names} for i,slot in enumerate(o.material_slots)}
rs.setup_render(cfg,32);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2;s.cycles.use_denoising=False;s.cycles.seed=0;s.render.dither_intensity=0;s.render.use_motion_blur=False
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[d for d in prefs.devices if d.type=='OPTIX'];assert gpu
for d in prefs.devices:d.use=d==gpu[0]
s.cycles.device='GPU';cam=n.gk.ensure_camera('R114 four armor finishes')
cameras={'unit':([0,-.15,1.15],(-.65,1,-.35),3.25,(560,640)),
         'detail':([0,-.25,1.83],(.25,1,-.12),1.20,(560,640)),
         'opposite':([0,-.15,1.15],(1,0,-.18),3.25,(560,640))}
for kind in ['lamellar','scale']:
 for name in scale_names:bpy.data.objects[name].hide_render=kind!='scale'
 for name in lamellar_names:
  o=bpy.data.objects[name];o.hide_render=kind!='lamellar';o.hide_viewport=False;o.hide_set(False)
 for finish in ['steel','gilded']:
  chosen=[o for o in set(visible)|{bpy.data.objects[x] for x in scale_names+lamellar_names} if not o.hide_render]
  originals={}
  for o in chosen:
   for i,slot in enumerate(o.material_slots):
    base=(scale_horse if kind=='scale' else lamellar_mats)[o.name] if o.name in horse_names and i==0 else original_slots[o.name,i]
    # Gold on actual armor, helmet and steel mace only; tack/cloth/shield unchanged.
    gild=o.name in scale_names+lamellar_names+horse_names+['R97_Cataphract_Helmet','Cataphract_Mace'] and not base.get('team_colour') and not base.get('team_color_region')
    role='helmet' if o.name=='R97_Cataphract_Helmet' else kind
    key=(role,base.name)
    if finish=='gilded' and gild and key not in gold:gold[key]=calibrated_gold(steel[base.name],role)
    m=gold[key] if finish=='gilded' and gild else steel[base.name]
    slot.link='OBJECT';slot.material=m;originals[o.name,i]=m
  masks={m.name:mask_copy(m)[0] for m in set(originals.values())}
  for view,(center,direction,ortho,size) in cameras.items():
   n.gk.aim_camera(cam,center,direction,ortho)
   for label in ['beauty','mask']:
    rs.set_view(s,'Standard' if label=='beauty' else 'Raw','None')
    for o in chosen:
     for i,slot in enumerate(o.material_slots):m=originals[o.name,i];slot.material=m if label=='beauty' else masks[m.name]
    dest=W/(prefix+'armor')/f'{kind}_{finish}_{view}_{label}.png';dest.parent.mkdir(parents=True,exist_ok=True);assert not dest.exists();n.gk.render_png(cam,dest,size)
    rows.append({'armor':kind,'finish':finish,'view':view,'pass':label,'path':dest.relative_to(R).as_posix(),'sha256':n.sha(dest),'frame':0})
   print('## R114 native armor/mask',kind,finish,view,flush=True)
assert all(n.c.mesh_hash(bpy.data.objects[name])==value for name,value in protected_objects.items());assert {o.name:n.c.rig_hash(o) for o in s.objects if o.type=='ARMATURE'}==rigs
assert all(n.graph(m)==graphs[name] for name,m in materials.items());assert n.sha(source)==actor['scene_sha256'];assert n.sha(p)==lam['candidate_sha256']
(H/(prefix+'armor_render_receipt.json')).write_text(json.dumps({'rows':rows,'actor_sha256':actor['scene_sha256'],'lamellar_horse_material_source_sha256':lam['candidate_sha256'],
 'cameras':cameras,'geometry_UVs_original_fists_rig_and_source_shaders_unchanged':True,'neutral':.67,'team_depth':.56,'black_linear_depth':.43 if black else 1.,
 'finish':'Original current native PBR and approved R108 helmet. Accepted scale gold recipe retained; lamellar metal eligibility x2.5; helmet gold uses paler hue plus0.018 native luma lift; texture, wear, roughness, normals and fixed leather/cloth remain. Mace metal follows the gilded finish in this proposed comparison; no production assignment changed.',
 'method':'Same saved current rider/horse frame0, same three cameras/lighting. Body and horse armor material style changes together. Native authored team mask and opaque-only emissive override preserve decal alpha. Static review only; no saved scene/new animation/export/install.'},indent=2)+'\n',encoding='utf8')
