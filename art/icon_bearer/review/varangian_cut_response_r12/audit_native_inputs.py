"""Actual saved inputs/cache pins and protected body/materials versus R11."""
import bpy, hashlib, json, math, sys, struct
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'art/icon_bearer/review/varangian_cut_settle_r7'))
from clock import map_frame,source_phases
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
candidate=Path(bpy.data.filepath);out=candidate.parent
rep=json.loads((out/'receipt.json').read_text());body=json.loads((out/'body_receipt.json').read_text())
assert sha(candidate)==rep['candidate_sha256']
source=out.parent/'icon_bearer_varangian_cut_settle_r11/icon_bearer_varangian_cut_settle_r11_LOCAL.blend'
assert sha(source)=='54f4ddfd6061cd4c763017af6a93b5299cf755d5a4358d06602df0d7cec8f1c0'
old_body=json.loads((source.parent/'body_receipt.json').read_text())
phases=source_phases(body['retiming'])
owners=('IB_Mantle_Clasp','IB_Mantle_Fastening_-1','IB_Mantle_Fastening_1','IB_Spathion','IB_Icon_Standard')
def sample(clock):
    rows={};rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];sc=bpy.context.scene
    for source_frame in phases:
        f=map_frame(source_frame,clock);sc.frame_set(math.floor(f),subframe=f%1);bpy.context.view_layer.update()
        rows[source_frame]={**{n:np.array(pb.matrix_basis).copy() for n,pb in rig.pose.bones.items()},**{n:np.array(bpy.data.objects[n].matrix_world).copy() for n in owners}}
    return rows
def materials():
    rows={}
    for m in bpy.data.materials:
        nodes=[];links=[]
        if m.use_nodes:
            for n in m.node_tree.nodes:
                values=[]
                for s in n.inputs:
                    if hasattr(s,'default_value'):
                        value=s.default_value
                        if isinstance(value,(bool,int,float,str)):values.append((s.identifier,value))
                        elif hasattr(value,'__iter__'):values.append((s.identifier,list(value)))
                nodes.append((n.name,n.bl_idname,values,getattr(n,'operation',None),getattr(n,'blend_type',None),getattr(getattr(n,'image',None),'name',None)))
            links=sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in m.node_tree.links)
        rows[m.name]={'diffuse':list(m.diffuse_color),'metallic':m.metallic,'roughness':m.roughness,'nodes':nodes,'links':links}
    return rows
def images():
    return {i.name:{'size':list(i.size),'source':i.source,'packed_sha256':hashlib.sha256(i.packed_file.data).hexdigest() if i.packed_file else None} for i in bpy.data.images}
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);reference=sample(old_body['retiming']);old_materials=materials();old_images=images()
bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False);actual=sample(body['retiming']);new_materials=materials();new_images=images()
err=max(float(np.abs(actual[f][n]-v).max()) for f,r in reference.items() for n,v in r.items())
assert err<1e-5,('Accepted body/grip/fastenings changed',err)
assert old_materials==new_materials,'Saved production materials changed'
assert old_images==new_images,'Packed texture inputs changed'
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
sc.frame_set(1);bpy.context.view_layer.update();chest0=rig.matrix_world @ rig.pose.bones['spine_03'].matrix
cache=out/('blendcache_'+out.name+'_LOCAL')
rows=[];cache_count=0;verbatim_keys=0;banner_keys=0
for record in rep['native_cloths']:
    solver=bpy.data.objects[record.get('solver',record['object'])];cm=next(m for m in solver.modifiers if m.type=='CLOTH')
    solver.hide_viewport=False;solver.hide_set(False);cm.show_viewport=False
    expected_count=len(solver.data.vertices)
    for name,h in record['cache_manifest_sha256'].items():
        raw=(cache/name).read_bytes();assert hashlib.sha256(raw).hexdigest()==h
        assert raw[:8]==b'BPHYSICS' and struct.unpack('<3i',raw[8:20])[1]==expected_count
        if record['kind']=='cape' or record.get('source_native_fps'):
            display=bpy.data.objects[record['object']]
            frame=int(name.rsplit('_',2)[1])
            key=display.data.shape_keys.key_blocks[frame]
            actual_key=np.empty(expected_count*3,dtype='<f4');key.data.foreach_get('co',actual_key)
            native=np.frombuffer(raw[20:],dtype='<f4').reshape(expected_count,-1)[:,:3]
            assert np.array_equal(actual_key.reshape(expected_count,3),native),('Non-verbatim cloth display',record['kind'],frame)
            if record['kind']=='cape':verbatim_keys+=1
            else:banner_keys+=1
        cache_count+=1
    if record['kind']!='cape':continue
    group=solver.vertex_groups[cm.settings.vertex_group_mass]
    pins=[v.index for v in solver.data.vertices if any(g.group==group.index and g.weight>.99999 for g in v.groups)]
    assert len(pins)==record['pins']==195
    basis=np.array([v.co[:] for v in solver.data.shape_keys.key_blocks[0].data])[pins]
    for phase in phases:
        f=map_frame(phase,body['retiming']);assert f==round(f)
        sc.frame_set(round(f));bpy.context.view_layer.update()
        D=np.array((rig.matrix_world @ rig.pose.bones['spine_03'].matrix) @ chest0.inverted())
        desired=basis @ D[:3,:3].T+D[:3,3]
        raw=(cache/f'{record["cache"]}_{round(f):06}_00.bphys').read_bytes()
        coords=np.frombuffer(raw[20:],dtype='<f4').reshape(expected_count,-1)[:,:3][pins]
        rows.append({'source_frame':phase,'native_frame':f,'sewn_pin_max_error_mm':float(np.linalg.norm(coords-desired,axis=1).max()*1000),'actual_air':cm.settings.air_damping,'actual_wind':cm.settings.effector_weights.wind})
    assert max(r['sewn_pin_max_error_mm'] for r in rows)<.1
    assert all(abs(r['actual_air']-rep.get('effective_delivery_air',3))<1e-6 for r in rows if r['source_frame']<=107)
    assert all(abs(r['actual_air']-10)<1e-6 and abs(r['actual_wind'])<1e-6 for r in rows if r['source_frame']>=115)
    assert rows[0]['actual_wind']==0 and max(r['actual_wind'] for r in rows)>.99
result={'candidate_sha256':sha(candidate),'baseline_sha256':sha(source),'body_grip_fastening_matrix_max_error':err,'preserved_pose_samples':len(phases),'material_tables_identical':True,'materials_compared':len(old_materials),'texture_input_tables_identical':True,'images_compared':len(old_images),'cache_files_hash_and_point_counts_verified':cache_count,'verbatim_cape_keys_verified':verbatim_keys,'verbatim_banner_keys_verified':banner_keys,'native_cape_fps':rep.get('native_cape_fps',30),'sewn_pins':195,'max_sewn_pin_error_mm':max(r['sewn_pin_max_error_mm'] for r in rows),'actual_effective_inputs':rows,'limits':'38 saved source-phase preservation and input/pin samples, every native cache header/hash and frozen cloth key. Saved material tables and packed textures compare exactly; external texture files are not historical-byte evidence. Not continuous collision or author approval. R12 banner native positions are frozen verbatim and aligned by equivalent original source phase; weighted pendant and print preservation is checked separately.'}
if 'scabbard_collision_correction' in rep:
    solver=bpy.data.objects[rep['native_cloths'][0]['solver']]
    cm=next(m for m in solver.modifiers if m.type=='CLOTH')
    fix=rep['scabbard_collision_correction'];col=bpy.data.objects[fix['collider']]
    assert abs(col.collision.thickness_outer-fix['outer_margin'])<1e-8
    assert cm.collision_settings.collision_quality==fix['collision_quality']
    result['actual_scabbard_collision']={'outer_margin':col.collision.thickness_outer,'collision_quality':cm.collision_settings.collision_quality}
    shell_rows=[]
    for name in (rep['native_cloths'][0]['object'],rep['native_cloths'][0]['solver']):
        o=bpy.data.objects[name];solid=next(m for m in o.modifiers if m.type=='SOLIDIFY')
        assert abs(solid.thickness-.002)<1e-8 and solid.offset==1
        if name==solver.name:assert list(o.modifiers).index(cm)<list(o.modifiers).index(solid)
        shell_rows.append({'object':name,'thickness':solid.thickness,'offset':solid.offset})
    result['actual_outward_draw_shell']=shell_rows
(HERE/'native_inputs_audit.json').write_text(json.dumps(result,indent=2)+'\n')
print('## native inputs',json.dumps({k:v for k,v in result.items() if k!='actual_effective_inputs'}),flush=True)
