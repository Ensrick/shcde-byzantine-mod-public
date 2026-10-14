"""Five protected standing shots, shared approved back-slide reference, saved checks."""
import ast,sys,json,hashlib,math,time
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(R/'art/border_rider/review/soft_sling_shot_r156'),str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/equipment_idle_r136'),str(R/'art/border_rider/review/right_shoulder_carry_r150'),str(R/'art/border_rider/review/body_sling_r152')]
import inspect_fitting as read,geometry_reader as geo,body_frame,rigid_lance,propagate as preserve,build_sling as shapes,body_sling_clean as envelope
sys.path.insert(0,str(R/'art/border_rider/review/back_slide_r157'))
import torso_hull
from preservation_contract_g import host,material
from streaming_hash import install_streaming_sha
install_streaming_sha(read)
bank=json.loads((O/'inputs.json').read_bytes())['bank'];ref=np.load(P/'_work/body_reference.npz')['points'];r0=np.load(O/'_work/static_torso_rotation.npy');canonical=np.load(P/'_work/canonical_lance.npz')['points'];surface_ref=np.load(O/'_work/static_torso_surface.npz')['points']
recipe=R/'art/border_rider/review/far_right_clearance_r159/build_D.py';tree=ast.parse(recipe.read_text());functions=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('resample','smooth','curve','make_band')];assert len(functions)==4
exec(compile(ast.Module(body=functions,type_ignores=[]),str(recipe),'exec'),globals())
reference=np.load(R/'art/border_rider/review/far_right_clearance_r159/_work/approved_sling_reference_D.npz');body_local=reference['body_local'];bottom_ref=reference['bottom'];axis_ref=reference['axis']
r155=json.loads((R/'art/border_rider/review/saddle_side_r155/static_fitting_A.json').read_bytes());side_ref=np.array(r155['shaft_saddle_side_bearing']);lib=json.loads((R/'art/border_rider/review/stowed_lance_r144/fitting_manifest.json').read_bytes());library=R/lib['canonical_library'];assert read.sha(library)==lib['canonical_library_sha256']
hard={'BR_R89_Display_Kenchoo_Body_CC0_Gaits_PROOF','BR_R89_Display_Kenchoo_Sphere','BR_R89_Display_Kenchoo_Sphere.001','BR_R89_Display_Warrior_Part_Upper','BR_R89_Display_Warrior_Part_Skirt_L','BR_R89_Display_Warrior_Part_Skirt_R','BR_R89_Display_Warrior_Part_Leg_L','BR_R89_Display_Warrior_Part_Leg_R','BR_R89_Display_Male_Peasant_Arms','BR_R89_Display_BR_Bow'}
def mesh(name,p,faces,mat=None):
    me=bpy.data.meshes.new(name);me.from_pydata(np.asarray(p).tolist(),[],faces);me.update()
    if mat:me.materials.append(mat)
    ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob);return ob
def keyed(ob,poses,clock):
    for i,p in enumerate(poses):
        k=ob.shape_key_add(name='R160_'+str(i));k.data.foreach_set('co',np.asarray(p,np.float32).ravel());k.interpolation='KEY_LINEAR'
        if i==0:ob.data.shape_keys.use_relative=False
    d=ob.data.shape_keys.driver_add('eval_time');d.driver.type='SCRIPTED';v=d.driver.variables.new();v.name='source_clock';v.type='SINGLE_PROP';v.targets[0].id_type='KEY';v.targets[0].id=clock;v.targets[0].data_path='eval_time';d.driver.expression='source_clock*2.0'
    assert max(abs(k.frame-i*10) for i,k in enumerate(ob.data.shape_keys.key_blocks))<.01
def digest_pose(names):return {n:hashlib.sha256(geo.world(bpy.data.objects[n])[0].astype('<f4').tobytes()).hexdigest() for n in names}
results=[]
for index in (1,2,5,6,7):
    row=bank[index];dest=O/row['candidate'];assert not dest.exists();source=R/row['original'];assert read.sha(source)==row['original_sha256'];bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene;read.frame(691)
    originals={ob.name:preserve.mesh_digest(ob) for ob in scene.objects if ob.type=='MESH'};hosts={n:host(bpy.data.objects[n]) for n in originals};mats={n:material(m) for n,m in bpy.data.materials.items()};actions=preserve.actions();visible=[ob.name for ob in scene.objects if ob.type=='MESH' and not ob.hide_render and ob.visible_camera];assert hard.issubset(visible)
    poses={}
    for f in (691,706,721,736,751,766,781,796,810):read.frame(f);poses[str(f)]=digest_pose(visible)
    read.frame(691);tack_ref=geo.world(bpy.data.objects['BR_R89_Display_BR_Tack'])[0];clock=bpy.data.objects['BR_R89_Chest_Clasp'].data.shape_keys;leather=bpy.data.objects['BR_Spear_Strap'].data.materials[0];contact=np.load(O/'_work'/('approved_surface_contact_'+str(row['reference_aim'])+'.npz'));states=[];slopes=[];previous=None
    for j in range(239):
        f=691+j*.5;read.frame(f);rot,off,_=body_frame.fit(ref,geo.world(bpy.data.objects['BR_R89_Chest_Clasp'])[0]);tr,to,_=body_frame.fit(tack_ref,geo.world(bpy.data.objects['BR_R89_Display_BR_Tack'])[0]);bearing=tr@side_ref+to;z=(tr@bottom_ref+to)[2];surface,_=torso_hull.hull(bpy.data.objects,geo.world,np.eye(3),np.zeros(3));assert surface.shape==surface_ref.shape;turn,_,_=body_frame.fit(surface_ref,surface);yaw=math.degrees(math.atan2(turn[1,0],turn[0,0]))
        if previous is not None:yaw=previous+(yaw-previous+180)%360-180
        previous=yaw;local=np.array([np.interp(yaw,contact['yaw'],contact['port_local'][:,k]) for k in range(3)]);upper=rot@local+off;assert upper[2]-bearing[2]>.4
        slopes.append((upper[:2]-bearing[:2])/(upper[2]-bearing[2]));states.append((rot,off,bearing,z,yaw))
    weights=np.exp(-np.arange(-9,10,dtype=float)**2/18);weights/=weights.sum();slopes=np.array(slopes);filtered=np.column_stack([np.convolve(np.pad(slopes[:,k],(9,9),mode='wrap'),weights,mode='valid') for k in range(2)])
    guides=[];bands=[];cuffs=[];motion=[]
    for j,(rot,off,bearing,z,yaw) in enumerate(states):
        read.frame(691+j*.5);axis=np.r_[filtered[j],1.];axis/=np.linalg.norm(axis);bottom=bearing-axis*((bearing[2]-z)/axis[2]);guides.append(np.array([bottom,bottom+axis]));bp,bf,cp,cf,info=make_band(bottom,axis,rot,off);bands.append(bp);cuffs.append(cp);motion.append({'frame':691+j*.5,'torso_yaw_deg':yaw,'bottom':bottom.tolist(),'axis':axis.tolist(),'bearing':bearing.tolist()})
        if j%60==0:print('## R160 FIT',index,j,'yaw',round(yaw,1),flush=True)
    guide=mesh(row['prefix']+'_Right_Side_Guide',guides[0],[]);guide.hide_render=True;guide.visible_camera=False;keyed(guide,guides,clock)
    band=mesh(row['prefix']+'_Soft_Rifle_Sling',bands[0],bf,leather);keyed(band,bands,clock);cuff=mesh(row['prefix']+'_Shaft_Cuffs',cuffs[0],cf,leather);keyed(cuff,cuffs,clock)
    for ob in (band,cuff):
        for p in ob.data.polygons:p.use_smooth=True
    with bpy.data.libraries.load(str(library),link=False) as(a,b):b.objects=['R144_Canonical_Lance']
    pole=b.objects[0];scene.collection.objects.link(pole);pole.name=row['prefix']+'_Carried_Lance';pole.hide_render=False;pole.visible_camera=True;rigid_lance.attach(pole,guide,canonical)
    assert all(preserve.mesh_digest(bpy.data.objects[n])==v and host(bpy.data.objects[n])==hosts[n] for n,v in originals.items());assert all(material(bpy.data.materials[n])==v for n,v in mats.items());assert all(preserve.actions().get(n)==v for n,v in actions.items())
    for f,expected in poses.items():read.frame(int(f));assert digest_pose(visible)==expected
    read.frame(691);scene.frame_start=691;scene.frame_end=810;scene.render.fps=30;bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
    record={'id':row['id'],'candidate':dest.relative_to(R).as_posix(),'candidate_sha256':read.sha(dest),'source':row['original'],'source_sha256':row['original_sha256'],'reference_aim':row['reference_aim'],'original_mesh_fingerprints':originals,'original_host_fingerprints':hosts,'original_material_fingerprints':mats,'original_action_fingerprints':actions,'protected_samples':poses,'visible_original':visible,'motion':motion,'actor_preservation':True,'source_review':'PROPOSED','active_source':False,'installed':False}
    (O/('raw_'+str(index)+'.json')).write_text(json.dumps(record,indent=2)+'\n');portable={k:v for k,v in record.items() if k!='original_material_fingerprints'};portable['original_material_names']=list(mats);portable['raw_receipt_sha256']=read.sha(O/('raw_'+str(index)+'.json'));(O/('source_'+str(index)+'.json')).write_text(json.dumps(portable,indent=2)+'\n')
    np.savez_compressed(O/'_work'/('captured_gear_'+str(index)+'.npz'),guide=np.array(guides),band=np.array(bands),cuffs=np.array(cuffs))
    # Reopen and audit the actual interpolated native GeometryNodes mesh.
    bpy.ops.wm.open_mainfile(filepath=str(dest));assert all(preserve.mesh_digest(bpy.data.objects[n])==v and host(bpy.data.objects[n])==hosts[n] for n,v in originals.items());assert all(material(bpy.data.materials[n])==v for n,v in mats.items())
    for f,expected in poses.items():read.frame(int(f));assert digest_pose(visible)==expected
    read.frame(691);tack_ref=geo.world(bpy.data.objects['BR_R89_Display_BR_Tack'])[0];base_p=geo.world(bpy.data.objects[row['prefix']+'_Carried_Lance'])[0];base_center=base_p.mean(0);base_zero=base_p-base_center;contacts=[];hard_hits=[];axes=[];anchor=0.;rigidity=0.
    for j in range(477):
        f=691+j/4;read.frame(f);gp,_=geo.world(bpy.data.objects[row['prefix']+'_Right_Side_Guide']);axis=gp[1]-gp[0];axis/=np.linalg.norm(axis);axes.append(axis);tp,_=geo.world(bpy.data.objects['BR_R89_Display_BR_Tack']);tr,to,_=body_frame.fit(tack_ref,tp);at=gp[0]+axis*((1.24-gp[0,2])/axis[2]);anchor=max(anchor,float(np.linalg.norm(at-(tr@side_ref+to))));p,t=geo.world(bpy.data.objects[row['prefix']+'_Carried_Lance']);center=p.mean(0);u,_,vt=np.linalg.svd(base_zero.T@(p-center));rot=u@vt
        if np.linalg.det(rot)<0:u[:,-1]*=-1;rot=u@vt
        rigidity=max(rigidity,float(np.linalg.norm(base_zero@rot+center-p,axis=1).max()));ptree=BVHTree.FromPolygons(p,t,all_triangles=True);lo=p.min(0);hi=p.max(0);hits=[]
        for n in visible:
            vp,vt=geo.world(bpy.data.objects[n])
            if np.any(vp.max(0)<lo) or np.any(vp.min(0)>hi):continue
            overlap=ptree.overlap(BVHTree.FromPolygons(vp,vt,all_triangles=True))
            if overlap:
                h={'mesh':n,'triangle_pairs':len(overlap)};hits.append(h)
                if n in hard:hard_hits.append({'frame':f,**h})
        if hits:contacts.append({'frame':f,'hits':hits})
        if j%120==0:print('## R160 SAVED AUDIT',index,j,'hard',len(hard_hits),flush=True)
    aa=np.array(axes);step=float(np.degrees(np.arccos(np.clip((aa[1:]*aa[:-1]).sum(1),-1,1))).max());audit={'id':row['id'],'candidate_sha256':record['candidate_sha256'],'sample_count':477,'actor_preservation':True,'original_meshes':len(originals),'original_materials':len(mats),'original_actions':len(actions),'evaluated_protected_poses':9,'hard_guard_meshes':sorted(hard),'hard_lance_hits':hard_hits,'all_visible_shaft_contacts':contacts,'max_saddle_bearing_error_m':anchor,'rigid_registration_max_vertex_residual_m':rigidity,'largest_quarter_axis_step_deg':step,'numeric_carry_pass':not hard_hits and anchor<.0005 and rigidity<.00001 and step<1.5,'scope':'Complete saved standing shot; original actors and materials retained. All visible original surfaces checked against shaft; full sling/cuff/cape contact cleanup, variants, gait/export/runtime/live QA not certified. Geometric drape, not free physics.','author_review':'pending','installed':False}
    (O/('audit_'+str(index)+'.json')).write_text(json.dumps(audit,indent=2)+'\n');results.append({'id':row['id'],'candidate':record['candidate'],'candidate_sha256':record['candidate_sha256'],'audit':'audit_'+str(index)+'.json','numeric_carry_pass':audit['numeric_carry_pass'],'hard_hit_count':len(hard_hits)})
    (O/'remaining_results.json').write_text(json.dumps(results,indent=2)+'\n');print('## R160 RESULT',index,audit['numeric_carry_pass'],'hard',len(hard_hits),'step',step,flush=True)
    # Preserve failed source and finish diagnostic coverage of the other directions.
print('## R160 FIVE COMPLETE',json.dumps(results),flush=True)
