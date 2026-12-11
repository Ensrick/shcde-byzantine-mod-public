"""Authored by full_catalog_frontend; fake RNA graph tests, never native/GPU.

Only the graph ownership/routing transaction and pure numerical guards are
tested. Shader execution, actual EXR decoding and native cleanup are not faked
as evidence; Root owns that independent qualification and source review.
"""
import hashlib
from pathlib import Path
import sys
import struct
from types import SimpleNamespace as NS
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

HERE = Path(__file__).resolve().parent
if HERE.name == 'actor_split_source' and HERE.parent.name == 'cataphract-fast-export-20261102':
    FAST = HERE.parents[2]/'runtime/cataphract-fast-export-20261102'
elif HERE.name == 'cataphract-fast-export-20261102' and HERE.parent.name == 'runtime':
    FAST = HERE
else:
    raise RuntimeError('Test requires the known W candidate or FAST source location')
sys.path.insert(0, str(FAST))
sys.path.insert(0, str(HERE))
import actor_split_aov as subject
from hybrid_probe import shader_signature


class Identity:
    serial = 100

    def __init__(self):
        Identity.serial += 1
        self.pointer = Identity.serial

    def as_pointer(self): return self.pointer


class Socket(Identity):
    def __init__(self, node, name, output):
        super().__init__(); self.node=node;self.name=name;self.identifier=name
        self.default_value=0.;self.links=[];self.is_output=output
        self.enabled=True;self.is_unavailable=False

    @property
    def is_linked(self): return bool(self.links)


class Sockets:
    def __init__(self, node, names, output=False):
        self.items = [Socket(node,name,output) for name in names]

    def __iter__(self): return iter(self.items)
    def __len__(self): return len(self.items)
    def values(self): return list(self.items)
    def get(self, name, default=None):
        return next((s for s in self.items if s.name == name or s.identifier == name), default)
    def __getitem__(self, key):
        if isinstance(key, int): return self.items[key]
        result = self.get(key)
        if result is None: raise KeyError(key)
        return result


class Link(Identity):
    def __init__(self, source, target):
        super().__init__();self.from_node=source.node;self.from_socket=source
        self.to_node=target.node;self.to_socket=target;self.is_valid=True;self.is_muted=False


class Links:
    def __init__(self): self.items = []
    def __iter__(self): return iter(self.items)
    def __len__(self): return len(self.items)
    def new(self, source, target):
        # Blender input link limits replace its old incoming link.
        for old in list(target.links): self.remove(old)
        link = Link(source,target)
        self.items.append(link); source.links.append(link); target.links.append(link)
        return link
    def remove(self, link):
        self.items.remove(link); link.from_socket.links.remove(link); link.to_socket.links.remove(link)


class Node(Identity):
    types = {'ShaderNodeMath':'MATH', 'ShaderNodeOutputAOV':'OUTPUT_AOV',
             'ShaderNodeCameraData':'CAMERA', 'ShaderNodeObjectInfo':'OBJECT_INFO',
             'ShaderNodeBsdfPrincipled':'BSDF_PRINCIPLED', 'ShaderNodeOutputMaterial':'OUTPUT_MATERIAL',
             'ShaderNodeGroup':'GROUP', 'CompositorNodeOutputFile':'OUTPUT_FILE',
             'CompositorNodeRLayers':'R_LAYERS'}

    def __init__(self, kind, name):
        super().__init__(); self.bl_idname=kind; self.type=self.types[kind]; self.name=name
        self.label=''; self.mute=False; self.hide=False; self.use_clamp=False; self.location=(0.,0.)
        if self.type == 'MATH':
            self.operation='ADD'; ins=('Value','Value_001','Value_002'); outs=('Value',)
        elif self.type == 'OUTPUT_AOV':
            self.aov_name=''; ins=('Color','Value'); outs=()
        elif self.type == 'CAMERA': ins=(); outs=('View Vector','View Z Depth','View Distance')
        elif self.type == 'OBJECT_INFO': ins=(); outs=('Location','Color','Alpha','Object Index','Material Index','Random')
        elif self.type == 'BSDF_PRINCIPLED': ins=('Base Color','Roughness'); outs=('BSDF',)
        elif self.type == 'OUTPUT_MATERIAL': ins=('Surface','Volume','Displacement'); outs=()
        elif self.type == 'OUTPUT_FILE':
            self.format=NS(file_format='OPEN_EXR',color_mode='BW',color_depth='32',exr_codec='ZIP')
            self.base_path='';ins=();outs=()
        elif self.type == 'R_LAYERS':
            self.scene=None;self.layer='ViewLayer';ins=()
            outs=('Image','Depth','CAT_NATIVE_Z','CAT_NATIVE_TEAM','CAT_NATIVE_WEIGHT',*subject.PASSES.values())
        else: self.node_tree=None; ins=(); outs=()
        self.inputs=Sockets(self,ins); self.outputs=Sockets(self,outs,output=True)
        if self.type=='OUTPUT_FILE':self.file_slots=FileSlots(self)


class FileSlots:
    def __init__(self,node):self.node=node;self.items=[]
    def __iter__(self):return iter(self.items)
    def __len__(self):return len(self.items)
    def clear(self):self.items.clear();self.node.inputs.items.clear()
    def new(self,name):
        slot=NS(path=name);self.items.append(slot);self.node.inputs.items.append(Socket(self.node,name,False));return slot


class Nodes:
    def __init__(self, tree): self.tree=tree; self.items=[]
    def __iter__(self): return iter(self.items)
    def __len__(self): return len(self.items)
    def values(self): return list(self.items)
    def get(self, name, default=None): return next((n for n in self.items if n.name==name),default)
    def new(self, kind):
        node=Node(kind,kind+'.'+str(len(self.items))); self.items.append(node); return node
    def remove(self, node):
        for link in list(self.tree.links):
            if link.from_node is node or link.to_node is node: self.tree.links.remove(link)
        self.items.remove(node)


class Tree(Identity):
    def __init__(self):
        super().__init__(); self.links=Links(); self.nodes=Nodes(self);self.is_embedded_data=True


class Material(Identity):
    def __init__(self, name):
        super().__init__(); self.name=name; self.name_full=name; self.node_tree=Tree()
        self.use_nodes=True; self.library=None; self.cycles=NS(emission_sampling='AUTO')


class AOV(Identity):
    def __init__(self): super().__init__();self.name='';self.type='VALUE'


class AOVs:
    def __init__(self): self.items=[]
    def __iter__(self): return iter(self.items)
    def __len__(self): return len(self.items)
    def get(self, name, default=None): return next((a for a in self.items if a.name==name),default)
    def add(self):
        a=AOV(); self.items.append(a); return a
    def remove(self, a): self.items.remove(a)


class Injected(RuntimeError): pass


def fail_second_split_pass(view):
    """Raise after the second extra AOV has been returned and owned."""
    original=view.aovs.add;calls=[0]
    class FailingAOV(AOV):
        def __setattr__(self,key,value):
            if key=='type' and getattr(self,'armed',False):
                self.armed=False;raise Injected('extra pass setter')
            super().__setattr__(key,value)
    def add():
        calls[0]+=1
        if calls[0]!=2:return original()
        value=FailingAOV();value.armed=True;view.aovs.items.append(value);return value
    view.aovs.add=add


def material(name='owned'):
    m=Material(name); t=m.node_tree
    camera=t.nodes.new('ShaderNodeCameraData'); info=t.nodes.new('ShaderNodeObjectInfo')
    sub=t.nodes.new('ShaderNodeMath'); sub.name='CAT_Tile_Depth_Offset'; sub.operation='SUBTRACT'
    t.links.new(camera.outputs['View Z Depth'],sub.inputs[0]); t.links.new(info.outputs['Object Index'],sub.inputs[1])
    for name in ('CAT_NATIVE_Z','CAT_NATIVE_WEIGHT','CAT_NATIVE_TEAM'):
        n=t.nodes.new('ShaderNodeOutputAOV'); n.aov_name=name
        if name=='CAT_NATIVE_Z': t.links.new(sub.outputs[0],n.inputs['Value'])
        else: n.inputs['Value'].default_value=1. if name=='CAT_NATIVE_WEIGHT' else .25
    bsdf=t.nodes.new('ShaderNodeBsdfPrincipled'); out=t.nodes.new('ShaderNodeOutputMaterial')
    t.links.new(bsdf.outputs['BSDF'],out.inputs['Surface'])
    return m


def fixture():
    owned=material(); canonical=material('canonical'); view=Identity()
    view.aovs=AOVs();view.name='ViewLayer';view.update_render_passes=lambda:None
    for name in ('CAT_NATIVE_Z','CAT_NATIVE_WEIGHT','CAT_NATIVE_TEAM'):
        a=view.aovs.add(); a.name=name
    scene=Identity();scene.view_layers=[view];scene.use_nodes=True;scene.node_tree=Tree()
    tree=scene.node_tree;layer=tree.nodes.new('CompositorNodeRLayers');layer.scene=scene
    out=tree.nodes.new('CompositorNodeOutputFile');out.format.color_mode='RGBA'
    out.file_slots.new('rgba');tree.links.new(layer.outputs['Image'],out.inputs['rgba'])
    fields=tree.nodes.new('CompositorNodeOutputFile')
    for name,source in (('zaid','CAT_NATIVE_Z'),('team','CAT_NATIVE_TEAM'),('weight','CAT_NATIVE_WEIGHT')):
        fields.file_slots.new(name);tree.links.new(layer.outputs[source],fields.inputs[name])
    cap=NS(input=NS(working_ids={'materials':{owned.as_pointer():owned}},
                    loader=NS(materials={'canonical':canonical}),canonical_scene=Identity()),s=scene,
           out=out,fields=fields,scratch=Path('C:/fake-owned-scratch'),render_backend=None)
    cap.input.working_ids['scenes']={scene.as_pointer():scene}
    cap.tile_material=lambda *args:(owned,None)
    return cap,owned,canonical,view


def routes(m):
    return [(l.from_node.as_pointer(),l.from_socket.identifier,
             l.to_node.as_pointer(),l.to_socket.identifier) for l in m.node_tree.links]


def scalar_fields(z=29.2765, n=64):
    """Synthetic exact lattice only; no claim to execute a GPU shader."""
    z=np.full((2,2),z,np.float32); writes=np.full(z.shape,n,np.float64)
    scaled=z*128.; high=np.floor(scaled).astype(np.float32); low=(scaled-high).astype(np.float32)
    values={'aid':z,'hi':high,'lo':low,'weight':np.ones_like(z),'count':np.ones_like(z),
            'bad':((z<8)|(z>=np.float32(65.534))).astype(np.float32)}
    return {key:(value.astype(np.float64)*writes/64.).astype(np.float32) for key,value in values.items()}


def fake_scalar_header(width=2, height=2):
    """Valid header metadata only; not an EXR payload or decoder oracle."""
    def attr(name,kind,value):return name+b'\0'+kind+b'\0'+struct.pack('<I',len(value))+value
    box=struct.pack('<4i',0,0,width-1,height-1)
    channel=b'Value\0'+struct.pack('<iB3xii',2,0,1,1)+b'\0'
    return (b'\x76\x2f\x31\x01\x02\x00\x00\x00'+attr(b'dataWindow',b'box2i',box)
            +attr(b'displayWindow',b'box2i',box)+attr(b'channels',b'chlist',channel)
            +attr(b'compression',b'compression',b'\x03')+b'\0')


class GraphTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.cap,self.m,self.canonical,self.view=fixture()
        self.scope=subject.ActorSplitAOVScope(self.cap,np,Path(self.tmp.name),lambda:None)
        self.scope.install()

    def aov(self, name):
        return next(n for n in self.m.node_tree.nodes if n.type=='OUTPUT_AOV' and n.aov_name==name)

    def test_exact_owned_material_only_foreign_and_canonical_refuse_before_writes(self):
        forged=material('foreign_pointer_wrapper');forged.pointer=self.m.pointer
        for candidate in (self.canonical,material('foreign'),forged):
            with self.subTest(name=candidate.name):
                signature=shader_signature(candidate); nodes=list(candidate.node_tree.nodes)
                with self.assertRaises((RuntimeError,ValueError)): self.scope.instrument(candidate)
                self.assertEqual(list(candidate.node_tree.nodes),nodes)
                self.assertEqual(shader_signature(candidate),signature)

    def test_install_refuses_foreign_or_canonical_scene_before_allocations(self):
        for canonical in (False,True):
            cap,_,_,view=fixture();nodes=list(cap.s.node_tree.nodes);passes=list(view.aovs)
            if canonical:cap.input.canonical_scene=cap.s
            else:cap.input.working_ids['scenes'].clear()
            scope=subject.ActorSplitAOVScope(cap,np,Path(self.tmp.name),lambda:None)
            with self.subTest(canonical=canonical),self.assertRaises(RuntimeError):scope.install()
            self.assertEqual(list(cap.s.node_tree.nodes),nodes);self.assertEqual(list(view.aovs),passes)

    def test_original_aid_team_weight_pbr_routes_are_preserved_while_split_is_added(self):
        original_nodes=list(self.m.node_tree.nodes); original_links=list(self.m.node_tree.links)
        original_aid_link=self.aov('CAT_NATIVE_Z').inputs['Value'].links[0]
        canonical_sig=shader_signature(self.canonical)
        self.scope.instrument(self.m); self.scope.verify()
        self.assertTrue(all(n in list(self.m.node_tree.nodes) for n in original_nodes))
        self.assertTrue(all(l in list(self.m.node_tree.links) for l in original_links))
        self.assertIs(self.aov('CAT_NATIVE_Z').inputs['Value'].links[0],original_aid_link)
        self.assertEqual(self.aov('CAT_NATIVE_WEIGHT').inputs['Value'].default_value,1.)
        added=[n for n in self.m.node_tree.nodes if n not in original_nodes]
        self.assertEqual(len([n for n in added if n.type=='OUTPUT_AOV']),4)
        self.assertEqual(shader_signature(self.canonical),canonical_sig)

    def test_existing_duplicate_and_nested_native_writer_refuse(self):
        for nested in (False,True):
            cap,m,_,_=fixture(); t=m.node_tree
            if nested:
                group=t.nodes.new('ShaderNodeGroup'); group.node_tree=Tree(); t=group.node_tree
            extra=t.nodes.new('ShaderNodeOutputAOV'); extra.aov_name='CAT_NATIVE_Z'
            scope=subject.ActorSplitAOVScope(cap,np,Path(self.tmp.name),lambda:None)
            scope.install()
            before=shader_signature(m)
            with self.subTest(nested=nested),self.assertRaises((RuntimeError,ValueError)): scope.instrument(m)
            self.assertEqual(shader_signature(m),before)

    def test_nonliteral_or_changed_weight_refuses_without_graph_changes(self):
        for linked in (False,True):
            cap,m,_,_=fixture(); weight=next(n for n in m.node_tree.nodes if n.type=='OUTPUT_AOV' and n.aov_name=='CAT_NATIVE_WEIGHT')
            if linked:
                sub=m.node_tree.nodes.get('CAT_Tile_Depth_Offset');m.node_tree.links.new(sub.outputs[0],weight.inputs['Value'])
            else: weight.inputs['Value'].default_value=.5
            scope=subject.ActorSplitAOVScope(cap,np,Path(self.tmp.name),lambda:None);scope.install();before=shader_signature(m)
            with self.subTest(linked=linked),self.assertRaises((RuntimeError,ValueError)): scope.instrument(m)
            self.assertEqual(shader_signature(m),before)

    def test_incorrect_original_depth_offset_route_refuses(self):
        sub=self.m.node_tree.nodes.get('CAT_Tile_Depth_Offset');sub.operation='ADD'
        before=shader_signature(self.m)
        with self.assertRaises((RuntimeError,ValueError)): self.scope.instrument(self.m)
        self.assertEqual(shader_signature(self.m),before)

    def test_original_shader_mutation_is_detected(self):
        self.scope.instrument(self.m)
        bsdf=next(n for n in self.m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        bsdf.inputs['Roughness'].default_value=.8
        with self.assertRaises((RuntimeError,ValueError)): self.scope.verify()

    def test_exact_added_nodes_passes_cleanup_preserves_original_callable(self):
        signature=shader_signature(self.m); original_nodes=list(self.m.node_tree.nodes)
        original_routes=routes(self.m);original_passes=[a for a in self.view.aovs if a.name not in subject.PASSES.values()]
        original_compositor=[n for n in self.cap.s.node_tree.nodes if n is not self.scope.output]
        original_callable=self.cap.tile_material
        self.scope.instrument(self.m);self.scope.verify();self.scope.close()
        self.assertEqual(list(self.m.node_tree.nodes),original_nodes)
        self.assertEqual(routes(self.m),original_routes)
        self.assertEqual(shader_signature(self.m),signature)
        self.assertEqual(list(self.view.aovs),original_passes)
        self.assertEqual(list(self.cap.s.node_tree.nodes),original_compositor)
        self.assertIs(self.cap.tile_material,original_callable)

    def test_backend_must_be_released_before_removing_added_graph(self):
        self.scope.instrument(self.m);nodes=list(self.m.node_tree.nodes);passes=list(self.view.aovs)
        self.cap.render_backend=object()
        with self.assertRaises((RuntimeError,ValueError)):self.scope.close()
        self.assertEqual(list(self.m.node_tree.nodes),nodes);self.assertEqual(list(self.view.aovs),passes)
        self.cap.render_backend=None;self.scope.close()


class ScalarFlowTests(unittest.TestCase):
    """EXR decode is explicitly fake; actual numeric analyzer/archive are used."""
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.cap,self.m,_,_=fixture()
        self.cap.scratch=self.root/'scratch';self.cap.scratch.mkdir()
        self.cap._pool_module=NS(bpy=NS(data=NS(images=[])))
        self.cap._owned_field=lambda name:self.cap.scratch/('current_'+name+'_0001.exr')
        self.scope=subject.ActorSplitAOVScope(self.cap,np,self.root,lambda:None);self.scope.install();self.scope.instrument(self.m)
        self.plan=NS(width=2,height=2,pixels=4)

    def read(self, values, *, direct=None):
        lookup={}
        extent = (self.plan.width, self.plan.height)
        for name in ('rgba','zaid','team','weight','split_hi','split_lo','split_count','split_bad'):
            p=self.cap._owned_field(name);p.write_bytes(fake_scalar_header(*extent))
            key={'zaid':'aid','split_hi':'hi','split_lo':'lo','split_count':'count','split_bad':'bad'}.get(name,name)
            if key in values:lookup[str(p)]=values[key]
        class FakeReader:
            def __init__(self,*args,**kwargs):pass
            def read_scalar(self,path,actual_extent):
                assert actual_extent == extent
                value=lookup.pop(str(path));path.unlink();return value
        direct=direct or NS(aid=values['aid'],weight=values['weight'])
        with patch.dict(sys.modules,{'buffers':NS(NativeFieldReader=FakeReader)}):
            return self.scope.read_job(0,self.plan,direct)

    def test_actual_analyzer_accepts_synthetic_exact_fields_and_retires_fake_files(self):
        row=self.read(scalar_fields())
        self.assertTrue(row['arithmetic_valid']);self.assertTrue(row['count_equals_weight'])
        self.assertEqual(row['maximum_writes'],64);self.assertEqual(row['refused_rows'],[])
        self.assertIsNotNone(row['mean_sha256']);self.assertFalse(row['raw_RGBA_and_Team_decoded'])
        self.assertEqual(list(self.cap.scratch.iterdir()),[])
        self.assertEqual(set(row['archive']['arrays']),{'aid','weight','hi','lo','bad'})

    def test_out_of_range_fields_preserve_numeric_evidence_and_refuse_reconstruction(self):
        row=self.read(scalar_fields(80.2765))
        self.assertFalse(row['arithmetic_valid']);self.assertIsNone(row['mean_sha256'])
        self.assertEqual(len(row['refused_rows']),2)
        self.assertTrue((self.root/row['archive']['file']).is_file())

    def wide_fields(self):
        self.plan = NS(width=1536, height=2, pixels=3072)
        first, second = scalar_fields(29.2765), scalar_fields(30.8125)
        return {name: np.concatenate((np.tile(value, (1, 512)),
                                      np.tile(second[name], (1, 256))), axis=1)
                for name, value in first.items()}

    def test_original_film_width_preserves_full_mean_digest(self):
        values = self.wide_fields()
        row = self.read(values)
        expected = np.concatenate((np.full((2, 1024), np.float32(29.2765), np.float64),
                                   np.full((2, 512), np.float32(30.8125), np.float64)), axis=1)
        self.assertTrue(row['arithmetic_valid'])
        self.assertEqual(row['covered_pixels'], self.plan.pixels)
        self.assertEqual(row['uncovered_pixels'], 0)
        self.assertEqual(row['analysis_chunk_pixels'], 1024)
        self.assertEqual(row['mean_sha256'], hashlib.sha256(expected.tobytes()).hexdigest())

    def test_invalid_second_chunk_of_wide_row_is_detected(self):
        values = self.wide_fields()
        values['bad'][1, 1210] = 1.
        row = self.read(values)
        self.assertFalse(row['arithmetic_valid'])
        self.assertIsNone(row['mean_sha256'])
        self.assertEqual(len(row['refused_rows']), 1)
        refusal, = row['refused_rows']
        self.assertEqual((refusal['row'], refusal['column'], refusal['width']), (1, 1024, 512))
        self.assertIn('range witness', refusal['error'])

    def test_count_mismatch_is_archived_before_refusal(self):
        values=scalar_fields();values['count']=np.zeros((2,2),np.float32)
        with self.assertRaisesRegex(RuntimeError,'Count/W mismatch'):self.read(values)
        self.assertEqual(len(self.scope.rows),1);row=self.scope.rows[0]
        self.assertFalse(row['count_equals_weight']);self.assertFalse(row['arithmetic_valid'])
        self.assertIn('count',row['archive']['arrays'])


class FailureCleanupTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.out=Path(self.tmp.name)

    def assert_restored(self,cap,m,view,baseline):
        self.assertEqual(shader_signature(m),baseline['shader'])
        self.assertEqual(list(cap.s.node_tree.nodes),baseline['nodes'])
        self.assertEqual(list(view.aovs),baseline['passes'])
        self.assertIs(next(n for n in m.node_tree.nodes if n.type=='OUTPUT_AOV' and n.aov_name=='CAT_NATIVE_Z')
                      .inputs['Value'].links[0],baseline['z_link'])

    @staticmethod
    def baseline(cap,m,view):
        return dict(shader=shader_signature(m),nodes=list(cap.s.node_tree.nodes),passes=list(view.aovs),
            z_link=next(n for n in m.node_tree.nodes if n.type=='OUTPUT_AOV' and n.aov_name=='CAT_NATIVE_Z').inputs['Value'].links[0])

    def test_partial_pass_setter_failure_retires_exact_created_passes(self):
        cap,m,_,view=fixture();before=self.baseline(cap,m,view);fail_second_split_pass(view)
        scope=subject.ActorSplitAOVScope(cap,np,self.out,lambda:None)
        with self.assertRaisesRegex(Injected,'pass setter'):scope.install()
        self.assertEqual(len(scope.aovs),2);self.assertEqual(len(view.aovs),5)
        self.assertTrue(scope.close()['complete']);self.assert_restored(cap,m,view,before)

    def test_failed_initial_scene_admission_close_is_noop(self):
        cap,m,_,view=fixture();before=self.baseline(cap,m,view);updates=[]
        view.update_render_passes=lambda:updates.append('update')
        cap.input.working_ids['scenes'].clear()
        scope=subject.ActorSplitAOVScope(cap,np,self.out,lambda:None)
        with self.assertRaisesRegex(RuntimeError,'Only the exact owned'):scope.install()
        self.assertTrue(scope.close()['complete'])
        self.assertEqual(updates,[])
        self.assert_restored(cap,m,view,before)

    def test_partial_install_foreign_drift_refuses_before_any_deletion_or_update(self):
        for changed in ('scene','tree','view','pass','output'):
            with self.subTest(changed=changed):
                cap,m,_,view=fixture();original_tree=cap.s.node_tree;updates=[]
                view.update_render_passes=lambda:updates.append('update')
                scope=subject.ActorSplitAOVScope(cap,np,self.out,lambda:None)
                if changed=='output':
                    original_new=original_tree.links.new
                    def failed_link(*args):raise Injected('output link')
                    original_tree.links.new=failed_link
                else:fail_second_split_pass(view)
                with self.assertRaises(Injected):scope.install()
                if changed=='scene':
                    foreign=Identity();foreign.view_layers=cap.s.view_layers;foreign.node_tree=original_tree
                    foreign.use_nodes=True;cap.s=foreign
                elif changed=='tree':cap.s.node_tree=Tree()
                elif changed=='view':
                    foreign=Identity();foreign.aovs=view.aovs;foreign.name=view.name
                    foreign.update_render_passes=view.update_render_passes;cap.s.view_layers=[foreign]
                elif changed=='pass':
                    held=scope.aovs[0];index=view.aovs.items.index(held)
                    foreign=AOV();foreign.name=held.name;foreign.type=held.type;view.aovs.items[index]=foreign
                else:
                    original_tree.links.new=original_new
                    original_tree.nodes.remove(scope.output);original_tree.nodes.new('CompositorNodeOutputFile')
                before_nodes=list(original_tree.nodes);before_passes=list(view.aovs);before_updates=list(updates)
                error=None
                try:scope.close()
                except BaseException as exc:error=exc
                self.assertEqual(list(original_tree.nodes),before_nodes,'Refusal must preserve every existing compositor node')
                self.assertEqual(list(view.aovs),before_passes,'All held pass identities must preflight before any removal')
                self.assertEqual(updates,before_updates,'Refusal cannot update a foreign or incomplete context')
                self.assertIsInstance(error,RuntimeError)

    def test_partial_node_and_link_failure_retire_only_owned_additions(self):
        for kind in ('node','link'):
            with self.subTest(kind=kind):
                cap,m,_,view=fixture();before=self.baseline(cap,m,view)
                scope=subject.ActorSplitAOVScope(cap,np,self.out,lambda:None);scope.install()
                collection=m.node_tree.nodes if kind=='node' else m.node_tree.links
                original=collection.new;calls=[0]
                def new(*args,**kwargs):
                    calls[0]+=1
                    if calls[0]==3:raise Injected(kind+' allocation/link')
                    return original(*args,**kwargs)
                collection.new=new
                with self.assertRaises(Injected):scope.instrument(m)
                entry=scope.entries[m.as_pointer()]
                self.assertFalse(entry['complete']);self.assertGreater(len(entry['nodes']),0)
                self.assertTrue(scope.close()['complete']);self.assert_restored(cap,m,view,before)

    def diagnostic_base(self,*,live_backend=False):
        instances=[];case=self
        class Base:
            def __init__(self):
                cap,self.material,_,self.view=fixture();self.__dict__.update(cap.__dict__)
                self.baseline=case.baseline(self,self.material,self.view);self.base_closes=0;instances.append(self)
                fail_second_split_pass(self.view)
                if live_backend:self.render_backend=object()
            def tile_material(self,*args,**kwargs):return self.material,None
            def close(self):
                case.assert_restored(self,self.material,self.view,self.baseline)
                self.base_closes+=1;return dict(complete=True)
        factory=subject.SplitPoolFactory(lambda *,resident:Base,np,self.out,lambda:None)
        return factory(resident=False),instances

    def test_actual_subclass_constructor_failure_unwinds_before_base_close(self):
        pool,instances=self.diagnostic_base()
        with self.assertRaisesRegex(Injected,'pass setter'):pool()
        self.assertEqual(len(instances),1);instance=instances[0]
        self.assertEqual(instance.base_closes,1)
        self.assertTrue(instance.split_aov_cleanup['complete'])
        self.assert_restored(instance,instance.material,instance.view,instance.baseline)

    def test_actual_subclass_initial_admission_failure_does_not_update_or_remove(self):
        instances=[];case=self
        class Base:
            def __init__(self):
                cap,self.material,_,self.view=fixture();self.__dict__.update(cap.__dict__)
                self.before=case.baseline(self,self.material,self.view);self.base_closes=0;self.updates=[]
                self.view.update_render_passes=lambda:self.updates.append('update')
                self.input.working_ids['scenes'].clear();instances.append(self)
            def close(self):self.base_closes+=1;return dict(complete=True)
        factory=subject.SplitPoolFactory(lambda *,resident:Base,np,self.out,lambda:None)
        with self.assertRaisesRegex(RuntimeError,'Only the exact owned'):factory(resident=False)()
        self.assertEqual(len(instances),1);instance=instances[0]
        self.assertEqual(instance.updates,[]);self.assertEqual(instance.base_closes,1)
        self.assert_restored(instance,instance.material,instance.view,instance.before)

    def test_constructor_preserves_primary_and_live_backend_cleanup_failure(self):
        pool,instances=self.diagnostic_base(live_backend=True)
        with self.assertRaises(BaseExceptionGroup) as caught:pool()
        self.assertEqual(len(caught.exception.exceptions),2)
        self.assertIsInstance(caught.exception.exceptions[0],Injected)
        self.assertRegex(str(caught.exception.exceptions[1]),'backend closure')
        instance=instances[0]
        self.assertEqual(instance.base_closes,0)
        self.assertEqual(len(instance.view.aovs),5)  # Refusal made no partial deletion.
        self.assertEqual(shader_signature(instance.material),instance.baseline['shader'])
        instance.render_backend=None;instance.close()
        self.assertEqual(instance.base_closes,1)
        self.assert_restored(instance,instance.material,instance.view,instance.baseline)


if __name__=='__main__': unittest.main()
