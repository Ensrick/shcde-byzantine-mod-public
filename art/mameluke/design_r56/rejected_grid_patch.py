"""Add only a horse-following underlap across the saddle/rear coverage wedge.
Original evaluated assembly and native R51j cloth remain immutable.
"""
import bpy,numpy as np,json,hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;O=Path('D:/CodexArt/shcde-mameluke-design/design_r56')
zf=np.load(O/'original_assembly.npz');z={n:zf[n] for n in zf.files};zf.close()
meta=json.loads((O/'assembly.json').read_text());scene=bpy.context.scene
raw=bpy.data.objects[meta['rear_template']]
body_name='Kenchoo_Body_CC0_Gaits_PROOF';body=bpy.data.objects[meta[body_name]['frozen']]
body.data.calc_loop_triangles();tris=np.array([t.vertices for t in body.data.loop_triangles]);p=z[body_name][0]
tree=BVHTree.FromPolygons([Vector(v) for v in p],tris.tolist(),all_triangles=True)
# A regular high-back panel. Its four borders lie under existing barding/blanket.
# Project at rest onto actual horse triangles and retain those topology anchors
# through the native gait rather than reprojecting or simulating every frame.
NX,NY=33,29;angles=np.linspace(-.8,.8,NX);ys=np.linspace(-.145,.355,NY)
anchors=[];barys=[];ref=[]
for y in ys:
    for angle in angles:
        radial=Vector((float(np.sin(angle)),0,float(np.cos(angle))))
        center=Vector((.015,float(y),1.02))
        hit=tree.ray_cast(center+radial*.9,-radial)
        assert hit[0] is not None,('Missing back surface',angle,y)
        loc,n,fi,_=hit;fi=int(fi);triangle=p[tris[fi]]
        basis=np.column_stack((triangle[1]-triangle[0],triangle[2]-triangle[0]))
        ab=np.linalg.lstsq(basis,np.array(loc)-triangle[0],rcond=None)[0]
        anchors.append(fi);barys.append([1-ab.sum(),ab[0],ab[1]]);ref.append(np.array(loc))
anchors=np.array(anchors);barys=np.array(barys);ref=np.array(ref)
faces=[]
for j in range(NY-1):
    for i in range(NX-1):
        a=j*NX+i;faces.append((a,a+1,a+NX+1,a+NX))
def normals(q):
    t=q[tris];fn=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);vn=np.zeros_like(q)
    for k in range(3):np.add.at(vn,tris[:,k],fn)
    vn/=np.maximum(np.linalg.norm(vn,axis=1,keepdims=True),1e-12);return vn
positions=[]
torso=np.load('D:/CodexArt/shcde-mameluke-design/design_r51/investigate/mameluke_gallop.npz')['torso2']
local_ref=np.column_stack((ref,np.ones(len(ref))))@np.linalg.inv(torso[0]).T
for phase in range(33):
    q=z[body_name][phase];vn=normals(q)
    pp=(local_ref@torso[phase%32].T)[:,:3]
    # The native back skin has folds that can place a barycentric anchor on
    # an inner face during the gait. Fit this *new* top panel to the visible
    # upper envelope at those anchored X/Y coordinates. No original surface
    # is moved; fixed 24 mm clearance sits under the original 32 mm fitting.
    bt=BVHTree.FromPolygons([Vector(v) for v in q],tris.tolist(),all_triangles=True)
    fitted=[]
    for point in pp:
        hit=bt.ray_cast(Vector(point)+Vector((0,0,.8)),Vector((0,0,-1)))
        assert hit[0] is not None,('Missing animated upper surface',phase,point)
        fitted.append(np.array(hit[0])+np.array((0,0,.024)))
    positions.append(fitted)
positions=np.array(positions)
me=bpy.data.meshes.new('R56_Saddle_Rear_Coverage_Underlap');me.from_pydata(positions[0].tolist(),[],faces);me.update()
for mat in raw.data.materials:me.materials.append(mat)
# Continue each original UV field by least-squares local affine extrapolation
# from the upper-front armor samples; never replace its material or texture.
raw.data.calc_loop_triangles()
q0=np.load('D:/CodexArt/shcde-mameluke-design/design_r51/capture.npz')['cloth_Cataphract_R7_Hind_Quarter_Armor'][0]
UV_REPORT={}
for source_uv in raw.data.uv_layers:
    samples=[];uvs=[]
    for poly in raw.data.polygons:
        for vi,li in zip(poly.vertices,poly.loop_indices):
            q=q0[vi]
            if -.10<q[1]<.45 and q[2]>1.25:
                samples.append(q);uvs.append(source_uv.data[li].uv[:])
    samples=np.array(samples);uvs=np.array(uvs)
    assert len(samples)>100
    # Curvature across X is represented by the surface Z term.
    # The cylindrical U field wraps at the horse's back; unwrap its seam.
    uvs[:,0]=np.where(uvs[:,0]>.5,uvs[:,0]-1,uvs[:,0])
    angle=np.arctan2(samples[:,0]-.015,samples[:,2]-1.02)
    basis=np.column_stack((angle,samples[:,1],np.ones(len(samples))))
    coef=np.linalg.lstsq(basis,uvs,rcond=None)[0]
    ap=np.arctan2(positions[0,:,0]-.015,positions[0,:,2]-1.02)
    uv=np.column_stack((ap,positions[0,:,1],np.ones(len(positions[0]))))@coef
    layer=me.uv_layers.new(name=source_uv.name)
    for poly in me.polygons:
        for vi,li in zip(poly.vertices,poly.loop_indices):layer.data[li].uv=uv[vi]
    UV_REPORT[source_uv.name]={'samples':len(samples),'rms_source_fit':float(np.sqrt(np.mean((basis@coef-uvs)**2))),'coefficients':coef.tolist()}
ob=bpy.data.objects.new('Mameluke_R56_Saddle_Rear_Coverage_Underlap',me);scene.collection.objects.link(ob)
for poly in me.polygons:poly.use_smooth=True
so=ob.modifiers.new('Matching outward armor thickness','SOLIDIFY');so.thickness=.004;so.offset=1;so.use_even_offset=False
def pose(ph,after=True,body_only=False):
    i=int(np.floor(ph));u=ph-i
    for n,row in meta.items():
        if not isinstance(row,dict):continue
        if body_only and n!=body_name:continue
        fo=bpy.data.objects[row['frozen']];a=z[n];q=a[i]*(1-u)+a[min(i+1,32)]*u
        fo.data.vertices.foreach_set('co',q.ravel());fo.data.update()
    q=positions[i]*(1-u)+positions[min(i+1,32)]*u;me.vertices.foreach_set('co',q.ravel());me.update();ob.hide_render=not after
    bpy.context.view_layer.update()
cam=scene.camera or bpy.data.objects['Mameluke_R51_Barding']
def shot(path,target,d,scale,res=640):
    cam.location=Vector(target)-Vector(d).normalized()*8;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=scale
    scene.camera=cam;scene.render.resolution_x=scene.render.resolution_y=res;scene.render.resolution_percentage=100
    path.parent.mkdir(parents=True,exist_ok=True);scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
checks=[]
for ph in np.arange(0,32,.5):
    pose(float(ph),body_only=True);dg=bpy.context.evaluated_depsgraph_get();e=ob.evaluated_get(dg);surface=e.to_mesh();surface.calc_loop_triangles()
    qp=np.array([v.co[:] for v in surface.vertices]);pf=[tuple(t.vertices) for t in surface.loop_triangles];e.to_mesh_clear()
    hp=np.array([v.co[:] for v in body.data.vertices]);bt=BVHTree.FromPolygons([Vector(v) for v in hp],tris.tolist(),all_triangles=True)
    pt=BVHTree.FromPolygons([Vector(v) for v in qp],pf,all_triangles=True)
    crosses=len(bt.overlap(pt));inside=0;mind=1e9
    for v in qp:
        loc,n,fi,dist=bt.find_nearest(Vector(v));mind=min(mind,dist)
        if (Vector(v)-loc).dot(n)<-1e-5:inside+=1
    bad=[]
    for vi,v in enumerate(qp):
        loc,n,fi,dist=bt.find_nearest(Vector(v))
        if (Vector(v)-loc).dot(n)<-1e-5:bad.append({'vertex':vi,'position':v.tolist(),'nearest':list(loc),'normal':list(n),'depth_mm':dist*1000})
    contained=[]
    for v in bad:
        votes=0
        for direction in ((1,0,0),(0,1,0),(0,0,1)):
            origin=Vector(v['position']);d=Vector(direction);count=0
            for _ in range(64):
                hit=bt.ray_cast(origin,d)
                if hit[0] is None:break
                count+=1;origin=hit[0]+d*1e-5
            votes+=count%2
        if votes>=2:contained.append(v)
    checks.append({'phase':float(ph),'horse_crossing_pairs':crosses,'inside_nearest_normal':inside,'inside_parity_confirmed':len(contained),'minimum_clearance_mm':mind*1000,'inside_points':contained})
    if ph%8==0:print('## R56 clearance phase',ph,flush=True)
audit={'original_geometry_modified':False,'new_vertices':len(me.vertices),'new_faces':len(me.polygons),'horse_anchor_triangles':len(set(anchors.tolist())),'offset_m':.024,'uv':UV_REPORT,'checks':checks,'author_review':'pending','scope':'New saddle/rear underlap only. All original assembly mesh samples retained exactly; no physics/rig/material edit.'}
(H/'coverage_audit.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
np.savez_compressed(O/'saddle_coverage.npz',positions=positions,horse_triangle_ids=anchors,barycentric=barys)
print('## R56 new underlap',len(me.vertices),'verts; maximum crossings',max(c['horse_crossing_pairs'] for c in checks),'inside',max(c['inside_nearest_normal'] for c in checks),'UV fit',UV_REPORT,flush=True)
assert all(c['horse_crossing_pairs']==0 and c['inside_parity_confirmed']==0 for c in checks),'Patch/horse contacts: do not publish'
VIEWS={'left':((.12,.04,1.36),(-1,.25,-.4),1.05),'right':((-.12,.04,1.36),(1,.25,-.4),1.05),'top':((0,.02,1.36),(-.4,.1,-1),1.2),'full':((0,0,1.55),(-1,0,-.12),4.25)}
for ph in (0,8,16,25):
    for after in (False,True):
        pose(ph,after)
        for v in ('left','top'):
            shot(O/'stills'/f'{"after" if after else "before"}_{v}_p{ph:02d}.png',*VIEWS[v])
pose(0)
shot(O/'stills'/'after_right_p00.png',*VIEWS['right'])
for ph in range(0,32,2):
    pose(ph)
    for v in ('left','full'):shot(O/'frames'/v/f'{ph:02d}.png',*VIEWS[v],res=512)
    print('## R56 full stride review phase',ph,flush=True)
pose(0)
bpy.ops.wm.save_as_mainfile(filepath=str(O/'Mameluke_R56_Saddle_Coverage_Review.blend'))
print('## R56 coverage preview complete',flush=True)
