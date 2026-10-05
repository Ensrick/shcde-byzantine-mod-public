"""Current Vanguard appearance with complete shared ladder action and stowed kit."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
m=json.loads((HERE.parent/'sprint_guard_r92/manifest.json').read_text());assert m['author_review']=='accepted_complete_sprint' and h.sha(bpy.data.filepath)==m['sha256']
contract=json.loads((REPO/'art/reference_workflow/cases/vanguard-ladder-r93/case.json').read_text());motion=REPO/contract['source_motion']['path'];assert h.sha(motion)==contract['source_motion']['sha256']
a=json.loads(motion.read_text())['actions']['Shared_Ladder_Climb'];rig=bpy.data.objects[m['rig']];ps=rig.pose.bones;scene=bpy.context.scene
h.c.ac.play(rig,bpy.data.actions[m['action']]);scene.frame_set(1);bpy.context.view_layer.update();base={n:dict(q=list(p.rotation_quaternion),loc=list(p.location),scale=list(p.scale)) for n,p in ps.items()};rig.animation_data_clear()
assert len(a['frames'])==12;assert set(a['rotation_quaternion'])<=set(ps.keys())
keys={};last={}
for i in range(25):
 phase=i%12;cycle=i//12;f=1+i*12
 for n,p in ps.items():
  p.rotation_quaternion=a['rotation_quaternion'][n][phase] if n in a['rotation_quaternion'] and n not in m['fingers'] else base[n]['q']
  p.location=a['location'][n][phase] if n in a['location'] else (0,0,0);p.scale=base[n]['scale']
 bpy.context.view_layer.update()
 # Compensate some of the rigid ladder lean so he looks at the rungs above.
 head=ps['Head'];head.matrix=Matrix.Translation(head.head)@(Matrix.Rotation(math.radians(-20),3,'X')@head.matrix.to_3x3().normalized()).to_4x4();bpy.context.view_layer.update()
 # Source climbing root uses model-space +Z for the per-rung translation.
 ps['root'].location.z+=cycle*.3;bpy.context.view_layer.update()
 for n,p in ps.items():
  q=p.rotation_quaternion.copy();q.normalize()
  if n in last:q.make_compatible(last[n])
  last[n]=q.copy()
  for field,values in [('rotation_quaternion',q),('location',p.location),('scale',p.scale)]:
   for j,v in enumerate(values):keys.setdefault((f'pose.bones["{n}"].{field}',j),[]).extend((f,float(v)))
action=h.c.ac.write_keys('Vanguard_R93_Stowed_Ladder_Two_Rungs',rig,keys);h.c.ac.play(rig,action);scene.frame_start=1;scene.frame_end=289;scene.render.fps=60;scene.frame_set(1);bpy.context.view_layer.update()
for n in ('Vanguard_Sword','Vanguard_Javelin_Left_A','Vanguard_Javelin_Left_B','Vanguard_Javelin_Left_C','Vanguard_Javelin_Throw'):bpy.data.objects[n].hide_render=True
bpy.data.objects['Vanguard_Sword_Sheathed'].hide_render=False
# Fit with the intended equipped visibility, before caching evaluated surfaces.
for n in ('Vanguard_Sword_Sheathed','Vanguard_Belt_Scabbard'):
 obj=bpy.data.objects[n];obj.hide_viewport=False;obj.hide_set(False);obj.update_tag()
bpy.context.view_layer.update()
# Preserve the arm shield and derive a back copy without protruding arm straps.
sys.path.insert(0,str(HERE));import stow
shield,stow_report=stow.fit(rig,scene,h,HERE)
# Preview guide only: repeated .30m rungs; never part of unit sprite export.
verts=[];faces=[]
def box(x0,x1,y0,y1,z0,z1):
 start=len(verts);verts.extend([(x,y,z) for z in (z0,z1) for y in (y0,y1) for x in (x0,x1)])
 faces.extend([tuple(start+j for j in face) for face in ((0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5))])
for x in (-.24,.24):box(x-.022,x+.022,-.228,-.172,-1.5,4.5)
for i in range(-5,15):z=.25+.3*i;box(-.24,.24,-.217,-.183,z-.017,z+.017)
mesh=bpy.data.meshes.new('R93_Ladder_Guide_Mesh');mesh.from_pydata(verts,[],faces);mesh.update();guide=bpy.data.objects.new('R93_Ladder_Guide',mesh);scene.collection.objects.link(guide);guide.matrix_world=rig.matrix_world.copy()
mat=bpy.data.materials.new('R93_Ladder_Guide_Wood');mat.use_nodes=True;bsdf=mat.node_tree.nodes['Principled BSDF'];bsdf.inputs['Base Color'].default_value=(.22,.115,.045,1);bsdf.inputs['Roughness'].default_value=.8;mesh.materials.append(mat)
# Same 30-degree rigid guide/body tilt as the separately reviewed Hoplite ladder.
anchor=Vector((0,-.2,0));basis=rig.matrix_basis.copy();lean=bpy.data.objects.new('R93_Ladder_Lean',None);scene.collection.objects.link(lean);lean.parent=rig.parent;lean.matrix_basis=Matrix.Translation(anchor)@Matrix.Rotation(math.radians(30),4,'X')@Matrix.Translation(-anchor)
guide.parent=lean;guide.matrix_parent_inverse=Matrix.Identity(4);guide.matrix_basis=basis.copy()
rig.parent=lean;rig.matrix_parent_inverse=Matrix.Identity(4);rig.matrix_basis=basis;bpy.context.view_layer.update()
out=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-ladder-r93/stow_fit_visible');out.mkdir(parents=True,exist_ok=True);dest=out/'vanguard_ladder_r93.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
new={k:m[k] for k in ('rig','geometry','fingers','sword_mount')};new.update(scene=str(dest),sha256=h.sha(dest),action=action.name,source_scene=m['scene'],source_sha256=m['sha256'],motion_scene=str(motion),motion_sha256=h.sha(motion),motion_action='Shared_Ladder_Climb',raw_render_root=str(out),frames=[1,289],fps=60,duration_seconds=4.8,phase_frames=list(range(1,289,12)),source_scales={n:p['scale'] for n,p in base.items()},shield_mount=[list(r) for r in shield.matrix_basis],status='Complete existing ladder body on current appearance; equipped checks and visual review pending.',author_review='pending_complete_ladder',installed_in_game=False,rigid_ladder_tilt_degrees=30,preview_only_additions=['R93_Ladder_Guide','R93_Ladder_Lean'],loop_note='Two ascending rungs; preview resets height when GIF restarts. Runtime ladder progression/alignment not validated.')
new['head_gaze_counterpitch_degrees']=-20;new['allowed_body_rotation_edits']=['Head']
new['stowed_shield']=shield.name;new['stowed_shield_geometry']=h.geometry_signature(shield);new['stowed_shield_fit']=stow_report['chosen'];new['removed_arm_strap_faces_in_derived_copy']=stow_report['removed_strap_faces']
(HERE/'manifest.json').write_text(json.dumps(new,indent=2)+'\n');print('## R93 ladder saved',new['sha256'],flush=True)
