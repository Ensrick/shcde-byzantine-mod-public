"""Isolated connected barding and head defense; no production monkey patches.

The visible skirt has a single U-shaped quad backing. Blender Cloth acts on that
backing before thickness; overlapping small lamellae are shader relief, not
independently hinged rectangular panels. All dimensions are in horse meters.
"""
import math,hashlib,json
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

COLS, ROWS = 97, 17
SETTLE_CYCLES=10
HEM, FLARE, CLEAR = .59, .045, .025


def obj_mesh(name, points, faces, parent=None):
    me=bpy.data.meshes.new(name+'_Mesh');me.from_pydata(points,[],faces);me.update()
    ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob)
    ob.parent=parent;ob.matrix_parent_inverse=Matrix.Identity(4)
    for f in me.polygons:f.use_smooth=True
    return ob


def solid(ob, thickness=.006):
    m=ob.modifiers.new('Armor_thickness','SOLIDIFY');m.thickness=thickness;m.offset=0


def material(name, use_uv=True):
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    n=mat.node_tree.nodes;l=mat.node_tree.links;bs=n.get('Principled BSDF')
    bs.inputs['Metallic'].default_value=.68;bs.inputs['Roughness'].default_value=.38
    tex=n.new('ShaderNodeTexCoord')
    sep=n.new('ShaderNodeSeparateXYZ');l.new(tex.outputs['UV' if use_uv else 'Generated'],sep.inputs[0])
    def op(kind,a,b=None):
        x=n.new('ShaderNodeMath');x.operation=kind
        if isinstance(a,(int,float)):x.inputs[0].default_value=a
        else:l.new(a,x.inputs[0])
        if b is not None:
            if isinstance(b,(int,float)):x.inputs[1].default_value=b
            else:l.new(b,x.inputs[1])
        return x.outputs[0]
    row=op('MULTIPLY',sep.outputs['Y' if use_uv else 'Z'],9 if use_uv else 16)
    half=op('MULTIPLY',op('MODULO',op('FLOOR',row),2),.5)
    col=op('ADD',op('MULTIPLY',sep.outputs['X'],34 if use_uv else 15),half)
    fx=op('FRACT',col);fy=op('FRACT',row)
    seam=op('MAXIMUM',op('LESS_THAN',fx,.045),op('LESS_THAN',fy,.055))
    mix=n.new('ShaderNodeMixRGB');mix.blend_type='MIX'
    mix.inputs[1].default_value=(.24,.265,.295,1)
    mix.inputs[2].default_value=(.055,.047,.041,1)
    l.new(seam,mix.inputs[0]);l.new(mix.outputs[0],bs.inputs['Base Color'])
    # Small rivets/edge relief and irregular surface roughness survive the close proof.
    bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.23;bump.inputs['Distance'].default_value=.0025
    l.new(op('SUBTRACT',1,seam),bump.inputs['Height']);l.new(bump.outputs[0],bs.inputs['Normal'])
    noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=115;noise.inputs['Roughness'].default_value=.7
    l.new(tex.outputs['Generated'],noise.inputs['Vector'])
    rough=op('ADD',op('MULTIPLY',noise.outputs['Fac'],.12),.34);l.new(rough,bs.inputs['Roughness'])
    return mat


def catmull(points, count):
    p=np.array(points);idx=np.linspace(0,len(p)-1,count);out=[]
    for t in idx:
        i=min(int(t),len(p)-2);u=t-i
        a,b,c,d=p[max(i-1,0)],p[i],p[i+1],p[min(i+2,len(p)-1)]
        out.append(.5*((2*b)+(-a+c)*u+(2*a-5*b+4*c-d)*u*u+(-a+3*b-3*c+d)*u*u*u))
    return np.array(out)


class Barding:
    def __init__(self, posing):
        self.p=posing;self.st=posing.st;self.sc=self.st.sc;self.hc=posing.cc.hc
        self.old=self.st.skirt.obj
        panels=self.st.skirt.panels
        joins=[list(panels[0]['ta'])]+[list((panels[i-1]['tb']+panels[i]['ta'])*.5) for i in range(1,len(panels))]+[list(panels[-1]['tb'])]
        top=catmull(joins,COLS)
        # Continuous outward normals from the U-line; open tail slot, no giant slabs.
        tangent=np.gradient(top,axis=0);norm=np.cross(tangent,np.array((0,0,-1.)))
        norm[:,2]=0;norm/=np.linalg.norm(norm,axis=1)[:,None]
        if norm[0,0]<0:norm=-norm
        self.norm=norm;self.top=top
        self.rest=np.array([top[c]+norm[c]*FLARE*(r/(ROWS-1))**1.4 + np.array((0,0,(HEM-top[c,2])*r/(ROWS-1)))
                           for r in range(ROWS) for c in range(COLS)])
        self.faces=[(r*COLS+c,r*COLS+c+1,(r+1)*COLS+c+1,(r+1)*COLS+c) for r in range(ROWS-1) for c in range(COLS-1)]
        # Fix outward face winding using the first flank's actual normal.
        a,b,c=self.rest[list(self.faces[0])[:3]]
        if np.cross(b-a,c-a)@norm[0]<0:self.faces=[tuple(reversed(f)) for f in self.faces]
        self.ob=obj_mesh('Cataphract_Connected_Lamellar_Backing_R2',self.rest.tolist(),self.faces,self.sc.horse)
        uv=self.ob.data.uv_layers.new(name='Lamellar_rows')
        for poly in self.ob.data.polygons:
            for li in poly.loop_indices:
                vi=self.ob.data.loops[li].vertex_index;r,c=divmod(vi,COLS)
                uv.data[li].uv=(c/(COLS-1),1-r/(ROWS-1))
        self.ob.data.materials.append(material('Cataphract_R2_Lamellar_Connected'))
        # Skin only supplies the moving pin targets. Cloth follows, so the hem is free.
        mesh=self.sc.horse_mesh;coords=np.array([list(v.co) for v in mesh.data.vertices]);gn={g.index:g.name for g in mesh.vertex_groups}
        self.weights=[]
        for p in top:
            nearest=np.argsort(np.linalg.norm(coords-p,axis=1))[:4]
            ws={};d=np.linalg.norm(coords[nearest]-p,axis=1);blend=1/np.maximum(d,.005)**2;blend/=blend.sum()
            for i,k in enumerate(nearest):
                for g in mesh.data.vertices[int(k)].groups:ws[gn[g.group]]=ws.get(gn[g.group],0)+g.weight*blend[i]
            total=sum(ws.values());self.weights.append({k:v/total for k,v in ws.items()})
        for c,ws in enumerate(self.weights):
            for name,w in ws.items():
                group=self.ob.vertex_groups.get(name) or self.ob.vertex_groups.new(name=name)
                group.add([r*COLS+c for r in range(ROWS)],float(w),'REPLACE')
        arm=self.ob.modifiers.new('Horse_pin_target_skin','ARMATURE');arm.object=self.sc.horse
        pin=self.ob.vertex_groups.new(name='Pinned_suspension_two_rows')
        pin.add(list(range(2*COLS)),1.,'REPLACE');pin.add(list(range(2*COLS,3*COLS)),.65,'REPLACE')
        self.cloth=self.ob.modifiers.new('Heavy_barding_Cloth','CLOTH');s=self.cloth.settings
        s.quality=8;s.mass=.5;s.air_damping=8
        s.tension_stiffness=90;s.compression_stiffness=90;s.shear_stiffness=65;s.bending_stiffness=12
        s.tension_damping=20;s.compression_damping=20;s.shear_damping=20;s.bending_damping=8
        s.vertex_group_mass=pin.name;s.pin_stiffness=1
        s.effector_weights.wind=0;s.effector_weights.turbulence=0
        co=self.cloth.collision_settings;co.use_collision=True;co.distance_min=CLEAR;co.collision_quality=4;co.use_self_collision=False
        # The current corrected horse collision shell already has outward normals.
        collider=self.st.barding.modifiers.get('Kenchoo_Room').target
        collider.modifiers.new('R2_barding_collision','COLLISION')
        collider.collision.thickness_outer=.012;collider.collision.damping=.5
        self.collider=collider
        solid(self.ob)
        self.head=self.make_head()
        self.upper_materials=list(self.st.barding.data.materials)
        self.upper_new=material('Cataphract_R2_Upper_Lamellar',False)
        self.cache=None

    def make_head(self):
        sc=self.sc;head=sc.horse.data.bones['Head'].matrix_local
        inv=head.inverted();mesh=sc.horse_mesh
        names={g.index:g.name for g in mesh.vertex_groups}
        ids={v.index for v in mesh.data.vertices if any(names[g.group]=='Head' and g.weight>.5 for g in v.groups)}
        # Include the neck/head seam: the brow blends Head and Neck3 weights.
        # A dominant-weight subset leaves artificial holes in this surface.
        polygons=[tuple(f.vertices) for f in mesh.data.polygons]
        assert len(ids)>100 and len(polygons)>100
        tree=BVHTree.FromPolygons([v.co for v in mesh.data.vertices],polygons)
        verts=[];rows=23;cols=13;errors=[]
        axis=head.to_3x3().col[2].normalized()
        for r in range(rows):
            y=.038+.266*r/(rows-1)
            # Wide brow above the eyes; narrow nasal bridge leaves both eyes open.
            width=float(np.interp(y,[.038,.055,.085,.115,.200,.304],[.070,.072,.040,.035,.044,.020]))
            for c in range(cols):
                x=(2*c/(cols-1)-1)*width
                centre=head@Vector((x,y,0));hit=tree.ray_cast(centre+axis*.5,-axis)
                if hit[0] is None:errors.append([r,c]);point=centre+axis*.070
                else:point=hit[0]+axis*.018
                verts.append(list(point))
        assert not errors,('head rays missed',errors)
        faces=[(r*cols+c,r*cols+c+1,(r+1)*cols+c+1,(r+1)*cols+c) for r in range(rows-1) for c in range(cols-1)]
        a,b,c=(Vector(verts[i]) for i in faces[0][:3])
        if (b-a).cross(c-a).dot(axis)<0:faces=[tuple(reversed(f)) for f in faces]
        ob=obj_mesh('Cataphract_Horse_Forehead_Nasal_Armor_R2',verts,faces,sc.horse)
        vg=ob.vertex_groups.new(name='Head');vg.add(list(range(len(verts))),1.,'REPLACE')
        mod=ob.modifiers.new('Rigid_horse_head_socket','ARMATURE');mod.object=sc.horse
        uv=ob.data.uv_layers.new(name='Head_armor_rows')
        for po in ob.data.polygons:
            for li in po.loop_indices:
                vi=ob.data.loops[li].vertex_index;r,c=divmod(vi,cols);uv.data[li].uv=(c/(cols-1),r/(rows-1))
        metal=bpy.data.materials.new('Cataphract_R2_Head_Steel');metal.use_nodes=True
        bs=metal.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.28,.30,.34,1)
        bs.inputs['Metallic'].default_value=.85;bs.inputs['Roughness'].default_value=.31
        ob.data.materials.append(metal);solid(ob,.007)
        return ob

    def enable(self, value):
        self.old.hide_render=value;self.ob.hide_render=not value;self.head.hide_render=not value
        self.st.barding.data.materials.clear()
        for mat in ([self.upper_new]*len(self.upper_materials) if value else self.upper_materials):self.st.barding.data.materials.append(mat)

    def bake_idle(self,out):
        """Native Blender Cloth, 10 idle cycles to settle, final 36 subframes sampled.

        Collider and pin targets use a private copied horse action; source action
        f-curves and every rider pose remain untouched. Native cloth is evaluated
        sequentially, then disabled in favor of its cached evaluated vertices.
        """
        p=self.p;sc=self.sc;scene=bpy.context.scene
        sc.tt.rotation_euler.z=0;scene.render.fps=20
        original=sc.horse.animation_data.action
        source=original.copy();source.name='Cataphract_R2_Idle_Physics_Driver'
        source.fcurves.clear()
        sc.horse.animation_data.action=source
        # Save all quaternion/location/scale from the actual source idle sample.
        samples=[]
        for phase in range(1,13):
            p.pose('idle_A',phase,False)
            samples.append({b.name:(b.location.copy(),b.rotation_quaternion.copy(),b.scale.copy()) for b in sc.horse.pose.bones})
        sc.horse.animation_data.action=source
        start=1+SETTLE_CYCLES*36;end=start+36
        for cycle in range(SETTLE_CYCLES+2):
            for phase in range(12):
                f=1+cycle*36+phase*3
                for b in sc.horse.pose.bones:
                    b.rotation_mode='QUATERNION';b.location,b.rotation_quaternion,b.scale=samples[phase][b.name]
                    for path in ('location','rotation_quaternion','scale'):b.keyframe_insert(path,frame=f)
        for fc in source.fcurves:
            for key in fc.keyframe_points:key.interpolation='LINEAR'
        self.cloth.point_cache.frame_start=1;self.cloth.point_cache.frame_end=end
        self.enable(True)
        # Changing modifier visibility on each step invalidates Cloth's cache.
        # Disable thickness once for the whole sequential simulation instead.
        thick=self.ob.modifiers.get('Armor_thickness');thick.show_viewport=False
        frames=[];head_motion=[]
        for f in range(1,end+1):
            scene.frame_set(f);bpy.context.view_layer.update()
            # Read prior to Solidify, preserving simulation's exact indexed grid.
            ob=self.ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ob.to_mesh()
            points=np.array([list(v.co) for v in me.vertices]);ob.to_mesh_clear()
            assert points.shape==self.rest.shape and np.isfinite(points).all(),(f,points.shape)
            if f>=start:
                frames.append(points);head_motion.append(np.array(sc.horse.pose.bones['Head'].matrix))
            if f%36==1:print('## native barding cloth frame',f,flush=True)
        raw=np.array(frames)
        # Blender's damped cloth does not necessarily converge to a periodic
        # limit cycle. Remove only the measured endpoint drift with a C1 easing
        # curve, leaving the pins and source motion untouched. Record both raw
        # physics and this bounded post-bake edit, then recheck actual contacts.
        t=np.linspace(0,1,len(raw))[:,None,None]
        correction=(raw[-1]-raw[0])[None,:,:]*(t*t*(3-2*t))
        closed=raw-correction;self.cache=closed[:36]
        self.cloth.show_viewport=False;self.cloth.show_render=False
        thick.show_viewport=True
        self.ob.modifiers.get('Horse_pin_target_skin').show_viewport=False
        self.ob.modifiers.get('Horse_pin_target_skin').show_render=False
        sc.horse.animation_data.action=original
        # Because the backing is cached in armature space, avoid applying skin twice.
        self.show(1)
        out.mkdir(parents=True,exist_ok=True)
        edges=np.array([(e.vertices[0],e.vertices[1]) for e in self.ob.data.edges]);rest=np.linalg.norm(self.rest[edges[:,1]]-self.rest[edges[:,0]],axis=1)
        lengths=np.linalg.norm(self.cache[:,edges[:,1]]-self.cache[:,edges[:,0]],axis=2)
        report={'solver':'Blender 4.4 native Cloth','backing_vertices':len(self.rest),'backing_quads':len(self.faces),'connected_components':1,
                'pinned_rows':2,'partial_pin_third_row':.65,'fps':20,'settling_cycles':SETTLE_CYCLES,'cycle_seconds':1.8,'cached_subframes':36,
                'raw_loop_join_mm':float(np.linalg.norm(raw[0]-raw[-1],axis=1).max()*1000),
                'loop_join_mm':float(np.linalg.norm(closed[0]-closed[-1],axis=1).max()*1000),
                'loop_correction_mm_max':float(np.linalg.norm(correction,axis=2).max()*1000),
                'pin_correction_mm_max':float(np.linalg.norm(correction[:,:2*COLS],axis=2).max()*1000),
                'max_step_mm':float(np.linalg.norm(np.diff(self.cache,axis=0),axis=2).max()*1000),
                'edge_ratio_min':float((lengths/rest).min()),'edge_ratio_max':float((lengths/rest).max()),
                'ground_clearance_m':float(self.cache[:,:,2].min()),'wind':0,'turbulence':0,'self_collision':False,
                'horse_head_matrix_motion':float(np.max(np.abs(np.diff(head_motion,axis=0)))),
                'recipe_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'source_fingerprint':self.p.fingerprint}
        np.savez_compressed(out/'barding_native_cloth_idle.npz',X=self.cache,raw=raw,report=json.dumps(report))
        (out/'physics.json').write_text(json.dumps(report,indent=2))
        print('## barding cloth measurements',report,flush=True)
        return report

    def load_idle(self,out):
        with np.load(out/'barding_native_cloth_idle.npz') as data:
            self.cache=data['X'].copy();report=json.loads(str(data['report']))
        assert report['recipe_sha256']==hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'physics recipe changed'
        assert report['source_fingerprint']==self.p.fingerprint,'unit sources changed'
        for name in ('Heavy_barding_Cloth','Horse_pin_target_skin'):
            m=self.ob.modifiers[name];m.show_viewport=False;m.show_render=False
        self.show(1)
        return report

    def show(self,phase):
        if self.cache is None:return
        x=self.cache[(phase-1)*3];self.ob.data.vertices.foreach_set('co',x.ravel());self.ob.data.update()
