"""Headless export of approved Sentinel actions; no motion authoring.

One Blender invocation per action keeps historical module side effects isolated.
Shared rendering/finishing helpers are imported read-only. Output is external.
"""
import argparse, hashlib, importlib.util, json, math, os, shutil, sys, time
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

HERE=Path(__file__).resolve().parent
UNIT=HERE.parent
REPO=UNIT.parents[1]
sys.path.insert(0,str(HERE))
import slots

def mod(name,path):
    sp=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def append_action(sen,source,name):
    with bpy.data.libraries.load(str(source),link=False) as (src,dst):
        dst.actions=[name]
        dst.objects=[n for n in src.objects if n=='Shared_Humanoid_CC0_Rig']
    assert len(dst.actions)==1 and dst.actions[0]
    donor=dst.objects[0]
    assert donor and donor.type=='ARMATURE'
    for b in sen.rig.data.bones:
        assert b.name in donor.data.bones
        assert max(abs(b.matrix_local[i][j]-donor.data.bones[b.name].matrix_local[i][j]) for i in range(4) for j in range(4))<2e-5
    for k in donor.keys():
        if k.startswith(('R27_','R31_')):sen.rig[k]=donor[k]
    return dst.actions[0]

class Approved:
    def __init__(self,block):
        self.block=block
        r61=mod('export_r61',UNIT/'review/belt_axe_rest_r61/r61.py')
        self.r60=r61.r60;self.r60.use_r60()
        self.belt,self.a,self.root=self.r60.belt,self.r60.a,self.r60.root
        self.death=None;self.shot=None;self.rows=None
        if block.startswith('death_'):
            death=mod('export_death',UNIT/'review/deaths_r57/r57.py')
            death.KIND='arrow' if block=='death_arrow' else 'melee'
            self.sen=death.setup();self.death=death.Scene(self.sen)
            self.belt,self.a,self.root=death.belt,death.a,death.root
            self.source=UNIT/'review/deaths_r57'/('fitted_arrow.json' if death.KIND=='arrow' else 'fitted_melee.json')
        elif block in ('chop','sweep'):
            folder='axe_chop_r51' if block=='chop' else 'axe_sweep_r53'
            m=mod('export_melee',UNIT/'review'/folder/('r51.py' if block=='chop' else 'r53.py'))
            self.sen=m.setup(True)
            if block=='chop':self.belt.axe_scale.apply(self.sen.axe)
            self.a,self.root=m.a,m.root
            self.source=m.CANDIDATE;self.action=bpy.data.actions[m.ACTION]
        else:
            self.sen=self.belt.setup();self.source=self.a.SOURCE
            if block.startswith(('draw_','aim_','release_')):
                direction=block.split('_')[1]
                folder={'level':'rear_foot_r27','up':'direct_up_r31','down':'direct_down_r31'}[direction]
                pk=mod('export_shot',UNIT/'review'/folder/'package.py')
                self.shot=pk;self.source=pk.m.CANDIDATE
                self.action=append_action(self.sen,self.source,pk.m.ACTION)
                bm=mod('export_bow',UNIT/'review/recurve_unwind_r29/bow.py')
                self.sen.flex=bm.Bow(self.sen)
                self.shot_receipt=read(UNIT/'review'/folder/'preservation.json')
                assert sha(self.source)==self.shot_receipt['candidate_sha256']
            elif block in ('celebrate','climb'):
                folder='celebrate_r54' if block=='celebrate' else 'ladder_hoplite_r56'
                self.source=UNIT/'review'/folder/'fitted.json'
                data=read(self.source)
                self.rows=[{k:Matrix(v) for k,v in row.items()} for row in data['basis']]
                if block=='celebrate':
                    assert sha(self.source)==read(UNIT/'review/celebrate_r54/approval.json')['fitted_sha256']
                else:
                    ladder=mod('export_ladder',UNIT/'review/ladder_hoplite_r56/r56.py')
                    self.right_bow=ladder.bow_in_right_hand(self.sen)
            else:
                action={'walk':'Sentinel_Walk_R48','sprint':'Sentinel_Sprint_R45',
                        'alert':'Sentinel_Alert_Idle_R38','relaxed':'Sentinel_Alert_Idle_R39',
                        'rest':'Sentinel_Alert_Idle_R39','dig_placeholder':'Sentinel_Alert_Idle_R39'}[block]
                self.action=bpy.data.actions[action]
        self.sen.tt.rotation_euler.z=0
        if block not in ('chop','sweep','climb','sprint','dig_placeholder') and not self.death:
            self.holder,_=self.r60.holder_for(self.sen)
            self.axe=self.belt.belt_object(self.sen)
        else:self.axe=None
        self.curve=read(UNIT/'review/belt_axe_rest_r61/arm_curve.json')['fourier_deg'] if block=='walk' else None
        self.source_sha=sha(self.source)
        self.cache={};self.shown_key=None

    def pose(self,p,alt):
        # Cache the approved pose/axe lean before turning: no facing-dependent
        # contact fitting and no native action evaluation after manual R61 edit.
        key=(p,alt)
        s=self.sen;b=self.block
        # Cached cross-bank poses must also detach the checkpoint action.
        # Otherwise render evaluation restores its standing frame over the
        # manually applied approved pose.
        s.rig.animation_data.action=None
        if self.shown_key==key:return self.cache[key][0]
        if key not in self.cache:
            s.tt.rotation_euler.z=0
            if self.death:
                s.rig.animation_data.action=None
                f=self.death.frame(p)
            elif self.shot:
                r=self.shot_receipt;times=r['phase_times_s']
                full=r.get('aim_end_s',times[16]);release=times[20]
                if b.startswith('draw_'):
                    # Retrieval, straight arrow handling and footwork all fit
                    # the eight native draw phases; final one is full draw.
                    t=[times[i] for i in (0,2,4,6,8,10,13,16)][p]
                elif b.startswith('aim_'):t=full
                else:
                    # Native arrow leaves on release phase six.
                    t=[full,full+(release-full)*.25,full+(release-full)*.5,
                       full+(release-full)*.75,release-1/120,
                       release+1/60,(release+r['duration_s'])/2,r['duration_s']][p]
                s.rig.animation_data.action=self.action
                f=self.shot.native(s,t)
                s.rig.animation_data.action=None
            elif self.rows:
                s.rig.animation_data.action=None
                pose=self.a.c.br.Pose(s.rig).fk(self.rows[p])
                f=self.a.frame(s,pose,'walk',p)
                if b=='climb':
                    f['bow']=pose.m['hand_r']@self.right_bow
                    f['nock']=f['bow']@Vector(self.a.MOUNT['rest_nock'])
            else:
                n={'walk':16,'sprint':16,'alert':16,'relaxed':16,'rest':16,
                   'chop':6,'sweep':3,'dig_placeholder':1}[b]
                u=(p+(.5 if alt else 0))/n
                if b=='chop':u=(0,.20,.38,.48,.59,1)[p]
                if b=='sweep':u=(0,.55,1)[p]
                s.rig.animation_data.action=self.action
                lo,hi=self.action.frame_range;t=lo+u*(hi-lo)
                bpy.context.scene.frame_set(math.floor(t),subframe=t-math.floor(t))
                bpy.context.view_layer.update()
                pose=self.belt.pose_of(s)
                s.rig.animation_data.action=None
                if b=='walk':pose=self.r60.r58.abduct(pose,self.r60.r58.deg_at(self.curve,u))
                f=self.a.frame(s,pose,'walk',p)
            self.root.old.show(s,f)
            if self.death and b=='death_disease':self.death.blood.hide_render=True
            # Ground is an invisible holdout only for the accepted deaths.
            g=bpy.data.objects.get('Ground')
            if g:g.hide_render=not bool(self.death)
            axe_matrix=None
            if self.axe:
                bpy.context.view_layer.update()
                w,_=self.holder.world()
                rel,_,_,deg=self.r60.lean_swing(s,w,self.belt.targets(s))
                assert deg>=0, 'R61 belt fitting failed'
                axe_matrix=self.belt.tt_local(s,w@rel)
            self.cache[key]=(f,axe_matrix)
        f,axe_matrix=self.cache[key]
        if self.death:self.death.j=p
        self.root.old.show(s,f)
        if self.death and b=='death_disease':self.death.blood.hide_render=True
        for ob in (bpy.data.objects.get('Sentinel_Belt_Axe'),):
            if ob:ob.hide_render=self.axe is None
        if self.axe:
            self.axe.matrix_basis=axe_matrix;self.axe.hide_render=False
        self.shown_key=key
        bpy.context.view_layer.update()
        error=max(abs(s.rig.pose.bones[n].matrix[i][j]-m[i][j])
                  for n,m in f['pose'].m.items() for i in range(4) for j in range(4))
        assert error<2e-5, ('applied pose differs',b,p,alt,error)
        return f

def paint(sen,number):
    item=read(UNIT/'review/team_palette_r64/APPROVED_PATTERNS.json')['patterns'][number-1]
    source=UNIT/item['candidate'];assert sha(source)==item['candidate_sha256']
    board=next(o for o in sen.review_shield if 'VikingShieldWood_Circle.000' in o.name)
    old=board.data
    with bpy.data.libraries.load(str(source),link=False) as (src,dst):
        dst.objects=[n for n in src.objects if 'VikingShieldWood_Circle.000' in n]
    assert len(dst.objects)==1
    mesh=dst.objects[0].data
    assert tuple(tuple(v.co) for v in mesh.vertices)==tuple(tuple(v.co) for v in old.vertices)
    assert tuple(tuple(p.vertices) for p in mesh.polygons)==tuple(tuple(p.vertices) for p in old.polygons)
    board.data=mesh
    for mat in bpy.data.materials:
        if not mat.use_nodes:continue
        for node in mat.node_tree.nodes:
            if node.get('team_preview'):node.inputs[2].default_value=(1,1,1,1)
            if node.name=='SHCDE_Team_Color':node.outputs[0].default_value=(.67,.67,.67,1)
    depth=mod('export_depth',UNIT/'review/team_depth_r65/materials.py')
    edits=depth.apply()
    assert any(e['region']=='team cloth branch' for e in edits)
    assert any(e['region']=='shield field before fixed motif mix' for e in edits)
    return item

class Mask:
    def __init__(self):
        self.rows=[]
        for mat in bpy.data.materials:
            was=mat.use_nodes;mat.use_nodes=True;nt=mat.node_tree
            out=next((n for n in nt.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output),None)
            if out is None:continue
            surface=out.inputs['Surface'];old=surface.links[0].from_socket if surface.links else None
            emit=nt.nodes.new('ShaderNodeEmission');emit.inputs['Color'].default_value=(0,0,0,1)
            pattern=next((n for n in nt.nodes if n.name.startswith('Sprite_Team_Mask_R')),None)
            if pattern:nt.links.new(pattern.outputs[0],emit.inputs['Color'])
            elif any(n.get('team_preview') for n in nt.nodes):
                attr=nt.nodes.new('ShaderNodeAttribute');attr.attribute_type='GEOMETRY';attr.attribute_name='sprite_team'
                nt.links.new(attr.outputs['Fac'],emit.inputs['Color'])
            self.rows.append((mat,was,nt,out,old,emit))
            # Restore beauty immediately. Switch all meshes together below.
            mat.use_nodes=was
    def set(self,enabled):
        for mat,was,nt,out,old,emit in self.rows:
            mat.use_nodes=True
            if enabled:nt.links.new(emit.outputs[0],out.inputs['Surface'])
            elif old:nt.links.new(old,out.inputs['Surface'])
            else:
                for link in list(out.inputs['Surface'].links):nt.links.remove(link)
            if not enabled:mat.use_nodes=was
        bpy.context.scene.view_settings.view_transform='Raw' if enabled else 'Standard'

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--block',required=True,choices=slots.BLOCKS)
    ap.add_argument('--pattern',type=int,default=1);ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--smoke',action='store_true');ap.add_argument('--geometry-only',action='store_true')
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    approved=Approved(args.block);s=approved.sen;item=paint(s,args.pattern)
    sys.path[:0]=[str(REPO/'art/hoplite/sprites'),str(REPO/'art/hoplite/actions'),str(REPO/'runtime/preview/tools')]
    import render_sprites as rs
    # This legacy script calls main() unconditionally. Import its definitions
    # only; never invoke its obsolete Sentinel motion dispatcher.
    import types
    path=REPO/'runtime/preview/tools/render_unit_sprites.py'
    generic=types.ModuleType('export_geometry');generic.__file__=str(path)
    exec(compile(path.read_text().split('\ndef main():')[0],str(path),'exec'),generic.__dict__)
    cfg=read(HERE/'sprite_config.json')
    rs.setup_render(cfg,cfg['render']['samples'])
    preferences=bpy.context.preferences.addons['cycles'].preferences
    preferences.compute_device_type='OPTIX';preferences.get_devices()
    for d in preferences.devices:d.use=d.type=='OPTIX'
    assert any(d.use for d in preferences.devices),'No OptiX device'
    scene=bpy.context.scene;scene.cycles.device='GPU'
    scene.render.dither_intensity=0;scene.render.use_motion_blur=False;scene.render.use_border=False
    bpy.context.view_layer.material_override=None
    cam=rs.Camera(cfg);lights=rs.setup_lights(cfg,cfg['lighting']['preset'])
    mask=Mask()
    out=args.out/'raw'/args.block;out.mkdir(parents=True,exist_ok=True)
    geo=generic.Geometry(cfg,cam,('Ground','R57_Blood'))
    reuse=None
    if args.pattern>1:
        base=args.out.parent/'pattern_1'/'raw'/args.block
        reuse=read(base/'frames.json')
        assert reuse['render']==cfg['render'] and reuse['camera']==cam.info()
        assert reuse['shadow']==cfg['shadow'] and reuse['mask']==cfg['mask']
        assert not reuse['geometry_only']
        data=read(base/'poses.json')
        assert data['source_sha256']==approved.source_sha
        for row in data['poses']:
            f=row['frame'];f['pose']=approved.a.c.br.Pose(s.rig).fk({k:Matrix(v) for k,v in row['basis'].items()})
            for name in ('bow','arrow'):
                if f.get(name) is not None:f[name]=Matrix(f[name])
            f['nock']=Vector(f['nock'])
            approved.cache[(row['p'],row['alt'])]=(f,Matrix(row['axe']) if row['axe'] else None)
        for path in list(base.glob('*.npz'))+list(base.glob('*.npy')):
            target=out/path.name
            if target.exists():assert sha(target)==sha(path)
            else:
                try:os.link(path,target)
                except OSError:shutil.copy2(path,target)
        base_records={r['key']:r for r in reuse['frames']}
    records=[]
    planned=list(slots.frames(args.block))
    if args.smoke:
        picks=sorted(set((0,len(planned)//2,len(planned)-1)))
        planned=[planned[i] for i in picks]
    for p,facing,alt,slot in planned:
        key=f'{args.block}_p{p+1:02d}{"x" if alt else ""}_f{facing}'
        rec=dict(key=key,block=args.block,phase=p+1,facing=facing,alt=alt,
                 slot=f'body_archer-{slot}{"x" if alt else ""}',source={'source':str(approved.source),'sha256':approved.source_sha,
                 'action':args.block,'pattern':item['key'],'pattern_sha256':item['candidate_sha256']})
        approved.pose(p,alt);s.tt.rotation_euler.z=math.radians((3-facing)*45)
        bpy.context.view_layer.update()
        if reuse:
            for name in ('bounds_px','body_bounds_px','rendered_objects','shadow_objects','shadow_vertices','shadow_triangles'):
                rec[name]=base_records[key][name]
        else:rec.update(geo.frame(key,out))
        rec.update(image=key+'.png',raw_mask=key+'_raw_m.png',shadow=key+'.shadow.npz')
        records.append(rec)
        if len(records)%32==0:print('R66 GEOMETRY',args.block,len(records),len(planned),flush=True)
    poses=[]
    for (p,alt),(f,axe) in approved.cache.items():
        poses.append({'p':p,'alt':alt,'basis':approved.a.c.shot.plain(f['pose'].basis()),
                      'frame':approved.a.c.shot.plain({k:v for k,v in f.items() if k!='pose'}),
                      'axe':approved.a.c.shot.plain(axe) if axe else None})
    (out/'poses.json').write_text(json.dumps({'source_sha256':approved.source_sha,'poses':poses})+'\n')
    if not args.geometry_only:
        # Switch materials once per pass. Per-frame switches rebuild all shader
        # kernels and image uploads and dominate a tiny native-scale sprite.
        for is_mask,field in ((False,'image'),(True,'raw_mask')):
            mask.set(is_mask)
            for index,(rec,(p,facing,alt,_)) in enumerate(zip(records,planned)):
                approved.pose(p,alt);s.tt.rotation_euler.z=math.radians((3-facing)*45)
                bpy.context.view_layer.update();scene.render.filepath=str(out/rec[field])
                bpy.ops.render.render(write_still=True)
                expected=approved.cache[(p,alt)][0]['pose']
                error=max(abs(s.rig.pose.bones[n].matrix[i][j]-m[i][j])
                          for n,m in expected.m.items() for i in range(4) for j in range(4))
                assert error<2e-5, ('render evaluation changed pose',args.block,p,facing,error)
                rec['render_evaluated_pose_error']=max(rec.get('render_evaluated_pose_error',0),error)
                print('R66 FRAME',item['key'],rec['key'],field,index+1,len(planned),flush=True)
        mask.set(False)
    assert sha(approved.source)==approved.source_sha
    man={'schema':'preview_unit_raw/1','unit':'Sentinel','file':'body_archer','group':args.block,
         'camera':cam.info(),'render':cfg['render'],'shadow':cfg['shadow'],'mask':cfg['mask'],
         'lighting':lights,'atlas_pixels_per_unit':cfg['atlas']['pixels_per_unit'],
         'readability':{'shaft_scale':None},'frames':records,'pattern':item,
         'geometry_only':args.geometry_only,'renderer_sha256':sha(__file__),
         'written':time.strftime('%Y-%m-%d %H:%M:%S')}
    (out/'frames.json').write_text(json.dumps(man,indent=1)+'\n')
    print('R66 COMPLETE',args.block,len(records),flush=True)

if __name__=='__main__':main()
