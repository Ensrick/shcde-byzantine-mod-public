"""R12 isolated riding-quiver rebuild over the accepted R11 appearance."""
import sys,json,math,hashlib
from pathlib import Path
import bpy,bmesh
import numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import saddle_r11 as r11
r10=r11.r10;r9=r11.r9;r6=r11.r6;base=r11.base
OUT=base.ART/'border_rider'/'review'/'quiver_r12'
PARAMS={'length_m':.4176,'mouth_radii_m':[.048,.085],
        'bottom_radii_m':[.028,.038],'wall_m':.0035,'arrows':8,
        'feather_length_m':.106,'feather_max_width_m':.014,'fan_degrees':7}

def fingerprint(me):
    h=hashlib.sha256()
    h.update(np.array([list(v.co) for v in me.vertices],dtype=np.float64).tobytes())
    h.update(r9.mesh_fingerprint(me).encode())
    return h.hexdigest()

def rebuild(stage):
    obj=stage.kit['quiver'];old=obj.data.copy();parent=obj.parent;matrix=obj.matrix_world.copy()
    bm=bmesh.new();role=bm.faces.layers.int.new('R12_role')
    arrow=bm.faces.layers.int.new('R12_arrow');uv=bm.loops.layers.uv.verify()
    def face(vs,mi,ri,ai=-1):
        f=bm.faces.new(vs);f.material_index=mi;f[role]=ri;f[arrow]=ai;f.smooth=ri<3
        for l in f.loops:
            p=l.vert.co;l[uv].uv=(math.atan2(p.y,p.x)/(2*math.pi)+.5,-p.z)
        return f
    N=48
    # Mouth origin and hanging axis stay identical to R5. Long ellipse axis is
    # local Y (along rider/horse), avoiding added width into the rider's leg.
    profile=[(0,.048,.085),(-.018,.0475,.084),(-.10,.045,.077),
             (-.22,.039,.063),(-.34,.032,.048),(-.405,.028,.038),
             (-.4176,.025,.034)]
    grids=[]
    for inside in (False,True):
        grid=[]
        for z,rx,ry in profile:
            if inside:z=max(z,-.411);rx-=PARAMS['wall_m'];ry-=PARAMS['wall_m']
            ring=[bm.verts.new((rx*math.cos(2*math.pi*k/N),ry*math.sin(2*math.pi*k/N),z)) for k in range(N)]
            grid.append(ring)
        for a,b in zip(grid,grid[1:]):
            for k in range(N):
                vs=[a[k],b[k],b[(k+1)%N],a[(k+1)%N]]
                if inside:vs.reverse()
                face(vs,3 if inside else 0,1 if inside else 0)
        centre=bm.verts.new((0,0,-.411 if inside else -.4176))
        for k in range(N):
            vs=[grid[-1][k],centre,grid[-1][(k+1)%N]]
            if inside:vs.reverse()
            face(vs,3 if inside else 0,1 if inside else 0)
        grids.append(grid)
    outer,inner=grids
    # Rounded rolled leather lip joins the outer and inner walls. Open centre.
    lip=[outer[0]]
    for j in range(1,9):
        t=math.pi*j/9;inset=.00175*(1-math.cos(t))
        lip.append([bm.verts.new(((.048-inset)*math.cos(2*math.pi*k/N),
                  (.085-inset)*math.sin(2*math.pi*k/N),.00175*math.sin(t))) for k in range(N)])
    lip.append(inner[0])
    for a,b in zip(lip,lip[1:]):
        for k in range(N):face((a[k],b[k],b[(k+1)%N],a[(k+1)%N]),0,2)
    # Eight discrete arrows. Shafts remain below the rim; the exposed tails
    # have three curved, tapered vanes, feather ribs and small nocks.
    ends=[]
    for k in range(PARAMS['arrows']):
        theta=2*math.pi*k/PARAMS['arrows']+.16
        p=Vector((.023*math.cos(theta),.044*math.sin(theta),-.025))
        direction=Vector((math.sin(math.radians(PARAMS['fan_degrees']))*math.cos(theta),
                          math.sin(math.radians(PARAMS['fan_degrees']))*math.sin(theta),
                          math.cos(math.radians(PARAMS['fan_degrees']))))
        length=PARAMS['feather_length_m']+(.006 if k%3==0 else -.004 if k%3==1 else 0)
        rot=Vector((0,0,1)).rotation_difference(direction).to_matrix()
        def point(x,y,z):return p+rot@Vector((x,y,z))
        # Only the shaft inside the pouch; no exposed long bare rods.
        rings=[]
        for z in (-.25,-.028,.022):
            rings.append([bm.verts.new(point(.0026*math.cos(2*math.pi*j/8),.0026*math.sin(2*math.pi*j/8),z)) for j in range(8)])
        for a,b in zip(rings,rings[1:]):
            for j in range(8):face((a[j],b[j],b[(j+1)%8],a[(j+1)%8]),2,3,k)
        face(list(reversed(rings[0])),2,3,k);face(rings[-1],2,3,k)
        # Finite feather thickness, asymmetric aerodynamic profile and a
        # curved leading/trailing silhouette instead of box-like rectangles.
        profile_v=[(0,.003),(.12,.010),(.30,.014),(.58,.0125),(.83,.007),(.96,.0035),(1,.001)]
        for vane in range(3):
            a=theta+vane*2*math.pi/3
            ca,sa=math.cos(a),math.sin(a);layers=[]
            for sign in (-1,1):
                rows=[]
                for t,w in profile_v:
                    row=[]
                    for s in (0,.5,1):
                        radius=.0026+w*s
                        # Subtle cupping (not waving/cloth); individual vanes.
                        tangent=sign*.00065+.0014*math.sin(math.pi*t)*s*s
                        row.append(bm.verts.new(point(radius*ca-tangent*sa,radius*sa+tangent*ca,length*t)))
                    rows.append(row)
                layers.append(rows)
                for i in range(len(rows)-1):
                    for j in range(2):
                        vs=[rows[i][j],rows[i+1][j],rows[i+1][j+1],rows[i][j+1]]
                        if sign<0:vs.reverse()
                        face(vs,1,4,k)
            lo,hi=layers
            for i in range(len(profile_v)-1):
                for j in (0,2):face((lo[i][j],lo[i+1][j],hi[i+1][j],hi[i][j]),1,4,k)
            for i in (0,len(profile_v)-1):
                for j in range(2):face((lo[i][j],lo[i][j+1],hi[i][j+1],hi[i][j]),1,4,k)
        # Small dark nock at the tail, rather than a big wood block.
        start_faces=set(bm.faces)
        base.br.add_tube(bm,[point(0,0,length-.008),point(0,0,length+.002)],.0032,segments=6,mat_index=2)
        for f in set(bm.faces)-start_faces:f[role]=5;f[arrow]=k
        ends.append(list(point(0,0,length)))
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    minimum_area=min(f.calc_area() for f in bm.faces)
    assert minimum_area>1e-12,minimum_area
    me=bpy.data.meshes.new('BR_R12_RidingQuiver');bm.to_mesh(me);bm.free()
    leather=r11.leather_material(old.materials[0]);leather.name='BR_R12_QuiverLeather'
    lining=leather.copy();lining.name='BR_R12_QuiverLining'
    lining.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.042,.024,.011,1)
    for m in (leather,old.materials[1],old.materials[2],lining):me.materials.append(m)
    obj.data=me;me.update()
    assert obj.parent==parent and obj.matrix_world==matrix
    assert all(len([f for f in me.polygons if me.attributes['R12_role'].data[f.index].value==i])>0 for i in range(6))
    check=bmesh.new();check.from_mesh(me);nonmanifold=sum(not e.is_manifold for e in check.edges);check.free()
    assert nonmanifold==0,nonmanifold
    return old,{'parameters':PARAMS,'original_vertices':len(old.vertices),'new_vertices':len(me.vertices),
        'role_faces':{str(i):sum(me.attributes['R12_role'].data[f.index].value==i for f in me.polygons) for i in range(6)},
        'nonmanifold_edges':nonmanifold,'minimum_face_area_m2':minimum_area,'arrow_tip_local_m':ends,
        'mount_preserved':True,'materials':'Separate grain leather/lining; original feather and wood slots retained'}

def main():
    mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'proof'
    OUT.mkdir(parents=True,exist_ok=True)
    frozen=json.loads((r11.OUT/'loop_manifest.json').read_text())['source_sha256']
    frozen[str(Path(__file__).relative_to(base.REPO))]=base.sha(Path(__file__))
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    stage,frames,_=r6.prepare();r6.padded_materials();r9.thickening(stage)
    stage.sc.horse_rest();r11.rebuild(stage)
    preserved={o.name:fingerprint(o.data) for o in [stage.kit['tack'],base.warrior._STATE['source'],stage.sc.horse_mesh]}
    mats={m.name:r6.material_signature(m) for m in base.warrior._STATE['source'].data.materials}
    old,report=rebuild(stage);new=stage.kit['quiver'].data
    corrected=[r10.frame(stage,f) for f in frames]
    base.rs.setup_render(base.CFG,16 if mode=='loop' else 24)
    base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset']);bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('QuiverR12_Review')
    views={'right':(1,0,-.12),'front_right':(1,1,-.22),'back_right':(1,-1,-.18),'mouth':(1,-.45,-.8)}
    def render(f,prefix):
        r10.apply(stage,f)
        mouth=stage.kit['quiver'].matrix_world.translation
        target=mouth+Vector((0,0,-.13))
        for name,d in views.items():
            base.hc.gk.aim_camera(cam,target,Vector(d),.84)
            base.hc.gk.render_png(cam,OUT/f'{prefix}_{name}.png',(640,640))
            print('## R12 rendered',prefix,name,flush=True)
    if mode=='proof':
        stage.kit['quiver'].data=old;render(corrected[0],'before')
        stage.kit['quiver'].data=new;render(corrected[0],'after')
        r10.apply(stage,corrected[0]);base.hc.gk.aim_camera(cam,Vector((0,0,1.4)),Vector((1,1,-.35)),3.9)
        base.hc.gk.render_png(cam,OUT/'whole_rider.png',(640,640))
    checks=[]
    for f in corrected:
        r10.apply(stage,f)
        pairs={}
        for name,objects in {'outfit':[base.warrior._STATE['display']],
                             'horse':[stage.sc.horse_mesh],'tack':[stage.kit['tack']],
                             'hands':[bpy.data.objects[base.warrior.ARMS]],
                             'bow':[stage.kit['bow']], 'spear':[stage.kit['spear']]}.items():
            pairs[name]=base.bm.crossings([stage.kit['quiver']],base.bm.tree_of(objects))
        checks.append({'phase':f['p'],'pairs':pairs,'case_hidden':stage.kit['case'].hide_render})
        if mode=='loop':
            for name in ('right','back_right'):
                dest=OUT/'loop'/name/f'{f["p"]:02d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
                target=stage.kit['quiver'].matrix_world.translation+Vector((0,0,-.13))
                base.hc.gk.aim_camera(cam,target,Vector(views[name]),.92)
                base.hc.gk.render_png(cam,dest,(384,384))
            print('## R12 loop',f['p'],flush=True)
    for o in [stage.kit['tack'],base.warrior._STATE['source'],stage.sc.horse_mesh]:assert fingerprint(o.data)==preserved[o.name],o.name
    for m in base.warrior._STATE['source'].data.materials:assert r6.material_signature(m)==mats[m.name],m.name
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    (OUT/f'{mode}_manifest.json').write_text(json.dumps({'geometry':report,'checks':checks,'source_sha256':frozen,
        'protected_mesh_hashes':preserved,'material_signatures':mats,'idle_table':base.bid.IDLE_TABLE,
        'entry_duration_ms':150,'author_review':'pending','installed':False},indent=2))
    print('## R12 geometry',report,flush=True)
    print('## R12 contacts',{k:max(c['pairs'][k] for c in checks) for k in checks[0]['pairs']},flush=True)

if __name__=='__main__':main()
