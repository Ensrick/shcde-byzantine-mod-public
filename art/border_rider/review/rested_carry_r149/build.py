"""Separate source scenes, protected actors, close supported rigid lance."""
import sys,json,math,os
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix
O=Path(__file__).resolve().parent;R=O.parents[3];W=O/'_work';P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/equipment_idle_r136'),str(R/'art/border_rider/review/left_shoulder_carry_r148')]
import fit_motion,inspect_fitting as read,geometry_reader as geo,propagate as preserve,rigid_lance,build_sling as shapes
def mesh(name,points,faces,mat):
    me=bpy.data.meshes.new(name);me.from_pydata(points,[],faces);me.materials.append(mat);ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob);return ob
def keyed(ob,states,clock):
    ob.matrix_world=Matrix.Identity(4);ob.data.vertices.foreach_set('co',np.asarray(states[0],np.float32).ravel())
    for i,pts in enumerate(states[:-1]):
        k=ob.shape_key_add(name='R149_Carry_'+str(i));k.data.foreach_set('co',np.asarray(pts,np.float32).ravel());k.interpolation='KEY_LINEAR'
        if i==0:ob.data.shape_keys.use_relative=False
        assert abs(k.frame-clock.key_blocks[i].frame)<.001
    d=ob.data.shape_keys.driver_add('eval_time');d.driver.type='SCRIPTED';v=d.driver.variables.new();v.name='source_clock';v.type='SINGLE_PROP';v.targets[0].id_type='KEY';v.targets[0].id=clock;v.targets[0].data_path='eval_time';d.driver.expression='source_clock';ob.data.update()
def angle_at(path,f,component='angle'):
    values=[p.get(component,0) for p in path[:-1]];x=(f-691)/5;i=int(math.floor(x))%24;t=x-math.floor(x);a0=values[(i-1)%24];a1=values[i];a2=values[(i+1)%24];a3=values[(i+2)%24];m1=(a2-a0)/2;m2=(a3-a1)/2
    value=(2*t**3-3*t*t+1)*a1+(t**3-2*t*t+t)*m1+(-2*t**3+3*t*t)*a2+(t**3-t*t)*m2
    return max(min(a1,a2),min(max(a1,a2),value))
def main():
    fitting=json.loads((O/('motion_fitting_'+os.environ.get('R149_FIT_LABEL','a')+'.json')).read_bytes());prior=json.loads((R/'art/border_rider/review/stowed_lance_r144/fitting_manifest.json').read_bytes());library=R/prior['canonical_library'];assert read.sha(library)==prior['canonical_library_sha256'];local=np.load(P/'_work/canonical_lance.npz')['points'];records=json.loads((O/'fitting_manifest.json').read_bytes())['sources'] if (O/'fitting_manifest.json').exists() else []
    for row in fitting['records']:
        if not row['coarse_pass']:continue
        src=R/row['source'];assert read.sha(src)==row['source_sha256'];dest=W/('Border_Rider_'+row['id']+'_Close_Rested_R149.blend');assert not dest.exists();assert not any(r['id']==row['id'] for r in records);bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene;read.frame(691)
        for a in bpy.data.actions:a.use_fake_user=True
        originals={o.name:preserve.mesh_digest(o) for o in sc.objects if o.type=='MESH'};actions=preserve.actions();clock=bpy.data.objects['BR_R89_Chest_Clasp'].data.shape_keys;item=row['contact'];states=[];rings=[];straps=[];motion=[];mat=read.obj('BR_Spear_Strap').data.materials[0]
        for f in range(691,812):
            read.frame(f);surface,n=fit_motion.sample(item);mount=surface+n*item['offset_m'];a=angle_at(row['path'],f);lean=angle_at(row['path'],f,'normal_lean_deg');d=math.radians(lean);axis=fit_motion.tangent(n,a)*math.cos(d)+n*math.sin(d);bottom=mount-axis*1.6;states.append(np.array([bottom,bottom+axis]));p,rf=shapes.ring(mount,axis);rings.append(p);end=mount-n*.019;start=surface+n*.003;middle=(start+end)/2+n*.006;p,sf=shapes.strip([start,middle,end],width=.024,thickness=.004);straps.append(p);motion.append({'frame':f,'surface':surface.tolist(),'mount':mount.tolist(),'axis':axis.tolist(),'angle':a,'normal_lean_deg':lean,'bottom':bottom.tolist()})
        with bpy.data.libraries.load(str(library),link=False) as(a,b):b.objects=['R144_Canonical_Lance']
        pole=b.objects[0];sc.collection.objects.link(pole);pole.name='R149_Rested_Lance';pole.hide_render=False;pole.visible_camera=True;guide=mesh('R149_Rigid_Carry_Guide',states[0],[],mat);keyed(guide,states,clock);guide.hide_render=True;guide.visible_camera=False;rigid_lance.attach(pole,guide,local);band=mesh('R149_Short_Leather_Collar',rings[0],rf,mat);keyed(band,rings,clock);tab=mesh('R149_Seated_Leather_Loop',straps[0],sf,mat);keyed(tab,straps,clock)
        for name,digest in originals.items():assert preserve.mesh_digest(bpy.data.objects[name])==digest,name
        now=preserve.actions();assert all(now.get(name)==digest for name,digest in actions.items())
        sc.frame_start=691;sc.frame_end=811;sc.render.fps=30;sc.render.fps_base=1;read.frame(691);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
        record={'id':row['id'],'source':row['source'],'source_sha256':row['source_sha256'],'candidate':dest.relative_to(R).as_posix(),'candidate_sha256':read.sha(dest),'new_parts':[pole.name,band.name,tab.name],'guide':guide.name,'contact':item,'motion':motion,'lance_length_m':2.76,'below_support_m':1.60,'surface_to_shaft_center_m':item['offset_m'],'original_mesh_fingerprints':originals,'original_action_fingerprints':actions,'frame_range':[691,811],'fps':30,'author_review':'pending','installed':False};records.append(record);(O/(row['id']+'_receipt.json')).write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8',newline='\n');print('## R149 BUILT',row['id'],'surface offset',item['offset_m'],flush=True)
    (O/'fitting_manifest.json').write_text(json.dumps({'schema':'r149-close-rested-source/1','sources':records,'installed':False,'author_review':'pending'},indent=2)+'\n',encoding='utf-8',newline='\n');assert records,'No complete coarse action to save'
if __name__=='__main__':main()
