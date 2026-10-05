"""Static cavalry equipment fitting; frozen R37 gold model and native BR donors."""
import bpy, json, sys, math, hashlib
from pathlib import Path
from types import SimpleNamespace
from mathutils import Matrix, Vector
H=Path(__file__).resolve().parent; R=H.parents[2]
D=Path('D:/CodexArt/shcde-mameluke-design/design_r38')
sys.path[:0]=[str(R/'art/tools'),str(R/'art/border_rider'),str(R/'art/border_rider/candidates/shared_mount'),str(R/'art/shared_gear/recurve_bow')]
import gear_kit as gk, br_common as br, quiver_r12 as q12, recurve_bow as rb
rb.PREPARED=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod/art/shared_gear/recurve_bow/_source/prepared')
rb.MODEL_BLEND=rb.PREPARED/'recurve_bow.blend';rb.MODEL_DATA=rb.PREPARED/'recurve_bow.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
v=json.loads((H.parent/'design_r37/manifest.json').read_text())['variants'][0]
src=Path(v['candidate']);assert sha(src)==v['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.preferences.filepaths.save_version=0
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];old_names=set(bpy.context.scene.objects.keys())
def parent(o,world):
    o.animation_data_clear();o.parent=rig;o.parent_type='BONE';o.parent_bone='pelvis'
    bpy.context.view_layer.update();o.matrix_world=world
    o['attachment_role']='pelvis-carried cavalry kit; no hand/finger editing'
def leather(name,color):
    mat=bpy.data.materials.new(name);mat.use_nodes=True;nt=mat.node_tree;b=nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*color,1);b.inputs['Roughness'].default_value=.76
    tc=nt.nodes.new('ShaderNodeTexCoord');grain=nt.nodes.new('ShaderNodeTexNoise');grain.inputs['Scale'].default_value=130;grain.inputs['Detail'].default_value=2
    nt.links.new(tc.outputs['Generated'],grain.inputs['Vector']);bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.16;bump.inputs['Distance'].default_value=.0007
    nt.links.new(grain.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs['Normal'],b.inputs['Normal'])
    return mat
case_mat=leather('Mameluke_R38_Grained_Dark_Leather',(.045,.022,.009))
strap_mat=leather('Mameluke_R38_Suspension_Leather',(.065,.032,.013))
gold=bpy.data.materials.new('Mameluke_R38_Case_Gold_Fittings');gold.use_nodes=True
gb=gold.node_tree.nodes['Principled BSDF'];gb.inputs['Base Color'].default_value=(.34,.19,.055,1);gb.inputs['Metallic'].default_value=.8;gb.inputs['Roughness'].default_value=.38

# Actual prepared sabre scabbard and its two original suspension rings.
sabre_file=H.parent/'design_r2/_work/sabre_source.blend'
with bpy.data.libraries.load(str(sabre_file),link=False) as (a,b): b.objects=['Scabbard','Ring_1','Ring_1.001']
case,*rings=b.objects
original_case=case.matrix_world.copy();ring_relative=[original_case.inverted()@o.matrix_world for o in rings]
for o in b.objects:bpy.context.scene.collection.objects.link(o)
case.name='Mameluke_R38_Matching_Sabre_Scabbard'
W=gk.frame((.315,-.31,1.60),(0,.57,-.82),(1,0,0),primary_axis='X',secondary_axis='Z')@Matrix.Diagonal((.96,.96,.96,1))
parent(case,W)
for i,(o,rel) in enumerate(zip(rings,ring_relative)):
    o.name=f'Mameluke_R38_Scabbard_Suspension_Ring_{i+1}';parent(o,W@rel)

# Reuse the approved R12 quiver construction verbatim, including eight
# tapered feather/nock assemblies, ellipse mouth, lining and original roles.
quiver=br.build_quiver();quiver.name='Mameluke_R38_BR_Riding_Quiver'
_,quiver_report=q12.rebuild(SimpleNamespace(kit={'quiver':quiver}))
Q=gk.frame((-.315,-.15,1.54),(-.035,-.52,.853),(1,0,0))
parent(quiver,Q);quiver['donor']='Border Rider quiver_r12.py: original mesh generation and materials'

# Prepared BR cavalry bow loads only at render/use time. A private native
# source reference is recorded; strip its copyrighted mesh before saving.
bow=br.build_bow(string=False);bow.name='Mameluke_R38_BR_Cavalry_Bow'
BM=gk.frame((.345,-.14,1.52),(.05,-.48,.876),(1,0,0))
parent(bow,BM)
saved_bow_mesh=bow.data
pre_bow_blocks={kind:set(getattr(bpy.data,kind).keys()) for kind in ('meshes','materials','images')}
rb.use_model(bow,'bow','cavalry')
native_bow_bounds=[[min(v.co[k] for v in bow.data.vertices) for k in range(3)],[max(v.co[k] for v in bow.data.vertices) for k in range(3)]]

# Bow case follows the LOWER native bow limb, with an open rolled rim.
N=48;profile=[(-.035,-.065,.031,.110),(-.09,-.064,.032,.105),(-.19,-.055,.029,.094),(-.30,-.081,.026,.088),(-.40,-.125,.024,.052),(-.48,-.123,.022,.045),(-.545,-.105,.010,.029)]
verts=[];faces=[];materials=[];grids=[]
for inner in (False,True):
    grid=[]
    for z,cy,rx,ry in profile:
        row=[]
        if inner:rx-=.003;ry-=.003;z=max(z,-.541)
        for k in range(N):
            a=2*math.pi*k/N;row.append(len(verts));verts.append((rx*math.cos(a),cy+ry*math.sin(a),z))
        grid.append(row)
    for ra,rbow in zip(grid,grid[1:]):
        for k in range(N):
            f=(ra[k],rbow[k],rbow[(k+1)%N],ra[(k+1)%N]);faces.append(tuple(reversed(f)) if inner else f);materials.append(0)
    faces.append(tuple(grid[-1]) if inner else tuple(reversed(grid[-1])));materials.append(0);grids.append(grid)
for k in range(N):faces.append((grids[0][0][k],grids[0][0][(k+1)%N],grids[1][0][(k+1)%N],grids[1][0][k]));materials.append(0)
me=bpy.data.meshes.new('Mameluke_R38_Fitted_Open_Bow_Case');me.from_pydata(verts,[],faces);me.materials.append(case_mat)
bc=bpy.data.objects.new('Mameluke_R38_Curved_Leather_Bow_Case',me);bpy.context.scene.collection.objects.link(bc)
for p in me.polygons:p.use_smooth=True
parent(bc,BM)
def tube(name,points,radius,mat,world=None):
    curve=bpy.data.curves.new(name,'CURVE');curve.dimensions='3D';curve.resolution_u=12;curve.bevel_depth=radius;curve.bevel_resolution=3
    sp=curve.splines.new('POLY');sp.points.add(len(points)-1)
    for p,co in zip(sp.points,points):p.co=(*co,1)
    obj=bpy.data.objects.new(name,curve);bpy.context.scene.collection.objects.link(obj);obj.data.materials.append(mat)
    parent(obj,world or Matrix.Identity(4));return obj
rim=[(.030*math.cos(2*math.pi*k/N),-.065+.109*math.sin(2*math.pi*k/N),-.035) for k in range(N+1)]
tube('Mameluke_R38_Bow_Case_Rolled_Lip',rim,.0025,gold,BM)
# Suspension originates against the real sash side, rather than floating kit.
for i,(start,end) in enumerate([
    ((.239,-.22,1.615),(.315,-.305,1.596)),
    ((.242,-.18,1.615),(.34,-.16,1.49)),
    ((.232,-.10,1.60),(.346,-.10,1.455)),
    ((-.233,-.18,1.605),(-.315,-.17,1.545)),
    ((-.232,-.08,1.59),(-.316,-.12,1.50))]):
    mid=tuple((a+b)/2-(.012 if k==2 else 0) for k,(a,b) in enumerate(zip(start,end)))
    tube(f'Mameluke_R38_Kit_Suspension_{i+1}',[start,mid,end],.007,strap_mat)

# Bowstring follows the BR prepared nocks/brace hull exactly, not a straight
# line through the recurves. It remains inside the case where covered.
points,_=rb.string_path('cavalry',Vector((0,-rb.brace('cavalry'),0)))
string_mat=br.material('Mameluke_R38_Bow_String','string')
tube('Mameluke_R38_BR_Braced_Bowstring',points,.0025,string_mat,BM)
# Fit the combined bow and case against actual torso, shield and barding.
# Find the closest outward position with no crossings; never move anatomy.
targets=[bpy.data.objects[n] for n in ('Mameluke_Dark_Metal_Lamellar_R8','Mameluke_Seljuk_Eagle_Shield_R28','Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor')]
target_trees={o.name:gk.world_bvh(o) for o in targets}
kit_parts=[bow,bc,bpy.data.objects['Mameluke_R38_Bow_Case_Rolled_Lip'],bpy.data.objects['Mameluke_R38_BR_Braced_Bowstring']]
fit_trials=[]
for x in (.345,.375,.395,.415,.435,.455,.475):
    shift=Vector((x-.345,0,0));fitted=Matrix.Translation(shift)@BM
    for o in kit_parts:o.matrix_world=fitted
    bpy.context.view_layer.update()
    contacts={o.name:{name:len(gk.world_bvh(o).overlap(tree)) for name,tree in target_trees.items()} for o in (bow,bc)}
    fit_trials.append({'bow_grip_x_m':x,'contacts':contacts})
    if sum(v for row in contacts.values() for v in row.values())==0:break
else:raise RuntimeError('No close nonintersecting bow/case fit found; review instead of widening farther')
for name in ('Mameluke_R38_Kit_Suspension_2','Mameluke_R38_Kit_Suspension_3'):
    spline=bpy.data.objects[name].data.splines[0]
    for i,p in enumerate(spline.points):
        for k in range(3):p.co[k]+=shift[k]*i/(len(spline.points)-1)
BM=fitted
# The generic shared helper strips ALL gear_model tags, including unrelated
# inherited Cataphract parts. Scope cleanup strictly to this bow import.
bow.data=saved_bow_mesh
removed_bow_blocks={}
for kind in ('meshes','materials','images'):
    blocks=getattr(bpy.data,kind)
    added=[b for b in blocks if b.name not in pre_bow_blocks[kind] and 'gear_model' in b]
    removed_bow_blocks[kind]=[b.name for b in added]
    for b in added:blocks.remove(b)
assert bow.data==saved_bow_mesh and 'gear_model' not in bow.data
new_names=sorted(set(bpy.context.scene.objects.keys())-old_names)
for name in new_names:assert bpy.data.objects[name].parent==rig and bpy.data.objects[name].parent_bone=='pelvis'
bpy.ops.file.pack_all();dest=D/'Mameluke_Darker_Red_Gold_Checked_Cavalry_Kit_R38.blend';D.mkdir(parents=True,exist_ok=True);assert not dest.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
manifest={'source':str(src),'source_sha256':sha(src),'candidate':str(dest),'candidate_sha256':sha(dest),
 'added_objects':new_names,'scabbard':'Exact prepared matching Scabbard + original rings, same 0.96 uniform size as the held sabre.',
 'scabbard_source':str(sabre_file),'scabbard_source_sha256':sha(sabre_file),'scabbard_world':list(map(list,W)),
 'quiver_recipe':str(Path(q12.__file__)),'quiver_recipe_sha256':sha(Path(q12.__file__)),'quiver':quiver_report,
 'native_bow_source':str(rb.MODEL_BLEND),'native_bow_source_sha256':sha(rb.MODEL_BLEND),
 'native_bow_data':str(rb.MODEL_DATA),'native_bow_data_sha256':sha(rb.MODEL_DATA),'native_bow_local_bounds':native_bow_bounds,
 'bow_object':bow.name,'native_bow_not_embedded':True,'removed_native_bow_blocks':removed_bow_blocks,'review_directory':str(D/'review_checked'),
 'closest_actual_surface_bow_case_fit_trials':fit_trials,'bow_case_world':list(map(list,BM)),
 'first_fit_rejected':'First kit was too far behind the rider; preserved in original review/ and Mameluke_Darker_Red_Gold_Cavalry_Kit_R38.blend. Move mouths beside hips, lower straps and tilt along thighs.',
 'scope':'Static riding kit on frozen R37 gold. All original model geometry, joints, pose and materials preserved. New props pelvis-attached. Native prepared BR bow reloaded at render/use time; no hand or animation changes. Other finishes pending fitting acceptance.',
 'author_review':'pending','installed':False}
(H/'manifest.json').write_text(json.dumps(manifest,indent=2));print('## R38 matching scabbard and BR-derived archery kit saved',flush=True)
