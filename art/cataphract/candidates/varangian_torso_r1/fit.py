"""Isolated rider torso swap. Neither donor nor Cataphract source is saved."""
import json,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector
R=Path(__file__).resolve().parents[4]
DONOR=R/'art/varangian/composite_review/gold_trim_candidate/helmet_bright_r2/varangian_gold_trim_helmet_r2_rest_still.blend'
OUT=R/'art/cataphract/review/varangian_torso_r1'
HIDE=('Sol_Lamellar_Coat','Sol_Lamellar_Plates','Shared_Humanoid_Rectangular_Buckle','Byzantine_Padded_Sleeve_L','Byzantine_Padded_Sleeve_R')
def mesh_sha(ob):
 ob.data.calc_loop_triangles()
 h=hashlib.sha256(np.array([list(v.co) for v in ob.data.vertices],dtype=np.float64).tobytes())
 h.update(np.array([list(f.vertices) for f in ob.data.loop_triangles],dtype=np.int64).tobytes())
 return h.hexdigest()
def load(rig):
 with bpy.data.libraries.load(str(DONOR),link=False) as (src,dst):
  assert 'Varangian_Armour_Torso' in src.objects
  dst.objects=['Varangian_Armour_Torso']
 ob=dst.objects[0];bpy.context.scene.collection.objects.link(ob)
 donor_rig=ob.parent;report={'donor':str(DONOR.relative_to(R)),'sha256':hashlib.sha256(DONOR.read_bytes()).hexdigest()}
 # The prepared asset has skin weights for the same shared humanoid. Compare
 # the actual rest matrices before binding; never copy its posed rig or hands.
 groups=[g.name for g in ob.vertex_groups if g.name in rig.data.bones]
 drift={name:float(np.max(np.abs(np.array(donor_rig.data.bones[name].matrix_local)-np.array(rig.data.bones[name].matrix_local)))) for name in groups}
 report['rest_matrix_drift']=drift;report['weighted_bones']=groups
 assert max(drift.values())<1e-5,drift
 report['vertices']=len(ob.data.vertices);report['faces']=len(ob.data.polygons)
 assert report['vertices']==4304 and report['faces']==6897
 ob.animation_data_clear();ob.parent=rig;ob.matrix_parent_inverse=Matrix.Identity(4);ob.matrix_basis=Matrix.Identity(4)
 for mod in list(ob.modifiers):
  if mod.type in ('ARMATURE','COLLISION'):ob.modifiers.remove(mod)
 arm=ob.modifiers.new('Cataphract_shared_skeleton','ARMATURE');arm.object=rig
 ob.hide_render=ob.hide_viewport=False
 report['materials']=[m.name for m in ob.data.materials]
 report['team_faces']=sum(ob.data.materials[f.material_index].get('team_colour',False) for f in ob.data.polygons)
 assert report['team_faces']==960
 report['hidden_layers']={}
 for name in HIDE:
  old=bpy.data.objects.get(name)
  if old:report['hidden_layers'][name]=old.hide_render;old.hide_render=True
 # Torso donor does not include its separate vambraces. Keep original forearms
 # as well as hands, rather than leaving empty openings below its sleeve cuffs.
 arms=bpy.data.objects['Male_Peasant_Arms'];names={g.index:g.name for g in arms.vertex_groups};keep=[]
 for v in arms.data.vertices:
  share=sum(g.weight for g in v.groups if names[g.group].startswith(('lowerarm_','hand_','index_','middle_','ring_','pinky_','thumb_')))
  if share>.02:keep.append(v.index)
 assert keep,'Missing hands'
 group=arms.vertex_groups.new(name='Cataphract_Donor_Torso_Keep_Hands');group.add(keep,1,'REPLACE')
 mask=arms.modifiers.new('Covered_arm_underlayer_only','MASK');mask.vertex_group=group.name
 arms.modifiers.move(len(arms.modifiers)-1,0)
 report['hand_underlayer_kept_vertices']=len(keep)
 # Donor torso's quilt is already team-tagged; preserve all packed maps.
 for m in ob.data.materials:
  if m.get('team_colour'):
   team=next(n for n in m.node_tree.nodes if n.type=='VECT_MATH' and n.operation=='MULTIPLY')
   team.inputs[1].default_value=(.78,.11,.11)
 ob.name='Cataphract_Varangian_Torso_R1'
 return ob,report
