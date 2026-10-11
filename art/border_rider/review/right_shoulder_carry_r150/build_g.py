"""New R150 scene from the R147 actor, never from R148/R149 candidates."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/equipment_idle_r136'),str(R/'art/border_rider/review/rested_carry_r149')]
import inspect_fitting as read,geometry_reader as geo,propagate as preserve,rigid_lance,body_frame,build_sling as shapes
from fit_motion import sample
from refine_g import axis as refined_axis
import rigid_mount

def mesh(name,points,faces,mat):
    me=bpy.data.meshes.new(name);me.from_pydata(points,[],faces);me.materials.append(mat);ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob);return ob

def keyed(ob,states,clock):
    ob.matrix_world=Matrix.Identity(4);ob.data.vertices.foreach_set('co',np.asarray(states[0],np.float32).ravel())
    for i,points in enumerate(states):
        k=ob.shape_key_add(name='R150_Right_Carry_'+str(i));k.data.foreach_set('co',np.asarray(points,np.float32).ravel());k.interpolation='KEY_LINEAR'
        if i==0:ob.data.shape_keys.use_relative=False
        assert abs(k.frame-i*10)<.006
    d=ob.data.shape_keys.driver_add('eval_time');d.driver.type='SCRIPTED';v=d.driver.variables.new();v.name='torso_clock';v.type='SINGLE_PROP';v.targets[0].id_type='KEY';v.targets[0].id=clock;v.targets[0].data_path='eval_time';d.driver.expression='torso_clock*2';ob.data.update()

def at(path,f):
    q=(f-691)/5;i=min(23,int(q));t=q-i;a=np.array(path[i]['local_axis']);b=np.array(path[i+1]['local_axis']);v=(1-t)*a+t*b;v/=np.linalg.norm(v)
    return v,(1-t)*path[i]['below']+t*path[i+1]['below']

def main():
    (O/'_work').mkdir(exist_ok=True);dest_manifest=O/'fitting_manifest_g.json';assert not dest_manifest.exists();data=json.loads((O/'refined_f.json').read_bytes());assert data['records'];prior=json.loads((R/'art/border_rider/review/stowed_lance_r144/fitting_manifest.json').read_bytes());library=R/prior['canonical_library'];assert read.sha(library)==prior['canonical_library_sha256'];local=np.load(P/'_work/canonical_lance.npz')['points'];ref=np.load(P/'_work/body_reference.npz')['points'];records=[]
    for row in data['records']:
        if row['id']=='standing_aim_0':
            old=json.loads((O/'fitting_manifest_f.json').read_bytes());records.append(next(r for r in old['sources'] if r['id']==row['id']));continue
        src=R/row['source'];assert 'bow_invisible_r147' in row['source'];assert read.sha(src)==row['source_sha256'];dest=O/'_work'/('Border_Rider_'+row['id']+'_Right_Shoulder_R150G.blend');assert not dest.exists();bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene;read.frame(691)
        assert not any(o.name.startswith(('R148','R149')) for o in sc.objects),'Left trials are forbidden inputs'
        for a in bpy.data.actions:a.use_fake_user=True
        originals={o.name:preserve.mesh_digest(o) for o in sc.objects if o.type=='MESH'};actions=preserve.actions();clock=bpy.data.objects['BR_R89_Chest_Clasp'].data.shape_keys;mat=read.obj('BR_Spear_Strap').data.materials[0];guides=[];rings=[];tabs=[];motion=[]
        for j in range(241):
            f=691+j/2;read.frame(f);surface,n=sample(row['contact']);mount=surface+n*row['contact']['offset_m'];current,_=geo.world(bpy.data.objects['BR_R89_Chest_Clasp']);rot,off,res=body_frame.fit(ref,current);phase=691+clock.eval_time/10;axis,below=refined_axis(row,phase,json.loads((O/'quarter_refine_g.json').read_bytes())['chosen']['delta']);axis=rot@axis;bottom=mount-axis*below;guides.append(np.array([mount,mount+axis]));p,rf=shapes.ring(mount,axis);rings.append(p);end=mount-n*.019;start=surface+n*.003;p,tf=shapes.strip([start,(start+end)/2+n*.003,end],width=.025,thickness=.004);tabs.append(p);motion.append({'frame':f,'below_support_m':below,'mount':mount.tolist(),'axis':axis.tolist(),'surface':surface.tolist()})
        with bpy.data.libraries.load(str(library),link=False) as(a,b):b.objects=['R144_Canonical_Lance']
        pole=b.objects[0];sc.collection.objects.link(pole);pole.name='R150_Right_Shoulder_Lance';pole.hide_render=False;pole.visible_camera=True;guide=mesh('R150_Rigid_Carry_Guide',guides[0],[],mat);keyed(guide,guides,clock);guide.hide_render=True;guide.visible_camera=False;rigid_mount.attach(pole,guide,local,1.85);band=mesh('R150_Right_Carry_Collar',rings[0],rf,mat);keyed(band,rings,clock);tab=mesh('R150_Right_Seated_Loop',tabs[0],tf,mat);keyed(tab,tabs,clock)
        for n,d in originals.items():assert preserve.mesh_digest(bpy.data.objects[n])==d,n
        now=preserve.actions();assert all(now.get(n)==d for n,d in actions.items());sc.frame_start=691;sc.frame_end=811;sc.render.fps=30;sc.render.fps_base=1;read.frame(691);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
        record={**row,'candidate':dest.relative_to(R).as_posix(),'candidate_sha256':read.sha(dest),'new_parts':[pole.name,band.name,tab.name],'guide':guide.name,'guide_origin':'support','quarter_refine_g':'quarter_refine_g.json','motion':motion,'original_mesh_fingerprints':originals,'original_action_fingerprints':actions,'lance_length_m':2.76,'frame_range':[691,811],'fps':30,'author_review':'pending','installed':False};records.append(record);print('## R150 BUILT',row['id'],flush=True)
    dest_manifest.write_text(json.dumps({'schema':'r150-right-shoulder-source/1','sources':records,'installed':False,'author_review':'pending'},indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
