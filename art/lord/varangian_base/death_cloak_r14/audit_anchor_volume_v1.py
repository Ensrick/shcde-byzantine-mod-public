"""Read-only solid-angle witness check; distance alone does not rule out inside."""
import bpy,bmesh,json,sys,numpy as np
from pathlib import Path
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in cloth.modifiers if m.type=='CLOTH');group=cloth.vertex_groups[cl.settings.vertex_group_mass]
pins=sorted({v.index for v in cloth.data.vertices for g in v.groups if g.group==group.index and g.weight>0})
for ob in bpy.context.scene.objects:
    for m in ob.modifiers:
        if m.type=='CLOTH':m.show_viewport=False
rows=[]
for frame in [120,140,192.5]:
    bpy.context.scene.frame_set(int(frame),subframe=frame-int(frame));bpy.context.view_layer.update();q,_=gk.world_mesh(cloth)
    for name in ['Male_Peasant_Body','Chest clasp disk','Lord_Helmet_Cylinder.001']:
        ob=bpy.data.objects[name];v,t=gk.world_mesh(ob)
        mesh=bpy.data.meshes.new('R14 readonly volume mesh');mesh.from_pydata(v.tolist(),[],t.tolist());bm=bmesh.new();bm.from_mesh(mesh)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-6)
        closed=all(len(e.link_faces)==2 for e in bm.edges);bm.free();bpy.data.meshes.remove(mesh)
        inside=[]
        for index in pins:
            a,b,c=(v[t]-q[index]).transpose(1,0,2);la,lb,lc=[np.linalg.norm(x,axis=1) for x in (a,b,c)]
            det=np.einsum('ij,ij->i',a,np.cross(b,c));den=la*lb*lc+np.einsum('ij,ij->i',a,b)*lc+np.einsum('ij,ij->i',b,c)*la+np.einsum('ij,ij->i',c,a)*lb
            winding=float((2*np.arctan2(det,den)).sum()/(4*np.pi))
            if abs(winding)>.5:inside.append(dict(index=index,winding=winding))
        rows.append(dict(frame=frame,body=name,welded_closed=closed,inside_winding_witnesses=inside))
        print('## Fixed anchor volume witnesses',frame,name,'closed',closed,'inside',inside,flush=True)
(folder/'anchor_volume_audit.json').write_text(json.dumps(dict(pins=len(pins),observations=rows,
    scope='Actual saved goal solid-angle witnesses at3 source phases and1micrometre welded-edge closure. Closed surfaces support inside interpretation; open body winding is diagnostic. Not full649 containment or cloth acceptance.'),indent=2))
