"""Finite factory-only CPU Cycles callback/pass API fixture; no exporter/assets.

Stock CYCLES supplies Combined references through transient32-bit EXR only.
A separate official-delegating
single-render engine supplies four-pass references. The candidate delegates the
same installed functions three times inside one live callback. This is an API
qualification, never a PBR/production/45-minute acceptance claim.
--separate-jobs-only explicitly excludes the known-negative multi-render loop.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))  # Cold runpy from repository CWD is supported.
PASSES=("Combined","CAT_API_Z","CAT_API_TEAM","CAT_API_WEIGHT")
KINDS=("scenes","objects","meshes","materials","worlds","cameras","lights","images","collections","node_groups","actions")
ADDON=Path("C:/Program Files/Blender Foundation/Blender 4.4/4.4/scripts/addons_core/cycles")
ADDON_SHA={"__init__.py":"8457411094a72d5932f094a58fa51728a1e30881845f0df5bede24eb211f497e",
           "engine.py":"a3f3681d3eb0c31cfaf243a4b0fde0f2b2abc331707a8798d63cfef05071d913"}
STATES=("A","B","A")


def need(value,message):
    if not value:raise RuntimeError(message)


def pointer(value):return value.as_pointer() if value is not None else 0


def registered_engine(bpy,identifier):
    return bpy.types.RenderEngine.bl_rna_get_subclass_py(identifier,None)


def save(path,value):
    raw=json.dumps(value,indent=2,allow_nan=False)+"\n"
    need(len(raw.encode())<=512*1024,"Bounded numeric receipt exceeded")
    path.write_text(raw,encoding="utf-8")


def pin_sources(ref):
    need(len(ref)==40 and all(c in "0123456789abcdef" for c in ref),"Committed full source reference required")
    rows={}
    for path in (Path(__file__).resolve(),HERE/"assembly_probe.py",HERE/"material_probe.py",
                 HERE.parent/"cataphract-export-speed-20261029/system_probe.py"):
        relative=path.relative_to(ROOT).as_posix();raw=path.read_bytes()
        native=subprocess.check_output(["git","-C",str(ROOT),"show",ref+":"+relative],
            creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0),timeout=20)
        need(raw.replace(b"\r\n",b"\n")==native,"Uncommitted callback fixture dependency: "+relative)
        rows[relative]=hashlib.sha256(raw).hexdigest()
    for name,digest in ADDON_SHA.items():
        need(hashlib.sha256((ADDON/name).read_bytes()).hexdigest()==digest,"Installed official Cycles addon changed: "+name)
    return rows


def context_state(bpy):
    c=bpy.context
    return dict(scene=pointer(c.scene),view_layer=pointer(c.view_layer),
        windows=[(pointer(w),pointer(w.scene),pointer(w.screen),pointer(w.workspace)) for w in bpy.data.window_managers[0].windows])


def main_ids(data):return {kind:{pointer(x):x for x in getattr(data,kind)} for kind in KINDS}


def factory_render_results(data):
    """Keep the native factory viewer ID; its renderer payload is an output sink."""
    need(data.filepath=="","Unsaved factory-only callback scene required")
    slots=[x for x in data.images if x.type=="RENDER_RESULT"]
    need(len(slots)<=1 and all(x.name=="Render Result" and x.source=="VIEWER"
        and x.users in (0,1) and not x.use_fake_user and x.library is None for x in slots),
        "Unrecognized factory RenderResult slot; preserve identities")
    return [dict(pointer=pointer(x),name=x.name,type=x.type,source=x.source,users=x.users,
        fake=x.use_fake_user,library=pointer(x.library),has_data_advisory=bool(x.has_data),
        payload_scope="Native renderer payload may change; ImageUser-free pixels are not inspected") for x in slots]


def source_state(ids):
    """Protected Main identities/users, object transforms/data, and node graph fields."""
    result={}
    for kind,items in ids.items():
        rows=[]
        for p,x in sorted(items.items()):
            row=dict(pointer=p,name=x.name,users=x.users,fake=x.use_fake_user)
            if kind=="objects":row.update(data=pointer(x.data),matrix=[list(v) for v in x.matrix_world],hide=x.hide_render)
            if kind=="images":row.update(type=x.type,source=x.source,library=pointer(x.library))
            if kind=="meshes":
                need(len(x.vertices)<=1024,"Factory-only protected mesh limit exceeded")
                row["geometry"]=dict(vertices=[list(v.co) for v in x.vertices],
                    polygons=[(list(p.vertices),p.material_index,p.use_smooth) for p in x.polygons],
                    uv={u.name:[list(v.uv) for v in u.data] for u in x.uv_layers})
            nt=getattr(x,"node_tree",None)
            if nt:
                row["graph"]=[(n.name,n.type,[(s.name,list(s.default_value) if getattr(s,"is_linked",False) is False
                    and hasattr(s,"default_value") and hasattr(s.default_value,"__len__") else
                    float(s.default_value) if hasattr(s,"default_value") and type(s.default_value) in (int,float,bool) else None)
                    for s in n.inputs]) for n in nt.nodes]
                row["links"]=[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in nt.links]
            rows.append(row)
        result[kind]=rows
    return result


def fields_from_result(result,np):
    need(result is not None and result.resolution_x==32 and result.resolution_y==32,"Live fixed32 RenderResult required")
    need(len(result.layers)==1,"Exactly one owned result layer required")
    fields={}
    for name in PASSES:
        value=result.layers[0].passes.get(name)
        need(value is not None,"Missing native render pass: "+name)
        channels=4 if name=="Combined" else 1
        need(value.channels==channels,"Unexpected native pass channels: "+name)
        values=np.empty(32*32*channels,np.float32)
        value.rect.foreach_get(values)
        need(np.isfinite(values).all(),"Nonfinite native pass: "+name)
        fields[name]=values.reshape(32,32,channels).copy()
    return fields


def check_fields(fields,state,np):
    rgba=fields["Combined"];alpha=rgba[:,:,3]
    weight=fields[PASSES[3]][:,:,0];team=fields[PASSES[2]][:,:,0];depth=fields[PASSES[1]][:,:,0]
    interior=(alpha>.99999)&(weight>.99999)
    need(int(interior.sum())>=64 and float(rgba[:,:,:3].max())>.01,"Native Combined/pass buffers are empty")
    need(float(np.max(np.abs(weight[interior]-1)))<=1e-5,"Interior WEIGHT mismatch")
    need(float(np.max(np.abs(team[interior]-.25)))<=1e-5,"Interior analytic TEAM mismatch")
    expected=3. if state=="A" else 4.
    need(float(np.max(np.abs(depth[interior]-expected)))<=1e-5,"Interior analytic camera Z mismatch")
    return dict(interior_pixels=int(interior.sum()),expected_plane_z=expected,analytic_scalar_scope="Opaque plane interior only; not stock AOV readback")


def differences(left,right,np):
    need(set(left)==set(right),"Compared pass sets differ")
    rows={}
    for name in left:
        a,b=left[name],right[name];need(a.shape==b.shape and a.dtype==b.dtype==np.float32,"Compared field layout changed")
        rows[name]=dict(max_abs=float(np.max(np.abs(a-b))),bit_changes=int(np.count_nonzero(a.view(np.uint32)!=b.view(np.uint32))))
    return rows


def cleanup_user_rows(owned,user_map):
    """RNA users and incoming MAIN-owner SETs are different observables."""
    def identity(x):
        return dict(pointer=pointer(x),name=x.name,rna_type=getattr(getattr(x,"bl_rna",None),"identifier",type(x).__name__),
            users=int(x.users),fake=bool(x.use_fake_user),extra=bool(getattr(x,"use_extra_user",False)),
            embedded=bool(getattr(x,"is_embedded_data",False)))
    need(sum(map(len,owned.values()))<=64,"Bounded cleanup user inventory exceeded")
    rows=[]
    for kind,items in owned.items():
        for item in items:
            incoming=user_map.get(item,set());need(len(incoming)<=64,"Bounded incoming-owner inventory exceeded")
            row=identity(item);row.update(kind=kind,owner_count=len(incoming),
                incoming_owners=sorted((identity(x) for x in incoming),key=lambda x:x["pointer"]),
                users_minus_fake=int(item.users)-int(item.use_fake_user),
                count_scope="user_map is a MAIN-owner SET, not a counted-reference total; private EXTRAUSER_SET not inspected")
            rows.append(row)
    return rows


class Fixture:
    def __init__(self,bpy,np,cycles,out,*,separate_jobs_only=False):
        need(type(separate_jobs_only) is bool,"Explicit separate-job mode required")
        self.bpy,self.np,self.cycles,self.out=bpy,np,cycles,out
        self.separate_jobs_only=separate_jobs_only
        self.before=main_ids(bpy.data);self.protected=source_state(self.before);self.context=context_state(bpy)
        self.owned={kind:[] for kind in KINDS};self.classes=[];self.single_index=0
        self.result=dict(complete=False,api_supported=False,stage="initial",errors=[],cleanup_errors=[],
            references=dict(stock_combined=[],delegating_all_passes=[]),candidate=[],callback_entries={},
            delegates=dict(create_updates=0,resets_inside_callback=0,renders=0,frame_finishes=0,frees=0),
            source_coverage="Factory Main ID/users, original object transforms/data and node graph fields",
            fixed=dict(film=[32,32],samples=64,device="CPU",threads=2,states=list(STATES),roi="fixed full film"),
            mode="separate-jobs-only" if separate_jobs_only else "callback-loop",loop_tested=not separate_jobs_only,
            quality_equivalence_verified=False,complete_bank=False,installed=False)
        self.arrays={};self.stock_class=cycles.CyclesRender

    def at(self,stage):self.result["stage"]=stage;save(self.out/"API_PROBE.json",self.result)
    def own(self,kind,value):
        need(pointer(value) not in self.before[kind],"Allocation aliases protected Main ID")
        self.owned[kind].append(value);return value
    def build(self):
        b=self.bpy;self.at("build")
        self.result["factory_render_result_before"]=factory_render_results(b.data)
        self.scene=self.own("scenes",b.data.scenes.new("CAT_Callback_API"));s=self.scene
        s.render.engine="CYCLES";s.cycles.device="CPU";s.cycles.samples=64
        s.cycles.use_adaptive_sampling=False;s.cycles.use_denoising=False;s.cycles.seed=0;s.cycles.use_animated_seed=False
        s.cycles.max_bounces=4;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=2
        s.render.threads_mode="FIXED";s.render.threads=2;s.render.use_persistent_data=True
        s.render.resolution_x=s.render.resolution_y=32;s.render.resolution_percentage=100
        s.render.use_compositing=s.render.use_sequencer=s.render.use_motion_blur=False
        s.render.film_transparent=True;s.render.use_border=False;s.use_nodes=False
        world=self.own("worlds",b.data.worlds.new("CAT_Callback_World"));world.use_nodes=True
        world.node_tree.nodes.get("Background").inputs["Strength"].default_value=.05;s.world=world
        mesh=self.own("meshes",b.data.meshes.new("CAT_Callback_Plane"))
        mesh.from_pydata([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[],[(0,1,2,3)]);mesh.update()
        uv=mesh.uv_layers.new(name="UVMap")
        for item,value in zip(uv.data,((0,0),(1,0),(1,1),(0,1))):item.uv=value
        obj=self.own("objects",b.data.objects.new("CAT_Callback_Plane",mesh));s.collection.objects.link(obj)
        self.material=self.own("materials",b.data.materials.new("CAT_Callback_Material"));self.material.use_nodes=True
        bs=self.material.node_tree.nodes.get("Principled BSDF");bs.inputs["Roughness"].default_value=.6;mesh.materials.append(self.material)
        nt=self.material.node_tree;camera=nt.nodes.new("ShaderNodeCameraData")
        for name in PASSES[1:]:
            a=s.view_layers[0].aovs.add();a.name=name;a.type="VALUE"
            node=nt.nodes.new("ShaderNodeOutputAOV");node.aov_name=name
            if name==PASSES[1]:nt.links.new(camera.outputs["View Z Depth"],node.inputs["Value"])
            else:node.inputs["Value"].default_value=.25 if name==PASSES[2] else 1.
        camera_data=self.own("cameras",b.data.cameras.new("CAT_Callback_Camera"));camera_data.type="ORTHO";camera_data.ortho_scale=3
        self.camera=self.own("objects",b.data.objects.new("CAT_Callback_Camera",camera_data));s.collection.objects.link(self.camera);s.camera=self.camera
        self.lights=[]
        for i,position in enumerate(((-1,-1,2),(1,1,2))):
            ld=self.own("lights",b.data.lights.new("CAT_Callback_Light"+str(i),"AREA"));ld.energy=100;ld.size=2
            ob=self.own("objects",b.data.objects.new(ld.name,ld));s.collection.objects.link(ob);ob.location=position;self.lights.append(ob)

    def apply(self,state):
        need(state in ("A","B"),"Finite A/B state required")
        self.camera.location=(0,0,3 if state=="A" else 4)
        self.material.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=(.8,.12,.04,1) if state=="A" else (.04,.2,.8,1)
        self.lights[0].data.energy=100 if state=="A" else 55

    def archive(self,label,fields):
        need(len(self.arrays)<9 and sum(v.nbytes for v in fields.values())<=32*32*7*4,"Finite native field archive exceeded")
        self.arrays[label]={k:v.copy() for k,v in fields.items()}
        self.np.savez_compressed(self.out/(label+".npz"),**fields)
        return {k:dict(shape=list(v.shape),dtype=str(v.dtype),sha256=hashlib.sha256(v.tobytes()).hexdigest()) for k,v in fields.items()}

    def free(self,engine):
        if getattr(engine,"session",None):
            self.cycles.engine.free(engine);self.result["delegates"]["frees"]+=1
        engine.session=None  # Official free deletes it; outer frame_finish can still be called.

    def callback(self,engine,dg,loop):
        label="candidate" if loop else "single";self.result["callback_entries"][label]=self.result["callback_entries"].get(label,0)+1
        handle=getattr(engine,"session",None)
        try:
            need(dg.mode=="RENDER" and pointer(dg.scene)==pointer(self.scene),"Actual owned render depsgraph required")
            for index in (range(3) if loop else (self.single_index,)):
                state=STATES[index];self.at(label+".before_update."+str(index));self.apply(state);dg.update()
                self.cycles.engine.reset(engine,self.bpy.data,dg);self.result["delegates"]["resets_inside_callback"]+=1
                need(engine.session==handle,"Outer BlenderSession handle unexpectedly changed")
                self.at(label+".before_render."+str(index));began=time.monotonic()
                self.cycles.CyclesRender.render(engine,dg);self.result["delegates"]["renders"]+=1
                self.cycles.CyclesRender.render_frame_finish(engine);self.result["delegates"]["frame_finishes"]+=1
                fields=fields_from_result(engine.get_result(),self.np);proof=check_fields(fields,state,self.np)
                key=label+"_"+str(index);record=dict(state=state,seconds=time.monotonic()-began,
                    outer_session_handle=int(handle),inner_session_reuse_directly_observed=False,analytic=proof,fields=self.archive(key,fields))
                rows=self.result["candidate"] if loop else self.result["references"]["delegating_all_passes"]
                rows.append(record);self.at(label+".after_read."+str(index))
        except BaseException as error:
            self.result["errors"].append(dict(stage=self.result["stage"],error=repr(error)));raise
        finally:self.free(engine)

    def engine_class(self,loop):
        owner=self;official=self.cycles.CyclesRender
        class Engine(self.bpy.types.RenderEngine):
            bl_idname="CAT_CYCLES_LOOP_API" if loop else "CAT_CYCLES_SINGLE_API"
            bl_label="Owned Cycles callback API fixture"
            def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);self.session=None
            def __del__(self):
                try:owner.free(self)
                except Exception as error:owner.result["cleanup_errors"].append("engine destructor: "+repr(error))
            def update(self,data,dg):
                try:official.update(self,data,dg);owner.result["delegates"]["create_updates"]+=1
                except BaseException as error:
                    owner.result["errors"].append(dict(stage=owner.result["stage"],error="engine.update: "+repr(error)))
                    owner.free(self);raise
            def render(self,dg):owner.callback(self,dg,loop)
            def render_frame_finish(self):
                if getattr(self,"session",None):official.render_frame_finish(self)
            def update_render_passes(self,scene,layer):official.update_render_passes(self,scene,layer)
        Engine.__name__="CAT_CyclesLoopAPI" if loop else "CAT_CyclesSingleAPI"
        need(registered_engine(self.bpy,Engine.bl_idname) is None,"Owned engine identifier already registered")
        for name in ("bl_use_eevee_viewport","bl_use_preview","bl_use_exclude_layers","bl_use_spherical_stereo","bl_use_custom_freestyle","bl_use_alembic_procedural"):
            setattr(Engine,name,getattr(official,name))
        self.bpy.utils.register_class(Engine);self.classes.append(Engine);return Engine

    def render_job(self,engine,*,write_still=False):
        self.scene.render.engine=engine
        with self.bpy.context.temp_override(scene=self.scene,view_layer=self.scene.view_layers[0]):
            need(self.bpy.ops.render.render(scene=self.scene.name,write_still=write_still)=={"FINISHED"},"Native render operator did not finish")

    def stock_combined(self,index):
        """Approved reference-only transport; native RenderResult Image has no ImageUser."""
        path=self.out/("stock_reference_"+str(index)+".exr")
        need(not path.exists(),"Preserve previous stock reference EXR")
        r=self.scene.render;r.image_settings.file_format="OPEN_EXR"
        r.image_settings.color_depth="32";r.image_settings.color_mode="RGBA";r.filepath=str(path)
        self.render_job("CYCLES",write_still=True)
        need(path.is_file() and 0<path.stat().st_size<=1024*1024,"Finite stock reference EXR missing")
        digest=hashlib.sha256(path.read_bytes()).hexdigest();size=path.stat().st_size
        image=self.own("images",self.bpy.data.images.load(str(path),check_existing=False))
        need(image.type=="IMAGE" and image.source=="FILE" and tuple(image.size)==(32,32)
             and len(image.pixels)==32*32*4,"Stock FILE Combined pixels unavailable")
        a=self.np.empty(32*32*4,self.np.float32);image.pixels.foreach_get(a);a=a.reshape(32,32,4)
        need(self.np.isfinite(a).all() and float(a[:,:,:3].max())>.01 and float(a[:,:,3].max())>.99,"Stock Combined pixels empty/nonfinite")
        # RNA_Main_images_load explicitly drops the returned initial user. No
        # image is linked to an editor/node; refuse rather than unlink users.
        need(image.users==0 and not self.bpy.data.user_map(subset={image}).get(image),"Stock FILE image retained external users")
        image_index=self.owned["images"].index(image)
        self.bpy.data.images.remove(image,do_unlink=False);del self.owned["images"][image_index]
        need(hashlib.sha256(path.read_bytes()).hexdigest()==digest,"Stock temporary EXR changed before removal")
        path.unlink()
        return a,dict(bytes=size,sha256=digest,temporary_exr_removed=True,file_image_removed=True,
            transport="Untouched stock CYCLES -> temporary32bitRGBAEXR -> FILE bulkcopy; not callback AOV transport")

    def run(self):
        self.build()
        for index,state in enumerate(STATES):
            self.apply(state);self.at("stock.before_render."+str(index))
            a,transport=self.stock_combined(index)
            self.result["references"]["stock_combined"].append(dict(state=state,fields=self.archive("stock_"+str(index),{"Combined":a}),scalar_passes_read=False,transport=transport))
        single=self.engine_class(False)
        for index in range(3):
            self.single_index=index;self.apply(STATES[index]);self.at("single.before_job."+str(index));self.render_job(single.bl_idname)
        if not self.separate_jobs_only:
            loop=self.engine_class(True);self.apply("A");self.at("candidate.before_job");self.render_job(loop.bl_idname)
        self.qualify_fields()

    def qualify_fields(self):
        expected=dict(single=3) if self.separate_jobs_only else dict(single=3,candidate=1)
        need(self.result["callback_entries"]==expected,"Exact mode-specific callback coverage required")
        need(len(self.result["references"]["delegating_all_passes"])==3 and not self.result["errors"],"Missing callback pass coverage")
        need(len(self.result["candidate"])==(0 if self.separate_jobs_only else 3),"Unexpected loop coverage for selected mode")
        label="single" if self.separate_jobs_only else "candidate"
        comparisons=[];self.result["comparisons"]=comparisons
        for index in range(3):
            candidate=self.arrays[label+"_"+str(index)];reference=self.arrays["single_"+str(index)]
            analytic=check_fields(candidate,STATES[index],self.np)
            p={} if self.separate_jobs_only else differences(candidate,reference,self.np)
            stock=differences({"Combined":candidate["Combined"]},self.arrays["stock_"+str(index)],self.np)
            comparisons.append(dict(delegating_all_passes=p,actual_stock_combined=stock,analytic_scalars=analytic))
            need(all(r["max_abs"]<=1e-5 for r in (*p.values(),*stock.values())),"Fixed-film native API fields differ beyond1e-5")
        repeat=differences(self.arrays[label+"_0"],self.arrays[label+"_2"],self.np)
        need(all(r["max_abs"]<=1e-5 for r in repeat.values()),"A repeat changed")
        changed=differences(self.arrays[label+"_0"],self.arrays[label+"_1"],self.np)
        need(changed["Combined"]["max_abs"]>.01 and changed[PASSES[1]]["max_abs"]>.5,"B state did not actually update")
        self.result.update(comparisons=comparisons,repeat=repeat,changed_state=changed,api_supported=True,
            support_scope="Separate native render jobs; loop untested" if self.separate_jobs_only else "One native callback A/B/A")

    def qualified_scene_extra(self,now,user_map):
        scene=getattr(self,"scene",None);scenes=self.owned["scenes"]
        if scene is None or len(scenes)!=1 or pointer(scenes[0])!=pointer(scene):return None
        p=pointer(scene)
        if (p in self.before["scenes"] or p not in now["scenes"] or scene.library is not None
                or scene.is_embedded_data or scene.bl_rna.identifier!="Scene" or scene.use_fake_user
                or scene.users!=1 or not scene.use_extra_user or user_map.get(scene)
                or p==self.context["scene"] or not any(s.library is None for s in self.before["scenes"].values())):
            return None
        return scene

    def close(self):
        b=self.bpy;self.at("cleanup.preflight")
        identifiers=[cls.bl_idname for cls in self.classes]
        now=main_ids(b.data);owned={k:{pointer(x) for x in a} for k,a in self.owned.items()}
        transients=[x for p,x in now["images"].items() if p not in self.before["images"] and p not in owned["images"]]
        need(all(x.type=="RENDER_RESULT" and x.name=="Render Result" and x.users in (0,1)
            and not x.use_fake_user and x.library is None for x in transients),"Unclassified native image allocation; preserve IDs")
        transient_ids={pointer(x) for x in transients}
        need(all(set(now[k])==set(self.before[k])|owned[k]|(transient_ids if k=="images" else set()) for k in KINDS),"Unexpected native Main delta; preserve IDs")
        need(context_state(b)==self.context and self.cycles.CyclesRender is self.stock_class
             and registered_engine(b,self.stock_class.bl_idname) is self.stock_class,"Original context/stock Cycles class changed")
        need(len(set(identifiers))==len(identifiers) and all(registered_engine(b,c.bl_idname) is c for c in self.classes),"Owned engine registry identity changed")
        allowed=set().union(*owned.values())|{pointer(s.collection) for s in self.owned["scenes"]}
        subset={x for a in self.owned.values() for x in a}|set(transients)
        user_map=b.data.user_map(subset=subset)
        self.result["cleanup_user_rows"]=cleanup_user_rows(self.owned,user_map)
        self.result["cleanup_structural_refs"]=dict(
            scenes=[dict(pointer=pointer(s),camera=pointer(s.camera),world=pointer(s.world),
                master_collection=pointer(s.collection),objects=[pointer(o) for o in s.collection.objects]) for s in self.owned["scenes"]],
            objects=[dict(pointer=pointer(o),data=pointer(o.data)) for o in self.owned["objects"]],
            meshes=[dict(pointer=pointer(m),materials=[pointer(x) for x in m.materials]) for m in self.owned["meshes"]])
        self.at("cleanup.user_inventory")  # Durable before the unchanged refusal or any registry/ID mutation.
        need(all(pointer(user) in allowed for users in user_map.values() for user in users),"Owned fixture retained external users; preserve IDs")
        need(all(not user_map.get(x) for x in transients),"Native RenderResult acquired Main owners; preserve IDs")
        extra_scene=self.qualified_scene_extra(now,user_map)
        need(all((x.users==len(user_map.get(x,set())) or (extra_scene is not None and pointer(x)==pointer(extra_scene)))
            and not x.use_fake_user for a in self.owned.values() for x in a),
             "Owned fixture user counts do not match complete incoming-owner preflight")
        need(source_state({k:{p:now[k][p] for p in self.before[k]} for k in KINDS})==self.protected,"Protected source fields/users changed")
        if extra_scene is not None:
            row=dict(pointer=pointer(extra_scene),before_users=extra_scene.users,before_extra=extra_scene.use_extra_user)
            self.result["owned_scene_extra_release"]=row
            extra_scene.use_extra_user=False  # Public rna_ID setter -> id_us_clear_real, never user_clear/private tags.
            row.update(after_users=extra_scene.users,after_extra=extra_scene.use_extra_user)
            self.at("cleanup.owned_scene_extra_released")
            need(extra_scene.users==0 and not extra_scene.use_extra_user,"Qualified owned Scene extra-user release did not reach zero")
        # RNA unregister frees persistent render data globally. All identities,
        # incoming Main owners, source/context and registry checks precede it.
        for cls in reversed(self.classes):b.utils.unregister_class(cls)
        self.classes.clear()
        need(all(registered_engine(b,name) is None for name in identifiers),"Owned engine class retained registration")
        for kind in ("scenes","objects","meshes","materials","lights","cameras","worlds","images"):
            for item in self.owned[kind]:
                need(item.users==0,"Owned fixture ID retained users during dependency cleanup: "+item.name)
                getattr(b.data,kind).remove(item,do_unlink=False)
        final=main_ids(b.data)
        need(all(set(final[k])==set(self.before[k])|(transient_ids if k=="images" else set()) for k in KINDS),"Unexpected Main IDs after cleanup")
        need(source_state({k:{p:final[k][p] for p in self.before[k]} for k in KINDS})==self.protected,"Protected Main/source state changed after cleanup")
        need(context_state(b)==self.context and self.cycles.CyclesRender is self.stock_class
             and registered_engine(b,self.stock_class.bl_idname) is self.stock_class,"Original context/stock Cycles class changed")
        need(all(x.users in (0,1) and not b.data.user_map(subset={x}).get(x) for x in transients),"Renderer transient ownership changed after jobs freed")
        self.result["cleanup"]=dict(complete=True,protected_main_and_source_exact=True,all_main_ids_exact=not transients,
            renderer_transients_retained=[dict(pointer=pointer(x),name=x.name,type=x.type,users=x.users,
                reason="Native RenderResult initial reference retained; not user_clear/forced removal") for x in transients],
            context_exact=True,stock_registration_preserved=True,owned_classes_unregistered=True,
            remaining_owned_source_ids=0,removed={k:len(a) for k,a in self.owned.items()})
        if "factory_render_result_before" in self.result:
            self.result["factory_render_result_after"]=factory_render_results(b.data)
            fields=("pointer","name","type","source","users","fake","library")
            before=[tuple(row[k] for k in fields) for row in self.result["factory_render_result_before"]]
            after=[tuple(row[k] for k in fields) for row in self.result["factory_render_result_after"]
                   if row["pointer"] in self.before["images"]]
            need(after==before,"Factory RenderResult identity/metadata changed")
            self.result["cleanup"]["factory_render_result_identity_metadata_exact"]=True


def main():
    parser=argparse.ArgumentParser()
    for name in ("out","start-token"):parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--source-ref",required=True)
    parser.add_argument("--separate-jobs-only",action="store_true",help="Qualify one-render direct-pass delegates only; do not run/promote the known-negative loop.")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    sources=pin_sources(args.source_ref)
    import assembly_probe
    budget=assembly_probe.await_budget(args.start_token);need(0<budget<=2*2**30,"Callback API fixture requires at most2GiB hard Job")
    out=args.out.resolve();root=(ROOT/"_work/cataphract-fast-export-20261102").resolve()
    need(out!=root and out.is_relative_to(root),"Owned callback numeric output required");out.mkdir(parents=True,exist_ok=True)
    need(not any(out.iterdir()),"Preserve previous callback evidence; choose empty output")
    import bpy
    import numpy as np
    import cycles
    need(bpy.app.background and bpy.app.version==(4,4,0) and bpy.app.build_hash==b"05377985c527","Exact background Blender4.4.0 required")
    need(Path(cycles.__file__).resolve()==(ADDON/"__init__.py").resolve(),"Unexpected imported Cycles addon")
    need(Path(cycles.engine.__file__).resolve()==(ADDON/"engine.py").resolve(),"Unexpected imported Cycles engine delegate")
    fixture=Fixture(bpy,np,cycles,out,separate_jobs_only=args.separate_jobs_only)
    try:fixture.run()
    except BaseException as error:fixture.result["errors"].append(dict(stage=fixture.result["stage"],error=repr(error)))
    finally:
        try:fixture.close()
        except BaseException as error:fixture.result["cleanup_errors"].append(repr(error))
    try:need(pin_sources(args.source_ref)==sources,"Callback source/addon bookend changed")
    except BaseException as error:fixture.result["errors"].append(dict(stage="source_bookend",error=repr(error)))
    result=fixture.result;result.update(source_ref=args.source_ref,source_files=sources,addon_sha256=ADDON_SHA,hard_job_bytes=budget,
        complete=bool(result["api_supported"] and result.get("cleanup",{}).get("complete") and not result["errors"] and not result["cleanup_errors"]))
    save(out/"API_PROBE.json",result)
    if not result["complete"]:raise RuntimeError("Cycles callback API fixture failed; preserved API_PROBE.json")
    save(out/"NATIVE_COMPLETE.json",dict(source_ref=args.source_ref,api_probe_sha256=hashlib.sha256((out/"API_PROBE.json").read_bytes()).hexdigest(),
        api_supported=True,mode=result["mode"],loop_tested=result["loop_tested"],support_scope=result["support_scope"],
        quality_equivalence_verified=False,complete_bank=False,installed=False))


if __name__=="__main__":main()
