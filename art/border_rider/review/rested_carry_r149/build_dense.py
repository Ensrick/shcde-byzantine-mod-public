"""Save new immutable trial(s); half-frame attachments retain source clocks."""
import sys,json,math,os
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix
O=Path(__file__).resolve().parent;R=O.parents[3];W=O/'_work';P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/equipment_idle_r136')]
import fit_motion as fm,inspect_fitting as read,geometry_reader as geo,propagate as preserve,rigid_lance,build_sling as shapes,build,body_frame

def at(path,f,step,key):
    x=(f-691)/step;i=int(math.floor(x));t=x-i
    if i>=len(path)-1:return path[0].get(key,0)
    # Linear interpolation is intentional: no unverified spline overshoot.
    return (1-t)*path[i].get(key,0)+t*path[i+1].get(key,0)

def keyed(ob,states,clock):
    ob.matrix_world=Matrix.Identity(4);ob.data.vertices.foreach_set('co',np.asarray(states[0],np.float32).ravel())
    for i,points in enumerate(states):
        k=ob.shape_key_add(name='R149_Dense_Carry_'+str(i));k.data.foreach_set('co',np.asarray(points,np.float32).ravel());k.interpolation='KEY_LINEAR'
        if i==0:ob.data.shape_keys.use_relative=False
        # Native 4.4 spacing accumulates 0.005615 clock units across 241
        # keys (probe_key_clock.py); this is <0.0003 animation frame. The
        # reopened actual-geometry audit still keeps its 1.5mm seating bound.
        assert abs(k.frame-i*10)<.006,'Unexpected absolute-key spacing'
    # Blender assigns immutable 10-unit spacing. Twice the original clock
    # selects these twice-as-dense half-frame keys at the same native speed.
    d=ob.data.shape_keys.driver_add('eval_time');d.driver.type='SCRIPTED';v=d.driver.variables.new();v.name='source_clock';v.type='SINGLE_PROP';v.targets[0].id_type='KEY';v.targets[0].id=clock;v.targets[0].data_path='eval_time';d.driver.expression='source_clock*2';ob.data.update()

def main():
    label=os.environ.get('R149_BUILD_LABEL','f');dataset=O/({'e':'pivot_fitting_e.json','f':'dense_forward_fitting_f.json','g':'direct_rest_g.json','h':'direct_rest_h.json','i':'direct_rest_i.json'}[label]);folder=O/('trial_'+label);folder.mkdir(exist_ok=True);assert not (folder/'fitting_manifest.json').exists()
    prior=json.loads((R/'art/border_rider/review/stowed_lance_r144/fitting_manifest.json').read_bytes());library=R/prior['canonical_library'];assert read.sha(library)==prior['canonical_library_sha256'];local=np.load(P/'_work/canonical_lance.npz')['points'];records=[]
    data=json.loads(dataset.read_bytes());rows=[data] if label in ('g','h','i') else data['records'];torso_reference=np.load(P/'_work/body_reference.npz')['points']
    for row in rows:
        assert row['coarse_pass'],'Failed path cannot become an advertised source'
        src=R/row['source'];assert read.sha(src)==row['source_sha256'];dest=W/('Border_Rider_'+row['id']+'_Close_Rested_R149'+label.upper()+'.blend');assert not dest.exists();bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene;read.frame(691)
        for a in bpy.data.actions:a.use_fake_user=True
        originals={o.name:preserve.mesh_digest(o) for o in sc.objects if o.type=='MESH'};actions=preserve.actions();clock=bpy.data.objects['BR_R89_Chest_Clasp'].data.shape_keys;contact=row['contact'];step=row.get('sample_step_frames',5);guides=[];rings=[];straps=[];motion=[];mat=read.obj('BR_Spear_Strap').data.materials[0]
        for j in range(241):
            f=691+j/2;read.frame(f);surface,n=fm.sample(contact);mount=surface+n*contact['offset_m']
            if label in ('g','h','i'):
                current,_=geo.world(bpy.data.objects['BR_R89_Chest_Clasp']);rot,off,res=body_frame.fit(torso_reference,current);local_axis=np.array(row['selected']['local_axis']);below=row['selected']['below']
                if label=='i':
                    a,b,c,d=row['recovery_window'];strength=min(max((f-a)/(b-a),0),max((d-f)/(d-c),0),1);strength=strength*strength*(3-2*strength);tilt=row['selected']['tilt']+(row['recovery']['tilt']-row['selected']['tilt'])*strength;az=row['selected']['azimuth']+(row['recovery']['azimuth']-row['selected']['azimuth'])*strength;t=math.radians(tilt);z=math.radians(az);local_axis=np.array([math.sin(t)*math.cos(z),math.sin(t)*math.sin(z),math.cos(t)])
                axis=rot@local_axis
            else:
                angle=at(row['path'],f,step,'angle');lean=at(row['path'],f,step,'normal_lean_deg');below=at(row['path'],f,step,'below');axis=fm.tangent(n,angle)*math.cos(math.radians(lean))+n*math.sin(math.radians(lean))
            bottom=mount-axis*below;guides.append(np.array([bottom,bottom+axis]));p,rf=shapes.ring(mount,axis);rings.append(p);end=mount-n*.019;start=surface+n*.003;p,sf=shapes.strip([start,(start+end)/2+n*.006,end],width=.024,thickness=.004);straps.append(p);motion.append({'frame':f,'below_support_m':below,'mount':mount.tolist(),'axis':axis.tolist(),'surface':surface.tolist()})
        with bpy.data.libraries.load(str(library),link=False) as(a,b):b.objects=['R144_Canonical_Lance']
        pole=b.objects[0];sc.collection.objects.link(pole);pole.name='R149_Rested_Lance';pole.hide_render=False;pole.visible_camera=True;guide=build.mesh('R149_Rigid_Carry_Guide',guides[0],[],mat);keyed(guide,guides,clock);guide.hide_render=True;guide.visible_camera=False;rigid_lance.attach(pole,guide,local);band=build.mesh('R149_Short_Leather_Collar',rings[0],rf,mat);keyed(band,rings,clock);tab=build.mesh('R149_Seated_Leather_Loop',straps[0],sf,mat);keyed(tab,straps,clock)
        for name,digest in originals.items():assert preserve.mesh_digest(bpy.data.objects[name])==digest,name
        now=preserve.actions();assert all(now.get(name)==digest for name,digest in actions.items())
        sc.frame_start=691;sc.frame_end=811;sc.render.fps=30;sc.render.fps_base=1;read.frame(691);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
        record={'id':row['id'],'source':row['source'],'source_sha256':row['source_sha256'],'candidate':dest.relative_to(R).as_posix(),'candidate_sha256':read.sha(dest),'new_parts':[pole.name,band.name,tab.name],'guide':guide.name,'contact':contact,'motion':motion,'lance_length_m':2.76,'original_mesh_fingerprints':originals,'original_action_fingerprints':actions,'frame_range':[691,811],'fps':30,'author_review':'pending','installed':False};records.append(record);print('## R149 DENSE BUILT',label,row['id'],flush=True)
    assert records;(folder/'fitting_manifest.json').write_text(json.dumps({'schema':'r149-dense-supported-source/1','sources':records,'installed':False,'author_review':'pending'},indent=2)+'\n',encoding='utf-8',newline='\n')
if __name__=='__main__':main()
