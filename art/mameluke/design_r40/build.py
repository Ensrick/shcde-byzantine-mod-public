"""Raise accepted R39 bow by ten degrees and roll matching scabbard 90 degrees."""
import bpy,json,sys,math,hashlib
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path.insert(0,str(R/'art/tools'))
import gear_kit as gk
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
previous=json.loads((H.parent/'design_r39/manifest.json').read_text())
source=Path(previous['candidate']);assert sha(source)==previous['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.preferences.filepaths.save_version=0
names=[previous['bow_object'],'Mameluke_R38_Curved_Leather_Bow_Case','Mameluke_R38_Bow_Case_Rolled_Lip','Mameluke_R38_BR_Braced_Bowstring']
origin=bpy.data.objects[names[0]].matrix_world.translation.copy()
origin.x+=.020 # smallest clear offset on the five-millimeter contact probe grid
axis=Vector((0,math.cos(math.radians(35)),math.sin(math.radians(35))))
world=gk.frame(origin,axis,(1,0,0),primary_axis='Z',secondary_axis='X')
for name in names:bpy.data.objects[name].matrix_world=world
straps=['Mameluke_R38_Kit_Suspension_2','Mameluke_R38_Kit_Suspension_3']
for name,start,local_end in zip(straps,[(.240,-.18,1.61),(.232,-.08,1.59)],[(.026,-.045,-.045),(.026,-.035,-.23)]):
    obj=bpy.data.objects[name];end=world@Vector(local_end);start=Vector(start)
    mid=(start+end)/2;mid.z-=.015
    inv=obj.matrix_world.inverted();points=obj.data.splines[0].points
    assert len(points)==3
    for p,co in zip(points,(start,mid,end)):p.co=(*(inv@co),1)
case=bpy.data.objects['Mameluke_R38_Matching_Sabre_Scabbard']
old=case.matrix_world.copy()
new=old@Matrix.Rotation(math.radians(-90),4,'X')
delta=new@old.inverted()
case.matrix_world=new
ring_names=['Mameluke_R38_Scabbard_Suspension_Ring_1','Mameluke_R38_Scabbard_Suspension_Ring_2']
for name in ring_names:
    o=bpy.data.objects[name];o.matrix_world=delta@o.matrix_world
bpy.context.view_layer.update()
assert (case.matrix_world.translation-old.translation).length<1e-6
assert (case.matrix_world.to_3x3().col[0]-old.to_3x3().col[0]).length<1e-6
D=Path('D:/CodexArt/shcde-mameluke-design/design_r40');D.mkdir(parents=True,exist_ok=True)
dest=D/'Mameluke_Raised_Aft_Bow_Corrected_Scabbard_Flank_Clear_R40.blend';assert not dest.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
m={**previous,'source':str(source),'source_sha256':sha(source),'candidate':str(dest),'candidate_sha256':sha(dest),
   'review_directory':str(D/'review'),'changed_world_objects':names+[case.name]+ring_names,'changed_curve_points':straps,
   'bow_part_names':names,'bow_case_world':list(map(list,world)),'flank_angle_above_horizontal_deg':35,
   'bow_flank_clearance_offset_m':.020,
   'scabbard_roll_native_X_deg':-90,'scabbard_source_world':list(map(list,old)),
   'scabbard_world':list(map(list,new)),'scabbard_shared_delta':list(map(list,delta)),
   'scope':'Raise accepted bow/case angle 25 to 35 degrees, preserve flank plane and Y/Z origin, add 20mm outward clearance, refit two case straps. Roll native sabre scabbard and both suspension rings -90 degrees around local length X; mouth/length/scale fixed. No anatomy/material/quiver changes.',
   'author_review':'pending','installed':False}
for key in ('flank_fit_trials','removed_native_bow_blocks'):
    m.pop(key,None)
(H/'manifest.json').write_text(json.dumps(m,indent=2))
print('## R40 raised bow and corrected scabbard saved',flush=True)
