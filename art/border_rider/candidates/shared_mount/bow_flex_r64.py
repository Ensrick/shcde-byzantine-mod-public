"""Equipment-only delta over author-accepted R63 shooting poses.

Arc-length-preserving limb curves, fixed grip, coupled constant-length string.
This is an art constraint solve, not an elastic/dynamic bow simulation.
"""
import sys,json,math
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import shoot_outward_r63 as c
base=c.base
OUT=HERE.parents[1]/'review/bow_flex_r64'

def centre_line(wood,sign,grip):
    side=wood[sign*wood[:,2]>grip-.03]
    zs=np.arange(grip,float((sign*side[:,2]).max())+.001,.001)
    w=np.exp(-((sign*side[None,:,2]-zs[:,None])/.012)**2)
    return np.column_stack((zs,(w*side[None,:,1]).sum(axis=1)/w.sum(axis=1)))

class FlexBow:
    def __init__(self,obj):
        self.obj=obj;self.source=obj.data
        self.coords=np.array([v.co[:] for v in obj.data.vertices],dtype=float)
        self.meta=base.warrior.rb.data()['variants']['cavalry']
        wood=set();fixed=set()
        for p in obj.data.polygons:
            (wood if 'wood' in obj.data.materials[p.material_index].name.lower() else fixed).update(p.vertices)
        assert len(wood)>500 and len(fixed)>100
        self.wood=np.array(sorted(wood));self.fixed=np.array(sorted(fixed))
        self.grip=float(np.abs(self.coords[self.fixed,2]).max())
        self.lines={sign:centre_line(self.coords[self.wood],sign,self.grip) for sign in (1,-1)}
        self.maps={}
        for sign,line in self.lines.items():
            ids=np.array(sorted(v for v in wood-fixed if sign*self.coords[v,2]>self.grip))
            self.maps[sign]=(ids,self.prepare_map(self.coords[ids],sign))
        self.rest_nock=Vector((0,-self.meta['brace_from_grip_centre_m'],0))
        self.length=self.path(0,self.rest_nock)[2]
        self.obj.data=self.source.copy();self.obj.data.name='BR_R64_Flexed_Private_Bow'

    def prepare_map(self,points,sign):
        line=self.lines[sign]
        q=np.column_stack((sign*points[:,2],points[:,1]))
        indices=np.argmin(np.linalg.norm(q[:,None,:]-line[None,:,:],axis=2),axis=1)
        return points.copy(),indices,q-line[indices]

    def bent_line(self,sign,alpha):
        line=self.lines[sign];steps=np.diff(line,axis=0)
        arc=np.r_[0,np.cumsum(np.linalg.norm(steps,axis=1))]
        # Flexible working limb with a smooth shoulder; stiff recurved ears
        # retain their source shape after the working-limb rotation.
        u=np.clip(arc[:-1]/(arc[-1]*.78),0,1)
        theta=alpha*(2*u-u*u)
        cs,sn=np.cos(theta),np.sin(theta)
        rotated=np.column_stack((steps[:,0]*cs+steps[:,1]*sn,-steps[:,0]*sn+steps[:,1]*cs))
        new=np.vstack((line[0],line[0]+np.cumsum(rotated,axis=0)))
        tang0=np.gradient(line,axis=0);tang1=np.gradient(new,axis=0)
        angle=np.arctan2(tang1[:,1],tang1[:,0])-np.arctan2(tang0[:,1],tang0[:,0])
        return new,angle

    def mapped(self,prepared,sign,alpha):
        pts,j,offset=prepared;line,angle=self.bent_line(sign,alpha)
        cs,sn=np.cos(angle[j]),np.sin(angle[j])
        d=np.column_stack((offset[:,0]*cs-offset[:,1]*sn,offset[:,0]*sn+offset[:,1]*cs))
        q=line[j]+d;out=pts.copy();out[:,2]=sign*q[:,0];out[:,1]=q[:,1]
        return out

    def point(self,p,alpha):
        sign=1 if p[2]>=0 else -1
        return Vector(self.mapped(self.prepare_map(np.array([p]),sign),sign,alpha)[0])

    def path(self,alpha,nock):
        up,lo=[self.point(p,alpha) for p in self.meta['string_nocks']]
        belly={}
        for name,sign in [('upper',1),('lower',-1)]:
            points=np.array([(0,y,z) for z,y in self.meta['belly'][name]])
            b=self.mapped(self.prepare_map(points,sign),sign,alpha)
            belly[name]=[(p[2],p[1]) for p in b]
        hull=base.warrior.rb._lower_hull
        top=hull([(nock.z,nock.y),(up.z,up.y)]+[p for p in belly['upper'] if nock.z<p[0]<=up.z])
        bottom=hull([(lo.z,lo.y),(nock.z,nock.y)]+[p for p in belly['lower'] if lo.z<=p[0]<nock.z])
        def pt(z,y,tip):return Vector((nock.x*(tip.z-z)/(tip.z-nock.z),y,z))
        pts=[pt(z,y,up) for z,y in reversed(top[1:])]+[nock.copy()]+[pt(z,y,lo) for z,y in reversed(bottom[:-1])]
        assert (pts[0]-up).length<1e-5 and (pts[-1]-lo).length<1e-5
        return pts,len(top)-1,sum((a-b).length for a,b in zip(pts,pts[1:]))

    def solve(self,nock):
        if self.path(0,nock)[2]<=self.length+1e-6:return 0
        lo=0;hi=None
        # Bracket before folding a tip past the early high nocking point.
        # A far-away fixed upper bracket would invalidate the string hull.
        for trial in np.linspace(.05,1.35,27):
            tips=[self.point(p,float(trial)) for p in self.meta['string_nocks']]
            if not tips[1].z<nock.z<tips[0].z:break
            if self.path(float(trial),nock)[2]<self.length:hi=float(trial);break
            lo=float(trial)
        assert hi is not None,('Unreachable constant-string draw',list(nock))
        for _ in range(27):
            mid=(lo+hi)/2
            if self.path(mid,nock)[2]>self.length:lo=mid
            else:hi=mid
        return (lo+hi)/2

    def apply(self,f):
        # Only the nocked draw can load the bow. Legacy carry transformed a
        # released string point by the draw hand again, falsely redrawing it.
        active=9<=f['p']<=21
        nock=f['bow_m'].inverted()@f['nock'] if active else self.rest_nock.copy()
        alpha=self.solve(nock) if active else 0
        out=self.coords.copy()
        for sign,(ids,prep) in self.maps.items():out[ids]=self.mapped(prep,sign,alpha)
        self.obj.data.vertices.foreach_set('co',out.ravel());self.obj.data.update()
        assert np.abs(out[self.fixed]-self.coords[self.fixed]).max()==0
        pts,k,length=self.path(alpha,nock)
        world=[f['bow_m']@p for p in pts]
        bm=base.warrior._tube(world[:k+1],base.warrior.STRING_R)
        other=base.warrior._tube(world[k:],base.warrior.STRING_R)
        me=bpy.data.meshes.new('R64_string_half');other.to_mesh(me);other.free();bm.from_mesh(me);bpy.data.meshes.remove(me)
        base.br.replace_mesh(self.string,bm)
        tips=[self.point(p,alpha) for p in self.meta['string_nocks']]
        baseline=[Vector(p) for p in self.meta['string_nocks']]
        error=max(abs(np.linalg.norm(np.diff(self.bent_line(sign,alpha)[0],axis=0),axis=1).sum()-np.linalg.norm(np.diff(self.lines[sign],axis=0),axis=1).sum()) for sign in self.lines)
        return dict(phase=f['p'],active_draw=active,extra_limb_rotation_deg=math.degrees(alpha),nock_local=list(nock),
            string_length_m=length,string_error_m=length-self.length,centreline_length_error_m=float(error),
            tip_travel_m=max((a-b).length for a,b in zip(tips,baseline)),grip_vertex_error_m=0)

def arrowhead(obj):
    obj.data=obj.data.copy();obj.data.name='BR_R64_Shooting_Arrowhead'
    steel=bpy.data.materials.new('R64_Arrowhead_Steel');steel.use_nodes=True
    shader=steel.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(.31,.35,.40,1)
    shader.inputs['Metallic'].default_value=.7;shader.inputs['Roughness'].default_value=.28
    obj.data.materials[1]=steel
    bm=bmesh.new();bm.from_mesh(obj.data)
    old=[v for v in bm.verts if v.link_faces and all(p.material_index==1 for p in v.link_faces)]
    assert len(old)>8
    bmesh.ops.delete(bm,geom=old,context='VERTS')
    base.br.add_tube(bm,[(0,0,.721),(0,0,.738)],.0085,segments=8,mat_index=1)
    # A 44mm wide, 70mm long double-bevel steel leaf head. Raised central
    # ridge gives four readable planes; the tip really converges to a point.
    rings=[]
    for z,w,t in [(.730,.007,.004),(.746,.022,.006)]:
        rings.append([bm.verts.new(Vector(p)) for p in [(w,0,z),(0,t,z),(-w,0,z),(0,-t,z)]])
    tip=bm.verts.new((0,0,.800))
    for a,b in zip(rings,rings[1:]):
        for k in range(4):bm.faces.new((a[k],a[(k+1)%4],b[(k+1)%4],b[k])).material_index=1
    for k in range(4):bm.faces.new((rings[-1][k],rings[-1][(k+1)%4],tip)).material_index=1
    bm.faces.new(tuple(reversed(rings[0]))).material_index=1
    # Face the broad plane diagonally to avoid an edge-on disappearing head.
    rot=Matrix.Rotation(math.radians(35),3,'Z')
    for v in [v for v in bm.verts if v.link_faces and all(p.material_index==1 for p in v.link_faces)]:v.co=rot@v.co
    bm.to_mesh(obj.data);bm.free();obj.data.update()

def setup():
    s=c.old.setup();s['mount']=Matrix.Translation((0,-.055,0))@s['mount']
    flex=FlexBow(s['stage'].kit['bow']);flex.string=s['string'];s['flex']=flex
    s['source_arrow']=s['arrow'].data
    arrowhead(s['arrow']);return s

def apply(s,i,rows):
    source=c.old.apply(s,i);f=c.r62.restore(s,source,rows[i]);c.fit.apply_frame(s,f)
    report=s['flex'].apply(f);bpy.context.view_layer.update()
    return f,report

if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True);s=setup();rows=json.loads((c.OUT/'fit_probe.json').read_text());checks=[]
    for i in range(32):
        f,r=apply(s,i,rows);r['shield_contacts']=c.old.contacts(s);checks.append(r)
        print('## R64',r,flush=True)
    (OUT/'flex_probe.json').write_text(json.dumps(checks,indent=2))
