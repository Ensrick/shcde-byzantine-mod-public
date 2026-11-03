"""Explicit fake Material.copy/native operator boundaries, no Blender claim.

The committed asset-free native probe qualifies actual two-branch grouping,
finite output plumbing, restoration and retention cleanup separately.
"""
import ast
import copy
import importlib.util
import io
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('variant_materials_subject',HERE/'variant_materials.py')
subject=importlib.util.module_from_spec(spec);sys.modules[spec.name]=subject;spec.loader.exec_module(subject)


class ID:
    use_extra_user=False
    def __init__(self):self.users=0;self._fake=False
    def as_pointer(self):return id(self)
    @property
    def use_fake_user(self):return self._fake
    @use_fake_user.setter
    def use_fake_user(self,value):
        self.users+=int(value)-int(self._fake);self._fake=value


class Socket:
    def __init__(self,node,name,value=0.):
        self.node,self.name,self.identifier,self.default_value=node,name,name,value;self.links=[]
    @property
    def is_linked(self):return bool(self.links)


class Sockets(list):
    def __getitem__(self,key):
        return next(v for v in self if v.name==key) if isinstance(key,str) else super().__getitem__(key)


TYPES={'ShaderNodeBsdfPrincipled':'BSDF_PRINCIPLED','ShaderNodeOutputMaterial':'OUTPUT_MATERIAL',
       'ShaderNodeOutputAOV':'OUTPUT_AOV','ShaderNodeCameraData':'CAMERA','NodeGroupOutput':'GROUP_OUTPUT',
       'ShaderNodeGroup':'GROUP','ShaderNodeObjectInfo':'OBJECT_INFO','ShaderNodeSeparateColor':'SEPARATE_COLOR',
       'ShaderNodeValue':'VALUE','ShaderNodeMath':'MATH','ShaderNodeMixShader':'MIX_SHADER','ShaderNodeTexImage':'TEX_IMAGE',
       'ShaderNodeUVMap':'UVMAP','ShaderNodeHueSaturation':'HUE_SAT','ShaderNodeMapRange':'MAP_RANGE'}


class Node(ID):
    def __init__(self,tree,kind,name):
        super().__init__();self.tree,self.bl_idname,self.type,self.name=tree,kind,TYPES[kind],name
        self.mute=False;self.inputs=Sockets();self.outputs=Sockets();self._node_tree=None
        def inputs(values):self.inputs.extend(Socket(self,n,v) for n,v in values)
        def outputs(values):self.outputs.extend(Socket(self,n,v) for n,v in values)
        if self.type=='BSDF_PRINCIPLED':
            inputs([('Base Color',[.8,.8,.8,1.]),('Roughness',.5),('Alpha',1.),('Subsurface Weight',0.),('Emission Strength',0.)]);outputs([('BSDF',None)])
        elif self.type=='OUTPUT_MATERIAL':
            inputs([('Surface',None),('Volume',None),('Displacement',[0.,0.,0.])]);self.target='ALL';self.is_active_output=True
        elif self.type=='OUTPUT_AOV':inputs([('Color',[0.,0.,0.]),('Value',0.)]);self.aov_name=''
        elif self.type=='CAMERA':outputs([('View Z Depth',0.)])
        elif self.type=='OBJECT_INFO':outputs([('Color',[1.,1.,1.,1.]),('Object Index',0.),('Random',0.)])
        elif self.type=='SEPARATE_COLOR':inputs([('Color',[0.,0.,0.,1.])]);outputs([('Red',0.),('Green',0.),('Blue',0.)]);self.mode='RGB'
        elif self.type=='VALUE':outputs([('Value',0.)])
        elif self.type=='UVMAP':outputs([('UV',[0.,0.,0.])]);self.uv_map='';self.from_instancer=False
        elif self.type=='HUE_SAT':
            inputs([('Hue',.5),('Saturation',1.),('Value',1.),('Fac',1.),('Color',[.8,.8,.8,1.])]);outputs([('Color',[0.,0.,0.,1.])])
        elif self.type=='MAP_RANGE':
            inputs([('Value',1.),('From Min',0.),('From Max',1.),('To Min',0.),('To Max',1.),('Steps',4.)]);outputs([('Result',0.)])
            self.data_type='FLOAT';self.interpolation_type='LINEAR';self.clamp=True
        elif self.type=='MATH':inputs([('Value',0.),('Value_001',0.),('Value_002',0.)]);outputs([('Value',0.)]);self.operation='ADD';self.use_clamp=False
        elif self.type=='MIX_SHADER':inputs([('Fac',.5),('Shader',None),('Shader_001',None)]);outputs([('Shader',None)])
        elif self.type=='GROUP_OUTPUT':inputs([(s.name,None if s.socket_type=='NodeSocketShader' else 0.) for s in tree.interface.items_tree]);self.is_active_output=True
        elif self.type=='TEX_IMAGE':inputs([('Vector',[0.,0.,0.])]);outputs([('Color',[0.,0.,0.,1.]),('Alpha',1.)]);self.image=None
    @property
    def node_tree(self):return self._node_tree
    @node_tree.setter
    def node_tree(self,value):
        if value is not None and self.tree.data.refuse_assignment:raise RuntimeError('fake API assignment unsupported')
        if self._node_tree:self._node_tree.users-=1
        self._node_tree=value
        if value:
            value.users+=1
            self.outputs=Sockets(Socket(self,s.name,None if s.socket_type=='NodeSocketShader' else 0.) for s in value.interface.items_tree)


class Links(list):
    def new(self,a,b):
        for link in list(b.links):self.remove(link)
        link=NS(from_node=a.node,from_socket=a,to_node=b.node,to_socket=b)
        self.append(link);a.links.append(link);b.links.append(link);return link
    def remove(self,link):
        link.from_socket.links.remove(link);link.to_socket.links.remove(link);super().remove(link)


class Nodes(list):
    def __init__(self,tree):super().__init__();self.tree=tree
    def new(self,kind):
        name=kind;count=0
        while any(n.name==name for n in self):count+=1;name=kind+'.'+str(count)
        node=Node(self.tree,kind,name);self.append(node);return node
    def remove(self,node):
        for link in list(self.tree.links):
            if link.from_node==node or link.to_node==node:self.tree.links.remove(link)
        if node.node_tree:node.node_tree=None
        super().remove(node)
    def clear(self):
        for node in list(self):self.remove(node)


class Interface:
    def __init__(self):self.items_tree=[]
    def new_socket(self,*,name,in_out,socket_type):
        assert in_out=='OUTPUT';value=NS(name=name,identifier=name,socket_type=socket_type,item_type='SOCKET',in_out=in_out);self.items_tree.append(value);return value


    def remove(self,item):self.items_tree.remove(item)


class Tree(ID):
    bl_idname='ShaderNodeTree'
    animation_data=None
    def __init__(self,data,embedded):
        super().__init__();self.data,self.is_embedded_data=data,embedded;self.name="FakeTree"+str(id(self))
        self.nodes,self.links,self.interface=Nodes(self),Links(),Interface()
    def clone(self,standalone):
        result=Tree(self.data,self.data.embedded_copy if standalone else True)
        if standalone and not self.data.unregistered_copy:self.data.node_groups.append(result)
        for node in self.nodes:
            new=result.nodes.new(node.bl_idname);new.name=node.name
            for key in subject.NODE_PROPS:
                if hasattr(node,key):setattr(new,key,copy.deepcopy(getattr(node,key)))
            if hasattr(node,'image'):new.image=node.image
            for original,candidate in zip(node.inputs,new.inputs):candidate.default_value=copy.deepcopy(original.default_value)
            for original,candidate in zip(node.outputs,new.outputs):candidate.default_value=copy.deepcopy(original.default_value)
            if hasattr(node,'aov_name'):new.aov_name=node.aov_name
        for link in self.links:
            a=next(n for n in result.nodes if n.name==link.from_node.name);b=next(n for n in result.nodes if n.name==link.to_node.name)
            result.links.new(a.outputs[link.from_socket.name],b.inputs[link.to_socket.name])
        return result
    def copy(self):return self if self.data.alias_copy else self.clone(True)


class Material(ID):
    def __init__(self,data,name):
        super().__init__();self.data,self.name=data,name;self._use_nodes=False;self.node_tree=None;self.pass_index=0
        self.cycles=NS(use_transparent_shadow=True,emission_sampling='AUTO',displacement_method='BUMP')
    @property
    def use_nodes(self):return self._use_nodes
    @use_nodes.setter
    def use_nodes(self,value):
        self._use_nodes=value
        if value and self.node_tree is None:
            self.node_tree=Tree(self.data,True);bs=self.node_tree.nodes.new('ShaderNodeBsdfPrincipled');out=self.node_tree.nodes.new('ShaderNodeOutputMaterial')
            self.node_tree.links.new(bs.outputs[0],out.inputs['Surface'])
    def copy(self):
        new=copy.copy(self);new.node_tree=self.node_tree if self.data.alias_material_tree else self.node_tree.clone(False);new.cycles=copy.copy(self.cycles)
        new.users=int(new._fake);self.data.materials.append(new);return new


class IDs(list):
    def __init__(self,data,kind):super().__init__();self.data,self.kind=data,kind
    def new(self,name):
        assert self.kind=='material';m=Material(self.data,name);self.append(m);return m
    def remove(self,value,*,do_unlink):
        assert do_unlink is False and value.users==0
        self.data.deletions.append((self.kind,value.as_pointer()))
        if isinstance(value,Material):value.node_tree.nodes.clear()
        super().remove(value)


class Data:
    def __init__(self):
        self.deletions=[];self.alias_copy=self.embedded_copy=self.unregistered_copy=self.refuse_assignment=False
        self.alias_material_tree=False
        self.materials,self.node_groups=IDs(self,'material'),IDs(self,'group')


def sources(data):
    values=[]
    for i in range(2):
        m=data.materials.new(str(i));m.use_nodes=True;nt=m.node_tree
        bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');bs.inputs['Base Color'].default_value=[.2+i*.4,.3,.4,1.]
        camera=nt.nodes.new('ShaderNodeCameraData')
        for name in subject.AOVS:
            node=nt.nodes.new('ShaderNodeOutputAOV');node.aov_name=name
            if name==subject.AOVS[0]:nt.links.new(camera.outputs[0],node.inputs['Value'])
            else:node.inputs['Value'].default_value=1. if name==subject.AOVS[2] else .2+i*.6
        values.append(m)
    return values


def native_api(data):
    # Separate native operator/context fake, explicitly not Blender evidence.
    from test_native_group_probe import Native
    api=Native(native_lifecycle=True,geometry=True)
    data.screens=api.data.screens;api.data=data
    return api


class Tests(unittest.TestCase):
    def fixture(self):
        data=Data();values=sources(data);owner=subject.VariantMaterials(data,[(values[0],),(values[1],)],bpy=native_api(data))
        return data,values,owner

    def test_native_copy_conversion_shared_AOV_and_whole_preflight_cleanup(self):
        data,values,owner=self.fixture();before=[subject.material_state(m) for m in values]
        material=owner.build();proof=owner.proof()
        self.assertEqual(proof['outer_aov_names'],sorted(subject.AOVS));self.assertTrue(proof['branch_aov_writers_removed'])
        self.assertEqual(len(owner.groups),2);self.assertTrue(all(g.users==2 for g in owner.groups))
        self.assertEqual([subject.material_state(m) for m in values],before)
        self.assertEqual(owner.index((values[0],)),0);self.assertEqual(owner.index((values[1],)),1)
        self.assertEqual(subject.selector_value(1),.0625)
        result=owner.close();self.assertEqual((result['removed_materials'],result['removed_groups']),(3,2))
        self.assertEqual(len(data.materials),2);self.assertFalse(data.node_groups)
        self.assertEqual(owner.close()['removed_groups'],0)
        with self.assertRaisesRegex(RuntimeError,'single-use'):owner.build()

    def test_full_tuple_and_binary_selector_reject_unmapped_or_noninteger_ids(self):
        data,values,owner=self.fixture()
        for value in (False,-1,2,1.,'1'):
            with self.subTest(value=value),self.assertRaises(ValueError):subject.selector_value(value)
        for value in ((),(None,),(values[0],values[1])):
            with self.subTest(value=value),self.assertRaises(ValueError):subject.tuple_key(value)
        extra=data.materials.new('extra')
        with self.assertRaisesRegex(ValueError,'absent'):owner.index((extra,))

    def test_all_external_users_are_checked_before_first_material_deletion(self):
        data,values,owner=self.fixture();owner.build();owner.groups[1].users+=1
        with self.assertRaisesRegex(RuntimeError,'external users'):owner.close()
        self.assertEqual(data.deletions,[])
        owner.groups[1].users-=1;owner.material.users=1
        with self.assertRaisesRegex(RuntimeError,'external users'):owner.close()
        self.assertEqual(data.deletions,[])

    def test_source_graph_bookend_change_refuses_cleanup_before_any_delete(self):
        data,values,owner=self.fixture();owner.build()
        values[1].node_tree.nodes[0].inputs['Base Color'].default_value[0]+=.1
        with self.assertRaisesRegex(RuntimeError,'bookend'):owner.close()
        self.assertEqual(data.deletions,[])

    def test_frozen_bcabs_unsupported_tree_copy_RED_current_native_route_GREEN(self):
        raw=subprocess.check_output(['git','-C',str(HERE.parents[1]),'show',
            'bcabf16d0bc6a7f015d299b327d8d1541951a7ab:runtime/cataphract-fast-export-20261102/variant_materials.py'])
        namespace={'__file__':str(HERE/'variant_materials.py'),'__name__':'frozen_bcab_variant'}
        exec(compile(raw,'frozen_bcab_variant.py','exec'),namespace)
        data=Data();values=sources(data);data.embedded_copy=data.unregistered_copy=True
        old=namespace['VariantMaterials'](data,[(values[0],),(values[1],)])
        with self.assertRaisesRegex(RuntimeError,'not standalone in BlendData'):old.build()
        self.assertEqual(old.stage,'branch_0.native_tree_copy')
        data,values,owner=self.fixture();data.embedded_copy=data.unregistered_copy=data.alias_copy=True
        owner.build();self.assertTrue(all(p['native_group_make'] for p in owner.copy_proofs));owner.close()

    def test_group_assignment_failure_rolls_back_only_owned_groups_and_material(self):
        data,values,owner=self.fixture()
        original_stage=owner._stage
        def refuse_outer(stage):
            original_stage(stage)
            if stage=='outer.assign_native_groups':data.refuse_assignment=True
        owner._stage=refuse_outer
        with self.assertRaisesRegex(RuntimeError,'assignment unsupported'):owner.build()
        self.assertEqual(owner.stage,'outer.assign_native_groups')
        owner.close();self.assertEqual(len(data.materials),2);self.assertFalse(data.node_groups)

    def test_native_material_tree_alias_refuses_before_clearing_or_deleting_source_nodes(self):
        data,values,owner=self.fixture();before=[subject.material_state(m) for m in values]
        data.alias_material_tree=True
        with self.assertRaisesRegex(RuntimeError,'aliased protected original'):owner.build()
        self.assertEqual([subject.material_state(m) for m in values],before)
        with self.assertRaisesRegex(RuntimeError,'aliased original'):owner.close()
        self.assertEqual(data.deletions,[])

    def test_multioutput_volume_displacement_alpha_emission_flags_and_unknown_nodes_refuse_before_copy(self):
        for problem in ('multioutput','volume','displacement','alpha','emission','subsurface','flags','objectinfo','group','inactive_output','other_engine'):
            data=Data();values=sources(data);m=values[1];nt=m.node_tree;bs=nt.nodes[0];out=nt.nodes[1]
            if problem=='multioutput':nt.nodes.new('ShaderNodeOutputMaterial')
            elif problem in ('volume','displacement'):nt.links.new(bs.outputs[0],out.inputs[problem.title()])
            elif problem in ('alpha','emission','subsurface'):
                name={'alpha':'Alpha','emission':'Emission Strength','subsurface':'Subsurface Weight'}[problem];bs.inputs[name].default_value=.5
            elif problem=='flags':m.cycles.use_transparent_shadow=False
            elif problem=='objectinfo':
                node=nt.nodes.new('ShaderNodeObjectInfo');nt.links.new(node.outputs['Color'],bs.inputs['Base Color'])
            elif problem=='inactive_output':out.is_active_output=False
            elif problem=='other_engine':out.target='EEVEE'
            else:nt.nodes.new('ShaderNodeGroup')
            owner=subject.VariantMaterials(data,[(values[0],),(m,)],bpy=native_api(data))
            with self.subTest(problem=problem),self.assertRaises(ValueError):owner.build()
            self.assertFalse(data.node_groups);self.assertEqual(len(data.materials),2);self.assertEqual(data.deletions,[])

    def test_branch_duplicate_AOV_is_not_masked_by_zero_mix_factor(self):
        data=Data();values=sources(data);node=values[1].node_tree.nodes.new('ShaderNodeOutputAOV');node.aov_name=subject.AOVS[1]
        with self.assertRaisesRegex(ValueError,'duplicate'):subject.VariantMaterials(data,[(values[0],),(values[1],)],bpy=native_api(data)).build()

    def test_probe_is_asset_free_and_returns_precise_failure_stage(self):
        data=Data()
        with redirect_stdout(io.StringIO()):result=subject._api_probe(native_api(data))
        self.assertTrue(result['native_api_supported']);self.assertTrue(result['no_assets'] and result['no_render'])
        self.assertFalse(data.materials or data.node_groups)
        data=Data();api=native_api(data);api.app.background=False
        with redirect_stdout(io.StringIO()):result=subject._api_probe(api)
        self.assertFalse(result['native_api_supported']);self.assertEqual(result['failing_stage'],'branch_0.context.preflight')
        self.assertFalse(result['synthetic_sources_preserved']);self.assertFalse(data.materials or data.node_groups)

    def test_native_depth_index_is_preserved_only_for_its_single_reserved_consumer(self):
        data=Data();values=sources(data)
        for m in values:
            nt=m.node_tree;camera=next(n for n in nt.nodes if n.type=='CAMERA')
            index=nt.nodes.new('ShaderNodeObjectInfo');subtract=nt.nodes.new('ShaderNodeMath');subtract.operation='SUBTRACT'
            nt.links.new(camera.outputs[0],subtract.inputs[0]);nt.links.new(index.outputs['Object Index'],subtract.inputs[1])
            z=next(n for n in nt.nodes if n.type=='OUTPUT_AOV' and n.aov_name==subject.AOVS[0])
            nt.links.new(subtract.outputs[0],z.inputs['Value'])
        owner=subject.VariantMaterials(data,[(values[0],),(values[1],)],bpy=native_api(data));owner.build()
        self.assertTrue(all(p['z_recipe']=='camera_minus_object_index' for p in owner.proof()['eligibility']))
        owner.close()
        nt=values[1].node_tree;index=next(n for n in nt.nodes if n.type=='OBJECT_INFO')
        nt.links.new(index.outputs['Object Index'],nt.nodes[0].inputs['Base Color'])
        with self.assertRaisesRegex(ValueError,'exactly its depth consumer'):subject.eligibility(values[1])

    def test_copy_keeps_image_IDs_and_packed_bytes_without_decoding_getters(self):
        class Image(ID):
            name='packed source';source='FILE';filepath='//original.png';alpha_mode='STRAIGHT';use_view_as_render=False
            is_dirty=is_multiview=is_stereo_3d=False
            colorspace_settings=NS(name='sRGB');packed_file=NS(data=b'unchanged packed bytes')
            @property
            def size(self):raise AssertionError('Image decoding getter called')
        data=Data();values=sources(data);image=Image()
        for m in values:
            node=m.node_tree.nodes.new('ShaderNodeTexImage');node.image=image
            m.node_tree.links.new(node.outputs['Color'],m.node_tree.nodes[0].inputs['Base Color'])
        owner=subject.VariantMaterials(data,[(values[0],),(values[1],)],bpy=native_api(data));owner.build()
        self.assertTrue(all(any(getattr(n,'image',None) is image for n in g.nodes) for g in owner.groups))
        owner.close();self.assertEqual(image.packed_file.data,b'unchanged packed bytes')

    def test_native_copy_properties_and_AOV_names_have_source_dest_proofs(self):
        data,values,owner=self.fixture();owner.build();proof=owner.proof()
        for row in proof['native_copy_proofs']:
            self.assertEqual(row['source_graph_sha256'],row['copy_graph_sha256'])
        self.assertFalse(proof['compiled_flags_observed'] or proof['coordinate_baking_verified'])
        self.assertEqual(len(proof['eligibility']),2)
        source_aov=next(n for n in values[0].node_tree.nodes if n.type=='OUTPUT_AOV')
        source_aov.aov_name='unexpected_changed_writer'
        with self.assertRaisesRegex(RuntimeError,'bookend'):owner.verify_sources()

    def test_frozen336_three_standard_node_whitelist_RED_candidate_exact_props_GREEN(self):
        raw=subprocess.check_output(['git','-C',str(HERE.parents[1]),'show',
            '336ffd4a1e02a32edd3f073d2fb207394b2a15e0:runtime/cataphract-fast-export-20261102/variant_materials.py'])
        namespace={'__file__':str(HERE/'variant_materials.py'),'__name__':'frozen336_standard_node_control'}
        exec(compile(raw,'frozen336_standard_node_control.py','exec'),namespace)
        for kind in ('ShaderNodeUVMap','ShaderNodeHueSaturation','ShaderNodeMapRange'):
            data=Data();values=sources(data);node=values[0].node_tree.nodes.new(kind)
            if node.type=='UVMAP':node.uv_map='Fitted_armor_lamellae';node.from_instancer=False
            if node.type=='MAP_RANGE':node.interpolation_type='STEPPED';node.clamp=False
            with self.assertRaisesRegex(ValueError,'Unsupported flat node'):namespace['eligibility'](values[0])
            subject.eligibility(values[0])
            before=subject.material_state(values[0])
            owner=subject.VariantMaterials(data,[(values[0],),(values[1],)],bpy=native_api(data));owner.build()
            copied=next(n for n in owner.groups[0].nodes if n.type==node.type)
            self.assertEqual(subject._props(copied,subject.NODE_PROPS),subject._props(node,subject.NODE_PROPS))
            self.assertEqual(subject.material_state(values[0]),before);owner.close()

    def test_instancer_uv_and_uninspected_map_modes_refuse_before_copy(self):
        for kind,prop,value in (('ShaderNodeUVMap','from_instancer',True),
                ('ShaderNodeMapRange','data_type','FLOAT_VECTOR'),('ShaderNodeMapRange','interpolation_type','UNINSPECTED'),
                ('ShaderNodeMapRange','clamp',1)):
            data=Data();values=sources(data);node=values[0].node_tree.nodes.new(kind);setattr(node,prop,value)
            owner=subject.VariantMaterials(data,[(values[0],),(values[1],)],bpy=native_api(data))
            with self.assertRaises(ValueError):owner.build()
            self.assertEqual(len(data.materials),2);self.assertFalse(data.node_groups or data.deletions)

    def test_native_API_synthetic_standard_node_fixture_uses_nondefaults_and_all_links(self):
        data=Data()
        with redirect_stdout(io.StringIO()):result=subject._api_probe(native_api(data))
        self.assertTrue(result['native_api_supported'],result)
        for fixture in result['synthetic_standard_node_fixture']:
            nodes={n['type']:n for n in fixture['nodes']}
            self.assertEqual(set(nodes),{'ShaderNodeUVMap','ShaderNodeHueSaturation','ShaderNodeMapRange'})
            self.assertEqual(nodes['ShaderNodeUVMap']['props']['uv_map'],'CAT_API_Nondefault_UV')
            self.assertFalse(nodes['ShaderNodeUVMap']['props']['from_instancer'])
            props=nodes['ShaderNodeMapRange']['props']
            self.assertEqual((props['data_type'],props['interpolation_type'],props['clamp']),('FLOAT','STEPPED',False))
            self.assertEqual(len(fixture['links']),4)
        self.assertFalse(data.materials or data.node_groups)

    def test_constant_and_shared_endpoint_team_keep_three_exact_named_outputs(self):
        for linked in (False,True):
            data=Data();values=sources(data)
            for material in values:
                tree=material.node_tree
                team=next(n for n in tree.nodes if n.type=='OUTPUT_AOV' and n.aov_name==subject.AOVS[1])
                if linked:
                    camera=next(n for n in tree.nodes if n.type=='CAMERA');tree.links.new(camera.outputs[0],team.inputs['Value'])
                else:team.inputs['Value'].default_value=0.
            owner=subject.VariantMaterials(data,[(values[0],),(values[1],)],bpy=native_api(data));owner.build()
            for group,proof in zip(owner.groups,owner.copy_proofs):
                self.assertEqual(proof['output_names'],['Shader','Team','Z'])
                self.assertEqual(proof['constant_team_promoted'],not linked)
                output=next(n for n in group.nodes if n.type=='GROUP_OUTPUT')
                self.assertEqual([s.name for s in output.inputs],['Shader','Team','Z'])
                a=subject._from(output.inputs['Team']);b=subject._from(output.inputs['Z'])
                self.assertEqual(a is b,linked)
                self.assertFalse(any(n.type=='OUTPUT_AOV' for n in group.nodes))
            self.assertTrue(all(not any(n.type in ('OUTPUT_AOV','OUTPUT_MATERIAL') for n in m.node_tree.nodes)
                for m in owner.materials[:2]))
            owner.close()

    def test_protected_ownership_change_refuses_before_owned_extra_user_clear(self):
        data,values,owner=self.fixture();owner.build();values[0].node_tree.use_extra_user=True
        with self.assertRaisesRegex(RuntimeError,'Protected Main ownership'):owner.close()
        self.assertEqual(data.deletions,[]);self.assertTrue(all(g.use_extra_user for g in owner.groups))

    def test_unknown_main_material_or_group_refuses_before_retention_clear_or_delete(self):
        for kind in ('material','group'):
            data,values,owner=self.fixture();owner.build()
            if kind=='material':data.materials.new('ForeignMainMaterial')
            else:data.node_groups.append(Tree(data,False))
            with self.assertRaisesRegex(RuntimeError,'protected, absent or duplicate'):owner.close()
            self.assertEqual(data.deletions,[]);self.assertTrue(all(g.use_extra_user for g in owner.groups))

    def test_failed_editor_restore_blocks_all_cleanup_and_retention_writes(self):
        data,values,owner=self.fixture();space=owner.bpy.data.screens[1].areas[0].spaces.active
        original_clear=space.path.clear
        def fail_restore():
            original_clear();space._tree=space.edit_tree=values[0].node_tree
        space.path.clear=fail_restore
        with self.assertRaisesRegex(RuntimeError,'not restored'):owner.build()
        self.assertFalse(owner.native_operations[0]['editor_restored'])
        with self.assertRaisesRegex(RuntimeError,'not restored'):owner.close()
        self.assertEqual(data.deletions,[]);self.assertTrue(owner.groups[0].use_extra_user)

    def test_source_and_hard_job_gates_precede_bpy_import_and_output(self):
        import assembly_probe
        events=[]
        def sources(ref):events.append('source');return {}
        def budget(token):events.append('job');raise RuntimeError('gate refused')
        raw=(HERE/'variant_materials.py').read_bytes().replace(b'\r\n',b'\n')
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory)/'out'
            argv=['blender','--','--source-ref','a'*40,'--start-token',str(Path(directory)/'START'),'--out',str(out)]
            with patch.object(subject.sys,'argv',argv),patch.object(assembly_probe,'committed_sources',side_effect=sources), \
                 patch.object(assembly_probe,'await_budget',side_effect=budget),patch.object(subject.subprocess,'check_output',side_effect=lambda args,**kwargs:(HERE.parents[1]/args[-1].partition(':')[2]).read_bytes().replace(b'\r\n',b'\n')), \
                 self.assertRaisesRegex(RuntimeError,'gate refused'):subject.main()
            self.assertFalse(out.exists())
        self.assertEqual(events,['source','job'])
        self.assertEqual(subject.validate_probe_budget(2*2**30),2*2**30)
        for value in (False,0,-1,2.*2**30,2*2**30+1):
            with self.subTest(value=value),self.assertRaisesRegex(RuntimeError,'2GiB'):subject.validate_probe_budget(value)

    def test_no_native_import_or_actor_render_at_module_import(self):
        tree=ast.parse((HERE/'variant_materials.py').read_text())
        self.assertFalse(any(alias.name.split('.')[0] in ('bpy','numpy','selective')
            for node in tree.body if isinstance(node,(ast.Import,ast.ImportFrom)) for alias in node.names))
        self.assertNotIn('bpy.ops', (HERE/'variant_materials.py').read_text())

    def test_cold_absolute_worker_entry_without_pythonpath_resolves_exact_shared_helper(self):
        for name in ('variant_materials.py','native_group_probe.py'):
            code=('import runpy,sys,json; n=runpy.run_path(sys.argv[1],run_name="cold_worker_probe"); '
                  'h=sys.modules["native_node_groups"]; '
                  'print(json.dumps({"helper":h.__file__,"bpy_imported":"bpy" in sys.modules}))')
            result=subprocess.run([sys.executable,'-I','-c',code,str(HERE/name)],cwd=HERE.parents[1],
                capture_output=True,text=True,check=True)
            import json
            record=json.loads(result.stdout)
            self.assertEqual(Path(record['helper']).resolve(),(HERE/'native_node_groups.py').resolve())
            self.assertFalse(record['bpy_imported'])


if __name__=='__main__':unittest.main()
