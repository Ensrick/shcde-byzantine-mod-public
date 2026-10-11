"""Native right-side regression and original host/material preservation."""
import sys,json,hashlib
from pathlib import Path
import bpy,numpy as np
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(P),str(R/'art/border_rider/review/stowed_lance_r144')]
import inspect_fitting as read,geometry_reader as geo,body_frame

def clean(value):
    if isinstance(value,(str,int,float,bool)) or value is None:return value
    try:return [clean(v) for v in value]
    except TypeError:return repr(value)

def material(m):
    nodes=[];links=[]
    if m.use_nodes:
        for n in m.node_tree.nodes:
            row={'name':n.name,'type':n.bl_idname,'inputs':{s.identifier:clean(s.default_value) for s in n.inputs if hasattr(s,'default_value')}}
            if hasattr(n,'image') and n.image:
                im=n.image;row['image']={'name':im.name,'filepath':im.filepath,'packed':bool(im.packed_file),'colorspace':im.colorspace_settings.name}
                if im.packed_file:row['image']['sha256']=hashlib.sha256(im.packed_file.data).hexdigest()
                else:
                    path=Path(bpy.path.abspath(im.filepath))
                    if path.is_file():row['image']['sha256']=read.sha(path)
            nodes.append(row)
        links=sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in m.node_tree.links)
    return {'use_nodes':m.use_nodes,'diffuse_color':clean(m.diffuse_color),'metallic':m.metallic,'roughness':m.roughness,'nodes':nodes,'links':links}

def host(o):
    # Object transforms/parents/constraints/modifiers are separate from raw
    # mesh-data fingerprints and must remain unchanged too.
    mods=[]
    for m in o.modifiers:
        props={}
        for p in m.bl_rna.properties:
            if p.identifier=='rna_type' or p.is_readonly:continue
            v=getattr(m,p.identifier)
            props[p.identifier]=v.name if isinstance(v,bpy.types.ID) else clean(v)
        mods.append(props)
    drivers=[]
    for a in (o.animation_data,o.data.shape_keys.animation_data if o.type=='MESH' and o.data.shape_keys else None):
        if a:
            drivers += [{'path':d.data_path,'index':d.array_index,'expression':d.driver.expression,'variables':[[v.name,v.type,[[t.id.name if t.id else None,t.data_path,t.bone_target,t.transform_type,t.transform_space] for t in v.targets]] for v in d.driver.variables]} for d in a.drivers]
    return {'matrix_basis':clean(o.matrix_basis),'matrix_parent_inverse':clean(o.matrix_parent_inverse),'parent':o.parent.name if o.parent else None,'parent_type':o.parent_type,'parent_bone':o.parent_bone,'modifiers':mods,'drivers':drivers}

def rest_mount(row):
    read.frame(691);guide=bpy.data.objects[row['guide']];q,_=geo.world(guide);axis=q[1]-q[0];axis/=np.linalg.norm(axis);mount=q[0] if row.get('guide_origin')=='support' else q[0]+axis*row['motion'][0]['below_support_m'];clasp,_=geo.world(bpy.data.objects['BR_R89_Chest_Clasp']);ref=np.load(P/'_work/body_reference.npz')['points'];rot,off,res=body_frame.fit(ref,clasp)
    return {'reference_mount':(rot.T@(mount-off)).tolist(),'world_tilt_deg':float(np.degrees(np.arccos(np.clip(axis[2],-1,1))))}

def main():
    out=O/'preservation_contract_g.json';assert not out.exists();old=json.loads((R/'art/border_rider/review/rested_carry_r149/trial_i/fitting_manifest.json').read_bytes())['sources'][0];path=R/old['candidate'];assert read.sha(path)==old['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(path));baseline=rest_mount(old);baseline['pass_right_shoulder']=baseline['reference_mount'][0]<-.12;assert not baseline['pass_right_shoulder'],'Withdrawn LEFT trial must fail current RIGHT requirement'
    records=[];bank=json.loads((O/'fitting_manifest_g.json').read_bytes())
    for row in bank['sources']:
        if row['id']=='standing_aim_0':
            old=json.loads((O/'preservation_contract_f.json').read_bytes());passed=next(r for r in old['records'] if r['id']==row['id']);assert passed['pass'] and passed['candidate_sha256']==row['candidate_sha256'] and read.sha(R/row['candidate'])==row['candidate_sha256'];records.append({**passed,'reused_exact_preservation':'preservation_contract_f.json'});continue
        src=R/row['source'];assert read.sha(src)==row['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));read.frame(691);hosts={n:host(bpy.data.objects[n]) for n in row['original_mesh_fingerprints']};mats={m.name:material(m) for m in bpy.data.materials};native={}
        for f in (691,706,721,736,751,766,781,796,811):
            read.frame(f);native[str(f)]={n:hashlib.sha256(geo.world(bpy.data.objects[n])[0].astype('<f4').tobytes()).hexdigest() for n in hosts if not bpy.data.objects[n].hide_render and bpy.data.objects[n].visible_camera}
        path=R/row['candidate'];assert read.sha(path)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(path));read.frame(691)
        assert all(host(bpy.data.objects[n])==v for n,v in hosts.items()),'Host transform/modifier/driver changed'
        assert all(material(bpy.data.materials[n])==v for n,v in mats.items()),'Original material or texture bytes changed'
        for f,poses in native.items():
            read.frame(float(f))
            assert all(hashlib.sha256(geo.world(bpy.data.objects[n])[0].astype('<f4').tobytes()).hexdigest()==v for n,v in poses.items()),'Original evaluated actor moved'
        fit=rest_mount(row);assert fit['reference_mount'][0]<-.12 and fit['world_tilt_deg']<=25
        records.append({'id':row['id'],'source_sha256':row['source_sha256'],'candidate_sha256':row['candidate_sha256'],'right_shoulder':fit,'protected_hosts':len(hosts),'protected_materials':len(mats),'original_evaluated_poses':9,'pass':True});print('## R150 PRESERVATION',row['id'],'RIGHT shoulder',fit,'materials',len(mats),flush=True)
    out.write_text(json.dumps({'schema':'r150-native-preservation-contract/1','withdrawn_r149_actual_left_baseline':baseline,'records':records,'installed':False,'author_review':'pending'},indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
