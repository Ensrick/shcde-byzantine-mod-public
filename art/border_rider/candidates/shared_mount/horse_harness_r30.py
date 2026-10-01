"""Opt-in fitted flat leather horse tack; source horse and rider stay untouched."""
import math
import bpy, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree


def smooth_path(points, steps=8):
    p = [Vector(v) for v in points]
    out = []
    for i in range(len(p) - 1):
        a, b, c, d = p[max(0, i-1)], p[i], p[i+1], p[min(i+2, len(p)-1)]
        for j in range(steps):
            t = j / steps
            out.append((2*b + (-a+c)*t + (2*a-5*b+4*c-d)*t*t + (-a+3*b-3*c+d)*t*t*t)*.5)
    return out + [p[-1]]


class Surface:
    def __init__(self, stage, base):
        self.stage, self.base = stage, base
        obj = stage.sc.horse_mesh
        self.co, self.tr = base.hc.ac.world_mesh(obj)
        evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        self.me = evaluated.to_mesh()
        assert len(self.me.vertices) == len(obj.data.vertices) == len(self.co)
        self.tree = BVHTree.FromPolygons(self.co.tolist(), self.tr.tolist(), all_triangles=True)
        normal_matrix = obj.matrix_world.to_3x3().inverted().transposed()
        self.normals = [normal_matrix @ v.normal for v in self.me.vertices]
        names = {g.index: g.name for g in obj.vertex_groups}
        self.weights = [{names[g.group]: g.weight for g in v.groups if g.weight > 1e-6}
                        for v in obj.data.vertices]
        self.hp = {b.name: b.matrix.copy() for b in stage.sc.horse.pose.bones}
        self.bind = {b.name: b.matrix_local.inverted() for b in stage.sc.horse.data.bones}
        self.world_inv = stage.sc.horse.matrix_world.inverted()
        evaluated.to_mesh_clear()

    def nearest(self, p):
        hit, normal, tri, distance = self.tree.find_nearest(Vector(p))
        assert hit is not None
        indices = self.tr[tri]
        a, b, c = [Vector(self.co[v]) for v in indices]
        u, v, d = b-a, c-a, hit-a
        den = u.dot(u)*v.dot(v)-u.dot(v)**2
        assert abs(den) > 1e-16
        wb = (v.dot(v)*d.dot(u)-u.dot(v)*d.dot(v))/den
        wc = (u.dot(u)*d.dot(v)-u.dot(v)*d.dot(u))/den
        bary = np.maximum([1-wb-wc, wb, wc], 0); bary /= bary.sum()
        normal = sum((self.normals[int(index)] * float(w) for index, w in zip(indices, bary)), Vector()).normalized()
        weights = {}
        for index, w in zip(indices, bary):
            for name, value in self.weights[int(index)].items():
                weights[name] = weights.get(name, 0.) + float(w) * value
        total = sum(weights.values()); assert total > .99
        return hit, normal, {n: w/total for n, w in weights.items()}, distance

    def outside(self, p, clearance=.006):
        hit, normal, weights, distance = self.nearest(p)
        return hit + normal*clearance, normal, weights

    def unpose(self, p, weights):
        skin = Matrix(np.zeros((4, 4)).tolist())
        for n, w in weights.items():
            skin += (self.hp[n] @ self.bind[n]) * w
        return skin.inverted() @ (self.world_inv @ Vector(p))


class Builder:
    def __init__(self, surface):
        self.s = surface
        self.vertices, self.faces, self.weights, self.uvs, self.materials, self.roles = [], [], [], [], [], []

    def vertex(self, p, weights, uv):
        i = len(self.vertices)
        self.vertices.append(self.s.unpose(p, weights)); self.weights.append(weights); self.uvs.append(uv)
        return i

    def face(self, ids, material, role):
        self.faces.append(ids); self.materials.append(material); self.roles.append(role)

    def band(self, seeds, width, role, project=True, closed=False):
        points = smooth_path(seeds, 5)
        if closed:
            # Periodic Catmull-Rom avoids a seam kink in muzzle/girth bands.
            p = [Vector(v) for v in seeds[:-1]]
            points = []
            for i in range(len(p)):
                a, b, c, d = [p[k % len(p)] for k in (i-1, i, i+1, i+2)]
                for j in range(5):
                    t = j/5
                    points.append((2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t)*.5)
            points.append(points[0])
        rings, path, normals = [], [], []
        length = 0.
        for i, seed in enumerate(points):
            center, normal, weights = self.s.outside(seed)
            if i:
                length += (center-path[-1]).length
            tangent = (points[min(i+1, len(points)-1)]-points[max(0, i-1)]).normalized()
            across = tangent.cross(normal).normalized()
            assert across.length > .9, role
            ring = []
            for side, top in [(-1,-1), (1,-1), (1,1), (-1,1)]:
                point = center + across*side*width/2
                point, local_normal, local_weights = self.s.outside(point, .005+top*.002)
                ring.append(self.vertex(point, local_weights, (length/.1, (side+1)/2)))
            rings.append(ring); path.append(center); normals.append(normal)
            if i:
                a, b = rings[-2:]
                for k in range(4):
                    self.face((a[k], a[(k+1)%4], b[(k+1)%4], b[k]), 0, role)
        return path, normals

    def buckle(self, path, normals, index, width=.048, length=.038):
        i = max(1, min(index, len(path)-2))
        normal = normals[i]
        tangent = (path[i+1]-path[i-1]).normalized()
        across = tangent.cross(normal).normalized()
        normal = across.cross(tangent).normalized()
        center = path[i] + normal*.006
        weights = self.s.nearest(center)[2]
        # Rounded rectangular loop, with a cross pin; small real brass geometry.
        points = [center + across*x*width/2 + tangent*y*length/2
                  for x,y in [(-.75,-1),(.75,-1),(1,-.75),(1,.75),(.75,1),(-.75,1),(-1,.75),(-1,-.75),(-.75,-1)]]
        for line in (points, [center-across*width/2, center+across*width/2]):
            rings=[]
            for j, point in enumerate(line):
                direction=(line[min(j+1,len(line)-1)]-line[max(0,j-1)]).normalized()
                axis=direction.cross(normal).normalized()
                ring=[self.vertex(point+.003*(axis*math.cos(k*math.tau/8)+normal*math.sin(k*math.tau/8)),weights,(0,0)) for k in range(8)]
                rings.append(ring)
                if j:
                    a,b=rings[-2:]
                    for k in range(8):self.face((a[k],a[(k+1)%8],b[(k+1)%8],b[k]),1,'brass_buckle')

    def object(self, name, mats):
        me=bpy.data.meshes.new(name);me.from_pydata(self.vertices,[],self.faces);me.update()
        uv=me.uv_layers.new(name='Harness_UV')
        role=me.attributes.new('R30_role','INT','FACE');roles=sorted(set(self.roles))
        for p, mi, label in zip(me.polygons,self.materials,self.roles):
            p.material_index=mi;p.use_smooth=True;role.data[p.index].value=roles.index(label)
            for loop in p.loop_indices:uv.data[loop].uv=self.uvs[me.loops[loop].vertex_index]
        for m in mats:me.materials.append(m)
        obj=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(obj)
        obj.parent=self.s.stage.sc.horse;obj.matrix_parent_inverse=Matrix.Identity(4)
        for n in sorted(set(n for w in self.weights for n in w)):
            group=obj.vertex_groups.new(name=n)
            for i,w in enumerate(self.weights):
                if w.get(n,0) > 1e-6:group.add([i],w[n],'REPLACE')
        arm=obj.modifiers.new('Harness_follows_horse','ARMATURE');arm.object=self.s.stage.sc.horse
        arm.use_deform_preserve_volume=False
        obj['r30_roles']=roles
        return obj

    def bit_ring(self, center, normal):
        weights=self.s.nearest(center)[2]
        up=Vector((0,0,1));across=normal.cross(up).normalized();up=across.cross(normal).normalized()
        rings=[]
        for angle in np.linspace(0,math.tau,25):
            radial=across*math.cos(angle)+up*math.sin(angle)
            point=center+radial*.018
            rings.append([self.vertex(point+.0035*(radial*math.cos(k*math.tau/8)+normal*math.sin(k*math.tau/8)),weights,(0,0)) for k in range(8)])
            if len(rings)>1:
                a,b=rings[-2:]
                for k in range(8):self.face((a[k],a[(k+1)%8],b[(k+1)%8],b[k]),1,'bit_ring')


def materials(base):
    import warrior_textures_r4 as maps
    leather=bpy.data.materials.new('BR_R30_Team_Leather');leather.use_nodes=True
    leather['team_colour']=True;leather['br_r30_region']='harness_leather'
    nt=leather.node_tree;bs=nt.nodes['Principled BSDF']
    bs.inputs['Roughness'].default_value=.73;bs.inputs['Specular IOR Level'].default_value=.25
    uv=nt.nodes.new('ShaderNodeTexCoord');noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=72
    nt.links.new(uv.outputs['UV'],noise.inputs['Vector'])
    tint=nt.nodes.new('ShaderNodeRGB');tint.name='R30_Team_Tint'
    shade=maps._math(nt,'MULTIPLY',.34/base.cs.TEAM_BASE,maps._math(nt,'ADD',.82,maps._math(nt,'MULTIPLY',noise.outputs['Fac'],.28)))
    nt.links.new(maps._mix(nt,tint.outputs[0],shade),bs.inputs['Base Color'])
    bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.12;bump.inputs['Distance'].default_value=.0006
    nt.links.new(noise.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs[0],bs.inputs['Normal'])
    brass=bpy.data.materials.new('BR_R30_Buckle_Brass');brass.use_nodes=True
    bs=brass.node_tree.nodes['Principled BSDF'];bs.inputs['Base Color'].default_value=(.40,.24,.055,1)
    bs.inputs['Metallic'].default_value=.72;bs.inputs['Roughness'].default_value=.34
    rein=leather.copy();rein.name='BR_R30_Rein_Leather';rein['team_colour']=False
    del rein['br_r30_region']
    rein.node_tree.nodes['R30_Team_Tint'].outputs[0].default_value=(.065,.032,.014,1)
    return leather,brass,rein


def build(stage,base):
    surface=Surface(stage,base);builder=Builder(surface)
    head=surface.hp['Head'];bit={}
    for y,label in [(.080,'brow_throatlatch'),(.335,'noseband')]:
        points=[]
        for angle in np.linspace(0,math.tau,33):
            # Start outside the head; project onto its real surface, not a box.
            points.append(head @ Vector((.19*math.sin(angle),y,-.07+.20*math.cos(angle))))
        path,normals=builder.band(points,.024,label,closed=True)
        builder.buckle(path,normals,len(path)//4,width=.038,length=.030)
    for side in [-1,1]:
        points=[head @ Vector((side*.16,y,z)) for y,z in [(.025,-.035),(.08,-.070),(.20,-.100),(.335,-.105),(.400,-.105)]]
        path,normals=builder.band(points,.021,'cheek_strap')
        bit_point, bit_normal, _, _ = surface.nearest(head @ Vector((side*.16,.397,-.10)))
        bit_point += bit_normal*.014
        builder.bit_ring(bit_point,bit_normal)
        bit[side]=head.inverted() @ bit_point
        builder.buckle(path,normals,12,width=.032,length=.029)
        path,normals=builder.band([(side*.22,-.26,1.34),(side*.32,-.43,1.24),(side*.27,-.62,1.12),(side*.17,-.78,1.02),(0,-.86,.98)],.041,'breast_collar')
        builder.buckle(path,normals,10)
    path,normals=builder.band([(.21,.20,1.34),(.30,.40,1.23),(.28,.64,1.18),(.15,.82,1.19),(0,.88,1.21),(-.15,.82,1.19),(-.28,.64,1.18),(-.30,.40,1.23),(-.21,.20,1.34)],.038,'rear_crupper')
    for i in [10,len(path)-11]:builder.buckle(path,normals,i)
    path,normals=builder.band([(math.sin(a)*.42,.025,.99+math.cos(a)*.42) for a in np.linspace(0,math.tau,33)],.040,'girth',closed=True)
    mats=materials(base);obj=builder.object('BR_R30_Fitted_Harness',mats[:2])
    empty=bpy.data.meshes.new('R30_reins');reins=bpy.data.objects.new('BR_R30_Reins',empty)
    bpy.context.scene.collection.objects.link(reins);reins.parent=stage.sc.tt;empty.materials.append(mats[2])
    return {'surface':surface,'harness':obj,'reins':reins,'materials':mats,'bit_head_local':bit,'body_bind_vertices':len(builder.vertices),'roles':list(obj['r30_roles'])}


def tint(state,base,team):
    state['materials'][0].node_tree.nodes['R30_Team_Tint'].outputs[0].default_value=(*base.cs.tint_of(team),1.)


def apply(state,stage,base,f):
    """Two slack reins into the free right-hand socket; no pose or finger changes."""
    import bmesh
    head=f['hp']['Head']
    palm=(f['pose'].m['hand_r'] @ stage.sc.grip['r']['socket']).translation
    bm=bmesh.new();paths=[]
    tree=base.bm.tree_of([stage.sc.horse_mesh])
    for side in [-1,1]:
        bit=head @ state['bit_head_local'][side]
        end=palm+Vector((side*.008,0,0))
        # Sag with gravity, guide around each side of the neck. Resolve the
        # occasional interior sample outward against the current posed horse.
        points=[]
        for i in range(49):
            t=i/48;point=bit.lerp(end,t)
            point.x += side*.16*math.sin(math.pi*t)
            point.z -= .08*math.sin(math.pi*t)
            hit,normal,_,distance=tree.find_nearest(stage.sc.tt.matrix_world @ point)
            signed=(stage.sc.tt.matrix_world @ point-hit).dot(normal)
            if signed < .012 and t < .96:
                point=stage.sc.tt.matrix_world.inverted() @ (hit+normal*.012)
            points.append(point)
        normals=[]
        for i,p in enumerate(points):
            direction=(points[min(i+1,48)]-points[max(0,i-1)]).normalized()
            n=direction.cross(Vector((1,0,0)))
            if n.length < .1:n=direction.cross(Vector((0,0,1)))
            normals.append(n.normalized())
        base.br.add_band(bm,points,normals,width=.016,thick=.004)
        paths.append(points)
    base.br.replace_mesh(state['reins'],bm)
    state['reins'].hide_render=False
    bpy.context.view_layer.update()
    return {'rein_paths':paths,'right_hand_socket':list(palm),
            'ends_to_socket_mm':[1000*(p[-1]-palm).length for p in paths]}
