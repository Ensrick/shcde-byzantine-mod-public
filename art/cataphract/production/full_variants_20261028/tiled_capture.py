"""Native part tiles: shared pose meshes, isolated lights and unchanged cameras.

Each complete context is translated along the orthographic view axis to keep
contexts physically separate. Only its requested part is camera-visible; its
other native surfaces remain secondary-ray visible. The light/receiver/blocker
collection is context-specific. Compare against single-context pixels before
using this faster transport for production. Nothing is posed or saved here.
"""
from pathlib import Path
import bpy,math,time,json
import numpy as np
from mathutils import Matrix,Vector
from capture import Capture,n
from layer_packet import encode
from materials import mask_copy

class TiledCapture(Capture):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.tiles={};self.tile_mats={};self.tile_collections={};self.tile_coords={};self.tile_lights={};self.tile_geometry={}
        self.source_lights=[bpy.data.objects[name] for name in ['Sprite_Key','Sprite_Fill']]
        self.source_light_matrices=[o.matrix_world.copy() for o in self.source_lights]
        self.camera_location=self.cam.cam.location.copy();self.camera_rotation=self.cam.cam.rotation_euler.copy()
        self.original_clip_end=self.cam.cam.data.clip_end
        self.coordinate_by_copy={ob.as_pointer():key for key,(_,ob) in self.coordinates.items()}

    def clear_tiles(self):
        for objects in self.tiles.values():
            for ob in objects.values():bpy.data.objects.remove(ob,do_unlink=True)
        for mesh,_,_ in self.tile_geometry.values():bpy.data.meshes.remove(mesh)
        self.tile_geometry={}
        self.tiles={}

    def snapshot(self,frame):
        self.clear_tiles();super().snapshot(frame)
        # Bake only shader coordinate attributes onto evaluated temporary mesh
        # snapshots. They equal C^-1*P in the native pose and stay invariant when
        # snapshot and its coordinate frame turn/translate together. Source
        # meshes, UVs, weights and shader graphs remain unchanged.
        needed={name:set() for name in self.clones}
        for case in self.cases.values():
            for name,slots in case['slots'].items():
                for source in slots:
                    if source:
                        for node in self.material(source).node_tree.nodes:
                            if node.type=='TEX_COORD' and node.object and node.outputs['Object'].is_linked:needed[name].add(self.coordinate_by_copy[node.object.as_pointer()])
        for name,keys in needed.items():
            for coord_key in keys:
                inverse=np.array(self.coordinate_matrices[coord_key].inverted());q=self.points[name]@inverse[:3,:3].T+inverse[:3,3]
                attribute=self.clones[name].data.attributes.new('CAT_Native_Coord_'+str(coord_key),'FLOAT_VECTOR','POINT')
                attribute.data.foreach_set('vector',q.astype(np.float32).ravel())
        for key,case in self.cases.items():
            collection=self.tile_collections.get(key)
            if collection is None:
                collection=bpy.data.collections.new('CAT_Light_Context_'+key);self.s.collection.children.link(collection);self.tile_collections[key]=collection
                lights=[]
                for source in self.source_lights:
                    light=source.copy();light.data=source.data.copy();self.s.collection.objects.link(light)
                    light.light_linking.receiver_collection=collection;light.light_linking.blocker_collection=collection;light.hide_render=True;lights.append(light)
                self.tile_lights[key]=lights
            objects={}
            for name in case['objects']:
                source=self.clones[name];ob=source.copy()
                material_pairs=[self.tile_material(key,m) if m else (None,None) for m in case['slots'][name]]
                geometry_key=(source.data.as_pointer(),tuple(m[0].as_pointer() if m[0] else 0 for m in material_pairs))
                if geometry_key not in self.tile_geometry:
                    mesh=source.data.copy();assert len(mesh.materials)==len(material_pairs),'Native slot count changed'
                    indices=np.empty(len(mesh.polygons),np.int32);mesh.polygons.foreach_get('material_index',indices)
                    # Clearing the material collection silently resets face
                    # indices to0. Replace slots in place and prove the face
                    # assignment survives before this mesh is rendered.
                    for i,(material,_) in enumerate(material_pairs):mesh.materials[i]=material
                    actual=np.empty_like(indices);mesh.polygons.foreach_get('material_index',actual);assert np.array_equal(indices,actual),'Native face material indices changed'
                    self.tile_geometry[geometry_key]=(mesh,[m[0] for m in material_pairs],[m[1] for m in material_pairs])
                ob.data=self.tile_geometry[geometry_key][0];collection.objects.link(ob);ob.hide_render=True;ob.hide_set(False)
                for slot in ob.material_slots:slot.link='DATA'
                objects[name]=ob
            self.tiles[key]=objects

    def tile_material(self,key,source):
        cache=source.as_pointer()
        if cache in self.tile_mats:return self.tile_mats[cache]
        material=self.material(source).copy();material.name='CAT_Tile_PBR'
        nt=material.node_tree
        for node in list(nt.nodes):
            if node.type=='TEX_COORD' and node.object and node.outputs['Object'].is_linked:
                coord_key=self.coordinate_by_copy[node.object.as_pointer()]
                attr=nt.nodes.new('ShaderNodeAttribute');attr.attribute_type='GEOMETRY';attr.attribute_name='CAT_Native_Coord_'+str(coord_key)
                for target in [link.to_socket for link in node.outputs['Object'].links]:nt.links.new(attr.outputs['Vector'],target)
            if node.type=='NEW_GEOMETRY':assert not node.outputs['Position'].is_linked,('Unmapped world-position shader',source.name)
            if node.type=='OBJECT_INFO':assert not any(socket.is_linked for socket in node.outputs),('Unmapped instance-dependent shader',source.name)
        for node in material.node_tree.nodes:
            if node.type=='OUTPUT_AOV' and node.aov_name=='CAT_NATIVE_Z':
                socket=node.inputs['Value'].links[0].from_socket
                subtract=nt.nodes.new('ShaderNodeMath');subtract.name='CAT_Tile_Depth_Offset';subtract.operation='SUBTRACT';nt.links.new(socket,subtract.inputs[0]);info=nt.nodes.new('ShaderNodeObjectInfo');nt.links.new(info.outputs['Object Index'],subtract.inputs[1]);nt.links.new(subtract.outputs[0],node.inputs['Value'])
        masked=mask_copy(material)[0] if self.mask_mode=='emission' else None;self.tile_mats[cache]=(material,masked);return material,masked

    def restore_single(self):
        for objects in self.tiles.values():
            for ob in objects.values():ob.hide_render=True
        for lights in self.tile_lights.values():
            for light in lights:light.hide_render=True
        for light,matrix in zip(self.source_lights,self.source_light_matrices):light.hide_render=False;light.matrix_world=matrix
        self.cam.cam.data.ortho_scale=max(self.cam.W,self.cam.H)/self.cam.ppm;self.cam.cam.data.clip_end=self.original_clip_end
        self.s.render.resolution_x=self.cam.W;self.s.render.resolution_y=self.cam.H

    def render(self,*args,**kwargs):
        self.restore_single();return super().render(*args,**kwargs)

    def batch(self,keys,face):
        assert 1<=len(keys)<=32 and len(keys)==len(set(keys)),'Blender light-linking uses a bounded set table'
        self.facing(face)
        for ob in self.clones.values():ob.hide_render=True
        for light in self.source_lights:light.hide_render=True
        for mesh,color,_ in self.tile_geometry.values():
            for i,material in enumerate(color):mesh.materials[i]=material
        for key,objects in self.tiles.items():
            for ob in objects.values():ob.hide_render=True
            for light in self.tile_lights[key]:light.hide_render=True
        rot=np.array(Matrix.Rotation(math.radians((3-face)*45),4,'Z'))[:3,:3]
        boxes={}
        for key in keys:
            case=self.cases[key];pts=np.vstack([self.cam.to_px(self.points[name]@rot.T) for name in case['objects'] if case['groups'][name]==case['role']])
            left=int(np.floor(pts[:,0].min()))-6;top=int(np.floor(pts[:,1].min()))-6;right=int(np.ceil(pts[:,0].max()))+6;bottom=int(np.ceil(pts[:,1].max()))+6
            assert left>1 and top>1 and right<self.cam.W-1 and bottom<self.cam.H-1,(key,self.phase,face,'canvas',left,top,right,bottom)
            boxes[key]=[left,top,right-left,bottom-top]
        # Deterministic shelf packing only translates the camera plane. It never
        # rescales a part or squeezes tall equipment into a smaller rectangle.
        width=1536;x=y=row_h=0;packing={}
        for key in sorted(keys,key=lambda k:(-boxes[k][3],k)):
            w,h=boxes[key][2:];assert w+8<width
            if x+w+8>width:x=0;y+=row_h;row_h=0
            packing[key]=(x+4,y+4);x+=w+8;row_h=max(row_h,h+8)
        height=y+row_h;assert width*height<=8*1024*1024 and height<8192
        r=self.s.render;r.use_border=False;r.use_crop_to_border=False;r.resolution_x=width;r.resolution_y=height
        self.cam.cam.data.ortho_scale=max(width,height)/self.cam.ppm;self.cam.cam.data.clip_end=3400
        offsets={}
        for index,key in enumerate(keys):
            case=self.cases[key];left,top,w,h=boxes[key];px,py=packing[key]
            offset=100.*index;offsets[key]=offset
            translation=self.cam.right*((px-left-(width-self.cam.W)/2)/self.cam.ppm)-self.cam.up*((py-top-(height-self.cam.H)/2)/self.cam.ppm)+self.cam.d*offset
            transform=Matrix.Translation(translation)
            for name,ob in self.tiles[key].items():
                ob.hide_render=False;ob.visible_camera=case['groups'][name]==case['role'];ob.matrix_world=transform@self.clones[name].matrix_world;ob.pass_index=int(offset)
                assert all(slot.link=='DATA' for slot in ob.material_slots),'Temporary object override would duplicate tile BVHs'
            for (context,coord_key),ob in self.tile_coords.items():
                if context==key:ob.matrix_world=transform@self.coordinates[coord_key][1].matrix_world
            for light,matrix in zip(self.tile_lights[key],self.source_light_matrices):light.hide_render=False;light.matrix_world=transform@matrix
        self.out.file_slots[0].path='current_rgba_'
        for name,slot in zip(['z','zaid','team','weight'],self.fields.file_slots):slot.path='current_'+name+'_'
        self.fields.mute=False;bpy.context.view_layer.update();start=time.monotonic();bpy.ops.render.render()
        def array(name):
            path=next(self.scratch.glob('current_'+name+'_*.exr'));image=bpy.data.images.load(str(path),check_existing=False);w,h=image.size;data=np.empty(w*h*4,np.float32);image.pixels.foreach_get(data);bpy.data.images.remove(image);path.unlink()
            assert (w,h)==(width,height);return data.reshape(h,w,4)[::-1].copy()
        rgba=array('rgba');depth=array('z')[:,:,0];aid=array('zaid')[:,:,0];weight=array('weight')[:,:,0];team_field=array('team')[:,:,0]
        if self.mask_mode=='emission':
            for mesh,_,masked in self.tile_geometry.values():
                for i,material in enumerate(masked):mesh.materials[i]=material
            self.fields.mute=True;bpy.context.view_layer.update();bpy.ops.render.render();mask=array('rgba');self.fields.mute=False
        result={}
        for key in keys:
            px,py=packing[key];left,top,w,h=boxes[key];color=rgba[py:py+h,px:px+w].copy();alpha=color[:,:,3]
            dz=aid[py:py+h,px:px+w];dw=weight[py:py+h,px:px+w]
            covered=alpha>0;assert (dw[covered]>0).all(),('Native depth missing',key)
            z=np.divide(dz,dw,out=np.full_like(alpha,np.inf),where=dw>0)
            assert np.isfinite(z[covered]).all() and z[covered].min()>0 and z[covered].max()<65.534,(key,'depth')
            if self.mask_mode=='emission':
                m=mask[py:py+h,px:px+w];eligible=np.divide(m[:,:,0],m[:,:,3],out=np.zeros_like(alpha),where=m[:,:,3]>0)
            else:eligible=np.divide(team_field[py:py+h,px:px+w],dw,out=np.zeros_like(alpha),where=dw>0)
            assert np.isfinite(eligible).all() and eligible.min()>=-.0001 and eligible.max()<=1.001
            team=np.clip(eligible,0,1)*alpha
            assert not np.any(alpha[[0,-1],:]>0) and not np.any(alpha[:,[0,-1]]>0),('Tile crop touched',key)
            packet,info=encode(color,z,team,(left,top));info.update(phase=self.phase,facing=face,case=key,batch_seconds=time.monotonic()-start,batch_count=len(keys),tile_wh=[width,height])
            result[key]=(packet,info,(color,z,team));self.rows.append(info)
        return result
