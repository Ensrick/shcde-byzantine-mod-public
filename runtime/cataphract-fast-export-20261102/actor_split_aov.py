"""Owned actor split-AOV experiment; never a production reader or depth codec.

The caller retains the original direct fields and encoder. This scope adds only
four writers/pass registrations and one file node, then retires its own nodes
after backend closure. It never replaces the original Z link.
"""
import hashlib
import json
from pathlib import Path
import struct
from types import SimpleNamespace

EXTRA = ("hi", "lo", "count", "bad")
PASSES = {name:"CAT_SPLIT_"+name.upper() for name in EXTRA}
ORIGINAL = ("CAT_NATIVE_Z", "CAT_NATIVE_TEAM", "CAT_NATIVE_WEIGHT")


def need(value, message):
    if not value: raise RuntimeError(message)


def pointer(value):
    return int(value.as_pointer()) if value is not None else 0


def graph_signature(material, excluded=()):
    """Reuse the existing PBR signature on an original-node-only read view."""
    from hybrid_probe import shader_signature
    excluded = set(excluded)
    if not excluded: return shader_signature(material)
    tree = material.node_tree
    view = SimpleNamespace(nodes=[n for n in tree.nodes if pointer(n) not in excluded],
        links=[l for l in tree.links if pointer(l.from_node) not in excluded and pointer(l.to_node) not in excluded])
    return shader_signature(SimpleNamespace(node_tree=view, cycles=material.cycles))


def scalar_header(path, extent):
    """Qualified FLOAT/BW/ZIP header contract at the actual bounded actor extent."""
    with path.open("rb") as stream: raw=stream.read(65536)
    need(raw[:8]==b"\x76\x2f\x31\x01\x02\x00\x00\x00", "Single-part scalar EXR2 required")
    offset,attrs=8,{}
    def string():
        nonlocal offset
        end=raw.find(b"\0",offset,min(len(raw),offset+256));need(end>=offset,"Bounded EXR string required")
        value=raw[offset:end];offset=end+1;return value
    for _ in range(32):
        name=string()
        if not name:break
        kind=string();need(offset+4<=len(raw),"Truncated EXR header")
        size=struct.unpack_from("<I",raw,offset)[0];offset+=4
        need(name not in attrs and offset+size<=len(raw),"Invalid EXR attribute")
        attrs[name]=(kind,raw[offset:offset+size]);offset+=size
    else:raise RuntimeError("EXR attribute bound exceeded")
    width,height=extent;box=(b"box2i",struct.pack("<4i",0,0,width-1,height-1))
    need(attrs.get(b"dataWindow")==attrs.get(b"displayWindow")==box
         and attrs.get(b"compression")== (b"compression",b"\x03"),"Exact actor extent and ZIP scalar output required")
    kind,channels=attrs.get(b"channels",(None,b""));end=channels.find(b"\0")
    need(kind==b"chlist" and 0<end<=255 and len(channels)==end+18,"Exactly one scalar channel required")
    data_type,linear,xs,ys=struct.unpack_from("<iB3xii",channels,end+1)
    need(data_type==2 and linear in (0,1) and xs==ys==1 and channels[-1]==0,"FLOAT32 scalar channel required")
    return dict(type="FLOAT32",codec="ZIP",extent=list(extent))


class ActorSplitAOVScope:
    MAX_MATERIALS = 512

    def __init__(self, cap, np, out, check):
        self.cap, self.np, self.out, self.check = cap, np, Path(out), check
        self.entries, self.aovs, self.rows = {}, [], []
        self.output, self.output_pointer = None, 0
        self.original_scene, self.rlayers = None, None
        self.original_aovs = []
        self.scene = self.view = self.tree = None
        self.original_nodes = set()
        self.installed = self.closed = False
        self.first_split = None

    def install(self):
        from pool_readback import compositor_signature
        need(not self.installed and not self.closed, "Split scene installs only once")
        cap, scene = self.cap, self.cap.s
        need(cap.input.working_ids["scenes"].get(pointer(scene)) is scene
             and scene is not cap.input.canonical_scene, "Only the exact owned working Scene may acquire split passes")
        view = scene.view_layers[0]
        self.scene,self.view,self.tree=scene,view,scene.node_tree
        self.original_nodes={pointer(n) for n in self.tree.nodes}
        self.original_aovs=[(pointer(a),a.name,a.type) for a in view.aovs]
        need(not any(a.name in PASSES.values() for a in view.aovs), "Split pass name collision")
        self.original_scene = compositor_signature(cap); self.original_scene.pop("z_present", None)
        self.rlayers = cap.out.inputs[0].links[0].from_node
        for name in EXTRA:
            aov = view.aovs.add(); self.aovs.append(aov)
            aov.name = PASSES[name]; aov.type = "VALUE"
            need(aov.name == PASSES[name], "Split pass registration renamed")
        view.update_render_passes()
        tree = scene.node_tree
        self.output = tree.nodes.new("CompositorNodeOutputFile"); self.output_pointer = pointer(self.output)
        self.output.base_path = str(cap.scratch)
        self.output.format.file_format = "OPEN_EXR"; self.output.format.color_mode = "BW"
        self.output.format.color_depth = "32"; self.output.format.exr_codec = "ZIP"
        self.output.file_slots.clear()
        for name in EXTRA:
            slot = self.output.file_slots.new("split_"+name); slot.path = "current_split_"+name+"_"
            tree.links.new(self.rlayers.outputs[PASSES[name]], self.output.inputs[len(self.output.inputs)-1])
        self.installed = True
        self.verify()

    def _owned_material(self, material):
        cap, p = self.cap, pointer(material)
        need(p > 0 and cap.input.working_ids["materials"].get(p) is material
             and p not in {pointer(m) for m in cap.input.loader.materials.values()}
             and pointer(material.node_tree) not in {pointer(m.node_tree) for m in cap.input.loader.materials.values()}
             and material.library is None and material.node_tree.is_embedded_data,
             "Only exact owned derived material roots may acquire split writers")

    @staticmethod
    def _no_nested_writers(tree, visited=None):
        visited = set() if visited is None else visited
        p = pointer(tree)
        if p in visited: return
        visited.add(p); need(len(visited) <= 64 and len(tree.nodes) <= 512, "Bounded shader groups required")
        for node in tree.nodes:
            child = getattr(node, "node_tree", None)
            if child is not None:
                need(not any(n.type == "OUTPUT_AOV" for n in child.nodes), "Nested AOV writers are unsupported")
                ActorSplitAOVScope._no_nested_writers(child, visited)

    def instrument(self, material):
        self._owned_material(material)
        p = pointer(material)
        if p in self.entries:
            self._verify_entry(self.entries[p]); return material
        need(self.installed and not self.closed and len(self.entries) < self.MAX_MATERIALS, "Bounded live split scope required")
        tree = material.node_tree
        self._no_nested_writers(tree)
        outputs = {name:[n for n in tree.nodes if n.type == "OUTPUT_AOV" and n.aov_name == name] for name in ORIGINAL}
        need(all(len(nodes) == 1 for nodes in outputs.values()), "Unique original Z/Team/Weight writers required")
        need(not any(n.type == "OUTPUT_AOV" and n.aov_name in PASSES.values() for n in tree.nodes), "Split writer collision")
        z, weight = outputs["CAT_NATIVE_Z"][0], outputs["CAT_NATIVE_WEIGHT"][0]
        links = list(z.inputs["Value"].links)
        need(len(links) == 1, "Original Z writer must retain one scalar operand")
        source = links[0].from_socket; offset = links[0].from_node
        need(offset.type == "MATH" and offset.operation == "SUBTRACT"
             and offset.name.startswith("CAT_Tile_Depth_Offset"), "Original offset-depth operand required")
        left, right = list(offset.inputs[0].links), list(offset.inputs[1].links)
        need(len(left) == len(right) == 1 and left[0].from_node.type == "CAMERA"
             and left[0].from_socket.name == "View Z Depth" and right[0].from_node.type == "OBJECT_INFO"
             and right[0].from_socket.name == "Object Index", "Original ViewZ minus ObjectIndex route required")
        need(not weight.inputs["Value"].links and weight.inputs["Value"].default_value == 1.,
             "Original Weight must remain literal1")
        entry = dict(material=material, tree=tree, original=graph_signature(material), nodes=[],
            z=z, source=source, writers={}, complete=False)
        self.entries[p] = entry  # Own all subsequent nodes before any fallible setter/link.
        def new(kind):
            node = tree.nodes.new(kind); entry["nodes"].append(node); return node
        def math(operation, a, b=None):
            node = new("ShaderNodeMath"); node.operation = operation; node.use_clamp = False
            for index,value in enumerate((a,b)):
                if value is None: continue
                if isinstance(value,(int,float)): node.inputs[index].default_value = value
                else: tree.links.new(value,node.inputs[index])
            return node.outputs[0]
        scaled = math("MULTIPLY", source, 128.); hi = math("FLOOR", scaled); lo = math("SUBTRACT", scaled, hi)
        below = math("LESS_THAN", source, 8.); upper = math("LESS_THAN", source, float(self.np.float32(65.534)))
        valid = math("MULTIPLY", math("SUBTRACT",1.,below), upper); bad = math("SUBTRACT",1.,valid)
        for name,value in dict(hi=hi,lo=lo,count=1.,bad=bad).items():
            node = new("ShaderNodeOutputAOV"); node.aov_name = PASSES[name]; entry["writers"][name] = node
            if name == "count": node.inputs["Value"].default_value = 1.
            else: tree.links.new(value,node.inputs["Value"])
        entry["complete"] = True
        entry["instrumented"] = graph_signature(material)
        self._verify_entry(entry)
        return material

    def _verify_entry(self, entry):
        self._owned_material(entry["material"])
        ids = {pointer(n) for n in entry["nodes"]}
        need(len(ids) == len(entry["nodes"]) and ids <= {pointer(n) for n in entry["tree"].nodes}, "Added split node identity changed")
        need(graph_signature(entry["material"], ids) == entry["original"], "Original derived PBR/Z/Weight graph changed")
        links = list(entry["z"].inputs["Value"].links)
        need(len(links) == 1 and pointer(links[0].from_socket) == pointer(entry["source"]), "Original Z link was replaced")
        if entry["complete"]:
            need(graph_signature(entry["material"]) == entry["instrumented"], "Split graph changed after instrumentation")
            need(all(node.aov_name == PASSES[name] for name,node in entry["writers"].items()), "Split writer registration changed")
            count = entry["writers"]["count"].inputs["Value"]
            need(not count.links and count.default_value == 1. and all(not n.use_clamp for n in entry["nodes"] if n.type == "MATH"),
                 "Split literal-count/clamp contract changed")

    def _preflight_scene(self):
        need(self.scene is not None and self.cap.s is self.scene
             and self.cap.input.working_ids["scenes"].get(pointer(self.scene)) is self.scene
             and self.scene is not self.cap.input.canonical_scene
             and pointer(self.scene.node_tree)==pointer(self.tree)
             and pointer(self.scene.view_layers[0])==pointer(self.view),"Admitted split Scene/tree/view identity changed")
        expected=self.original_aovs+[(pointer(a),a.name,a.type) for a in self.aovs]
        need([(pointer(a),a.name,a.type) for a in self.view.aovs]==expected,"Allocated split pass ownership changed")
        expected_nodes=self.original_nodes|({self.output_pointer} if self.output is not None else set())
        need({pointer(n) for n in self.tree.nodes}==expected_nodes
             and (self.output is None or pointer(self.output)==self.output_pointer),"Allocated split output ownership changed")

    def verify(self):
        if self.closed: return dict(closed=True)
        self._preflight_scene()
        from pool_readback import compositor_signature
        current = compositor_signature(self.cap); current.pop("z_present",None)
        need(current == self.original_scene, "Original compositor routes changed")
        if self.installed:
            tree = self.cap.s.node_tree
            need(len(self.aovs)==len(self.output.inputs)==len(self.output.file_slots)==4
                and [(pointer(a),a.name,a.type) for a in self.cap.s.view_layers[0].aovs]
                    ==self.original_aovs+[(pointer(a),a.name,a.type) for a in self.aovs],"Exact split pass/socket population required")
            need(any(pointer(n) == self.output_pointer for n in tree.nodes), "Owned split output disappeared")
            need(self.output.base_path == str(self.cap.scratch)
                and self.output.format.file_format == "OPEN_EXR" and self.output.format.color_mode == "BW"
                and self.output.format.color_depth == "32" and self.output.format.exr_codec == "ZIP", "Split output format changed")
            for name,aov,socket,slot in zip(EXTRA,self.aovs,self.output.inputs,self.output.file_slots):
                links = list(socket.links)
                need(aov.name == PASSES[name] and aov.type == "VALUE" and len(links) == 1
                    and pointer(links[0].from_node) == pointer(self.rlayers)
                    and links[0].from_socket.name == PASSES[name] and slot.path == "current_split_"+name+"_", "Split pass/output route changed")
        for entry in self.entries.values(): self._verify_entry(entry)
        return dict(materials=len(self.entries), original_graphs_unchanged=True, added_passes=list(PASSES.values()))

    def read_job(self, sequence, plan, direct):
        """No RGBA decode/copy: verify original scalar transport, retain bounded NPZ."""
        from assembly_probe import write_arrays, sha_file
        from buffers import NativeFieldReader
        from aov_split_probe import MAX_ANALYSIS_PIXELS, analyze
        self.verify(); self.check()
        np, cap = self.np, self.cap
        paths={name:cap._owned_field(name) for name in ("rgba","zaid","team","weight")}
        paths.update({name:cap._owned_field("split_"+name) for name in EXTRA})
        need(set(Path(cap.scratch).glob("current_*.exr")) == set(paths.values()), "Exactly eight owned stock fields required")
        proofs={}
        for name,path in paths.items():
            maximum = plan.pixels*(16 if name == "rgba" else 4)+2**20
            need(path.resolve().parent == Path(cap.scratch).resolve() and not path.is_symlink()
                and 0 < path.stat().st_size <= maximum, "Bounded owned stock field required")
            with path.open("rb") as stream: need(stream.read(4) == b"\x76\x2f\x31\x01", "Actual stock EXR required")
            proofs[name]=dict(file=path.name,bytes=path.stat().st_size,sha256=sha_file(path))
            if name!="rgba":proofs[name]["header"]=scalar_header(path,(plan.width,plan.height))
        # These files are observed by hash only, never claimed to be decoded comparisons.
        paths["rgba"].unlink(); paths["team"].unlink()
        reader=NativeFieldReader(lambda:cap._pool_module.bpy.data.images,max_pixels=2**20,unlink=True)
        fields={name:reader.read_scalar(paths[path],(plan.width,plan.height)) for name,path in
            (("aid","zaid"),("weight","weight"),("hi","hi"),("lo","lo"),("count","count"),("bad","bad"))}
        need(not any(p.exists() for p in paths.values()), "Stock field retirement incomplete")
        same={name:bool(np.array_equal(fields[name].view(np.uint32),getattr(direct,name).view(np.uint32))) for name in ("aid","weight")}
        count_same=bool(np.array_equal(fields["count"].view(np.uint32),fields["weight"].view(np.uint32)))
        arrays={name:fields[name] for name in ("aid","weight","hi","lo","bad")}
        if not count_same: arrays["count"]=fields["count"]
        if not all(same.values()): arrays.update(aid_direct=direct.aid,weight_direct=direct.weight)
        archive=write_arrays(self.out/("SPLIT_SCALARS_"+str(sequence)+".npz"),arrays,
            maximum_file_bytes=sum(a.nbytes for a in arrays.values())+65536)
        row=dict(sequence=sequence,stock_files=proofs,archive=archive,same_job_original_scalars=same,
            count_equals_weight=count_same,count_sha256=hashlib.sha256(fields["count"]).hexdigest(),
            raw_RGBA_and_Team_decoded=False,arithmetic_valid=False,mean_sha256=None)
        self.rows.append(row)  # Preserve mismatch evidence before refusing.
        need(all(same.values()), "Original direct/stock scalar transport changed")
        need(count_same, "Count/W mismatch; Count retained as failure evidence")
        fields["aid"],fields["weight"]=direct.aid,direct.weight
        mean_hash=hashlib.sha256(); covered=uncovered=0; maximum=0; invalid=[]
        chunk_width = min(plan.width, MAX_ANALYSIS_PIXELS)
        for y in range(plan.height):
            for x in range(0, plan.width, chunk_width):
                stop = min(x + chunk_width, plan.width)
                chunk = {name: a[y:y+1, x:stop] for name, a in fields.items()}
                try:
                    proof, mean = analyze(np, chunk)
                except RuntimeError as error:
                    if len(invalid) < 16:
                        invalid.append(dict(row=y, column=x, width=stop-x, error=str(error)))
                    continue
                covered += proof["covered_pixels"]
                uncovered += proof["uncovered_pixels"]
                maximum = max(maximum, proof["maximum_writes"])
                mean_hash.update(mean.tobytes(order="C"))
        row.update(arithmetic_valid=not invalid,refused_rows=invalid,covered_pixels=covered,
            uncovered_pixels=uncovered,maximum_writes=maximum,analysis_chunk_pixels=chunk_width)
        if not invalid: row["mean_sha256"]=mean_hash.hexdigest()
        split={name:fields[name] for name in ("hi","lo")}
        if self.first_split is None:self.first_split=split
        else:row["split_repeat_bit_identical"]={name:bool(np.array_equal(self.first_split[name].view(np.uint32),a.view(np.uint32))) for name,a in split.items()}
        self.check()
        return row

    def close(self):
        if self.closed:return dict(complete=True,already_closed=True)
        need(getattr(self.cap,"render_backend",None) is None, "Split cleanup waits for backend closure")
        if self.scene is None:
            need(not self.entries and not self.aovs and self.output is None,"Unadmitted split scope cannot own resources")
            self.closed=True
            return dict(complete=True,scene_touched=False,materials=0,added_passes_removed=0)
        # All-or-nothing preflight before removing any owned node or pass.
        self._preflight_scene()
        if self.installed:self.verify()
        else:
            for entry in self.entries.values():self._verify_entry(entry)
        for entry in self.entries.values():
            for node in reversed(entry["nodes"]):entry["tree"].nodes.remove(node)
            need(graph_signature(entry["material"]) == entry["original"], "Original derived graph did not restore")
        if self.output is not None:
            need(any(pointer(n)==self.output_pointer for n in self.cap.s.node_tree.nodes),"Owned output identity changed")
            self.cap.s.node_tree.nodes.remove(self.output)
        view=self.cap.s.view_layers[0]
        for aov in reversed(self.aovs):view.aovs.remove(aov)
        if self.aovs:view.update_render_passes()
        self.first_split=None;self.closed=True
        return dict(complete=True,original_graphs_restored=True,materials=len(self.entries),added_passes_removed=len(self.aovs))


class SplitPoolFactory:
    """One diagnostic subclass; ordinary capture constructors/defaults unchanged."""
    def __init__(self, factory, np, out, check):self.factory,self.np,self.out,self.check=factory,np,out,check
    def __call__(self,*,resident):
        need(resident is False,"Split diagnostic uses the ordinary pool only")
        base=self.factory(resident=False); owner=self
        class SplitPool(base):
            def __init__(self,*args,**kwargs):
                super().__init__(*args,**kwargs)
                self.split_aov_scope=ActorSplitAOVScope(self,owner.np,owner.out,owner.check)
                try:self.split_aov_scope.install()
                except BaseException as primary:
                    try:self.close()
                    except BaseException as cleanup:
                        raise BaseExceptionGroup("Split pool construction and owned rollback failed",[primary,cleanup])
                    raise
            def tile_material(self,*args,**kwargs):
                pair=super().tile_material(*args,**kwargs)
                need(pair[1] is None,"Native PBR derivatives only")
                self.split_aov_scope.instrument(pair[0]);return pair
            def verify(self):
                result=super().verify()
                if hasattr(self,"split_aov_scope"):self.split_aov_scope.verify()
                return result
            def close(self):
                self.split_aov_cleanup=self.split_aov_scope.close()
                return super().close()
        return SplitPool
