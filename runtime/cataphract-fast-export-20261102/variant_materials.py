"""Two-choice opaque one-slot material-union prototype, never a pool override.

Native Material.copy and qualified public node.group_make own graph copying.
There is no embedded NodeTree.copy or manual RNA graph-copy fallback. The asset-free
command-line probe requires committed sources and a <=2GiB START Job first.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
from frozen_packed_payload import packed_digest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(HERE))
import native_node_groups as native
AOVS = ("CAT_NATIVE_Z", "CAT_NATIVE_TEAM", "CAT_NATIVE_WEIGHT")
ALLOWED = {"BSDF_PRINCIPLED", "TEX_IMAGE", "NORMAL_MAP", "BUMP", "RGB", "VALUE", "MIX_RGB",
           "MATH", "VECT_MATH", "RGBTOBW", "SEPRGB", "SEPARATE_COLOR", "COMBINE_COLOR",
           "MAPPING", "TEX_COORD", "UVMAP", "HUE_SAT", "MAP_RANGE", "ATTRIBUTE", "CAMERA", "OBJECT_INFO", "REROUTE",
           "OUTPUT_MATERIAL", "OUTPUT_AOV"}
NODE_PROPS = ("operation", "blend_type", "data_type", "mode", "space", "uv_map", "interpolation",
              "extension", "projection", "projection_blend", "distribution", "subsurface_method",
              "attribute_type", "attribute_name", "from_instancer", "vector_type", "invert",
              "use_clamp", "clamp", "interpolation_type", "mute", "target", "is_active_output", "aov_name")
MAT_PROPS = ("use_nodes", "use_backface_culling", "surface_render_method", "displacement_method",
             "use_transparency_overlap", "pass_index")
CYCLE_PROPS = ("use_transparent_shadow", "emission_sampling", "displacement_method", "volume_sampling",
               "homogeneous_volume", "volume_interpolation")


def _value(value):
    if value is None or type(value) in (str, bool, int): return value
    if isinstance(value, float):
        if not math.isfinite(value): raise ValueError("Nonfinite material value")
        return value
    return [_value(v) for v in value]


def _props(owner, names):
    return {name:_value(getattr(owner, name)) for name in names if hasattr(owner, name)}


def _image(image):
    if image is None: return None
    packed = image.packed_file
    return dict(pointer=image.as_pointer(), name=image.name, source=image.source, filepath=image.filepath,
        colorspace=image.colorspace_settings.name, alpha_mode=image.alpha_mode,
        use_view_as_render=bool(image.use_view_as_render), dirty=bool(image.is_dirty),
        packed_sha256=packed_digest(image, packed) if packed else None)


def tree_state(tree):
    """Bounded read-only proof; never acquire Image.size/channels/pixels buffers."""
    if len(tree.nodes) > 400 or len(tree.links) > 1200: raise ValueError("Prototype graph exceeds bounded capacity")
    nodes = []
    for node in tree.nodes:
        mapping = getattr(node, "texture_mapping", None)
        nodes.append(dict(name=node.name, type=node.bl_idname, props=_props(node,NODE_PROPS),
            inputs=[(s.identifier,_value(getattr(s,"default_value",None))) for s in node.inputs],
            outputs=[(s.identifier,_value(getattr(s,"default_value",None))) for s in node.outputs],
            image=_image(getattr(node,"image",None)),
            coordinate_object=getattr(node,"object",None).as_pointer() if getattr(node,"object",None) else None,
            texture_mapping=_props(mapping,("translation","rotation","scale","use_min","use_max","min","max",
                "vector_type","mapping_x","mapping_y","mapping_z")) if mapping else None))
    return dict(nodes=nodes, links=sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in tree.links))


def material_state(material):
    return dict(settings=_props(material,MAT_PROPS), cycles=_props(material.cycles,CYCLE_PROPS),
                tree=tree_state(material.node_tree))


def tuple_key(materials):
    if len(materials) != 1 or materials[0] is None: raise ValueError("First prototype requires one non-null material slot")
    pointer = materials[0].as_pointer()
    if type(pointer) is not int or pointer <= 0: raise ValueError("Live material identity required")
    return (pointer,)


def selector_value(index):
    if type(index) is not int or index not in (0,1): raise ValueError("Two exact integer variant IDs only")
    return index/16


def validate_probe_budget(value):
    if type(value) is not int or not 0<value<=2*2**30:
        raise RuntimeError("API probe requires at most2GiB hard Job")
    return value


def _from(socket):
    if len(socket.links) > 1: raise ValueError("Multiple source links unsupported")
    return socket.links[0].from_socket if socket.links else None


def _z_recipe(socket):
    source = _from(socket)
    if source is None: raise ValueError("Native depth must retain its camera expression")
    if source.node.type == "CAMERA" and source.name == "View Z Depth": return ("camera",None)
    node = source.node
    if node.type != "MATH" or node.operation != "SUBTRACT" or node.use_clamp:
        raise ValueError("Unsupported native depth expression")
    a,b = _from(node.inputs[0]),_from(node.inputs[1])
    if (a is None or b is None or a.node.type != "CAMERA" or a.name != "View Z Depth"
            or b.node.type != "OBJECT_INFO" or b.name != "Object Index"):
        raise ValueError("Native depth offset must be camera depth minus reserved Object Index")
    if len(b.links)!=1 or b.links[0].to_node.as_pointer()!=node.as_pointer() or b.links[0].to_socket!=node.inputs[1]:
        raise ValueError("Reserved depth Object Index must have exactly its depth consumer")
    return ("camera_minus_object_index",b.node)


def eligibility(material):
    if not material.use_nodes or material.node_tree is None: raise ValueError("Original node PBR required")
    tree = material.node_tree
    if getattr(tree,"animation_data",None): raise ValueError("Animated shader tree unsupported")
    if len(tree.interface.items_tree):raise ValueError("Preexisting material-tree interface unsupported")
    outputs = [n for n in tree.nodes if n.type == "OUTPUT_MATERIAL"]
    if len(outputs) != 1: raise ValueError("Exactly one original material output required")
    output = outputs[0]
    if not output.is_active_output or output.target not in ("ALL","CYCLES"):
        raise ValueError("One active Cycles material output required")
    if _from(output.inputs["Volume"]) or _from(output.inputs["Displacement"]):
        raise ValueError("Volume/displacement unsupported in opaque prototype")
    surface = _from(output.inputs["Surface"])
    if surface is None or surface.node.type != "BSDF_PRINCIPLED":
        raise ValueError("First prototype requires one direct Principled surface")
    aovs = {}
    for node in tree.nodes:
        if node.type not in ALLOWED or getattr(node,"mute",False): raise ValueError("Unsupported flat node: "+node.bl_idname)
        if node.type == "OUTPUT_AOV":
            if node.aov_name not in AOVS or node.aov_name in aovs: raise ValueError("Unknown/duplicate branch AOV writer")
            aovs[node.aov_name] = node
        if node.type == "BSDF_PRINCIPLED":
            for name,required in (("Alpha",1.),("Subsurface Weight",0.),("Emission Strength",0.)):
                socket = node.inputs[name]
                if socket.links or socket.default_value != required: raise ValueError("Non-opaque/emissive/subsurface closure unsupported: "+name)
        if node.type == "TEX_COORD" and getattr(node,"object",None) and node.outputs["Object"].is_linked:
            raise ValueError("Explicit source coordinate frames must already be baked")
        if node.type == "ATTRIBUTE" and node.attribute_type != "GEOMETRY": raise ValueError("Object/instancer attributes unsupported")
        if node.type == "UVMAP" and node.from_instancer:
            raise ValueError("Instancer UV maps unsupported; original mesh UV required")
        if node.type == "MAP_RANGE" and (node.data_type != "FLOAT" or type(node.clamp) is not bool
                or node.interpolation_type not in ("LINEAR","STEPPED","SMOOTHSTEP","SMOOTHERSTEP")):
            raise ValueError("Only inspected scalar Map Range modes/clamp supported")
        image = getattr(node,"image",None)
        if image and (image.source != "FILE" or image.packed_file is None or image.is_dirty
                      or getattr(image,"is_multiview",True) or getattr(image,"is_stereo_3d",True)):
            raise ValueError("Only clean packed static single-view image references supported")
    if set(aovs) != set(AOVS): raise ValueError("Exactly the three native branch AOVs required")
    weight = aovs[AOVS[2]].inputs["Value"]
    if weight.links or weight.default_value != 1: raise ValueError("Native weight must remain constant1")
    recipe,index_node = _z_recipe(aovs[AOVS[0]].inputs["Value"])
    for node in tree.nodes:
        if node.type == "OBJECT_INFO":
            if any(s.is_linked and not (index_node is not None and node.as_pointer() == index_node.as_pointer()
                                       and s.name == "Object Index") for s in node.outputs):
                raise ValueError("Unrecognized original linked Object Info")
    return dict(output=output, aovs=aovs, z_recipe=recipe,
        flags=dict(transparent=False,emission=False,bssrdf=False,volume=False,displacement=False),
        compiled_flags_observed=False)


class VariantMaterials:
    """One owned two-branch prototype; callers retain all actor/pool ownership."""
    def __init__(self, data, choices, *, bpy=None, on_stage=None):
        self.bpy=bpy
        self.data, self.choices = data, tuple(tuple(c) for c in choices)
        if len(self.choices) != 2: raise ValueError("Exactly two original full material tuples required")
        self.keys = tuple(tuple_key(c) for c in self.choices)
        if len(set(self.keys)) != 2: raise ValueError("Two distinct original material choices required")
        self.on_stage = on_stage or (lambda stage:None)
        self.stage = "initialization"
        self.original_materials = {m.as_pointer() for m in data.materials}
        self.original_groups = {g.as_pointer() for g in data.node_groups}
        protected_trees=[m.node_tree for m in data.materials if m.node_tree]+list(data.node_groups)
        self.original_trees={tree.as_pointer() for tree in protected_trees}
        self.original_nodes={node.as_pointer() for tree in protected_trees for node in tree.nodes}
        self.materials, self.groups, self.copy_proofs = [], [], []
        self.unclassified_copies, self.used = [], False
        self.sources = [c[0] for c in self.choices]
        self.before = [material_state(m) for m in self.sources]
        self.source_lifecycle = [(m.as_pointer(),m.name,m.node_tree.as_pointer(),bool(m.use_fake_user)) for m in self.sources]
        self.eligibility_proof = []
        self.material = None
        self.native_operations=[]
        self.original_ownership=native.ownership_state(data)

    def _stage(self, value):
        self.stage=value;self.on_stage(value)

    def index(self, materials):
        key=tuple_key(materials)
        if key not in self.keys: raise ValueError("Material tuple is absent from the exact selector table")
        return self.keys.index(key)

    def verify_sources(self):
        lifecycle=[(m.as_pointer(),m.name,m.node_tree.as_pointer(),bool(m.use_fake_user)) for m in self.sources]
        if lifecycle!=self.source_lifecycle or [material_state(m) for m in self.sources] != self.before:
            raise RuntimeError("Original shader/image bookend changed")

    def _copy_material(self,source,stage):
        self._stage(stage);material=source.copy()
        pointer=material.as_pointer()
        if pointer in self.original_materials or pointer not in {m.as_pointer() for m in self.data.materials}:
            self.unclassified_copies.append(pointer)
            raise RuntimeError("Native material copy did not return a new owned ID")
        self.materials.append(material);material.use_fake_user=False
        if (material.node_tree.as_pointer() in self.original_trees or
                {n.as_pointer() for n in material.node_tree.nodes}&self.original_nodes):
            raise RuntimeError("Native material copy aliased protected original tree/nodes")
        if material_state(material)!=material_state(source):raise RuntimeError("Native material copy changed original settings/graph")
        return material

    def _branch(self, material, index):
        if self.bpy is None:
            import bpy
            self.bpy=bpy
        if self.bpy.data!=self.data:raise RuntimeError("Native API Main differs from owned material Main")
        carrier=self._copy_material(material,"branch_"+str(index)+".native_material_copy")
        tree=carrier.node_tree;before=tree_state(tree)
        graph_hash=hashlib.sha256(json.dumps(before,sort_keys=True).encode("utf-8")).hexdigest()
        info=eligibility(carrier);shader=_from(info["output"].inputs["Surface"])
        team=info["aovs"][AOVS[1]].inputs["Value"];team_from=_from(team)
        z_from=_from(info["aovs"][AOVS[0]].inputs["Value"])
        constant_team=team_from is None
        if constant_team:
            value=tree.nodes.new("ShaderNodeValue");value.outputs[0].default_value=team.default_value
            tree.links.new(value.outputs[0],team);team_from=value.outputs[0]
        operation={};self.native_operations.append(operation)
        self._stage("branch_"+str(index)+".context.preflight")
        group=native.make_group(self.bpy,carrier,graph=sys.modules[__name__],tracked_groups=self.groups,
            proof=operation,on_stage=lambda stage:self._stage("branch_"+str(index)+"."+stage))
        self._stage("branch_"+str(index)+".group_interface")
        # All three endpoints remain the exact native moved socket identities.
        # Rebuild only this finite public output interface, allowing Team and Z
        # to share an original endpoint without losing deterministic port names.
        for node in list(group.nodes):
            if node.type in ("GROUP_INPUT","GROUP_OUTPUT"):group.nodes.remove(node)
        for item in list(group.interface.items_tree):group.interface.remove(item)
        for name,kind in (("Shader","NodeSocketShader"),("Team","NodeSocketFloat"),("Z","NodeSocketFloat")):
            group.interface.new_socket(name=name,in_out="OUTPUT",socket_type=kind)
        output=group.nodes.new("NodeGroupOutput");output.is_active_output=True
        for name,socket in (("Shader",shader),("Team",team_from),("Z",z_from)):
            group.links.new(socket,output.inputs[name])
        for node in list(tree.nodes):
            if node.type in ("OUTPUT_AOV","OUTPUT_MATERIAL"):tree.nodes.remove(node)
        if any(n.type in ("OUTPUT_AOV","OUTPUT_MATERIAL") for n in group.nodes):
            raise RuntimeError("Branch AOV/material writer survived native grouping")
        self.copy_proofs.append(dict(source_tree=material.node_tree.as_pointer(),copy_tree=tree.as_pointer(),
            group_tree=group.as_pointer(),standalone=True,source_graph_sha256=graph_hash,
            copy_graph_sha256=graph_hash,graph_equal_before_conversion=True,native_material_ID_copy=True,
            native_group_make=True,constant_team_promoted=constant_team,operation=operation,
            output_names=[s.name for s in group.interface.items_tree if s.item_type=="SOCKET" and s.in_out=="OUTPUT"]))
        self.verify_sources();return group

    def build(self):
        if self.used: raise RuntimeError("Prototype build is single-use")
        self.used=True
        self._stage("eligibility")
        infos=[eligibility(m) for m in self.sources]
        self.eligibility_proof=[dict(material=m.name,pointer=m.as_pointer(),flags=info["flags"],
            compiled_flags_observed=False,settings=before["settings"],cycles=before["cycles"],
            z_recipe=info["z_recipe"],source_nodes=len(m.node_tree.nodes))
            for m,info,before in zip(self.sources,infos,self.before)]
        if (self.before[0]["settings"],self.before[0]["cycles"],infos[0]["z_recipe"]) != (
                self.before[1]["settings"],self.before[1]["cycles"],infos[1]["z_recipe"]):
            raise ValueError("Original material flags or native depth recipes differ")
        groups=[self._branch(m,i) for i,m in enumerate(self.sources)]
        material=self._copy_material(self.sources[0],"outer.native_material_copy")
        nt=material.node_tree;nt.nodes.clear()
        self._stage("outer.assign_native_groups")
        branches=[]
        for group in groups:
            node=nt.nodes.new("ShaderNodeGroup");node.node_tree=group
            if node.node_tree != group: raise RuntimeError("Standalone tree was not assignable to ShaderNodeGroup")
            branches.append(node)
        info=nt.nodes.new("ShaderNodeObjectInfo")
        separate=nt.nodes.new("ShaderNodeSeparateColor");separate.mode="RGB";nt.links.new(info.outputs["Color"],separate.inputs["Color"])
        predicate=nt.nodes.new("ShaderNodeMath");predicate.operation="GREATER_THAN";predicate.inputs[1].default_value=1/32
        nt.links.new(separate.outputs["Red"],predicate.inputs[0])
        mix=nt.nodes.new("ShaderNodeMixShader");nt.links.new(predicate.outputs[0],mix.inputs[0])
        for i,node in enumerate(branches):nt.links.new(node.outputs["Shader"],mix.inputs[i+1])
        output=nt.nodes.new("ShaderNodeOutputMaterial");output.target=infos[0]["output"].target
        nt.links.new(mix.outputs[0],output.inputs["Surface"])
        complement=nt.nodes.new("ShaderNodeMath");complement.operation="SUBTRACT";complement.inputs[0].default_value=1
        nt.links.new(predicate.outputs[0],complement.inputs[1])
        selected=[]
        for node,factor in zip(branches,(complement,predicate)):
            mul=nt.nodes.new("ShaderNodeMath");mul.operation="MULTIPLY"
            nt.links.new(node.outputs["Team"],mul.inputs[0]);nt.links.new(factor.outputs[0],mul.inputs[1]);selected.append(mul)
        team=nt.nodes.new("ShaderNodeMath");team.operation="ADD"
        for i,node in enumerate(selected):nt.links.new(node.outputs[0],team.inputs[i])
        for name in AOVS:
            aov=nt.nodes.new("ShaderNodeOutputAOV");aov.aov_name=name
            if name==AOVS[0]:nt.links.new(branches[0].outputs["Z"],aov.inputs["Value"])
            elif name==AOVS[1]:nt.links.new(team.outputs[0],aov.inputs["Value"])
            else:aov.inputs["Value"].default_value=1
        self.material=material;self.verify_sources();self._stage("built")
        return material

    def proof(self):
        self.verify_sources()
        return dict(stage=self.stage,tuple_keys=self.keys,selector_values=[selector_value(i) for i in range(2)],
            native_copy_proofs=self.copy_proofs,source_bookends_unchanged=True,
            branch_aov_writers_removed=len(self.groups)==2 and all(not any(n.type=="OUTPUT_AOV" for n in g.nodes) for g in self.groups),
            outer_aov_names=sorted(n.aov_name for n in self.material.node_tree.nodes if n.type=="OUTPUT_AOV") if self.material else [],
            union_coordinate_attributes_required=True,coordinate_baking_verified=False,
            required_coordinate_attributes=sorted({n.attribute_name for m in self.sources for n in m.node_tree.nodes
                if n.type=="ATTRIBUTE" and n.attribute_name.startswith("CAT_Native_Coord_")}),
            eligibility=self.eligibility_proof,compiled_flags_observed=False,
            render_calls=0,pixel_fidelity_qualified=False,pool_integrated=False)

    def close(self):
        """Whole ownership/users preflight precedes the first derived-ID delete."""
        self._stage("cleanup.preflight")
        if self.unclassified_copies:raise RuntimeError("Unclassified native copy ownership; preserve all IDs")
        self.verify_sources()
        if any("native_context" in op and not all(op.get(key,False) for key in (
                "editor_restored","context_restored","window_screen_area_identity_unchanged","protected_main_ownership_exact"))
                for op in self.native_operations):
            raise RuntimeError("Native group editor/context ownership not restored; preserve all IDs")
        material_ids={m.as_pointer() for m in self.materials};group_ids={g.as_pointer() for g in self.groups}
        before_materials={m.as_pointer() for m in self.data.materials};before_groups={g.as_pointer() for g in self.data.node_groups}
        owned_trees=[m.node_tree for m in self.materials]+self.groups
        if (len(material_ids)!=len(self.materials) or len(group_ids)!=len(self.groups)
                or material_ids&self.original_materials or group_ids&self.original_groups
                or not material_ids<=before_materials or not group_ids<=before_groups
                or before_materials!=self.original_materials|material_ids
                or before_groups!=self.original_groups|group_ids):
            raise RuntimeError("Refuse cleanup of protected, absent or duplicate prototype IDs")
        if any(tree.as_pointer() in self.original_trees or
               {n.as_pointer() for n in tree.nodes}&self.original_nodes for tree in owned_trees):
            raise RuntimeError("Refuse cleanup of aliased original tree/node ownership")
        expected={pointer:0 for pointer in group_ids}
        for tree in owned_trees:
            for node in tree.nodes:
                child=getattr(node,"node_tree",None)
                if child and child.as_pointer() in expected:expected[child.as_pointer()]+=1
        if any(m.users!=0 for m in self.materials) or any(g.is_embedded_data or g.users!=expected[g.as_pointer()] for g in self.groups):
            raise RuntimeError("Prototype ID has external users or embedded ownership")
        if native.project_ownership(self.data,self.original_materials,self.original_groups,self.original_trees)!=self.original_ownership:
            raise RuntimeError("Protected Main ownership changed; preserve all IDs")
        native.clear_owned_group_retention(self.data,self.groups,expected,self.original_groups)
        for material in self.materials:self.data.materials.remove(material,do_unlink=False)
        for group in self.groups:
            if group.users!=0:raise RuntimeError("Owned group retained a user after material removal")
            self.data.node_groups.remove(group,do_unlink=False)
        if ({m.as_pointer() for m in self.data.materials}!=before_materials-material_ids or
                {g.as_pointer() for g in self.data.node_groups}!=before_groups-group_ids):
            raise RuntimeError("Prototype cleanup changed unexpected IDs")
        if native.ownership_state(self.data)!=self.original_ownership:
            raise RuntimeError("Protected Main ownership lifecycle changed after cleanup")
        self.materials=[];self.groups=[];self.material=None;self.verify_sources()
        return dict(removed_materials=len(material_ids),removed_groups=len(group_ids),whole_preflight=True)


def _api_probe(bpy):
    """No actor/assets/render: establish native embedded-tree copy capability."""
    data=bpy.data;before={m.as_pointer() for m in data.materials};sources=[];owner=None;stage="source_materials";preserve_sources=False
    try:
        for i in range(2):
            m=data.materials.new("CAT_Variant_API_Source");sources.append(m);m.use_nodes=True
            nt=m.node_tree;bs=next(n for n in nt.nodes if n.type=="BSDF_PRINCIPLED")
            bs.inputs["Base Color"].default_value=(.2+i*.4,.3,.4,1)
            uv=nt.nodes.new("ShaderNodeUVMap");uv.uv_map="CAT_API_Nondefault_UV";uv.from_instancer=False
            hue=nt.nodes.new("ShaderNodeHueSaturation")
            for name,value in (("Hue",.61),("Saturation",.73),("Value",.82),("Fac",.67)):
                hue.inputs[name].default_value=value
            mapping=nt.nodes.new("ShaderNodeMapRange");mapping.data_type="FLOAT"
            mapping.interpolation_type="STEPPED";mapping.clamp=False
            for name,value in (("From Min",-.25),("From Max",1.75),("To Min",.125),("To Max",.875),("Steps",5.)):
                mapping.inputs[name].default_value=value
            nt.links.new(uv.outputs["UV"],hue.inputs["Color"])
            nt.links.new(hue.outputs["Color"],mapping.inputs["Value"])
            nt.links.new(hue.outputs["Color"],bs.inputs["Base Color"])
            nt.links.new(mapping.outputs["Result"],bs.inputs["Roughness"])
            camera=nt.nodes.new("ShaderNodeCameraData")
            for name in AOVS:
                aov=nt.nodes.new("ShaderNodeOutputAOV");aov.aov_name=name
                if name==AOVS[0]:nt.links.new(camera.outputs["View Z Depth"],aov.inputs["Value"])
                else:aov.inputs["Value"].default_value=1 if name==AOVS[2] else .2+i*.6
        stage="owner_initialization"
        owner=VariantMaterials(data,[(sources[0],),(sources[1],)],bpy=bpy,on_stage=lambda s:print(json.dumps(dict(stage=s)),flush=True))
        owner.build();proof=owner.proof();cleanup=owner.close()
        fixture=[]
        for material in sources:
            state=tree_state(material.node_tree)
            nodes=[n for n in state["nodes"] if n["type"] in ("ShaderNodeUVMap","ShaderNodeHueSaturation","ShaderNodeMapRange")]
            names={n["name"] for n in nodes}
            fixture.append(dict(material=material.name,nodes=nodes,
                links=[link for link in state["links"] if link[0] in names or link[2] in names]))
        return dict(native_api_supported=True,proof=proof,cleanup=cleanup,synthetic_standard_node_fixture=fixture,
                    no_assets=True,no_render=True)
    except BaseException as error:
        cleanup_error=None
        if owner:
            stage=owner.stage
            try:owner.close()
            except BaseException as cleanup:cleanup_error=repr(cleanup);preserve_sources=True
        return dict(native_api_supported=False,failing_stage=stage,error=repr(error),cleanup_error=cleanup_error,
                    synthetic_sources_preserved=preserve_sources,no_assets=True,no_render=True)
    finally:
        # These synthetic sources are also probe-owned; preflight both before
        # deleting either. A failed external ownership check preserves them.
        if not preserve_sources:
            if any(m.as_pointer() in before or m.users!=0 for m in sources):
                raise RuntimeError("Synthetic source cleanup ownership changed")
            for material in sources:data.materials.remove(material,do_unlink=False)


def main():
    parser=argparse.ArgumentParser()
    for name in ("start-token","out"):parser.add_argument("--"+name,required=True,type=Path)
    parser.add_argument("--source-ref",required=True)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    sys.path.insert(0,str(HERE));import assembly_probe
    sources=assembly_probe.committed_sources(args.source_ref);initial_sources=dict(sources)
    own={}
    for path in (Path(__file__).resolve(),HERE/"native_node_groups.py"):
        relative=path.relative_to(ROOT).as_posix();raw=path.read_bytes()
        canonical=subprocess.check_output(["git","-C",str(ROOT),"show",args.source_ref+":"+relative],creationflags=subprocess.CREATE_NO_WINDOW)
        if raw.replace(b"\r\n",b"\n")!=canonical:raise RuntimeError("Uncommitted variant-material probe dependency: "+relative)
        own[path]=raw;sources[relative]=dict(sha256=hashlib.sha256(raw).hexdigest(),canonical_sha256=hashlib.sha256(canonical).hexdigest())
    budget=validate_probe_budget(assembly_probe.await_budget(args.start_token))
    import bpy
    out=args.out.resolve();root=(ROOT/"_work/cataphract-fast-export-20261102").resolve()
    if not out.is_relative_to(root) or out==root:raise ValueError("Owned API probe output required")
    out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()):raise ValueError("Preserve prior API evidence; choose empty output")
    result=_api_probe(bpy);result.update(source_ref=args.source_ref,source_files=sources,job_limit_bytes=budget)
    (out/"API_PROBE.json").write_text(json.dumps(result,indent=2,allow_nan=False),encoding="utf-8")
    print(json.dumps(dict(probe=str(out/"API_PROBE.json"),native_api_supported=result["native_api_supported"])),flush=True)
    if not result["native_api_supported"]:raise RuntimeError("Native graph-copy API unsupported; see exact failing stage")
    if assembly_probe.committed_sources(args.source_ref)!=initial_sources or any(p.read_bytes()!=raw for p,raw in own.items()):
        raise RuntimeError("API probe source binding changed; retain API_PROBE as unqualified evidence")
    (out/"NATIVE_COMPLETE.json").write_text(json.dumps(dict(source_ref=args.source_ref,job_limit_bytes=budget,
        api_probe_sha256=hashlib.sha256((out/"API_PROBE.json").read_bytes()).hexdigest(),
        native_api_supported=True,source_inputs_unchanged=True,render_calls=0,pool_integrated=False),indent=2),encoding="utf-8")


if __name__=="__main__":main()
