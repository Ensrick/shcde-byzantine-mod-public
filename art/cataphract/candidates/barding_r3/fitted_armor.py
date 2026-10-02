"""Full horse coverage: fitted croup/flanks, tail split, neck and face mask.

Geometry is sampled from the human-authored horse, rather than extruding the
old short skirt's suspension line. This is an isolated fitted/skinned candidate;
cloth dynamics are deferred until its coverage and shape are reviewed.
"""
import sys,math,json
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

R=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(R/'art/cataphract/candidates/barding_r2'))
from barding import obj_mesh,solid,material

GAP=.032
NECK_GAP=.020
HEAD_GAP=.016
BODY_COLS=129
BODY_UPPER=15
BODY_LOWER=17
TAIL_ANGLE=math.radians(5)
HEM=.57


def components(mesh):
    adj=[set() for _ in mesh.vertices]
    for edge in mesh.edges:
        a,b=edge.vertices;adj[a].add(b);adj[b].add(a)
    seen=set();parts=[]
    for v in range(len(adj)):
        if v in seen:continue
        stack=[v];seen.add(v);ids=[]
        while stack:
            k=stack.pop();ids.append(k)
            for q in adj[k]:
                if q not in seen:seen.add(q);stack.append(q)
        parts.append(ids)
    return parts


class Armor:
    def __init__(self,p):
        self.p=p;self.st=p.st;self.sc=p.st.sc;self.hc=p.cc.hc
        src=self.sc.horse_mesh;self.src=src
        self.coords=np.array([list(v.co) for v in src.data.vertices])
        self.names={g.index:g.name for g in src.vertex_groups}
        self.kd=KDTree(len(self.coords))
        for k,v in enumerate(self.coords):self.kd.insert(Vector(v),k)
        self.kd.balance()
        self.parts=[];self.tail_ids=set();self.neck_ids=set();self.lower_ids=set();self.torso_ids=set()
        for ids in components(src.data):
            q=self.coords[ids];lo=q.min(0);hi=q.max(0)
            is_tail=bool(max(abs(lo[0]),abs(hi[0]))<.11 and lo[1]>.29 and lo[2]<.72 and hi[2]>1.15)
            if is_tail:self.tail_ids.update(ids)
            if len(ids)==413 and lo[1]<-1.0 and hi[2]>1.7:self.neck_ids.update(ids)
            if len(ids)>100 and not is_tail and hi[2]<1.45:self.lower_ids.update(ids)
            if len(ids) in (987,365):self.torso_ids.update(ids)
            self.parts.append({'vertices':len(ids),'min':lo.tolist(),'max':hi.tolist(),'tail':is_tail})
        out=R/'art/cataphract/review/barding_r3/_work';out.mkdir(parents=True,exist_ok=True)
        (out/'source_components.json').write_text(json.dumps(self.parts,indent=2))
        assert self.tail_ids,'Failed to identify source tail component'
        assert self.neck_ids and self.lower_ids,'Missing neck or body/leg anatomy'
        src.data.calc_loop_triangles();polygons=[tuple(f.vertices) for f in src.data.loop_triangles]
        self.tree_triangles={};self.hit_weights={};self.hit_is_torso={}
        def tree(faces):
            result=BVHTree.FromPolygons([v.co for v in src.data.vertices],faces,all_triangles=True)
            self.tree_triangles[id(result)]=faces
            return result
        self.tree=tree(polygons)
        # The neck source is open at the chest. Include torso faces to measure
        # this anatomical join, but not the muzzle or any limb/hoof/tail island.
        join_ids=self.neck_ids|self.torso_ids
        head_ids={i for ids in components(src.data) if len(ids)==1624 for i in ids}
        join_ids|=head_ids
        self.neck_tree=tree([f for f in polygons if set(f).issubset(join_ids)])
        self.body_tree=self.neck_tree
        self.misses=[];self.objects=[]
        self.body=self.make_body()
        self.neck=self.make_neck()
        self.head=self.make_head()
        self.enable(True)

    def fit(self,centre,direction,tree=None,required=True,gap=GAP,surface_normal=False):
        n=Vector(direction).normalized();tree=tree or self.tree
        hit=tree.ray_cast(Vector(centre)+n*2.0,-n)
        if hit[0] is None:
            if required:raise RuntimeError(f'Armor fit ray missed: {tuple(centre)}, {tuple(n)}')
            return None
        normal=hit[1]
        if normal.dot(n)<0:normal=-normal
        # Transfer the exact triangle's interpolated source weights. A nearest
        # vertex blend can cross a disconnected head/neck anatomical seam.
        ids=self.tree_triangles[id(tree)][hit[2]]
        self.hit_is_torso[tuple(hit[0])]=set(ids).issubset(self.torso_ids)
        a,b,c=(Vector(self.coords[i]) for i in ids);v0=b-a;v1=c-a;v2=hit[0]-a
        d00=v0.dot(v0);d01=v0.dot(v1);d11=v1.dot(v1);d20=v2.dot(v0);d21=v2.dot(v1)
        den=d00*d11-d01*d01;assert abs(den)>1e-16,ids
        u=(d11*d20-d01*d21)/den;v=(d00*d21-d01*d20)/den
        coeff=np.maximum([1-u-v,u,v],0);coeff/=coeff.sum();weights={}
        for idx,value in zip(ids,coeff):
            for g in self.src.data.vertices[idx].groups:
                name=self.names[g.group];weights[name]=weights.get(name,0.)+float(value)*g.weight
        self.hit_weights[tuple(hit[0])]=weights
        # A radial clearance keeps the ring monotonic at source face seams;
        # unrelated flipped/interior source normals cannot fold the new shell.
        return hit[0]+(normal if surface_normal else n)*gap,hit[0]

    def weights(self,point):
        if tuple(point) in self.hit_weights:return self.hit_weights[tuple(point)]
        near=self.kd.find_n(Vector(point),4)
        blend=np.array([1/max(v[2],.004)**2 for v in near]);blend/=blend.sum()
        ws={}
        for value,(_,idx,_) in zip(blend,near):
            for g in self.src.data.vertices[idx].groups:
                name=self.names[g.group];ws[name]=ws.get(name,0.)+value*g.weight
        total=sum(ws.values());assert total>0
        return {n:float(v/total) for n,v in ws.items() if v/total>.0001}

    def mesh(self,name,verts,faces,weights,uvs):
        ob=obj_mesh(name,[list(v) for v in verts],faces,self.sc.horse)
        for i,ws in enumerate(weights):
            for bone,w in ws.items():
                group=ob.vertex_groups.get(bone) or ob.vertex_groups.new(name=bone);group.add([i],w,'REPLACE')
        arm=ob.modifiers.new('Follow_verified_horse_skin','ARMATURE');arm.object=self.sc.horse
        source_arm=next(m for m in self.src.modifiers if m.type=='ARMATURE')
        arm.use_deform_preserve_volume=source_arm.use_deform_preserve_volume
        layer=ob.data.uv_layers.new(name='Fitted_armor_lamellae')
        for face in ob.data.polygons:
            for li in face.loop_indices:layer.data[li].uv=uvs[ob.data.loops[li].vertex_index]
        ob.data.materials.append(material(name+'_Steel_Lamellae'))
        solid(ob,.005)
        self.objects.append(ob)
        return ob

    def make_body(self):
        angles=np.linspace(TAIL_ANGLE,2*math.pi-TAIL_ANGLE,BODY_COLS)
        # Upper dome follows actual skin; lower fitted curtain hangs from it.
        # Each side ends beside the real tail, not midway along the flank.
        centre=Vector((0,-.02,1.10));verts=[];ws=[];uvs=[];anchors=[];in_torso=[]
        phis=np.linspace(1.55,0,BODY_UPPER+1)
        for r,phi in enumerate(phis):
            for c,angle in enumerate(angles):
                n=Vector((math.sin(angle)*math.cos(phi),math.cos(angle)*math.cos(phi),math.sin(phi)))
                point,skin=self.fit(centre,n,self.body_tree)
                verts.append(point);ws.append(self.weights(skin));uvs.append((c/(BODY_COLS-1),1-r/(BODY_UPPER+BODY_LOWER)))
                in_torso.append(self.hit_is_torso[tuple(skin)])
                if r==BODY_UPPER:anchors.append((point,skin,ws[-1]))
        # The loose lower edge encloses the projected haunch/leg volume. A
        # cross-section at a single height would cut into the bulging thigh.
        points=sorted({tuple(self.coords[i,:2]) for i in self.lower_ids if .45<self.coords[i,2]<1.13})
        def cross(o,a,b):return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
        low=[];high=[]
        for pt in points:
            while len(low)>=2 and cross(low[-2],low[-1],pt)<=0:low.pop()
            low.append(pt)
        for pt in reversed(points):
            while len(high)>=2 and cross(high[-2],high[-1],pt)<=0:high.pop()
            high.append(pt)
        hull=low[:-1]+high[:-1];self.hem_hull=hull
        def radius(angle):
            n=np.array((math.sin(angle),math.cos(angle)));origin=np.array((0.,-.02))
            values=[]
            for a,b in zip(hull,hull[1:]+hull[:1]):
                a=np.array(a);edge=np.array(b)-a
                det=n[0]*(-edge[1])-n[1]*(-edge[0])
                if abs(det)<1e-10:continue
                rr,u=np.linalg.solve(np.column_stack((n,-edge)),a-origin)
                if rr>0 and -.00001<=u<=1.00001:values.append(rr)
            assert values,angle
            return max(values)+GAP
        radii=[radius(a) for a in angles]
        for r in range(1,BODY_LOWER+1):
            t=r/BODY_LOWER;z=centre.z+(HEM-centre.z)*t
            for c,angle in enumerate(angles):
                n=Vector((math.sin(angle),math.cos(angle),0))
                start=anchors[c][0];start_radius=(start-Vector((0,-.02,start.z))).dot(n)
                blend=min(1.,(centre.z-z)/.13);blend=blend*blend*(3-2*blend)
                rr=start_radius+(max(start_radius,radii[c])-start_radius)*blend
                point=Vector((n.x*rr,-.02+n.y*rr,z))
                verts.append(point);ws.append(anchors[c][2]);uvs.append((c/(BODY_COLS-1),1-(BODY_UPPER+r)/(BODY_UPPER+BODY_LOWER)))
                in_torso.append(True)
        rows=BODY_UPPER+BODY_LOWER+1;faces=[];saddle=[];neck_join=[]
        for r in range(rows-1):
            for c in range(BODY_COLS-1):
                face=(r*BODY_COLS+c,(r+1)*BODY_COLS+c,(r+1)*BODY_COLS+c+1,r*BODY_COLS+c+1)
                centre_face=sum((verts[v] for v in face),Vector())/4
                # Intentional saddle opening and neck connection; never hide a
                # failing contact frame by masking arbitrary crossed faces.
                if abs(centre_face.x)<.16 and -.38<centre_face.y<.18 and centre_face.z>1.24:
                    saddle.extend(face);continue
                if (r<BODY_UPPER and not all(in_torso[i] for i in face)) or (centre_face.y<-.65 and centre_face.z>1.18):
                    neck_join.extend(face);continue
                faces.append(face)
        faces=[tuple(reversed(f)) for f in faces]
        ob=self.mesh('Cataphract_R3_Full_Croup_Flanks_Tail_Split',verts,faces,ws,uvs)
        for name,ids in [('Full_upper_barding',range((BODY_UPPER+1)*BODY_COLS)),
                         ('Tail_parting_edges',[r*BODY_COLS+c for r in range(rows) for c in (0,BODY_COLS-1)]),
                         ('Free_lower_hem',range((rows-2)*BODY_COLS,rows*BODY_COLS)),
                         ('Saddle_cut_boundary',set(saddle)),('Neck_overlap_boundary',set(neck_join))]:
            group=ob.vertex_groups.new(name=name);group.add(list(ids),1,'REPLACE')
        self.tail_points=np.array([list(verts[r*BODY_COLS+c]) for r in range(rows) for c in (0,BODY_COLS-1)])
        thick=ob.modifiers.get('Armor_thickness');ob.modifiers.remove(thick)
        dense=ob.modifiers.new('Dense_upper_fit','SUBSURF');dense.subdivision_type='SIMPLE';dense.levels=1;dense.render_levels=1
        wrap=ob.modifiers.new('Evaluated_upper_surface_fit','SHRINKWRAP')
        wrap.wrap_method='NEAREST_SURFACEPOINT';wrap.wrap_mode='ABOVE_SURFACE';wrap.offset=GAP
        wrap.target=bpy.data.objects['Kenchoo_Barding_Collider'];wrap.vertex_group='Full_upper_barding'
        solid(ob,.005)
        return ob

    def make_neck(self):
        bones=self.sc.horse.data.bones
        centres=np.array([list(bones[n].head_local) for n in ('Neck1','Neck2','Neck3','Head')])
        distances=np.r_[0,np.cumsum(np.linalg.norm(np.diff(centres,axis=0),axis=1))]
        rows,cols=27,49;verts=[];ws=[];uvs=[]
        for r,t in enumerate(np.linspace(.015,.98,rows)):
            d=t*distances[-1];centre=Vector([float(np.interp(d,distances,centres[:,k])) for k in range(3)])
            i=min(int(np.searchsorted(distances,d,side='right'))-1,len(centres)-2)
            axis=Vector(centres[i+1]-centres[i]).normalized();side=Vector((1,0,0));back=axis.cross(side).normalized()
            for c,a in enumerate(np.linspace(0,2*math.pi,cols)):
                n=side*math.sin(a)+back*math.cos(a)
                point,skin=self.fit(centre,n,self.neck_tree,gap=NECK_GAP,surface_normal=True)
                verts.append(point);ws.append(self.weights(skin));uvs.append((c/(cols-1),r/(rows-1)))
        faces=[];jaw_cut=[];head_inv=bones['Head'].matrix_local.inverted()
        for r in range(rows-1):
            for c in range(cols-1):
                f=(r*cols+c,(r+1)*cols+c,(r+1)*cols+c+1,r*cols+c+1)
                # Neck protection ends behind the jaw; the separate fitted
                # face mask covers the cheeks/nose. Never drape the collar
                # forward under the muzzle merely because a ray hits it.
                if any((head_inv@verts[i]).y>.070 and verts[i].z>1.30 for i in f):
                    jaw_cut.extend(f);continue
                faces.append(f)
        ob=self.mesh('Cataphract_R3_Full_Neck_Scale_Hood',verts,faces,ws,uvs)
        # A sparse ring spanning a source skin crease can have clear vertices
        # but intersecting faces. Densify and fit the evaluated backing, before
        # thickness, to the existing outward-normal horse surface proxy.
        thick=ob.modifiers.get('Armor_thickness');ob.modifiers.remove(thick)
        dense=ob.modifiers.new('Dense_neck_fit','SUBSURF');dense.subdivision_type='SIMPLE';dense.levels=1;dense.render_levels=1
        wrap=ob.modifiers.new('Evaluated_neck_surface_fit','SHRINKWRAP')
        wrap.wrap_method='NEAREST_SURFACEPOINT';wrap.wrap_mode='ABOVE_SURFACE';wrap.offset=NECK_GAP
        wrap.target=bpy.data.objects['Kenchoo_Barding_Collider']
        solid(ob,.005)
        vg=ob.vertex_groups.new(name='Jaw_and_face_mask_boundary');vg.add(list(set(jaw_cut)),1,'REPLACE')
        return ob

    def make_head(self):
        head=self.sc.horse.data.bones['Head'].matrix_local;axis=head.to_3x3()
        rows,cols=31,49;verts=[];ws=[];uvs=[];angles=np.linspace(-2.04,2.04,cols)
        for r,y in enumerate(np.linspace(.038,.315,rows)):
            centre=head@Vector((0,y,0))
            for c,a in enumerate(angles):
                n=axis@Vector((math.sin(a),0,math.cos(a)))
                point,skin=self.fit(centre,n,gap=HEAD_GAP)
                verts.append(point);ws.append({'Head':1.});uvs.append((c/(cols-1),r/(rows-1)))
        faces=[];eye_cut=[]
        for r in range(rows-1):
            y=.038+.277*(r+.5)/(rows-1)
            for c in range(cols-1):
                a=.5*(angles[c]+angles[c+1])
                face=(r*cols+c,r*cols+c+1,(r+1)*cols+c+1,(r+1)*cols+c)
                eye=((y-.1165)/.044)**2+((abs(a)-1.447)/.47)**2
                if eye<1.3:eye_cut.extend(face);continue
                faces.append(face)
        ob=self.mesh('Cataphract_R3_Fitted_Brow_Nose_Cheek_Armor',verts,faces,ws,uvs)
        vg=ob.vertex_groups.new(name='Eye_opening_edges');vg.add(list(set(eye_cut)),1,'REPLACE')
        return ob

    def enable(self,visible):
        self.st.barding.hide_render=visible;self.st.skirt.obj.hide_render=visible
        for o in self.objects:o.hide_render=not visible

    def report(self):
        return {'body':{'vertices':len(self.body.data.vertices),'quads':len(self.body.data.polygons)},
                'neck':{'vertices':len(self.neck.data.vertices),'quads':len(self.neck.data.polygons)},
                'head':{'vertices':len(self.head.data.vertices),'quads':len(self.head.data.polygons)},
                'skin_offset_m':{'body':GAP,'neck':NECK_GAP,'head':HEAD_GAP},'hem_m':HEM,'tail_angle_degrees':math.degrees(TAIL_ANGLE),
                'lower_drape_hull':self.hem_hull,'source_neck_component_vertices':len(self.neck_ids),
                'tail_parting_bounds':{'min':self.tail_points.min(0).tolist(),'max':self.tail_points.max(0).tolist()},
                'source_tail_component_vertices':len(self.tail_ids),'source_components':self.parts,
                'motion':'source horse skinning only; new full-coverage cloth dynamics not yet baked'}
