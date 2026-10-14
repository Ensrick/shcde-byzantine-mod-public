"""Read-only exact raw130 shell observer; no live Cloth cache, save or solve."""
import ast, hashlib, json, sys, time
from pathlib import Path
import numpy as np
import bpy
from mathutils.bvhtree import BVHTree

OWN=Path(__file__).resolve().parent
V2=OWN.parent/'cape_inspection_r40_v2'
sys.path.insert(0,str(V2))
from case_common import c,PIPE
import native_common as n
sys.path[:0]=[str(c.REPO/'art/lord/varangian_base/cape_arms_r38/pattern_audit'),str(c.REPO/'art/lord/varangian_base/walk_cloak_r35/audit_review')]
import generic,replay_v2 as shell_map
from material_readback import verify as material_readback
c.require(Path(n.__file__).resolve()==(PIPE/'native_common.py').resolve(),'Wrong native helper')
c.require(Path(generic.__file__).resolve()==(c.REPO/'art/lord/varangian_base/cape_arms_r38/pattern_audit/generic.py').resolve(),'Wrong contact predicate')
c.require(Path(shell_map.__file__).resolve()==(c.REPO/'art/lord/varangian_base/walk_cloak_r35/audit_review/replay_v2.py').resolve(),'Wrong shell mapper')

def scalar(v):
    if v is None or isinstance(v,(str,bool,int,float)):return v
    if isinstance(v,bpy.types.ID):return {'id':v.name,'type':v.bl_rna.identifier}
    try:return [scalar(x) for x in v]
    except TypeError:return str(v)

def rna(value):
    return {p.identifier:scalar(getattr(value,p.identifier)) for p in value.bl_rna.properties
            if p.identifier!='rna_type' and p.type not in ('COLLECTION',) and not p.is_readonly}

def seal(visible,rigs):
    """Cheap actual constraints/material graph state; source file seals all bytes."""
    mats={s.material.name:s.material for name in visible for s in bpy.data.objects[name].material_slots if s.material}
    return {'constraints':{name:{'object':[rna(x) for x in bpy.data.objects[name].constraints],
            'bones':{b.name:[rna(x) for x in b.constraints] for b in bpy.data.objects[name].pose.bones if b.constraints}} for name in rigs},
            'materials':{name:{'diffuse':list(m.diffuse_color),'roughness':m.roughness,'metallic':m.metallic,
                'nodes':{x.name:{'type':x.bl_idname,'values':{str(i):scalar(s.default_value) for i,s in enumerate(x.inputs) if hasattr(s,'default_value')},
                    'image':x.image.name if x.type=='TEX_IMAGE' and x.image else None} for x in m.node_tree.nodes} if m.node_tree else {},
                'links':sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in m.node_tree.links) if m.node_tree else []} for name,m in mats.items()},
            'slots':{name:[s.material.name if s.material else None for s in bpy.data.objects[name].material_slots] for name in visible}}

def endpoints(a,b):
    """Inclusive Moller edge/triangle intersections, same tolerances as predicate."""
    points=[]
    for t,u in ((a,b),(b,a)):
        e1,e2=u[1]-u[0],u[2]-u[0]
        for j,k in ((0,1),(1,2),(2,0)):
            d=t[k]-t[j];pv=np.cross(d,e2);det=float(e1@pv)
            if abs(det)<=1e-12:continue
            tv=t[j]-u[0];bu=float(tv@pv)/det;qv=np.cross(tv,e1);bv=float(d@qv)/det;v=float(e2@qv)/det
            if bu>=-1e-7 and bv>=-1e-7 and bu+bv<=1+1e-7 and -1e-7<=v<=1+1e-7:
                p=t[j]+v*d
                if not any(np.linalg.norm(p-q)<1e-8 for q in points):points.append(p)
    return np.asarray(points).reshape(-1,3)

def main():
    start=time.monotonic();fpath=Path(sys.argv[-1]);entry_sha=c.sha(fpath);f=c.read(fpath);out=Path(f['out'])
    c.verify_files(f['files_sha256']);c.require(c.sha(bpy.data.filepath)==f['candidate_sha256'],'Wrong actual candidate')
    rejected=c.read(Path(f['audit'])/'RESULTS.json')
    c.require(rejected['status'].startswith('REJECT:') and rejected['total_nonadjacent_self_crossings']==2501,'Wrong failed audit baseline')
    out.mkdir(parents=True,exist_ok=False)
    result={'status':'RUNNING','source_sha256':f['candidate_sha256'],'native_saves':0,'native_solves':0,'native_renders':0}
    c.write(out/'NATIVE_ENTRY.json',dict(result,freeze_sha256=c.sha(fpath)))
    try:
        material_readback();authority=c.read(f['authority']);visible,rigs=authority['visible'],authority['rigs']
        with np.load(f['raw'],allow_pickle=False) as archive:raw={k:archive[k].copy() for k in archive.files}
        with np.load(f['prepared'],allow_pickle=False) as archive:data={k:archive[k].copy() for k in archive.files}
        clock=np.asarray([0]*120+list(range(10)))
        phaseproof=c.read(f['raw_authority']);setup=c.read(f['raw_setup'])
        c.require(raw['positions'].shape==(130,1413,3) and np.isfinite(raw['positions']).all() and np.array_equal(raw['frames'],np.arange(130)) and np.array_equal(raw['binding_phase'],clock),'Wrong actual130raw')
        c.require(phaseproof['frames']==list(range(130)) and phaseproof['binding_phase']==clock.tolist() and phaseproof['all_actual_steps_checked'] and phaseproof['source_sha256']==authority['source_sha256'],'Wrong actual130source proof')
        c.require(len(phaseproof['hashes'])==130 and all(h==authority['hashes'][p] for h,p in zip(phaseproof['hashes'],clock)),'Actual130bodyhash mismatch')
        c.require(np.array_equal(raw['triangles'],data['triangles']) and np.array_equal(raw['pins'],data['pins']),'Raw pattern changed')
        old_profile=c.read(f['solve_freeze'])['profile'];delta={k:[old_profile[k],setup['profile'][k]] for k in old_profile if old_profile[k]!=setup['profile'][k]}
        c.require(delta=={'bending_stiffness':[.006,.012]} and abs(setup['actual_settings']['bending_stiffness']-.012)<1e-8,'One actual bending delta missing')
        mesh=bpy.data.meshes.new('R40 disposable exact raw observer mesh');mesh.from_pydata(raw['positions'][120].astype(np.float32).tolist(),[],data['faces'].tolist());mesh.update()
        mesh.materials.append(bpy.data.materials[c.MATERIAL])
        for polygon in mesh.polygons:polygon.use_smooth=True
        cape=bpy.data.objects.new('R40 disposable exact raw observer',mesh);bpy.context.scene.collection.objects.link(cape)
        fixed=cape.modifiers.new('Exact fixed native triangles','TRIANGULATE');fixed.quad_method='FIXED';fixed.ngon_method='CLIP';fixed.keep_custom_normals=False
        solid=cape.modifiers.new('Exact two millimetre wool','SOLIDIFY');solid.thickness=.002;solid.offset=0
        scene=bpy.context.scene
        c.require(len(visible)==41 and len(rigs)==4 and [m.type for m in cape.modifiers]==['TRIANGULATE','SOLIDIFY'],'Unexpected source actor/shell')
        scene.frame_set(0);bpy.context.view_layer.update();before=seal(visible+[cape.name],rigs)
        c.require(n.actor_hash(visible,rigs)==authority['hashes'][0],'Source entry actor differs')
        module=ast.parse((PIPE/'audit_saved.py').read_text(encoding='utf-8'))
        function=next(x for x in module.body if isinstance(x,ast.FunctionDef) and x.name=='actual_self')
        namespace={'BVHTree':BVHTree,'np':np,'generic':generic,'c':c}
        exec(compile(ast.Module(body=[function],type_ignores=[]),str(PIPE/'audit_saved.py'),'exec'),namespace)
        with np.load(f['prepared'],allow_pickle=False) as archive:data={k:archive[k].copy() for k in archive.files}
        rows=[]
        for frame in f['frames']:
            mesh.vertices.foreach_set('co',raw['positions'][120+frame].astype(np.float32).ravel());mesh.update()
            scene.frame_set(frame);bpy.context.view_layer.update()
            c.require(n.actor_hash(visible,rigs)==authority['hashes'][frame],'Actual actor phase differs')
            fixed,solid=cape.modifiers;flags=(solid.show_viewport,solid.show_render)
            try:
                solid.show_viewport=solid.show_render=False;bpy.context.view_layer.update();mid,mt=n.gk.world_mesh(cape)
            finally:
                solid.show_viewport,solid.show_render=flags;bpy.context.view_layer.update()
            world,tris=n.gk.world_mesh(cape)
            c.require(world.shape==(2826,3) and tris.shape==(5648,3),'Actual full2mm shell missing')
            source_map,face_map,map_error=shell_map.solidify_source_map(world,tris,mid,data['faces'])
            measured=namespace['actual_self'](world,tris,source_map);old=c.read(Path(f['audit'])/('FRAME_'+str(frame)+'.json'))
            raw_error=float(np.max(np.linalg.norm(mid-raw['positions'][120+frame],axis=1)))
            float32_error=float(np.max(np.linalg.norm(mid-raw['positions'][120+frame].astype(np.float32).astype(mid.dtype),axis=1)))
            c.require(float32_error==0.,'Actual float32 raw coordinates differ')
            c.require(np.array_equal(mid.astype(np.float32),raw['positions'][120+frame].astype(np.float32)) and raw_error<1e-6,'Actual static raw replay differs')
            body_counts={}
            for name in visible:
                vertices,triangles=n.gk.world_mesh(bpy.data.objects[name])
                if len(vertices)==len(triangles)==0:
                    c.require(name in ('Male_Peasant_Feet','Varangian_Armour_Torso'),'Unexpected empty source target');continue
                pairs,_=n.contact.bounded_crossings(world[tris],vertices[triangles]);body_counts[name]=len(pairs)
            dg=bpy.context.evaluated_depsgraph_get();obj=cape.evaluated_get(dg);evaluated_mesh=obj.to_mesh()
            try:
                evaluated_mesh.calc_loop_triangles();loop_tris=np.asarray([tuple(t.vertices) for t in evaluated_mesh.loop_triangles],np.int32)
                c.require(np.array_equal(loop_tris,tris),'Triangle/polygon identity not exact')
                polygon_ids=np.asarray([t.polygon_index for t in evaluated_mesh.loop_triangles],np.int32)
                material_ids=np.asarray([evaluated_mesh.polygons[i].material_index for i in polygon_ids],np.int32)
            finally:obj.to_mesh_clear()
            contacts=[]
            for a,b in measured['crossing_pairs']:
                pa,pb=world[tris[a]],world[tris[b]];hit=endpoints(pa,pb)
                center=hit.mean(axis=0) if len(hit) else np.concatenate([pa,pb]).mean(axis=0)
                pin_dist=np.linalg.norm(mid[data['pins']]-center,axis=1);which=int(pin_dist.argmin())
                contacts.append({'shell_pair':[a,b],'source_vertices':[source_map[a].tolist(),source_map[b].tolist()],
                    'source_faces':[int(face_map[a]),int(face_map[b])],'polygon_ids':[int(polygon_ids[a]),int(polygon_ids[b])],
                    'material_ids':[int(material_ids[a]),int(material_ids[b])],'triangle_world_m':[pa.tolist(),pb.tolist()],
                    'intersection_endpoints_world_m':hit.tolist(),'closest_pin_id':int(data['pins'][which]),'closest_pin_distance_m':float(pin_dist[which]),
                    'coordinate_bounds_m':[np.minimum(pa.min(0),pb.min(0)).tolist(),np.maximum(pa.max(0),pb.max(0)).tolist()]})
            npz=out/('frame_'+str(frame)+'.npz')
            np.savez_compressed(npz,world=world,triangles=tris,raw_mid=mid,raw_triangles=mt,source_map=source_map,source_faces=face_map,
                polygon_ids=polygon_ids,material_ids=material_ids,pins=data['pins'],self_pairs=np.asarray(measured['crossing_pairs'],np.int32))
            rows.append({'frame':frame,'native_frame':120+frame,'raw_replay_error_m':raw_error,'float32_raw_replay_error_m':float32_error,'baseline_self_count':old['self']['count'],'body_surface_counts':body_counts,'total_body_crossings':sum(body_counts.values()),'self':measured,'contacts':contacts,'arrays_sha256':c.sha(npz),'map_error_m':map_error,
                'shell_bounds_m':[world.min(0).tolist(),world.max(0).tolist()],
                'modifiers':[rna(m) for m in cape.modifiers],
                'mesh_normal_settings':{p.identifier:scalar(getattr(cape.data,p.identifier)) for p in cape.data.bl_rna.properties if 'normal' in p.identifier and p.type!='COLLECTION'},
                'smooth_polygon_count':sum(p.use_smooth for p in cape.data.polygons)})
            c.require(time.monotonic()-start<120,'Read-only geometry120s cap exceeded')
        scene.frame_set(0);bpy.context.view_layer.update();material_readback()
        c.require(n.actor_hash(visible,rigs)==authority['hashes'][0] and before==seal(visible+[cape.name],rigs),'Read-only actor/constraints/material seal changed')
        c.verify_files(f['files_sha256']);c.require(c.sha(fpath)==entry_sha,'Freeze drift')
        c.require(time.monotonic()-start<120,'Final read-only geometry120s cap exceeded')
        result.update(status='PASS:actual partial-raw observer only; no correction/promotion',rows=rows,actor_frames=f['frames'],
            actual41surface_4rig_hashes_exact=True,constraints_material_graph_seal_unchanged=True,source_hash_unchanged=True,
            scope='Original actual raw130 physics observed through disposable exact raw120/129 meshes+TRIANGULATE/SOLIDIFY; all39physicalsource surfaces+self atbody0/9. No live Cloth re-evaluation/save/solve/render/full-action approval.',
            elapsed_seconds=time.monotonic()-start)
    except Exception as error:result.update(status='REFUSED',failure=repr(error));raise
    finally:c.write(out/'RESULTS.json',result)
    print('R40 actual failed-shell localization complete',flush=True)
if __name__=='__main__':main()
