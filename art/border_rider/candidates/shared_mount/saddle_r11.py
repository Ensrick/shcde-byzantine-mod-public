"""R11: contoured saddle and trouser-pattern blanket; original stirrups fixed."""
import sys,json,math,hashlib
from pathlib import Path
import bpy,bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import remove_left_case_r10 as r10
r9=r10.r9;r6=r10.r6;base=r10.base
OUT=base.ART/'border_rider'/'review'/'saddle_r11'

def components(bm):
    remaining=set(bm.verts);out=[]
    while remaining:
        todo=[remaining.pop()];found=set(todo)
        while todo:
            v=todo.pop()
            for e in v.link_edges:
                w=e.other_vert(v)
                if w in remaining:remaining.remove(w);found.add(w);todo.append(w)
        out.append(found)
    return out

def cloth_material():
    source=next(m for m in base.warrior._STATE['source'].data.materials
                if m.name.split('.')[0]=='Warrior_Trousers')
    mat=source.copy();mat.name='BR_R11_TrouserPattern_Blanket'
    nt=mat.node_tree;uv=nt.nodes.new('ShaderNodeTexCoord');split=nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(uv.outputs['UV'],split.inputs[0])
    combine=nt.nodes.new('ShaderNodeCombineXYZ')
    # Physical metre UVs sample only a green/gold interior of the actual trouser
    # atlas. Mirror repeats keep the colour continuous at patch boundaries.
    patch=((.318,.447,.24),(.493,.632,.26))
    for i,(lo,hi,period) in enumerate(patch):
        divide=nt.nodes.new('ShaderNodeMath');divide.operation='DIVIDE';divide.inputs[1].default_value=period
        nt.links.new(split.outputs[i],divide.inputs[0])
        ping=nt.nodes.new('ShaderNodeMath');ping.operation='PINGPONG';ping.inputs[1].default_value=1
        nt.links.new(divide.outputs[0],ping.inputs[0])
        scale=nt.nodes.new('ShaderNodeMath');scale.operation='MULTIPLY';scale.inputs[1].default_value=hi-lo
        nt.links.new(ping.outputs[0],scale.inputs[0])
        offset=nt.nodes.new('ShaderNodeMath');offset.operation='ADD';offset.inputs[1].default_value=lo
        nt.links.new(scale.outputs[0],offset.inputs[0]);nt.links.new(offset.outputs[0],combine.inputs[i])
    for n in nt.nodes:
        if n.type=='TEX_IMAGE':nt.links.new(combine.outputs[0],n.inputs['Vector'])
    mat['pattern_source']='Warrior_Trousers original PBR maps, interior UV patch'
    return mat,{'source_material':source.name,'atlas_patch_uv':[[x[0],x[1]] for x in patch],
                'mirror_repeat_period_m':[x[2] for x in patch],
                'source_images':[n.image.filepath for n in nt.nodes if n.type=='TEX_IMAGE']}

def leather_material(original):
    mat=original.copy();mat.name='BR_R11_Saddle_Leather';mat.use_nodes=True;nt=mat.node_tree
    bs=nt.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=original.diffuse_color
    bs.inputs['Roughness'].default_value=.76
    bs.inputs['Metallic'].default_value=0;bs.inputs['Specular IOR Level'].default_value=.27
    tc=nt.nodes.new('ShaderNodeTexCoord');noise=nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=100;noise.inputs['Detail'].default_value=2
    nt.links.new(tc.outputs['Generated'],noise.inputs['Vector'])
    bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.12;bump.inputs['Distance'].default_value=.001
    nt.links.new(noise.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs[0],bs.inputs['Normal'])
    return mat

def rebuild(stage):
    obj=stage.kit['tack'];original_mesh=obj.data.copy();bm=bmesh.new();bm.from_mesh(obj.data)
    role=bm.faces.layers.int.new('R11_role');cloth_side=bm.verts.layers.int.new('R11_cloth_side');uv=bm.loops.layers.uv.verify()
    y0=base.br.SADDLE_Y;top=stage.back_z;seat_z=top+base.br.CLOTH
    remove=set();counts={'blanket_components':0,'saddle_box_components':0}
    for verts in components(bm):
        faces={f for v in verts for f in v.link_faces};mats={f.material_index for f in faces}
        xyz=np.array([list(v.co) for v in verts]);dims=np.ptp(xyz,axis=0)
        if mats=={1}:
            remove|=verts;counts['blanket_components']+=1
        elif mats=={0} and len(verts)==8 and dims[2]<.31 and dims[1]>.06:
            remove|=verts;counts['saddle_box_components']+=1
    assert counts=={'blanket_components':8,'saddle_box_components':5},counts
    protected=sorted(tuple(v.co) for v in bm.verts if v not in remove)
    bmesh.ops.delete(bm,geom=list(remove),context='VERTS')
    protected_verts=list(bm.verts)
    pattern,pattern_report=cloth_material();leather=leather_material(obj.data.materials[0])
    cloth_index=len(obj.data.materials);leather_index=cloth_index+1
    def face(vs,mi,ri,coords=None):
        f=bm.faces.new(vs);f.material_index=mi;f[role]=ri;f.smooth=True
        if coords:
            for l,c in zip(f.loops,coords):l[uv].uv=c
        return f
    # A closed continuous cloth shell replaces eight disconnected arch boxes.
    N,M=40,16;limit=math.radians(70);radius=.30
    surfaces=[];uvcoords={}
    for sign in (-1,1):
        grid=[]
        for i in range(N+1):
            a=-limit+2*limit*i/N;half_y=.31-.035*(abs(a)/limit)**10
            row=[]
            for j in range(M+1):
                t=j/M;rr=radius+sign*.009
                v=bm.verts.new((rr*math.sin(a),y0+half_y*(2*t-1),top-radius+rr*math.cos(a)+.012))
                v[cloth_side]=sign
                row.append(v);uvcoords[v]=((a+limit)*radius,t*.62)
            grid.append(row)
        surfaces.append(grid)
    lo,hi=surfaces
    for grid,reverse in ((hi,False),(lo,True)):
        for i in range(N):
            for j in range(M):
                vs=[grid[i][j],grid[i+1][j],grid[i+1][j+1],grid[i][j+1]]
                if reverse:vs.reverse()
                face(vs,cloth_index,1,[uvcoords[v] for v in vs])
    for i in range(N):
        for j in (0,M):
            vs=[lo[i][j],lo[i+1][j],hi[i+1][j],hi[i][j]]
            face(vs,cloth_index,1,[uvcoords[v] for v in vs])
    for i in (0,N):
        for j in range(M):
            vs=[lo[i][j],lo[i][j+1],hi[i][j+1],hi[i][j]]
            face(vs,cloth_index,1,[uvcoords[v] for v in vs])
    # Shaped padded seat: rounded plan, shallow dish, constant central seat height.
    def seat_surface(bottom=False):
        centre=bm.verts.new((0,y0,seat_z if bottom else seat_z+base.br.SEAT));rings=[]
        for step in range(1,7):
            ring=[];r=step/6
            for k in range(64):
                a=2*math.pi*k/64;c,s=math.cos(a),math.sin(a)
                x=.15*math.copysign(abs(c)**.65,c)*r
                y=.23*math.copysign(abs(s)**.65,s)*r
                z=seat_z if bottom else seat_z+base.br.SEAT+.006*(x/.15)**2+.022*(y/.23)**4
                ring.append(bm.verts.new((x,y0+y,z)))
            rings.append(ring)
        for k in range(64):face((centre,rings[0][k],rings[0][(k+1)%64]),leather_index,2)
        for a,b in zip(rings,rings[1:]):
            for k in range(64):face((a[k],b[k],b[(k+1)%64],a[(k+1)%64]),leather_index,2)
        return rings[-1]
    bottom,upper=seat_surface(True),seat_surface(False)
    for k in range(64):face((bottom[k],bottom[(k+1)%64],upper[(k+1)%64],upper[k]),leather_index,2)
    # Rounded raised front and rear saddle bows instead of vertical box blocks.
    for yoff,width,height,ri in ((-.22,.115,.09,3),(.22,.14,.11,4)):
        rings=[]
        for k in range(25):
            x=width*(2*k/24-1);z=seat_z+base.br.SEAT+.025+(height-.025)*math.sqrt(max(0,1-(x/width)**2))
            ring=[]
            for j in range(12):
                a=2*math.pi*j/12
                ring.append(bm.verts.new((x,y0+yoff+.025*math.cos(a),z+.018*math.sin(a))))
            rings.append(ring)
        for a,b in zip(rings,rings[1:]):
            for k in range(12):face((a[k],b[k],b[(k+1)%12],a[(k+1)%12]),leather_index,ri)
        face(list(reversed(rings[0])),leather_index,ri);face(rings[-1],leather_index,ri)
    # Leather flaps keep their attachment points but have curved lower outlines.
    outline=[(-.15,-.025),(.15,-.025),(.17,-.05),(.17,-.12)]
    outline +=[(.17*math.cos(a),-.12-.145*math.sin(a)) for a in np.linspace(0,math.pi,25)[1:]]
    outline +=[(-.17,-.05)]
    for side,ri in ((1,5),(-1,6)):
        rings=[]
        for depth in (-.007,.007):
            rings.append([bm.verts.new((side*(.235+.028*((-.025-z)/.24))+depth,y0-.04+y,top+z)) for y,z in outline])
        face(list(reversed(rings[0])),leather_index,ri);face(rings[1],leather_index,ri)
        for k in range(len(outline)):
            kk=(k+1)%len(outline);face((rings[0][k],rings[0][kk],rings[1][kk],rings[1][k]),leather_index,ri)
    assert sorted(tuple(v.co) for v in protected_verts)==protected
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    counts['new_faces_by_role']={str(i):sum(f[role]==i for f in bm.faces) for i in range(7)}
    assert all(counts['new_faces_by_role'][str(i)]>0 for i in range(7))
    bm.to_mesh(obj.data);bm.free();obj.data.materials.append(pattern);obj.data.materials.append(leather)
    obj.data.update()
    # The placeholder arch assumed a circular barrel. Fit the new cloth to the
    # actual shared horse at rest, preserving all saddle and stirrup anchors.
    tree=base.bm.tree_of([stage.sc.horse_mesh]);world=obj.matrix_world;inv=world.inverted()
    attr=obj.data.attributes['R11_role'];ids={v for p in obj.data.polygons if attr.data[p.index].value==1 for v in p.vertices}
    displacements=[]
    for i in ids:
        v=obj.data.vertices[i];p=world@v.co;hit=tree.find_nearest(p)
        if hit[0] is None:continue
        point,normal,_,distance=hit;signed=(p-point).dot(normal)
        clearance=.005 if obj.data.attributes['R11_cloth_side'].data[i].value<0 else .023
        if signed<clearance:
            q=point+normal*clearance
            displacements.append((q-p).length)
            v.co=inv@q
    obj.data.update()
    return original_mesh,{**counts,'preserved_stirrup_and_strap_vertices':len(protected),
        'central_seat_top_m':seat_z+base.br.SEAT,'pattern':pattern_report,
        'rest_horse_fit_vertices':len(displacements),'rest_horse_fit_max_push_mm':max(displacements,default=0)*1000}

def contact_roles(obj,tree):
    co,tr=base.hc.ac.world_mesh(obj);me=obj.data;me.calc_loop_triangles()
    assert np.array_equal(tr,np.array([list(t.vertices) for t in me.loop_triangles]))
    attr=me.attributes['R11_role']
    roles=np.array([attr.data[t.polygon_index].value for t in me.loop_triangles])
    own=BVHTree.FromPolygons(co.tolist(),tr.tolist(),all_triangles=True)
    rows={str(i):0 for i in range(7)}
    for a,b in own.overlap(tree):rows[str(int(roles[a]))]+=1
    return rows

def main():
    mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'proof'
    OUT.mkdir(parents=True,exist_ok=True)
    frozen=json.loads((r10.OUT/'manifest.json').read_text())['source_sha256']
    frozen[str(Path(__file__).relative_to(base.REPO))]=base.sha(Path(__file__))
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    stage,frames,_=r6.prepare();r6.padded_materials();r9.thickening(stage)
    materials={m.name:r6.material_signature(m) for m in base.warrior._STATE['source'].data.materials}
    stage.sc.horse_rest();old,report=rebuild(stage);new=stage.kit['tack'].data
    corrected=[r10.frame(stage,f) for f in frames]
    base.rs.setup_render(base.CFG,16 if mode=='loop' else 24)
    base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset']);bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('SaddleR11_Review')
    views={'left':(-1,0,-.12),'right':(1,0,-.12),'front_left':(-1,1,-.2),'back_left':(-1,-1,-.16)}
    def render(f,prefix):
        r10.apply(stage,f)
        for name,d in views.items():
            base.hc.gk.aim_camera(cam,Vector((0,-.05,1.32)),Vector(d),1.42)
            base.hc.gk.render_png(cam,OUT/f'{prefix}_{name}.png',(640,640))
            print('## R11 rendered',prefix,name,flush=True)
    if mode=='proof':
        stage.kit['tack'].data=old;render(corrected[0],'before')
        stage.kit['tack'].data=new;render(corrected[0],'after')
        r10.apply(stage,corrected[0]);base.hc.gk.aim_camera(cam,Vector((0,0,1.4)),Vector((-1,1,-.35)),3.9)
        base.hc.gk.render_png(cam,OUT/'whole_rider.png',(640,640))
    checks=[]
    for f in corrected:
        r10.apply(stage,f)
        outfit_tree=base.bm.tree_of([base.warrior._STATE['display']]);horse_tree=base.bm.tree_of([stage.sc.horse_mesh])
        row={'phase':f['p'],'case_hidden':stage.kit['case'].hide_render,
             'outfit_pairs_by_role':contact_roles(stage.kit['tack'],outfit_tree),
             'horse_pairs_by_role':contact_roles(stage.kit['tack'],horse_tree)}
        row['tack_outfit_pairs']=sum(row['outfit_pairs_by_role'].values())
        row['tack_horse_pairs']=sum(row['horse_pairs_by_role'].values())
        checks.append(row)
        if mode=='loop':
            for name in ('left','front_left'):
                dest=OUT/'loop'/name/f'{f["p"]:02d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
                base.hc.gk.aim_camera(cam,Vector((0,-.05,1.32)),Vector(views[name]),1.42)
                base.hc.gk.render_png(cam,dest,(384,384))
            print('## R11 loop phase',f['p'],flush=True)
    for m in base.warrior._STATE['source'].data.materials:assert r6.material_signature(m)==materials[m.name],m.name
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    (OUT/f'{mode}_manifest.json').write_text(json.dumps({'geometry':report,'checks':checks,'source_sha256':frozen,
        'material_signatures':materials,'idle_table':base.bid.IDLE_TABLE,'entry_duration_ms':150,
        'author_review':'pending','installed':False},indent=2))
    print('## R11 geometry',report,flush=True)
    print('## R11 contact maxima',max(c['tack_outfit_pairs'] for c in checks),max(c['tack_horse_pairs'] for c in checks),flush=True)

if __name__=='__main__':main()
