"""Condition hidden rigid convex hulls before native cloth simulation.

Build in exact integer grid units, then scale back. This removes numerical
micro-slivers from the all-pose envelope, not detail from the visible model.
Retain the existing rigid target matrices by an audited affine fit.
"""
import bpy,numpy as np,subprocess
from pathlib import Path

def clean_hulls(artifact_dir):
    receipts=[]
    for name,spacing in [('R8H9 solid torso support',.0005),
                         ('R10 active collision Lord_Helmet_Plane',.00025)]:
        ob=bpy.data.objects[name];old=ob.data;old.use_fake_user=True
        assert not any(m.type in ['ARMATURE','MASK'] for m in ob.modifiers)
        group_names=[g.name for g in ob.vertex_groups]
        group_weights=[[(g.group,g.weight) for g in p.groups] for p in old.vertices]
        keys=old.shape_keys
        basis=np.array([p.co[:] for p in keys.key_blocks[0].data]) if keys else np.array([v.co[:] for v in old.vertices])
        grid=np.unique(np.rint(basis/spacing).astype(np.int64),axis=0)
        stem=name.replace(' ','_').replace('.','_')
        source=Path(artifact_dir)/(stem+'_grid.npz');dest=Path(artifact_dir)/(stem+'_qhull.npz')
        np.savez_compressed(source,integer_grid=grid)
        subprocess.run(['C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe',
                        str(Path(__file__).with_name('qhull_condition.py')),
                        'D:/CodexArtBackups/lord-varangian/cloth_repair_r9/math_dependencies',str(source),str(dest)],check=True)
        qh=np.load(dest);v=qh['vertices']*spacing
        mesh=bpy.data.meshes.new('R9 Qhull conditioned '+name)
        mesh.from_pydata(v.tolist(),[],qh['triangles'].tolist());mesh.update();mesh.calc_loop_triangles()
        t=np.array([list(p.vertices) for p in mesh.loop_triangles]);a,b,c=v[t[:,0]],v[t[:,1]],v[t[:,2]]
        cross=np.cross(b-a,c-a);area=np.linalg.norm(cross,axis=1)/2
        assert (area>spacing*spacing*.1).all(),(name,float(area.min()))
        signs=np.einsum('ij,ij->i',cross,(a+b+c)/3-v.mean(0))
        assert (signs>0).all(),(name,'Actual native face winding must be outward',int((signs<=0).sum()))
        normal=cross/np.linalg.norm(cross,axis=1)[:,None]
        excess=float(((basis[:,None,:]-a[None,:,:])*normal[None,:,:]).sum(2).max())
        print('## Conditioned hull',name,len(v),len(t),'source-envelope excess',excess,'minimum area',float(area.min()),flush=True)
        assert excess<=.001,(name,'Original envelope lost over1mm',excess)
        for mat in old.materials:mesh.materials.append(mat)
        ob.data=mesh;maximum_fit=0.
        # Static helmet collision copies retain unused donor group definitions.
        # No skinning modifier uses them; preserve the definitions and nearest
        # source weights rather than treating their presence as deformation.
        if group_names and not ob.vertex_groups:
            for group_name in group_names:ob.vertex_groups.new(name=group_name)
        assert [g.name for g in ob.vertex_groups]==group_names
        if group_names:
            nearest=[np.linalg.norm(basis-point,axis=1).argmin() for point in v]
            for i,j in enumerate(nearest):
                for gi,w in group_weights[j]:ob.vertex_groups[gi].add([i],w,'REPLACE')
        if keys:
            augmented=np.c_[basis,np.ones(len(basis))]
            for src in keys.key_blocks:
                coords=np.array([p.co[:] for p in src.data])
                transform=np.linalg.lstsq(augmented,coords,rcond=None)[0]
                error=float(np.linalg.norm(augmented@transform-coords,axis=1).max())
                maximum_fit=max(maximum_fit,error);assert error<1e-6,(name,src.name,error)
                rotation=transform[:3]
                assert np.max(np.abs(rotation@rotation.T-np.eye(3)))<1e-4
                assert np.linalg.det(rotation)>.9999
                dst=ob.shape_key_add(name=src.name);dst.data.foreach_set('co',(np.c_[v,np.ones(len(v))]@transform).ravel())
                dst.value=src.value;dst.interpolation=src.interpolation;dst.slider_min=src.slider_min;dst.slider_max=src.slider_max;dst.mute=src.mute
            for src,dst in zip(keys.key_blocks,mesh.shape_keys.key_blocks):dst.relative_key=mesh.shape_keys.key_blocks[src.relative_key.name]
            if keys.animation_data and keys.animation_data.action:
                mesh.shape_keys.animation_data_create();mesh.shape_keys.animation_data.action=keys.animation_data.action
                mesh.shape_keys.animation_data.action_slot=keys.animation_data.action_slot
        receipts.append(dict(object=name,grid_spacing_m=spacing,old_vertices=len(old.vertices),old_triangles=len(old.loop_triangles),new_vertices=len(v),new_triangles=len(t),minimum_triangle_area_m2=float(area.min()),maximum_original_envelope_plane_excess_m=excess,maximum_rigid_target_fit_error_m=maximum_fit,visible_geometry_changed=False))
    return receipts
