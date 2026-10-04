"""Add Hoplite designs to current teardrop without importing an old rider."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/hoplite_teardrop_r38';WORK=OUT/'_work';WORK.mkdir(exist_ok=True);ART=OUT/'artwork'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/cataphract/shields')]
import gear_kit as gk,render_sprites as rs,common as c,team_mask
outline=json.loads((OUT/'outline.json').read_text());source=R/outline['source'];assert c.sha(source)==outline['source_sha256']
art=json.loads((OUT/'artwork_receipt.json').read_text());xlo,xhi,zlo,zhi=art['physical_bounds'];cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());variants=[]
def geometry(ob):
 return c.digest({'co':[list(v.co) for v in ob.data.vertices],'polygons':[(list(p.vertices),p.material_index) for p in ob.data.polygons],'weights':[[[g.group,g.weight] for g in v.groups] for v in ob.data.vertices],'normals':[list(n.vector) for n in ob.data.corner_normals]})
def artwork_uv(ob):
 active=ob.data.uv_layers.active_index
 layer=ob.data.uv_layers.new(name='R38_ArtworkUV')
 for li,loop in enumerate(ob.data.loops):
  p=ob.data.vertices[loop.vertex_index].co;layer.data[li].uv=((p.x-xlo)/(xhi-xlo),(p.z-zlo)/(zhi-zlo))
 ob.data.uv_layers.active_index=active
 return layer.name
def image_node(nt,name,filename,uvname,noncolor=False):
 p=ART/filename;im=bpy.data.images.load(str(p),check_existing=False);im.name=name;im.colorspace_settings.name='Non-Color' if noncolor else 'sRGB';im.pack();assert hashlib.sha256(im.packed_file.data).hexdigest()==art['artwork'][filename]
 uv=nt.nodes.new('ShaderNodeUVMap');uv.uv_map=uvname;n=nt.nodes.new('ShaderNodeTexImage');n.name=name;n.image=im;n.extension='CLIP';nt.links.new(uv.outputs['UV'],n.inputs['Vector']);return n
def render(cam,name,target,d,scale,res):
 gk.aim_camera(cam,Vector(target),d,scale);p=OUT/(name+'.png');gk.render_png(cam,p,res);print('## rendered',name,flush=True);return str(p.relative_to(R))
for pattern in ['plain','flower_border','crescent_star','scalloped_star']:
 bpy.ops.wm.open_mainfile(filepath=str(source));board=bpy.data.objects['Cataphract_Variant_Board'];paint=bpy.data.objects['Cataphract_Variant_Paint'];carrier=bpy.data.objects['Cataphract_Shield']
 protected={o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH' and o not in [board,paint]};rigs={o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'};materials={m.name:c.material_hash(m) for m in bpy.data.materials}
 states={o.name:c.state(o) for o in bpy.context.scene.objects if o.type in ['MESH','ARMATURE'] and o not in [board,paint]}
 before_geo={o.name:geometry(o) for o in [board,paint]};old_uv={o.name:{u.name:c.digest([list(d.uv) for d in u.data]) for u in o.data.uv_layers} for o in [board,paint]}
 added=[]
 if pattern=='plain':paint.hide_render=True;paint.hide_viewport=True
 else:
  assert len(paint.material_slots)==1
  uvname=artwork_uv(paint)
  face=next(s.material for s in board.material_slots if s.material and '_Leather_' in s.material.name)
  mat=face.copy();mat.name='Cataphract_Teardrop_Hoplite_'+pattern+'_Paint_R38';mat['team_colour']=False;mat['team_mask_preserve_alpha']=True;mat['hoplite_pattern']=pattern
  if 'team_images' in mat:del mat['team_images']
  if 'team_depth_r36' in mat:del mat['team_depth_r36']
  paint.material_slots[0].material=mat;added.append(mat.name);nt=mat.node_tree;bs=nt.nodes['Principled BSDF'];out=nt.nodes['Material Output']
  nt.nodes['tint'].inputs[7].default_value=(1,1,1,1)
  field=bs.inputs['Base Color'].links[0].from_socket
  tex=image_node(nt,'R38_Fixed_Hoplite_Artwork',pattern+'.png',uvname)
  mix=nt.nodes.new('ShaderNodeMixRGB');mix.name='R38_Artwork_With_Original_Leather_Grain';mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;nt.links.new(field,mix.inputs[1]);nt.links.new(tex.outputs['Color'],mix.inputs[2]);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
  transparent=nt.nodes.new('ShaderNodeBsdfTransparent');alpha=nt.nodes.new('ShaderNodeMixShader');alpha.name='R38_Paint_Alpha';nt.links.new(tex.outputs['Alpha'],alpha.inputs[0]);nt.links.new(transparent.outputs[0],alpha.inputs[1]);nt.links.new(bs.outputs['BSDF'],alpha.inputs[2]);nt.links.new(alpha.outputs[0],out.inputs['Surface'])
  paint['shield_pattern']=pattern;paint['artwork_source']='Hoplite approved code-native vectors; R38 contour adaptation'
  if pattern=='scalloped_star':
   uvboard=artwork_uv(board);fieldmat=face.copy();fieldmat.name='Cataphract_Teardrop_Scalloped_Team_Band_R38';added.append(fieldmat.name)
   idx=next(i for i,s in enumerate(board.material_slots) if s.material==face);board.material_slots[idx].material=fieldmat;nt=fieldmat.node_tree;bs=nt.nodes['Principled BSDF'];color=bs.inputs['Base Color'].links[0].from_socket
   tone=image_node(nt,'R38_Darker_Team_Band','scalloped_star_tone.png',uvboard,True);multiply=nt.nodes.new('ShaderNodeMixRGB');multiply.blend_type='MULTIPLY';multiply.inputs[0].default_value=1;nt.links.new(color,multiply.inputs[1]);nt.links.new(tone.outputs['Color'],multiply.inputs[2]);nt.links.new(multiply.outputs[0],bs.inputs['Base Color'])
 assert all(geometry(bpy.data.objects[n])==h for n,h in before_geo.items())
 assert all(c.mesh_hash(bpy.data.objects[n])==h for n,h in protected.items())
 assert all(c.rig_hash(bpy.data.objects[n])==h for n,h in rigs.items())
 assert all(c.state(bpy.data.objects[n])==h for n,h in states.items())
 assert all(c.material_hash(bpy.data.materials[n])==h for n,h in materials.items())
 assert all(all(c.digest([list(d.uv) for d in bpy.data.objects[n].data.uv_layers[u].data])==h for u,h in layers.items()) for n,layers in old_uv.items())
 dest=WORK/(pattern+'.blend');bpy.ops.wm.save_as_mainfile(filepath=str(dest))
 rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b');bpy.context.scene.render.threads=2;cam=gk.ensure_camera('R38_Hoplite_Design_Review');views={}
 views['mounted']=render(cam,pattern+'_mounted',(0,-.02,1.28),(-.72,.7,-.24),3.35,(600,680))
 visible=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o not in [board,paint]]
 for o in visible:o.hide_render=True
 center=carrier.matrix_world@Vector((.4332,-.0063,.11275342));views['shield']=render(cam,pattern+'_shield',center,(-.94,.34,-.08),1.53,(480,640))
 if pattern!='plain':
  mask=team_mask.TeamMask();mask.apply([board,paint]);scene=bpy.context.scene;oldview=scene.view_settings.view_transform;scene.view_settings.view_transform='Raw';scene.world.color=(0,0,0)
  views['mask']=render(cam,pattern+'_team_mask',center,(-.94,.34,-.08),1.53,(480,640));mask.restore();scene.view_settings.view_transform=oldview
 variants.append({'pattern':pattern,'candidate':str(dest.relative_to(R)),'candidate_sha256':c.sha(dest),'new_materials':added,'views':{k:{'path':p,'sha256':c.sha(R/p)} for k,p in views.items()},'board_paint_geometry_hashes':before_geo,'old_uv_hashes':old_uv,'rider_horse_and_existing_materials_exact':True})
 print('## complete design',pattern,flush=True)
(OUT/'manifest.json').write_text(json.dumps({'source':outline['source'],'source_sha256':outline['source_sha256'],'variants':variants,'source_designs':'art/hoplite/shield_icon_candidate/patterns.json','existing_motifs_retained':['chi_rho_gold','cross_bs_gold','four_discs_gold'],'author_review':'R37 designs accepted; new Hoplite motifs pending review','scope':'New fixed paint material/projected UV only, plus scalloped team-field band. Current geometry, pose, source UVs and original materials preserved. No sprites or deploy.','installed':False},indent=2))
