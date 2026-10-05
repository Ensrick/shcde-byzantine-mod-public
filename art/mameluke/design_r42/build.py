"""First Arabic-style lance review, native sabre seated in its matching case."""
import bpy,json,math,sys
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path[:0]=[str(H.parent/'design_r41'),str(R/'art/tools')]
import common as c,gear_kit as gk
source=json.loads((H.parent/'design_r41/manifest.json').read_text())
grip_local=Vector(json.loads((H.parent/'design_r2/manifest.json').read_text())['sabre_grip_local'])
D=Path('D:/CodexArt/shcde-mameluke-design/design_r42');D.mkdir(parents=True,exist_ok=True)
LENGTH=3.20;GRIP=.65;NAME='Mameluke_Arabic_Lance_R42'
def material(name,color,metal=0,rough=.5):
 mat=bpy.data.materials.new(name);mat.use_nodes=True;b=mat.node_tree.nodes['Principled BSDF']
 b.inputs['Base Color'].default_value=(*color,1);b.inputs['Metallic'].default_value=metal;b.inputs['Roughness'].default_value=rough
 return mat
def lance(trim,palette):
 wood=material('Mameluke_R42_Grained_Ash',(.22,.105,.038),rough=.64)
 nt=wood.node_tree;bs=nt.nodes['Principled BSDF'];tc=nt.nodes.new('ShaderNodeTexCoord');stretch=nt.nodes.new('ShaderNodeVectorMath');stretch.operation='MULTIPLY';stretch.inputs[1].default_value=(35,35,2)
 nt.links.new(tc.outputs['Generated'],stretch.inputs[0]);noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=1;noise.inputs['Detail'].default_value=3;nt.links.new(stretch.outputs[0],noise.inputs['Vector'])
 color=nt.nodes.new('ShaderNodeMixRGB');color.inputs[1].default_value=(.13,.054,.017,1);color.inputs[2].default_value=(.34,.19,.08,1);nt.links.new(noise.outputs['Fac'],color.inputs[0]);nt.links.new(color.outputs[0],bs.inputs['Base Color'])
 bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.12;bump.inputs['Distance'].default_value=.00025;nt.links.new(noise.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs[0],bs.inputs['Normal'])
 steel=material('Mameluke_R42_Lance_Dark_Steel',(.20,.24,.29),.95,.29)
 trim_color=[(a+b)/2 for a,b in zip(palette[0][:3],palette[1][:3])]
 trim_mat=material('Mameluke_R42_'+trim+'_Lance_Fittings',trim_color,.95,.34)
 leather=material('Mameluke_R42_Lance_Grip_Leather',(.045,.025,.012),rough=.73)
 vs=[];fs=[];mi=[];smooth=[]
 def surface(profile,segments,mat_index,flutes=0,flat=False):
  rings=[]
  for z,r in profile:
   row=[]
   for k in range(segments):
    a=k*math.tau/segments;rr=r*(1-.10*math.cos(flutes*a)) if flutes else r
    row.append(len(vs));vs.append((rr*math.cos(a),rr*math.sin(a),z))
   rings.append(row)
  for a,b in zip(rings,rings[1:]):
   for k in range(segments):fs.append((a[k],a[(k+1)%segments],b[(k+1)%segments],b[k]));mi.append(mat_index);smooth.append(not flat)
  for row,reverse in ((rings[0],True),(rings[-1],False)):
   fs.append(tuple(reversed(row)) if reverse else tuple(row));mi.append(mat_index);smooth.append(False)
 surface([(.045,.014),(.55,.014),(.75,.014),(1.8,.013),(2.62,.011)],16,0)
 surface([(0,.002),(.022,.015),(.080,.015)],16,1)
 surface([(GRIP-.065,.0148),(GRIP+.065,.0148)],16,3)
 surface([(2.59,.018),(2.63,.019),(2.72,.016),(2.78,.012)],48,1,flutes=8)
 surface([(2.58,.019),(2.595,.019)],24,2)
 surface([(2.735,.0155),(2.750,.0155)],24,2)
 # Long narrow faceted point rather than a European jousting cone or cross.
 surface([(2.76,.012),(2.82,.029),(3.03,.017),(LENGTH,.00035)],3,1,flat=True)
 me=bpy.data.meshes.new(NAME);me.from_pydata(vs,[],fs);me.update()
 for mat in (wood,steel,trim_mat,leather):me.materials.append(mat)
 for p,index,sm in zip(me.polygons,mi,smooth):p.material_index=index;p.use_smooth=sm
 ob=bpy.data.objects.new(NAME,me);bpy.context.scene.collection.objects.link(ob)
 ob['attachment_role']='right palm, native preserved grip; local Z tip axis; local grip Z=.65m'
 ob['design_reference']='https://www.metmuseum.org/art/collection/search/22212 (ca.1500 Mamluk socket; loose later-period inspiration)'
 return ob
variants=[]
for v in source['variants']:
 if v['finish']!='ruddy':continue
 assert c.sha(v['candidate'])==v['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=v['candidate']);bpy.context.preferences.filepaths.save_version=0;bpy.context.view_layer.update()
 sword=bpy.data.objects[c.SWORD];case=bpy.data.objects[c.CASE];rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
 old_world=sword.matrix_world.copy();grip=old_world@grip_local;axis=old_world.to_3x3().col[0].normalized()
 normal=old_world.to_3x3().col[2].normalized()
 # Lowest clear 20mm-grid offset for the newly exposed hilt, not a body edit.
 offset=Matrix.Translation(Vector((.06,0,0)))
 for name in [c.CASE]+c.RINGS:
  prop=bpy.data.objects[name];prop.matrix_world=offset@prop.matrix_world
 strap=bpy.data.objects['Mameluke_R38_Kit_Suspension_1'];inv=strap.matrix_world.inverted()
 points=strap.data.splines[0].points
 for i,p in enumerate(points):
  w=strap.matrix_world@Vector(p.co[:3]);w.x+=.06*i/2;p.co=(*(inv@w),1)
 ob=lance(v['trim'],v['palette']);world=gk.frame(grip-axis*GRIP,axis,normal,primary_axis='Z',secondary_axis='X')
 ob.parent=rig;ob.parent_type='BONE';ob.parent_bone='hand_r';bpy.context.view_layer.update();ob.matrix_world=world
 # Native sword and matching case share +X blade/length and XZ curvature.
 # Withdraw 28 mm to keep the crossguard outside the mouth; uniform .96 scale.
 sword.parent=rig;sword.parent_type='BONE';sword.parent_bone='pelvis';bpy.context.view_layer.update()
 sword.matrix_world=case.matrix_world@Matrix.Translation(Vector((-.028,0,0)))
 sword['attachment_role']='sabre stowed in native matching scabbard; pelvis carried'
 # Keep native blade data for drawn-sword actions. In the stowed loadout,
 # expose only original hilt/collar faces, avoiding hidden blade/case overlap.
 group=bpy.data.node_groups.new('Mameluke_Stowed_Sabre_R42','GeometryNodeTree')
 group.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
 group.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
 inp=group.nodes.new('NodeGroupInput');out=group.nodes.new('NodeGroupOutput')
 attr=group.nodes.new('GeometryNodeInputNamedAttribute');attr.data_type='FLOAT';attr.inputs['Name'].default_value=c.HILT
 test=group.nodes.new('ShaderNodeMath');test.operation='LESS_THAN';test.inputs[1].default_value=.5
 delete=group.nodes.new('GeometryNodeDeleteGeometry');delete.domain='FACE';delete.mode='ALL'
 group.links.new(inp.outputs['Geometry'],delete.inputs['Geometry']);group.links.new(attr.outputs['Attribute'],test.inputs[0]);group.links.new(test.outputs[0],delete.inputs['Selection']);group.links.new(delete.outputs['Geometry'],out.inputs['Geometry'])
 mod=sword.modifiers.new('Mameluke_Stowed_Blade_R42','NODES');mod.node_group=group
 bpy.context.view_layer.update();assert (ob.matrix_world@Vector((0,0,GRIP))-grip).length<1e-6
 dest=D/f'Mameluke_Ruddy_{v["trim"]}_Lance_Clear_Sheathed_Hilt_R42.blend';assert not dest.exists()
 bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
 variants.append({'finish':v['finish'],'trim':v['trim'],'source':v['candidate'],'source_sha256':v['candidate_sha256'],'candidate':str(dest),'candidate_sha256':c.sha(dest),'lance_world':list(map(list,world)),'lance_grip_world':list(grip),'lance_axis_world':list(axis),'old_sword_world':list(map(list,old_world)),'sheathed_sword_world':list(map(list,sword.matrix_world)),'palette':v['palette']})
 print('## R42 saved lance / stowed sabre',v['trim'],flush=True)
m={k:source[k] for k in ('native_bow_source','native_bow_source_sha256','native_bow_data','native_bow_data_sha256','bow_object')}
m.update({'variants':variants,'lance_object':NAME,'lance_length_m':LENGTH,'lance_grip_local':[0,0,GRIP],'sabre_mouth_withdrawal_local_m':.028,'scabbard_outward_offset_m':.06,'review_directory':str(D/'review'),
 'scope':'Two static dark-ruddy trim prototypes. Original joints/hands/materials/mesh data fixed. Add lance to former sword grip, seat native sabre in case. Shift scabbard/rings 60mm outward and refit one suspension strap to clear visible hilt from arm/torso. Stowed Geometry Nodes hides only native blade component; full native sword retained. Remaining finishes preserved at R41 pending lance review.',
 'loadout_rule':{'sabre':.5,'lance':.5,'selection':'Independent shuffle bag: random first choice, then the remaining weapon; refill only after both have appeared. Separate from finish/horse/shield pools.','game_logic_implemented':False},
 'reference':{'url':'https://www.metmuseum.org/art/collection/search/22212','object':'14.25.474','date':'ca.1500','use':'Loose Mamluk fluted socket / narrow lance inspiration; stylized original procedural geometry, not a period-exact reconstruction.'},'author_review':'pending','installed':False})
(H/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
