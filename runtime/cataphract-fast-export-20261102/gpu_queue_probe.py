"""Bounded project-material GPU queue diagnostic; Root launches separate cohorts.

Reuses the qualified factory and official-Cycles readback. No actor/Session,
renderer implementation, scene save, review image, bank or install is created.
The entry environment is immutable; default one warmup and two measured jobs.
Explicit shader-mode cohorts use matched stock beauty transport for five jobs.
"""
import argparse
import ast
from collections import Counter
from datetime import datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
FACTOR_AT_IMPORT = os.environ.get("CYCLES_CONCURRENT_STATES_FACTOR")
CACHE_NAMES = ("OPTIX_CACHE_PATH", "CUDA_CACHE_PATH", "OPTIX_CACHE_MAXSIZE", "CUDA_CACHE_MAXSIZE")
CACHE_AT_IMPORT = {name: os.environ.get(name) for name in CACHE_NAMES}
FILM = (1024, 1024)
MAX_JOB_BYTES = 8 * 2**30
SCENE = ROOT/"art/cataphract/review/lance_walk_r112/_work/Cataphract_Scale_Lance_Walk_R112A.blend"
SCENE_SHA = "653cdc44556a3973daefd007c9e67a0dcac923c23bba53503acedaa5fc3665cd"
MATERIAL = "R108_R107_Cataphract_Helmet_Steel_Worn_Steel_R33.001"
APPENDER = ROOT/"art/cataphract/production/full_variants_20261028/loadout.py"
IMAGES = {"1cdb9d43a0bfa7bafeaa6df11e81ed928b945e048d7412fa55cc3c0c03c7d082": 1096588,
          "717ab416a87fcbe3b6b45195c8bc0ff0cba92555b502c6a1b07b24b46a615d94": 1378232}
NODE_COUNTS = {"BSDF_PRINCIPLED": 1, "OUTPUT_MATERIAL": 1, "TEX_IMAGE": 2,
    "NORMAL_MAP": 1, "MIX": 1, "TEX_COORD": 1, "TEX_NOISE": 1,
    "VALTORGB": 1, "MIX_RGB": 1, "MAP_RANGE": 1, "BUMP": 1, "GAMMA": 1}

from cycles_callback_probe import (Fixture, KINDS, need, save, pointer, main_ids,
    source_state, context_state)
from cycles_readback_probe import ReadbackFixture
from cycles_readback import CyclesReadback, official_signature
from buffers import NativeFields


def sha_file(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        while value := f.read(2**20): h.update(value)
    return h.hexdigest()


def factor_contract(mode, environ, imported):
    need(mode in ("quarter", "default"), "Explicit finite queue factor required")
    expected = "0.25" if mode == "quarter" else None
    actual = environ.get("CYCLES_CONCURRENT_STATES_FACTOR")
    need(actual == imported == expected, "Queue factor must match immutable process-entry environment")
    return dict(mode=mode, raw_environment=actual, expected_factor=.25 if actual else 1.,
        source="Inherited before worker/native imports; never changed by this worker",
        actual_state_slots=None, actual_state_allocation_requires_supervisor_log=True)



def beauty_cache_contract(environ, imported):
    current = {name: environ.get(name) for name in CACHE_NAMES}
    need(current == imported, "Beauty cache environment changed since process entry")
    work = (ROOT/"_work/cataphract-fast-export-20261102").resolve()
    paths = []
    for name in CACHE_NAMES[:2]:
        raw = current[name]
        need(type(raw) is str and Path(raw).is_absolute(), "Explicit owned child cache path required")
        path = Path(raw).resolve()
        need(path != work and path.is_relative_to(work), "Beauty cache must remain in owned work root")
        paths.append(path)
    need(paths[0] != paths[1] and not paths[0].is_relative_to(paths[1])
        and not paths[1].is_relative_to(paths[0]), "Separate nonnested CUDA/OptiX cache directories required")
    for name in CACHE_NAMES[2:]:
        raw = current[name]
        need(type(raw) is str and raw.isascii() and raw.isdecimal()
            and 0 < int(raw) <= 256*2**20, "Each child disk cache must be bounded to256MiB")
    return dict(environment=current, immutable_process_entry=True,
        scope="Inherited copied child environment only; no user/machine settings or cache deletion")


def shader_contract(mode, scene, cycles):
    need(mode in ("svm", "osl"), "Explicit matched beauty shader mode required")
    prop = scene.cycles.bl_rna.properties.get("shading_system")
    need(prop is not None and prop.type == "BOOLEAN" and not prop.is_readonly
        and type(scene.cycles.shading_system) is bool
        and scene.cycles.shading_system == (mode == "osl"), "Public shader-system setting did not read back")
    with_osl, version = bool(cycles.engine.with_osl()), tuple(cycles.engine.osl_version())
    if mode == "osl":
        need(with_osl and len(version) == 3 and all(type(x) is int for x in version)
            and version >= (1, 13, 0), "Compiled OptiX OSL>=1.13 required")
    return dict(mode=mode, shading_system=scene.cycles.shading_system,
        compiled_with_osl=with_osl, osl_version=list(version), custom_aovs_supported=False,
        custom_aovs_read=False, beauty_only=True, actual_gpu_execution_verified=False,
        actual_gpu_execution_requires_supervisor_log=True, export_supported=False,
        quality_equivalence_verified=False)


def beauty_record(rgba, np, extent=FILM):
    w, h = extent
    need(type(w) is int and type(h) is int and 0 < w*h <= FILM[0]*FILM[1]
        and rgba.dtype == np.float32 and rgba.shape == (h, w, 4)
        and rgba.nbytes == w*h*16 and np.isfinite(rgba).all(), "Finite bounded float32 beauty RGBA required")
    alpha = rgba[:, :, 3]
    need(float(alpha.max()) > .99 and int((alpha > 0).sum()) > w*h//4
        and float(alpha.min()) >= 0 and float(alpha.max()) <= 1.001
        and float(rgba[:, :, :3].max()) > .01, "Substantial finite project beauty support required")
    return dict(rgba=dict(shape=list(rgba.shape), dtype=rgba.dtype.str, bytes=rgba.nbytes,
        sha256=hashlib.sha256(memoryview(rgba).cast("B")).hexdigest()))


def run_beauty_frames(render, np, emit, extent=FILM):
    rows, repeat, previous = [], [], None
    for index in range(5):
        current, receipt = render(index)
        label = "warmup" if index == 0 else "repeat_"+str(index-1)
        row = dict(label=label, fields=beauty_record(current, np, extent), receipt=receipt,
            seconds=receipt["seconds"])
        if previous is not None:
            repeat.append(dict(left="repeat_"+str(index-2), right=label,
                rgba=dict(bit_changes=int(np.count_nonzero(previous.view(np.uint32) != current.view(np.uint32))),
                    max_abs=float(np.max(np.abs(previous-current))))))
        previous = current if index else None
        rows.append(row); emit(row)
        if index == 0: del current
    return current, rows, repeat


def validate_start(token, pid, parent, job, now):
    need(token.get("schema") == "cat-fast-pilot-start/1"
        and type(token.get("pid")) is int and token["pid"] == pid
        and token.get("supervisorPid") == parent, "START does not identify this worker")
    budget = token.get("jobCommitLimitBytes")
    need(type(budget) is int and 0 < budget <= MAX_JOB_BYTES
        and job.get("jobMemoryLimitEnabled") is True
        and job.get("jobMemoryLimit") == budget, "Matching actual hard Job <=8GiB required")
    age = now - datetime.fromisoformat(token["issuedUtc"]).timestamp()
    need(0 <= age <= 600, "Fresh START required")
    return budget


def await_budget(path):
    deadline = time.monotonic() + 30
    while not path.exists():
        need(time.monotonic() < deadline, "Supervisor START timeout")
        time.sleep(.05)
    p = HERE.parent/"cataphract-export-speed-20261029/system_probe.py"
    spec = importlib.util.spec_from_file_location("cat_queue_budget", p)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return validate_start(json.loads(path.read_text()), os.getpid(), os.getppid(),
        module.MemoryProbe().startup["currentJob"], time.time())


def source_pins(ref):
    from execution_inputs import git_blob
    need(len(ref)==40 and all(c in "0123456789abcdef" for c in ref),
        "Full immutable committed source reference required")
    paths = [Path(__file__), HERE/"cycles_callback_probe.py", HERE/"cycles_readback_probe.py",
        HERE/"cycles_readback.py", HERE/"buffers.py", HERE/"execution_inputs.py",
        HERE/"variant_materials.py", HERE/"native_node_groups.py", HERE/"shield_library_cache.py",
        HERE.parent/"cataphract-export-speed-20261029/system_probe.py", APPENDER]
    rows = {}
    for path in paths:
        key = path.relative_to(ROOT).as_posix(); raw = path.read_bytes()
        need(raw.replace(b"\r\n", b"\n") == git_blob(ROOT, ref, key),
            "Executed helper differs from committed source: " + key)
        rows[key] = dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
    return rows


def append_function(path, bpy):
    """Compile only the pinned existing append-only function, no Session imports."""
    source = Path(path).read_text()
    functions = [n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef)
        and n.name == "append_materials"]
    need(len(functions) == 1, "Unique existing append-only helper required")
    namespace = dict(bpy=bpy, Path=Path)
    exec(compile(ast.Module(body=functions, type_ignores=[]), str(path), "exec"), namespace)
    return namespace["append_materials"]


def image_user_proof(owner, tree, bpy):
    """ImageUser has RNA but no custom-property storage in pinned Blender4.4.

    Keep the complete public pointer closure; never call its unsupported items().
    The saved source DNA scene pointer is zero (separate dependency proof). This
    runtime RNA contract does not inspect private DNA or invent a scene getter.
    """
    need(isinstance(owner,bpy.types.ImageUser) and owner.bl_rna.identifier=="ImageUser"
        and pointer(owner.id_data)==pointer(tree), "Exact owned ImageUser RNA required")
    scene_exposed=False
    for prop in owner.bl_rna.properties:
        if prop.type!="POINTER":continue
        value=getattr(owner,prop.identifier)
        if prop.identifier=="rna_type":
            need(prop.is_readonly is True and getattr(prop.fixed_type,"identifier",None)=="Struct"
                and pointer(value)==pointer(owner.bl_rna),"ImageUser schema identity changed")
        elif prop.identifier=="id_data":
            need(pointer(value)==pointer(tree),"Foreign ImageUser owner")
        elif prop.identifier=="scene":
            scene_exposed=True
            need(value is None,"Foreign ImageUser scene")
        else:need(False,"Unknown ImageUser pointer: "+prop.identifier)
    return dict(scalars=scalar_settings(owner),scene_pointer_exposed=scene_exposed,
        private_scene_not_inspected=True,custom_properties_supported=False)


def bounded_exception(error):
    raw="".join(traceback.format_exception(type(error),error,error.__traceback__,limit=-12)).encode("utf-8")
    limit=16384
    if len(raw)<=limit:return raw.decode("utf-8")
    prefix=b"[traceback tail; bounded to16384UTF8bytes]\n"
    return prefix.decode()+raw[-(limit-len(prefix)):].decode("utf-8",errors="ignore")


def material_proof(material, images, bpy):
    from shield_library_cache import _pointers, _properties
    tree = material.node_tree
    need(material.name == MATERIAL and material.library is None and material.use_nodes
        and tree is not None and tree.is_embedded_data and not material.animation_data
        and not tree.animation_data, "Exact local static project material required")
    need(dict(Counter(n.type for n in tree.nodes)) == NODE_COUNTS,
        "Pinned 13-node project material changed")
    need(len(images) == 2, "Exactly two appended project images required")
    expected = set()
    for image in images:
        need(image.library is None and not image.use_fake_user and not image.is_dirty
            and image.source == "FILE" and len(image.packed_files) == 1,
            "Unknown external/nonpacked project image")
        packed = image.packed_files[0].packed_file
        raw = packed.data; digest = hashlib.sha256(raw).hexdigest()
        need(digest in IMAGES and len(raw) == IMAGES[digest]
            and raw[:8] == b"\x89PNG\r\n\x1a\n"
            and raw[16:24] == b"\x00\x00\x04\x00\x00\x00\x04\x00" and raw[24] == 8,
            "Project image payload/1024-square8-bit header changed")
        expected.add(digest)
        _pointers(image, bpy, lambda prop, item: False)
    need(expected == set(IMAGES), "Both exact project image payloads required")
    _pointers(material, bpy, lambda prop, item: prop == "node_tree" and item == tree)
    _pointers(tree, bpy, lambda prop, item: False)
    outputs = [n for n in tree.nodes if n.type == "OUTPUT_MATERIAL"]
    need(len(outputs) == 1 and outputs[0].is_active_output and outputs[0].target in ("ALL", "CYCLES")
        and not outputs[0].inputs["Volume"].is_linked
        and not outputs[0].inputs["Displacement"].is_linked, "Original surface output changed")
    image_users=[]
    for node in tree.nodes:
        need(not node.mute, "Muted project graph unsupported")
        _pointers(node, bpy, lambda prop, item: (prop == "id_data" and item == tree)
            or (prop == "image" and item in images))
        for socket in (*node.inputs, *node.outputs): _properties(socket, bpy)
        if node.type == "TEX_COORD":
            need(node.object is None and not node.from_instancer, "External coordinate object refused")
        if node.type == "NORMAL_MAP":
            need(node.space == "TANGENT" and node.uv_map == "UVMap",
                "Project normal map requires fixed factory UVMap")
        if node.type == "TEX_IMAGE": need(node.image in images, "Unknown material image")
        if hasattr(node,"image_user"):
            image_users.append(image_user_proof(node.image_user,tree,bpy))
    return dict(material=MATERIAL, source_scene=str(SCENE.relative_to(ROOT)), source_sha256=SCENE_SHA,
        packed_images=sorted(expected), image_users=image_users, original_nodes=13, external_id_dependencies=False,
        coordinates="Original implicit texture UV and explicit NormalMap UVMap on fixed factory quad; Object coordinates use that quad. This is not actor geometry or an actor-look comparison.")


def material_state(material):
    from variant_materials import material_state as existing
    value = existing(material)
    value["cycles"] = scalar_settings(material.cycles)
    # Pointer-independent cohort fingerprint; supplement the existing serializer
    # for the actual Noise/ramp/ImageUser fields which this fixture exercises.
    for node, record in zip(material.node_tree.nodes, value["tree"]["nodes"]):
        if record["image"]: record["image"].pop("pointer")
        for name in ("noise_dimensions", "noise_type", "normalize"):
            if hasattr(node, name): record["props"][name] = getattr(node, name)
        if hasattr(node, "color_ramp"):
            record["ramp"] = dict(interpolation=node.color_ramp.interpolation,
                color_mode=node.color_ramp.color_mode, hue_interpolation=node.color_ramp.hue_interpolation,
                elements=[(float(e.position), list(e.color)) for e in node.color_ramp.elements])
        if hasattr(node, "image_user"):
            record["image_user"] = scalar_settings(node.image_user)
    return value


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
        allow_nan=False).encode()).hexdigest()


def scalar_settings(owner):
    props=[p.identifier for p in owner.bl_rna.properties if p.type in
        ("BOOLEAN","INT","FLOAT","STRING","ENUM") and p.identifier!="rna_type"]
    need(len(props)<=256,"Bounded RNA setting inventory exceeded")
    values={name:getattr(owner,name) for name in props}
    json.dumps(values,allow_nan=False)
    return values


def frame_record(fields, np, extent=FILM):
    need(isinstance(fields, NativeFields), "Actual four-field NativeFields required")
    w, h = extent
    need(0 < w*h <= FILM[0]*FILM[1] and sum(v.nbytes for v in fields) == w*h*28,
        "Exact bounded28-byte native frame required")
    rows = {}
    for name, value in zip(("rgba", "aid", "weight", "team"), fields):
        need(value.dtype == np.float32 and value.shape == ((h,w,4) if name=="rgba" else (h,w))
            and np.isfinite(value).all(), "Finite actual float32 field/layout required: " + name)
        rows[name] = dict(shape=list(value.shape), dtype=value.dtype.str, bytes=value.nbytes,
            sha256=hashlib.sha256(memoryview(value).cast("B")).hexdigest())
    alpha = fields.rgba[:,:,3]
    need(float(alpha.max()) > .99 and int((alpha>0).sum()) > w*h//4
        and float(alpha.min()) >= 0 and float(alpha.max()) <= 1.001,
        "Substantial opaque project-material support required")
    need(float(fields.weight.min()) >= 0 and float(fields.weight.max()) <= 1.001
        and np.all(fields.weight[alpha>0] > 0), "Native AOV coverage missing/outside unit bounds")
    return rows


def run_frames(manager, np, emit, extent=FILM):
    rows = []
    warm, receipt = manager.render()
    rows.append(dict(label="warmup", fields=frame_record(warm,np,extent), receipt=receipt,
        seconds=receipt["seconds"]))
    del warm
    emit(rows[-1])
    previous, receipt = manager.render()
    rows.append(dict(label="repeat_0", fields=frame_record(previous,np,extent), receipt=receipt,
        seconds=receipt["seconds"]))
    emit(rows[-1])
    last, receipt = manager.render()
    rows.append(dict(label="repeat_1", fields=frame_record(last,np,extent), receipt=receipt,
        seconds=receipt["seconds"]))
    repeat = {}
    for name, left, right in zip(("rgba","aid","weight","team"), previous, last):
        repeat[name] = dict(bit_changes=int(np.count_nonzero(left.view(np.uint32)!=right.view(np.uint32))),
            max_abs=float(np.max(np.abs(left-right))))
    del previous, left, right
    emit(rows[-1])
    return last, rows, repeat


class BeautyFileImages:
    """Guard only the owned transient FILE image used by the existing reader."""
    def __init__(self, bpy, path):
        self.bpy, self.path, self.loaded = bpy, Path(path).resolve(), None
        self.before = {pointer(x) for x in bpy.data.images}

    def load(self, path, *, check_existing):
        need(self.loaded is None and check_existing is False and Path(path).resolve() == self.path,
            "Only the declared fresh beauty FILE image may be loaded")
        self.loaded = self.bpy.data.images.load(str(path), check_existing=False)
        return self.loaded

    def remove(self, image):
        need(image is self.loaded and pointer(image) not in self.before
            and {pointer(x) for x in self.bpy.data.images} == self.before | {pointer(image)}
            and image.type == "IMAGE" and image.source == "FILE" and image.library is None
            and image.users == 0 and not image.use_fake_user and not image.use_extra_user
            and not self.bpy.data.user_map(subset={image}).get(image),
            "Refuse foreign/borrowed beauty FILE image removal")
        self.bpy.data.images.remove(image, do_unlink=False)
        self.loaded = None


class QueueFixture(Fixture):
    def __init__(self, *args, factor, execution, shader_mode=None):
        super().__init__(*args, separate_jobs_only=True)
        self.factor, self.execution, self.manager, self.gpu_saved = factor, execution, None, None
        self.recipe = None
        self.shader_mode, self.stock_saved, self.shader_saved = shader_mode, None, None
        need(shader_mode in (None, "svm", "osl"), "Unknown optional shader mode")
        self.result.update(mode="project-material-gpu-queue", loop_tested=False,
            fixed=dict(film=list(FILM), samples=64, threads=2, seed=0, jobs=3),
            diagnostic_only=True, actor_quality_verified=False, array_policy="One warmup released; at most2returned frames; onlylast4fieldNPZ retained",
            factor=factor_contract(factor,os.environ,FACTOR_AT_IMPORT), candidate=[])
        if shader_mode is not None:
            need(factor == "quarter", "Matched beauty screen requires original quarter queue")
            self.result.update(mode="project-material-gpu-beauty", shader_mode=shader_mode,
                fixed=dict(film=list(FILM), samples=64, threads=2, seed=0, jobs=5),
                array_policy="Only beauty read; at most2RGBA frames, last-only16MiB archive",
                custom_aovs_supported=False, custom_aovs_read=False, export_supported=False,
                comparison_scope="Compare ONLY optional SVM/OSL matched stock transport; not default direct timings",
                child_cache=beauty_cache_contract(os.environ, CACHE_AT_IMPORT))

    def semantic(self):
        s=self.scene;mesh=self.owned["meshes"][0]
        prefs=self.bpy.context.preferences.addons["cycles"].preferences
        active=[d for d in prefs.devices if d.use]
        need(s.cycles.samples==64 and s.cycles.device=="GPU" and s.cycles.seed==0
            and not s.cycles.use_animated_seed and not s.cycles.use_adaptive_sampling
            and not s.cycles.use_denoising and s.cycles.filter_width==.75
            and s.cycles.pixel_filter_type=="BLACKMAN_HARRIS"
            and (s.render.resolution_x,s.render.resolution_y)==FILM
            and prefs.compute_device_type=="OPTIX" and len(active)==1
            and active[0].type=="OPTIX" and active[0].name=="NVIDIA GeForce RTX 3080 Ti",
            "Actual fixed64sample/film/OptiX policy changed")
        if self.shader_mode is not None: shader_contract(self.shader_mode, s, self.cycles)
        return dict(frame=int(s.frame_current),film=[s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage],
            render={k:getattr(s.render,k) for k in ("engine","threads","threads_mode","use_border","use_crop_to_border",
                "film_transparent","use_compositing","use_sequencer","use_persistent_data","use_motion_blur")},
            cycles=scalar_settings(s.cycles),world_cycles=scalar_settings(s.world.cycles),
            gpu=dict(backend=prefs.compute_device_type,active_ids=[d.id for d in active]),
            camera=dict(matrix=[list(v) for v in self.camera.matrix_world],type=self.camera.data.type,
                ortho=self.camera.data.ortho_scale,near=self.camera.data.clip_start,far=self.camera.data.clip_end),
            mesh=dict(vertices=[list(v.co) for v in mesh.vertices],
                faces=[list(p.vertices) for p in mesh.polygons],
                uv=[list(v.uv) for v in mesh.uv_layers["UVMap"].data],
                object_matrices=[[list(v) for v in o.matrix_world] for o in self.owned["objects"] if o.type=="MESH"]),
            lights=[dict(matrix=[list(v) for v in o.matrix_world],type=o.data.type,energy=o.data.energy,size=o.data.size) for o in self.lights],
            world=material_state(self.scene.world),
            material=material_state(self.material))

    def release_imported_fake(self, material):
        now=main_ids(self.bpy.data)
        owned={k:{pointer(x) for x in values} for k,values in self.owned.items()}
        need(all(set(now[k])==set(self.before[k])|owned[k] for k in KINDS)
            and source_state({k:{p:now[k][p] for p in self.before[k]} for k in KINDS})==self.protected
            and context_state(self.bpy)==self.context, "Append changed protected Main/source/context")
        users=self.bpy.data.user_map(subset={x for values in self.owned.values() for x in values})
        allowed=set().union(*owned.values())|{pointer(self.scene.collection)}
        extra=self.qualified_scene_extra(now,users)
        need(all(pointer(u) in allowed for owners in users.values() for u in owners)
            and all((not x.use_fake_user or x is material) and
                (x.users==len(users.get(x,set()))+int(x.use_fake_user) or x is extra)
                for values in self.owned.values() for x in values),
            "Unknown fake/count/incoming owner before imported fake-user release")
        need(material in self.owned["materials"] and pointer(material) not in self.before["materials"]
            and not users.get(material) and material.users==int(material.use_fake_user),
            "Only the unattached owned imported material fake user can be released")
        self.result["imported_fake_user"] = dict(before=bool(material.use_fake_user), users_before=material.users)
        if material.use_fake_user: material.use_fake_user=False
        need(material.users==0 and not material.use_fake_user, "Owned fake-user release failed")

    def build(self):
        super().build();self.apply("A")
        need(sha_file(SCENE)==SCENE_SHA, "Pinned project scene bytes changed")
        before=main_ids(self.bpy.data)
        imported=append_function(APPENDER,self.bpy)(SCENE,[MATERIAL])
        after=main_ids(self.bpy.data)
        delta={k:[x for p,x in after[k].items() if p not in before[k]] for k in KINDS}
        # Register the finite expected kinds immediately; unknown IDs are never
        # adopted or forcibly unlinked, and will make the inherited close refuse.
        for kind,limit in (("materials",1),("images",2)):
            need(len(delta[kind])<=limit, "Appended dependency population exceeded")
            for value in delta[kind]: self.own(kind,value)
        need(len(imported)==1 and delta["materials"]==imported and len(delta["images"])==2
            and all(not values for k,values in delta.items() if k not in ("materials","images")),
            "Unknown library ID dependency; refuse whole-actor import")
        self.material=imported[0]
        self.result["project_material"]=material_proof(self.material,delta["images"],self.bpy)
        self.release_imported_fake(self.material)
        mesh=self.owned["meshes"][0];mesh.materials[0]=self.material
        tree=self.material.node_tree
        if self.shader_mode is None:
            camera=tree.nodes.new("ShaderNodeCameraData")
            for name in ("CAT_NATIVE_Z","CAT_NATIVE_TEAM","CAT_NATIVE_WEIGHT"):
                aov=self.scene.view_layers[0].aovs.get(name) or self.scene.view_layers[0].aovs.add();aov.name=name;aov.type="VALUE"
                node=tree.nodes.new("ShaderNodeOutputAOV");node.aov_name=name
                if name=="CAT_NATIVE_Z":tree.links.new(camera.outputs["View Z Depth"],node.inputs["Value"])
                else:node.inputs["Value"].default_value=.25 if name=="CAT_NATIVE_TEAM" else 1.
        # Remove only the now-unused inherited declarations, not graph nodes.
        for aov in list(self.scene.view_layers[0].aovs):
            if aov.name.startswith("CAT_API_"):self.scene.view_layers[0].aovs.remove(aov)
        s=self.scene;s.render.resolution_x,s.render.resolution_y=FILM
        s.render.use_crop_to_border=False;s.cycles.device="GPU";s.cycles.filter_width=.75
        s.cycles.pixel_filter_type="BLACKMAN_HARRIS"
        prefs=self.bpy.context.preferences.addons["cycles"].preferences
        self.gpu_saved=dict(type=prefs.compute_device_type,devices=[])
        prefs.compute_device_type="OPTIX";prefs.get_devices()
        self.gpu_saved["devices"]=[(d.id,d.type,bool(d.use)) for d in prefs.devices]
        selected=[d for d in prefs.devices if d.type=="OPTIX" and d.name=="NVIDIA GeForce RTX 3080 Ti"]
        need(len(selected)==1,"Exact one RTX3080Ti OptiX device required")
        for device in prefs.devices:device.use=device==selected[0]
        self.result["gpu"]=dict(compute_device_type=prefs.compute_device_type,
            devices=[dict(id=d.id,name=d.name,type=d.type,use=bool(d.use)) for d in prefs.devices])
        if self.shader_mode is not None:
            counts = dict(Counter(node.type for node in tree.nodes))
            declarations = [dict(name=aov.name,type=aov.type) for aov in s.view_layers[0].aovs]
            need(counts == NODE_COUNTS and not declarations, "Beauty fixture must retain original13nodes and no AOV declarations")
            self.result["beauty_graph"] = dict(node_counts=counts, nodes=sum(counts.values()),
                aov_declarations=declarations, original_graph_unchanged=True)
            self.shader_saved = bool(s.cycles.shading_system)
            s.cycles.shading_system = self.shader_mode == "osl"
            self.result["shader"] = shader_contract(self.shader_mode, s, self.cycles)
        self.execution.verify("after_project_material_append")
        self.result["project_source_after_append"]=sha_file(SCENE)
        need(self.result["project_source_after_append"]==SCENE_SHA,"Project source changed during append")

    def check_semantic(self, message):
        actual = self.semantic()
        if digest(actual) != self.recipe:
            raw = json.dumps(actual, sort_keys=True, allow_nan=False).encode("utf-8")
            self.result.setdefault("failed_semantic", actual if len(raw) <= 64*1024 else
                dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),detail="Witness exceeds64KiB"))
            self.result.setdefault("semantic_failure_message", message)
        need(digest(actual) == self.recipe, message)

    def guard(self):
        factor_contract(self.factor,os.environ,FACTOR_AT_IMPORT)
        if self.recipe is not None:self.check_semantic("Fixed project fixture changed between jobs")
        need(sha_file(SCENE)==SCENE_SHA,"Original project scene changed")
        need(source_pins(self.execution.source_ref)==self.source_files,"Executed queue helper changed before release")
        self.execution.verify("before_queue_engine_release")
        ReadbackFixture.pre_close_guard(self)

    def stock_beauty(self, index):
        from buffers import NativeFieldReader
        path = self.out/"beauty_transport.exr"
        need(type(index) is int and 0 <= index < 5 and not path.exists(), "Finite fresh beauty transport required")
        r = self.scene.render; r.filepath = str(path)
        before = {pointer(x) for x in self.bpy.data.images}
        began = time.monotonic()
        with self.bpy.context.temp_override(scene=self.scene, view_layer=self.scene.view_layers[0]):
            result = self.bpy.ops.render.render(scene=self.scene.name, write_still=True)
        render_seconds = time.monotonic()-began
        need(result == {"FINISHED"} and path.is_file() and 0 < path.stat().st_size <= 32*2**20,
            "Bounded stock beauty EXR missing or render unfinished")
        file = dict(bytes=path.stat().st_size, sha256=sha_file(path))
        images = BeautyFileImages(self.bpy, path)
        rgba = NativeFieldReader(lambda: images, max_pixels=FILM[0]*FILM[1], unlink=True).read_rgba(path, FILM)
        need(not path.exists() and {pointer(x) for x in self.bpy.data.images} == before,
            "Beauty FILE transport retained an image or file")
        return rgba, dict(seconds=time.monotonic()-began, render_write_seconds=render_seconds,
            native_sampling_seconds_requires_supervisor_log=True, render_calls=1,
            transport="Stock CYCLES RGBA32EXR/public bulk FILE read; no custom AOV reads", file=file,
            temporary_exr_and_image_removed=True)

    def run_beauty(self):
        r = self.scene.render; settings = r.image_settings
        self.stock_saved = dict(persistent=r.use_persistent_data,
            shading_system=self.shader_saved, filepath=r.filepath,
            image={name:getattr(settings,name) for name in ("file_format","color_mode","color_depth","exr_codec")})
        r.use_persistent_data=True
        settings.file_format="OPEN_EXR";settings.color_mode="RGBA";settings.color_depth="32";settings.exr_codec="ZIP"
        def matrices():
            return dict(camera=[list(row) for row in self.camera.matrix_world],
                lights=[[list(row) for row in light.matrix_world] for light in self.lights])
        self.result["owned_layer_update"] = dict(before=matrices())
        with self.bpy.context.temp_override(scene=self.scene, view_layer=self.scene.view_layers[0]):
            self.bpy.context.view_layer.update()
        self.result["owned_layer_update"]["after"] = matrices()
        semantic=self.semantic();self.recipe=digest(semantic)
        self.result["fixed_semantic"]=semantic;self.result["fixed_semantic_sha256"]=self.recipe
        def emit(row):
            beauty_cache_contract(os.environ, CACHE_AT_IMPORT)
            factor_contract(self.factor,os.environ,FACTOR_AT_IMPORT)
            self.check_semantic("Beauty render changed fixed project inputs")
            self.result["candidate"].append(row);self.at(row["label"]+".read")
        last, rows, repeat = run_beauty_frames(self.stock_beauty, self.np, emit)
        self.result["repeat"]=repeat;self.result["last_frame"]=beauty_record(last,self.np)
        path=self.out/"last_beauty.npz";need(not path.exists(),"Preserve existing raw beauty")
        self.np.savez(path,rgba=last)
        self.result["last_archive"]=dict(file=path.name,bytes=path.stat().st_size,sha256=sha_file(path),logical_array_bytes=last.nbytes)
        need(path.stat().st_size<=16*2**20+4096,"Last-only beauty archive exceeded bound")
        self.guard()
        self.result.update(api_supported=True,stock_jobs=5,actual_gpu_execution_requires_supervisor_log=True)

    def run(self):
        self.build()
        if self.shader_mode is not None:
            self.run_beauty(); return
        self.manager=CyclesReadback(self.bpy,self.np,self.cycles,self.scene,self.scene.view_layers[0],
            max_pixels=FILM[0]*FILM[1],pre_close=self.guard)
        with self.manager:
            self.bpy.context.view_layer.update()
            with self.bpy.context.temp_override(scene=self.scene,view_layer=self.scene.view_layers[0]):
                self.bpy.context.view_layer.update()
            semantic=self.semantic();self.recipe=digest(semantic)
            self.result["fixed_semantic"]=semantic;self.result["fixed_semantic_sha256"]=self.recipe
            def emit(row):
                factor_contract(self.factor,os.environ,FACTOR_AT_IMPORT)
                need(digest(self.semantic())==self.recipe,"Render changed fixed project inputs")
                self.result["candidate"].append(row);self.at(row["label"]+".read")
            last,rows,repeat=run_frames(self.manager,self.np,emit)
            self.result["repeat"]=repeat;self.result["last_frame"]=frame_record(last,self.np)
            path=self.out/"last_fields.npz";need(not path.exists(),"Preserve existing raw fields")
            self.np.savez(path,**dict(zip(("rgba","aid","weight","team"),last)))
            self.result["last_archive"]=dict(file=path.name,bytes=path.stat().st_size,
                sha256=sha_file(path),logical_array_bytes=sum(v.nbytes for v in last))
            need(path.stat().st_size<=28*2**20+4096,"Last-only raw archive exceeded bound")
            del last
        self.result.update(api_supported=True,manager_after_close=self.manager.stats())

    def close(self):
        try:
            if self.manager is not None:self.result["manager_close"]=self.manager.close()
            if self.stock_saved is not None:
                self.guard()  # Qualify all sources/owners BEFORE persistent data release.
                r=self.scene.render;saved=self.stock_saved
                r.use_persistent_data=saved["persistent"]
                r.filepath=saved["filepath"]
                for name,value in saved["image"].items():setattr(r.image_settings,name,value)
                self.result["stock_io_restored"]=(r.use_persistent_data==saved["persistent"]
                    and r.filepath==saved["filepath"] and all(getattr(r.image_settings,k)==v for k,v in saved["image"].items()))
                need(self.result["stock_io_restored"],"Beauty IO/persistence flags not restored")
            if self.shader_saved is not None:
                self.scene.cycles.shading_system=self.shader_saved
                need(self.scene.cycles.shading_system==self.shader_saved,"Shader mode not restored")
                self.result["shader_mode_restored"]=True
        finally:
            if self.gpu_saved is not None:
                prefs=self.bpy.context.preferences.addons["cycles"].preferences
                saved={(key,typ):use for key,typ,use in self.gpu_saved["devices"]}
                for device in prefs.devices:
                    if (device.id,device.type) in saved:device.use=saved[(device.id,device.type)]
                prefs.compute_device_type=self.gpu_saved["type"]
                current={(d.id,d.type):bool(d.use) for d in prefs.devices}
                self.result["gpu_preferences_restored"]=(prefs.compute_device_type==self.gpu_saved["type"]
                    and all(current.get(key)==use for key,use in saved.items()))
                self.result["gpu_preference_restore_scope"]="Original backend and post-discovery use flags; discovery may add process-local device entries. User preferences are never saved."
                need(self.result["gpu_preferences_restored"],"Process-local GPU preferences not restored")
        super().close()


def main():
    parser=argparse.ArgumentParser()
    for name in ("out","start-token"):parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--source-ref",required=True);parser.add_argument("--factor",choices=("quarter","default"),required=True)
    parser.add_argument("--shader-mode",choices=("svm","osl"),default=None)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    factor_contract(args.factor,os.environ,FACTOR_AT_IMPORT)
    if args.shader_mode is not None:
        need(args.factor == "quarter", "Matched beauty screen requires original quarter queue")
        beauty_cache_contract(os.environ, CACHE_AT_IMPORT)
    native_args=sys.argv[:sys.argv.index("--")]
    need("--debug-cycles" in native_args and any(native_args[i:i+2]==["--verbose","3"]
        for i in range(len(native_args)-1)), "Actual named Cycles allocation logging required")
    sources=source_pins(args.source_ref);budget=await_budget(args.start_token)
    out=args.out.resolve();work=(ROOT/"_work/cataphract-fast-export-20261102").resolve()
    need(out!=work and out.is_relative_to(work),"Owned numeric output required")
    out.mkdir(parents=True,exist_ok=True);need(not any(out.iterdir()),"Preserve previous evidence")
    from execution_inputs import ExecutionInputs
    execution=ExecutionInputs(ROOT,args.source_ref,"lance_walk")
    import bpy
    import numpy as np
    import cycles
    official_signature(bpy,cycles)
    fixture=QueueFixture(bpy,np,cycles,out,factor=args.factor,execution=execution,shader_mode=args.shader_mode)
    fixture.source_files=sources
    try:fixture.run()
    except BaseException as error:fixture.result["errors"].append(dict(stage=fixture.result["stage"],
        error=repr(error)[:2048],traceback=bounded_exception(error)))
    finally:
        try:fixture.close()
        except BaseException as error:
            fixture.result["cleanup_errors"].append(repr(error)[:2048])
            fixture.result.setdefault("cleanup_tracebacks",[]).append(bounded_exception(error))
    try:
        execution.verify("after_queue_fixture_close")
        need(source_pins(args.source_ref)==sources and sha_file(SCENE)==SCENE_SHA,"Queue source bookend changed")
        factor_contract(args.factor,os.environ,FACTOR_AT_IMPORT)
    except BaseException as error:fixture.result["errors"].append(dict(stage="source_bookend",
        error=repr(error)[:2048],traceback=bounded_exception(error)))
    fixture.result.update(source_ref=args.source_ref,source_files=sources,hard_job_bytes=budget,
        execution_inputs=execution.receipt(),quality_equivalence_verified=False,complete_bank=False,installed=False,
        complete=bool(fixture.result["api_supported"] and fixture.result.get("cleanup",{}).get("complete")
            and not fixture.result["errors"] and not fixture.result["cleanup_errors"]))
    save(out/"API_PROBE.json",fixture.result)
    need(fixture.result["complete"],"Project-material queue diagnostic incomplete; preserve API_PROBE.json")
    save(out/"NATIVE_COMPLETE.json",dict(source_ref=args.source_ref,
        api_probe_sha256=sha_file(out/"API_PROBE.json"),diagnostic_only=True,quality_equivalence_verified=False,
        actual_queue_slots_require_supervisor_allocation_log=True))


if __name__=="__main__":main()

