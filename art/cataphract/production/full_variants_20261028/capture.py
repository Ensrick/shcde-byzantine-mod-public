"""Reusable exact native-pose snapshots and cropped PBR/AOV part capture.

This is an exporter, never a pose solver. The actor and all shader-coordinate
frames are snapshotted at the source phase before facing rotation. Original
scenes/actions/fists/UVs stay protected by loadout.Session.verify().
"""
from pathlib import Path
import bpy,math,sys,time,hashlib,zipfile
import numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path[:0]=[str(H),str(R/'art/hoplite/sprites')]
import loadout,render_sprites as rs
from native_mask import copy_mask
from shield_select import select as shield_select
from layer_packet import encode
from image_reuse import Images
n=loadout.n

class Capture:
    def __init__(self,item,scratch,donors=None,refs=None,extra=None,mask_mode='native'):
        assert mask_mode in ['emission','native'];self.mask_mode=mask_mode
        self.item=item;self.scratch=Path(scratch);self.scratch.mkdir(parents=True,exist_ok=True)
        assert self.scratch.resolve().is_relative_to((R/'_work/cataphract-full-variants-20261028').resolve())
        stale=list(self.scratch.glob('current_*.exr'))
        if stale:
            evidence=self.scratch.parent/'forensics';evidence.mkdir(exist_ok=True);archive=evidence/('interrupted_fields_'+str(time.time_ns())+'.zip')
            with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_STORED) as z:
                for path in stale:z.write(path,path.name)
            with zipfile.ZipFile(archive) as z:
                for path in stale:
                    assert hashlib.sha256(z.read(path.name)).digest()==hashlib.sha256(path.read_bytes()).digest();path.unlink()
            for old in sorted(evidence.glob('interrupted_fields_*.zip'))[:-2]:
                assert old.resolve().is_relative_to(evidence.resolve());old.unlink()
        self.session=loadout.Session(item,refs or loadout.sf.references(),donors or loadout.donor_references())
        self.s=bpy.context.scene;self.cases={};self.clones={};self.coordinates={};self.materials={};self.masks={};self.maximum=0.;self.rows=[];self.images=Images()
        self.inp=n.read(H/'inputs.json')
        yellow={v['key'] for v in n.read(R/'art/cataphract/review/variant_fit_finish_r114/shield_exception_receipt_C.json')['rows'] if v['color']=='Yellow'}
        self.s.frame_set(0);self.session.update(0)
        # Each description stores actual object-slot overrides and its native
        # visibility. No later look is derived from a previously tinted look.
        for style in ['lamellar','scale']:
            for finish in ['steel','fire_gilded']:
                for black in [False,True]:
                    self.add('core_'+style+'_'+finish+('_black' if black else ''),'core',style=style,finish=finish,palette=6 if black else 1)
        for coat in self.inp['coats']:self.add('horse_'+coat['key'],'horse',coat=coat['key'])
        for entry in self.inp['shields']:
            for palette,suffix in [(1,''),(6,'_black')]+([(4,'_yellow')] if entry['key'] in yellow else []):
                self.add('shield_'+str(entry['index']).zfill(2)+suffix,'shield',shield=entry['key'],palette=palette)
        assert len(self.cases)==74
        for key,choices in (extra or {}).items():self.add(key,'core',**choices)
        self.session.verify()
        self.sources={name:bpy.data.objects[name] for case in self.cases.values() for name in case['objects']}
        for source in self.sources.values():
            if source.type=='MESH':
                # Only a temporary render attribute; no original vertex/UV/skin
                # edit. Mixed fixed artwork uses the native shader's own mask.
                values=[float(bool(slot.material and slot.material.get('team_colour'))) for slot in source.material_slots]
                if any(values):
                    attr=source.data.attributes.get('sprite_team') or source.data.attributes.new('sprite_team','FLOAT','FACE')
                    attr.data.foreach_set('value',np.array([values[p.material_index] for p in source.data.polygons],np.float32));source.data.update()
        for source in self.s.objects:
            if source.type in ['LIGHT','CAMERA'] or source.name=='Ground':source.hide_render=True
        self.cfg=n.read(R/'art/cataphract/review/sprite_pilot_r96/sprite_config.json')
        if 'death' in item['action']:self.cfg['canvas'].update(width=512,height=512,pivot_px=[256,208])
        self.native_cfg=n.read(R/'art/cataphract/review/sprite_pilot_r96/sprite_config.json')
        self.native_cfg['canvas']=dict(self.cfg['canvas'])
        self.cfg['px_per_m']*=2
        for key in ['width','height']:self.cfg['canvas'][key]*=2
        self.cfg['canvas']['pivot_px']=[v*2 for v in self.cfg['canvas']['pivot_px']]
        rs.setup_render(self.cfg,64);self.lights=rs.setup_lights(self.cfg,self.cfg['lighting']['preset']);self.cam=rs.Camera(self.cfg)
        prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[v for v in prefs.devices if v.type=='OPTIX'];assert gpu
        for device in prefs.devices:device.use=device==gpu[0]
        self.s.cycles.device='GPU';self.s.render.threads=2
        view=bpy.context.view_layer;view.use_pass_z=True
        for name in ['CAT_NATIVE_Z','CAT_NATIVE_TEAM','CAT_NATIVE_WEIGHT']:
            aov=view.aovs.get(name) or view.aovs.add();aov.name=name;aov.type='VALUE'
        self.s.use_nodes=True;self.s.render.use_compositing=True;nt=self.s.node_tree;nt.nodes.clear()
        layer=nt.nodes.new('CompositorNodeRLayers');self.out=nt.nodes.new('CompositorNodeOutputFile');self.out.base_path=str(self.scratch)
        self.out.format.file_format='OPEN_EXR';self.out.format.color_mode='RGBA';self.out.format.color_depth='32';self.out.format.exr_codec='ZIP';self.out.file_slots.clear()
        self.out.file_slots.new('rgba');nt.links.new(layer.outputs['Image'],self.out.inputs['rgba'])
        self.fields=nt.nodes.new('CompositorNodeOutputFile');self.fields.base_path=str(self.scratch)
        self.fields.format.file_format='OPEN_EXR';self.fields.format.color_mode='BW';self.fields.format.color_depth='32';self.fields.format.exr_codec='ZIP';self.fields.file_slots.clear()
        for key,socket in [('z','Depth'),('zaid','CAT_NATIVE_Z'),('team','CAT_NATIVE_TEAM'),('weight','CAT_NATIVE_WEIGHT')]:
            self.fields.file_slots.new(key);nt.links.new(layer.outputs[socket],self.fields.inputs[key])
        for case in self.cases.values():
            for slots in case['slots'].values():
                for material in slots:
                    if material:self.material(material)
        self.phase=None;self.face=None

    def add(self,key,role,coat='Black',style='scale',finish='steel',palette=1,shield=None):
        update,_=self.session.select(coat=coat,style=style,finish=finish,owner_palette=palette)
        shield_parts=None;advance=None
        if shield:
            # The common source update runs once per phase. This callback only
            # advances the rigid approved carrier (and existing death support).
            advance,fit=shield_select(shield,lambda frame:None,owner_palette=palette,death='death' in self.item['action'])
            shield_parts=set(fit['parts'])
        visible=[o for o in self.s.objects if o.type in ['MESH','CURVE'] and not o.hide_render and not o.hide_get() and o.name!='Ground']
        def group(ob):
            if ob.name.startswith('Kenchoo_'):return 'horse'
            if shield_parts is not None:
                if ob.name in shield_parts or (shield.startswith('sentinel_round/') and ob.name.startswith('R114_Round_')):return 'shield'
            else:
                parent=ob.parent;native_carrier=False
                while parent is not None:
                    native_carrier|=parent.name=='Cataphract_Shield';parent=parent.parent
                native_surface=any(slot.material and 'Sentinel_Alt_Round_R8_Source_Material' in slot.material.name for slot in ob.material_slots)
                if native_carrier or native_surface or ob.name.startswith(('R114_Round_','R97_R72_10_','Cataphract_Round_flower_border_','R72_10_')):return 'shield'
            return 'core'
        groups={o.name:group(o) for o in visible}
        assert {'core','horse','shield'}.issubset(set(groups.values())),(key,groups)
        self.cases[key]={'key':key,'role':role,'coat':coat,'style':style,'finish':finish,'palette':palette,'shield':shield,'advance':advance,
            'objects':set(groups),'groups':groups,'slots':{o.name:[v.material for v in o.material_slots] for o in visible}}

    def material(self,source):
        if source.as_pointer() in self.materials:return self.materials[source.as_pointer()]
        m=source.copy();m.name='CAT_PBR_AOV';nt=m.node_tree;self.images.material(m)
        for node in nt.nodes:
            if node.type=='TEX_COORD' and node.object:
                original=node.object
                if original.as_pointer() not in self.coordinates:
                    ob=bpy.data.objects.new('CAT_Snapshot_Coordinate',None);self.s.collection.objects.link(ob)
                    self.coordinates[original.as_pointer()]=(original,ob)
                node.object=self.coordinates[original.as_pointer()][1]
        camera=nt.nodes.new('ShaderNodeCameraData');depth=nt.nodes.new('ShaderNodeOutputAOV');depth.aov_name='CAT_NATIVE_Z';nt.links.new(camera.outputs['View Z Depth'],depth.inputs['Value'])
        eligible=[v for v in nt.nodes if v.name.startswith('Sprite_Team_Mask_R')];assert len(eligible)<=1
        out=nt.nodes.new('ShaderNodeOutputAOV');out.aov_name='CAT_NATIVE_TEAM'
        if eligible:nt.links.new(eligible[0].outputs[0],out.inputs['Value'])
        elif m.get('team_colour'):out.inputs['Value'].default_value=1
        elif any(v.get('team_preview') for v in nt.nodes):
            attr=nt.nodes.new('ShaderNodeAttribute');attr.attribute_type='GEOMETRY';attr.attribute_name='sprite_team';nt.links.new(attr.outputs['Fac'],out.inputs['Value'])
        else:out.inputs['Value'].default_value=0
        weight=nt.nodes.new('ShaderNodeOutputAOV');weight.aov_name='CAT_NATIVE_WEIGHT';weight.inputs['Value'].default_value=1
        self.materials[source.as_pointer()]=m
        if self.mask_mode=='emission':self.masks[source.as_pointer()]=copy_mask(m)[0]
        return m

    def snapshot(self,frame):
        for ob in self.clones.values():
            data=ob.data;bpy.data.objects.remove(ob,do_unlink=True);bpy.data.meshes.remove(data)
        self.clones={};self.matrices={};self.points={};self.triangles={}
        for source in self.sources.values():source.hide_set(False);source.hide_viewport=False;source.hide_render=True
        self.session.update(frame)
        for case in self.cases.values():
            if case['advance']:case['advance'](frame)
        for source in self.sources.values():source.hide_render=True
        bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
        for name,source in self.sources.items():
            ev=source.evaluated_get(dg);mesh=bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=True,depsgraph=dg)
            ob=bpy.data.objects.new('CAT_Posed_Snapshot',mesh);self.s.collection.objects.link(ob);ob.matrix_world=ev.matrix_world.copy()
            expected,tri=n.gk.world_mesh(source);actual,ct=n.gk.world_mesh(ob);error=float(np.max(np.abs(expected-actual))) if len(actual) else 0.
            assert np.array_equal(tri,ct) and error<4e-6,(name,error);self.maximum=max(self.maximum,error)
            self.clones[name]=ob;self.matrices[name]=ob.matrix_world.copy();self.points[name]=actual;self.triangles[name]=tri
        self.coordinate_matrices={key:source.matrix_world.copy() for key,(source,_) in self.coordinates.items()}
        self.phase=frame;self.face=None

    def facing(self,face):
        if self.face==face:return
        rot=Matrix.Rotation(math.radians((3-face)*45),4,'Z')
        for name,ob in self.clones.items():ob.matrix_world=rot@self.matrices[name]
        for key,(_,ob) in self.coordinates.items():ob.matrix_world=rot@self.coordinate_matrices[key]
        self.face=face;bpy.context.view_layer.update()

    def activate(self,key,whole=False,mask=False):
        case=self.cases[key]
        for name,ob in self.clones.items():
            show=name in case['objects'];ob.hide_render=not show;ob.visible_camera=show and (whole or case['groups'][name]==case['role'])
            if show:
                for slot,source in zip(ob.material_slots,case['slots'][name]):
                    slot.link='OBJECT';slot.material=(self.masks[source.as_pointer()] if mask else self.material(source)) if source else None
        return case

    def render(self,key,face,whole=False):
        assert self.phase is not None
        self.facing(face);case=self.activate(key,whole);rot=np.array(Matrix.Rotation(math.radians((3-face)*45),4,'Z'))[:3,:3]
        names=[name for name in case['objects'] if whole or case['groups'][name]==case['role']]
        points=np.vstack([self.cam.to_px(self.points[name]@rot.T) for name in names]);W,H=self.cam.W,self.cam.H
        left=max(0,int(np.floor(points[:,0].min()))-6);top=max(0,int(np.floor(points[:,1].min()))-6)
        right=min(W,int(np.ceil(points[:,0].max()))+6);bottom=min(H,int(np.ceil(points[:,1].max()))+6)
        assert left>1 and top>1 and right<W-1 and bottom<H-1,(key,self.phase,face,'native canvas',left,top,right,bottom)
        r=self.s.render;r.use_border=True;r.use_crop_to_border=True
        r.border_min_x=(left+.001)/W;r.border_max_x=(right+.001)/W;r.border_min_y=(H-bottom+.001)/H;r.border_max_y=(H-top+.001)/H
        self.out.file_slots[0].path='current_rgba_'
        for name,slot in zip(['z','zaid','team','weight'],self.fields.file_slots):slot.path='current_'+name+'_'
        self.fields.mute=False
        bpy.context.view_layer.update();start=time.monotonic();bpy.ops.render.render()
        def array(name):
            path=next(self.scratch.glob('current_'+name+'_*.exr'));image=bpy.data.images.load(str(path),check_existing=False);w,h=image.size
            values=np.empty(w*h*4,np.float32);image.pixels.foreach_get(values);bpy.data.images.remove(image);path.unlink()
            assert (w,h)==(right-left,bottom-top),(name,(w,h),(right-left,bottom-top))
            return values.reshape(h,w,4)[::-1].copy()
        rgba=array('rgba');z=array('z')[:,:,0];aid=array('zaid')[:,:,0];raw_team=array('team')[:,:,0];weight=array('weight')[:,:,0];alpha=rgba[:,:,3]
        covered=alpha>0
        # Transparent decal closures can contribute several AOV samples even
        # where the beauty closure contributes less alpha. Divide camera depth
        # by its own native constant-AOV coverage, never by beauty alpha.
        assert (weight[covered]>0).all()
        aov_z=np.divide(aid,weight,out=np.full_like(z,np.inf),where=weight>0)
        raw_difference=np.abs(z[covered]-aov_z[covered])
        raw_difference=raw_difference[np.isfinite(raw_difference)]
        z=aov_z
        if self.mask_mode=='emission':
            self.activate(key,whole,mask=True);self.fields.mute=True;bpy.context.view_layer.update();bpy.ops.render.render()
            mask=array('rgba');self.fields.mute=False
        # Preserve the accepted producer's R101/R114 3D shader eligibility route.
        # EXR is premultiplied; the old straight raw-mask PNG represented R/A.
        # The actual PBR alpha remains the sole packet-opacity authority.
        eligibility=np.divide(mask[:,:,0],mask[:,:,3],out=np.zeros_like(alpha),where=mask[:,:,3]>0) if self.mask_mode=='emission' else np.divide(raw_team,weight,out=np.zeros_like(alpha),where=weight>0)
        assert np.isfinite(eligibility).all() and eligibility.min()>=-.0001 and eligibility.max()<=1.001
        team=np.clip(eligibility,0,1)*alpha
        valid=np.isfinite(z)&(z>0)&(z<65.534)
        if not valid[covered].all():
            import json
            bad=covered&~valid
            np.savez_compressed(self.scratch.parent/'FAILED_NATIVE_FIELDS.npz',rgba=rgba,z=z,aid=aid,team=team)
            report={'key':key,'phase':self.phase,'face':face,'bad_pixels':int(bad.sum()),'bad_alpha_min':float(alpha[bad].min()),'bad_alpha_max':float(alpha[bad].max()),'bad_z':z[bad].tolist(),'bad_aid':aid[bad].tolist(),'camera_role':case['role'],'slots':{name:[v.name if v else None for v in slots] for name,slots in case['slots'].items() if case['groups'][name]==case['role']}}
            (self.scratch.parent/'FAILED_NATIVE_FIELDS.json').write_text(json.dumps(report,indent=2)+'\n')
            raise AssertionError(('Native covered depth missing',key,self.phase,face,int(bad.sum()),float(alpha[bad].max())))
        assert np.isfinite(team).all() and team.min()>-.0001 and float((team-alpha).max())<=.01
        team=np.clip(team,0,alpha)
        packet,info=encode(rgba,z,team,(left,top));info.update(seconds=time.monotonic()-start,origin=[left,top],phase=self.phase,facing=face,case=key,whole=whole,team_source=self.mask_mode,depth_source='Native camera-depth AOV / native AOV coverage',unfiltered_z_difference_max_m=float(raw_difference.max()) if len(raw_difference) else None,native_AOV_coverage_max=float(weight.max()))
        self.rows.append(info)
        return packet,info,(rgba,z,team)

    def verify(self):
        self.session.verify()
        return {'original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged':True,'maximum_snapshot_error_m':self.maximum,
            'source':self.item,'native_canvas':self.native_cfg['canvas'],'native_pixels_per_metre':57.37,'AOV':'Original PBR closure with model-authored team and camera-depth value AOVs','shader_coordinate_frames_snapshotted_and_rotated':len(self.coordinates),'renders':len(self.rows)}
