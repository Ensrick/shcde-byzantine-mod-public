"""Direction-matched moving carry; preserve complete original horse/rider shot."""
import ast,sys,json,hashlib,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(R/'art/border_rider/review/soft_sling_shot_r156'),str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/equipment_idle_r136'),str(R/'art/border_rider/review/right_shoulder_carry_r150'),str(R/'art/border_rider/review/body_sling_r152')]
import inspect_fitting as read,geometry_reader as geo,body_frame,rigid_lance,propagate as preserve,build_sling as shapes,body_sling_clean as envelope
from preservation_contract_g import host,material
from streaming_hash import install_streaming_sha
install_streaming_sha(read)
INDEX=globals().get('ACTION_INDEX');assert INDEX in range(1,8);case=json.loads((O/'inputs.json').read_bytes())['bank'][INDEX];clearance=json.loads((O/'clearance_selections.json').read_bytes())[str(INDEX)]; ref=np.load(P/'_work/body_reference.npz')['points'];canonical=np.load(P/'_work/canonical_lance.npz')['points']
reference=np.load(O/'_work'/('standing_reference_'+str(INDEX)+'.npz')); standing_tack=np.load(O/'_work/standing_tack.npz')['points']
recipe=R/'art/border_rider/review/far_right_clearance_r159/build_D.py';tree=ast.parse(recipe.read_text());functions=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('resample','smooth','curve','make_band')];assert len(functions)==4
exec(compile(ast.Module(body=functions,type_ignores=[]),str(recipe),'exec'),globals())
sl=np.load(R/'art/border_rider/review/far_right_clearance_r159/_work/approved_sling_reference_D.npz');body_local=sl['body_local'];bottom_ref=sl['bottom'];axis_ref=sl['axis']
r155=json.loads((R/'art/border_rider/review/saddle_side_r155/static_fitting_A.json').read_bytes());side_ref=np.array(r155['shaft_saddle_side_bearing'])
lib=json.loads((R/'art/border_rider/review/stowed_lance_r144/fitting_manifest.json').read_bytes());library=R/lib['canonical_library'];assert read.sha(library)==lib['canonical_library_sha256']
hard={'BR_R89_Display_Kenchoo_Body_CC0_Gaits_PROOF','BR_R89_Display_Kenchoo_Sphere','BR_R89_Display_Kenchoo_Sphere.001','BR_R89_Display_Warrior_Part_Upper','BR_R89_Display_Warrior_Part_Skirt_L','BR_R89_Display_Warrior_Part_Skirt_R','BR_R89_Display_Warrior_Part_Leg_L','BR_R89_Display_Warrior_Part_Leg_R','BR_R89_Display_Male_Peasant_Arms','BR_R89_Display_BR_Bow'}
dest=O/'_work'/('Border_Rider_moving_aim_'+str(INDEX)+'_R162B.blend');assert not dest.exists();assert read.sha(R/case['source'])==case['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(R/case['source']));scene=bpy.context.scene;read.frame(691)
originals={ob.name:preserve.mesh_digest(ob) for ob in scene.objects if ob.type=='MESH'};hosts={n:host(bpy.data.objects[n]) for n in originals};mats={n:material(m) for n,m in bpy.data.materials.items()};actions=preserve.actions();visible=[o.name for o in scene.objects if o.type=='MESH' and not o.hide_render and o.visible_camera];assert hard.issubset(visible)
def pose():return {n:hashlib.sha256(geo.world(bpy.data.objects[n])[0].astype('<f4').tobytes()).hexdigest() for n in visible}
protected={}
for f in (691,706,721,736,751,766,781,796,810):read.frame(f);protected[str(f)]=pose()
read.frame(691);clock=bpy.data.objects['BR_R89_Chest_Clasp'].data.shape_keys;leather=bpy.data.objects['BR_Spear_Strap'].data.materials[0];states=[];raw_slopes=[]
for j in range(239):
    f=691+j*.5;read.frame(f);rot,off,_=body_frame.fit(ref,geo.world(bpy.data.objects['BR_R89_Chest_Clasp'])[0]);tr,to,fit=body_frame.fit(standing_tack,geo.world(bpy.data.objects['BR_R89_Display_BR_Tack'])[0]);bearing=tr@side_ref+to;low=tr@bottom_ref+to;upper=rot@reference['port_local'][j]+off;assert upper[2]-bearing[2]>.4
    raw_slopes.append((upper[:2]-bearing[:2])/(upper[2]-bearing[2]));states.append((rot,off,bearing,low,fit))
weights=np.exp(-np.arange(-9,10,dtype=float)**2/18);weights/=weights.sum();raw_slopes=np.array(raw_slopes);slopes=np.column_stack([np.convolve(np.pad(raw_slopes[:,k],(9,9),mode='wrap'),weights,mode='valid') for k in range(2)])
guides=[];bands=[];cuffs=[];motion=[]
for j,(rot,off,bearing,low,fit) in enumerate(states):
    read.frame(691+j*.5);axis=np.r_[slopes[j],1.];axis/=np.linalg.norm(axis);upper=bearing+axis*((1.965-bearing[2])/axis[2]);shift=np.r_[clearance['offset_xy_m'],0.]*math.sin(math.pi*(j*.5)/119)**2;axis=upper+shift-bearing;axis/=np.linalg.norm(axis);bottom=bearing-axis*((bearing[2]-low[2])/axis[2]);guides.append(np.array([bottom,bottom+axis]));bp,bf,cp,cf,info=make_band(bottom,axis,rot,off);bands.append(bp);cuffs.append(cp);motion.append({'frame':691+j*.5,'saddle_bearing':bearing.tolist(),'lower_end':bottom.tolist(),'axis':axis.tolist(),'tack_fit_residual_m':fit,**info})
    if j%60==0:print('## R162 FIT',j,flush=True)
def mesh(name,points,faces,mat=None):
    me=bpy.data.meshes.new(name);me.from_pydata(np.asarray(points).tolist(),[],faces);me.update()
    if mat:me.materials.append(mat)
    ob=bpy.data.objects.new(name,me);scene.collection.objects.link(ob);return ob
def keyed(ob,poses):
    for i,p in enumerate(poses):
        key=ob.shape_key_add(name='R162_'+str(i));key.data.foreach_set('co',np.asarray(p,np.float32).ravel());key.interpolation='KEY_LINEAR'
        if i==0:ob.data.shape_keys.use_relative=False
    driver=ob.data.shape_keys.driver_add('eval_time').driver;driver.type='SCRIPTED';v=driver.variables.new();v.name='source_clock';v.type='SINGLE_PROP';v.targets[0].id_type='KEY';v.targets[0].id=clock;v.targets[0].data_path='eval_time';driver.expression='source_clock*2.0'
    assert max(abs(k.frame-i*10) for i,k in enumerate(ob.data.shape_keys.key_blocks))<.01
guide=mesh('R162_Right_Side_Guide',guides[0],[]);guide.hide_render=True;guide.visible_camera=False;keyed(guide,guides)
band=mesh('R162_Soft_Rifle_Sling',bands[0],bf,leather);keyed(band,bands);cuff=mesh('R162_Shaft_Cuffs',cuffs[0],cf,leather);keyed(cuff,cuffs)
for ob in (band,cuff):
    for polygon in ob.data.polygons:polygon.use_smooth=True
with bpy.data.libraries.load(str(library),link=False) as(a,b):b.objects=['R144_Canonical_Lance']
pole=b.objects[0];scene.collection.objects.link(pole);pole.name='R162_Carried_Lance';pole.hide_render=False;pole.visible_camera=True;rigid_lance.attach(pole,guide,canonical)
def preserved():
    assert all(preserve.mesh_digest(bpy.data.objects[n])==h and host(bpy.data.objects[n])==hosts[n] for n,h in originals.items());assert all(material(bpy.data.materials[n])==h for n,h in mats.items());assert all(preserve.actions().get(n)==h for n,h in actions.items())
    for f,p in protected.items():read.frame(int(f));assert pose()==p
preserved();read.frame(691);scene.frame_start=691;scene.frame_end=810;scene.render.fps=30;bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
source_sha=read.sha(dest);np.savez_compressed(O/'_work'/('captured_gear_'+str(INDEX)+'_B.npz'),guide=np.array(guides),band=np.array(bands),cuffs=np.array(cuffs))
record={'candidate':dest.relative_to(R).as_posix(),'candidate_sha256':source_sha,'source':case['source'],'source_sha256':case['source_sha256'],'approved_reference':case['approved_reference'],'approved_reference_sha256':case['approved_reference_sha256'],'original_mesh_fingerprints':originals,'original_host_fingerprints':hosts,'original_material_fingerprints':mats,'original_action_fingerprints':actions,'protected_samples':protected,'visible_original':visible,'motion':motion,'clearance':clearance,'actor_preservation':True,'source_review':'PROPOSED','active_source':False,'installed':False}
(O/('raw_source_'+str(INDEX)+'_B.json')).write_text(json.dumps(record,indent=2)+'\n');portable={k:v for k,v in record.items() if k!='original_material_fingerprints'};portable['original_material_names']=list(mats);portable['raw_receipt_sha256']=read.sha(O/('raw_source_'+str(INDEX)+'_B.json'));(O/('source_'+str(INDEX)+'_B.json')).write_text(json.dumps(portable,indent=2)+'\n')
# Reopen actual saved file and test native intermediate geometry, including bow.
bpy.ops.wm.open_mainfile(filepath=str(dest));preserved();read.frame(691);base_p=geo.world(bpy.data.objects['R162_Carried_Lance'])[0];center0=base_p.mean(0);zero=base_p-center0;contacts=[];hard_hits=[];axes=[];anchor=0.;rigidity=0.;below=[]
for j in range(477):
    f=691+j/4;read.frame(f);gp,_=geo.world(bpy.data.objects['R162_Right_Side_Guide']);axis=gp[1]-gp[0];axis/=np.linalg.norm(axis);axes.append(axis);tr,to,_=body_frame.fit(standing_tack,geo.world(bpy.data.objects['BR_R89_Display_BR_Tack'])[0]);bearing=tr@side_ref+to;onshaft=gp[0]+axis*((bearing-gp[0])@axis);anchor=max(anchor,float(np.linalg.norm(onshaft-bearing)));p,t=geo.world(bpy.data.objects['R162_Carried_Lance']);pc=p.mean(0);u,_,vt=np.linalg.svd(zero.T@(p-pc));rotation=u@vt
    if np.linalg.det(rotation)<0:u[:,-1]*=-1;rotation=u@vt
    rigidity=max(rigidity,float(np.linalg.norm(zero@rotation+pc-p,axis=1).max()));ptree=BVHTree.FromPolygons(p,t,all_triangles=True);lo=p.min(0);hi=p.max(0);hits=[]
    for n in visible:
        vp,vtri=geo.world(bpy.data.objects[n])
        if np.any(vp.max(0)<lo) or np.any(vp.min(0)>hi):continue
        overlap=ptree.overlap(BVHTree.FromPolygons(vp,vtri,all_triangles=True))
        if overlap:
            hit={'mesh':n,'triangle_pairs':len(overlap)};hits.append(hit)
            if n in hard:hard_hits.append({'frame':f,**hit})
    if hits:contacts.append({'frame':f,'hits':hits})
    if j%120==0:print('## R162 SAVED AUDIT',j,'hard',len(hard_hits),flush=True)
aa=np.array(axes);step=float(np.degrees(np.arccos(np.clip((aa[1:]*aa[:-1]).sum(1),-1,1))).max());join=float(np.degrees(np.arccos(np.clip(aa[0]@aa[-1],-1,1))))
audit={'candidate_sha256':source_sha,'sample_count':477,'actor_preservation':True,'original_meshes':len(originals),'original_materials':len(mats),'original_actions':len(actions),'evaluated_protected_poses':9,'hard_guard_meshes':sorted(hard),'hard_lance_hits':hard_hits,'all_visible_shaft_contacts':contacts,'max_saddle_bearing_error_m':anchor,'rigid_registration_max_vertex_residual_m':rigidity,'largest_quarter_axis_step_deg':step,'end_to_start_axis_deg':join,'numeric_carry_pass':not hard_hits and anchor<.0005 and rigidity<.00001 and step<1.5,'scope':'Complete saved synchronized direction-matched moving shot. Actual source horse/rider/shot/hands/materials protected. Shaft checks against all original visible surfaces. Full sling/cuff/cape contact cleanup, other moving aims, independent clock combinations, variants, sprite/runtime/live checks not certified. Geometric drape, not free physics.','author_review':'pending','installed':False}
(O/('audit_'+str(INDEX)+'_B.json')).write_text(json.dumps(audit,indent=2)+'\n');print('## R162 RESULT',audit['numeric_carry_pass'],'hard',len(hard_hits),'step',step,'bearing',anchor,'rigidity',rigidity,flush=True)
