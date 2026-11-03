"""Opt-in action-lifetime joined geometry; no renderer or source writes.

Cold native joins compile complete typed domain mappings. Warm poses refresh
the SAME owned Mesh IDs from current snapshots. Unknown structure fails closed.
This remains experimental until native multi-pose and final-pixel gates pass.
"""
import time

import numpy as np

from join_layout import compile_layout, identity_layout, exact_topology, matches_topology
from join_probe import OwnedIDs
from occluder_join import (BUILTINS, LAYOUT, TAGS, OccluderJoin, attribute, fetch,
    material_key, matrix_key, ray_key)
from joined_render_catalog import JoinedRenderCatalog, material_ids, pointer


MAX_BYTES=128*1024**2


def need(value,message):
    if not value:raise RuntimeError(message)


def topology(mesh,*,name="joined",ordinal=0):
    return dict(name=name,ordinal=ordinal,vertex_count=len(mesh.vertices),
        edge_vertices=fetch(mesh.edges,"vertices","i4",2),
        loop_vertices=fetch(mesh.loops,"vertex_index","i4")[:,0].copy(),
        loop_edges=fetch(mesh.loops,"edge_index","i4")[:,0].copy(),
        face_starts=fetch(mesh.polygons,"loop_start","i4")[:,0].copy(),
        face_counts=fetch(mesh.polygons,"loop_total","i4")[:,0].copy())


def field_schema(mesh):
    uvs=tuple((layer.name,layer.active_render,layer.active_clone) for layer in mesh.uv_layers)
    names={name for name,_,_ in uvs}
    attrs=tuple(sorted((a.name,a.domain,a.data_type) for a in mesh.attributes
        if a.name not in BUILTINS and a.name not in names))
    return (uvs,mesh.uv_layers.active_index,attrs,mesh.normals_domain,mesh.has_custom_normals)


def fields(mesh):
    result={"uv:"+layer.name:("CORNER","FLOAT2",fetch(layer.data,"uv","f4",2)) for layer in mesh.uv_layers}
    names={layer.name for layer in mesh.uv_layers}
    for attr in mesh.attributes:
        if attr.name not in BUILTINS and attr.name not in names:
            result["attr:"+attr.name]=(attr.domain,attr.data_type,attribute(attr))
    return result


def same_bytes(left,right):
    return left.dtype==right.dtype and left.shape==right.shape and np.array_equal(left.view(np.uint8),right.view(np.uint8))


class PersistentFieldMismatch(RuntimeError):
    def __init__(self,field,actual,expected):
        proof=dict(stage="persistent_field_readback",field=field,actual_dtype=actual.dtype.str,
            expected_dtype=expected.dtype.str,actual_shape=list(actual.shape),expected_shape=list(expected.shape))
        if actual.dtype==expected.dtype and actual.shape==expected.shape:
            left,right=actual.reshape(-1),expected.reshape(-1);changed=0;maximum=0.;examples=[]
            for offset in range(0,left.size,8192):
                aa,bb=left[offset:offset+8192],right[offset:offset+8192]
                bits=aa.view(np.uint8).reshape(-1,aa.dtype.itemsize)!=bb.view(np.uint8).reshape(-1,bb.dtype.itemsize)
                indices=np.flatnonzero(bits.any(1));changed+=len(indices)
                if aa.dtype.kind in "fiu":
                    delta=np.abs(aa.astype(np.float64)-bb.astype(np.float64))
                    if np.isfinite(delta).all():maximum=max(maximum,float(delta.max(initial=0.)))
                for index in indices[:max(0,8-len(examples))]:
                    examples.append(dict(index=offset+int(index),actual=repr(aa[index].item()),expected=repr(bb[index].item())))
            proof.update(changed_elements=changed,maximum_abs_error=maximum,examples=examples)
        self.diagnostic=proof
        super().__init__("Persistent exact field readback differs: "+field)


def require_array(field,actual,expected):
    if not same_bytes(actual,expected):raise PersistentFieldMismatch(field,actual,expected)


class PoseFields:
    """One fresh read per distinct source, not per appearance/material tuple."""
    def __init__(self,cap,ordinals,*,maximum_bytes=MAX_BYTES):
        self.cap,self.rows,self.coordinate_cache=cap,{},{}
        self.maximum_bytes=maximum_bytes;self.topology_results={}
        need(type(maximum_bytes) is int and 0<maximum_bytes<=MAX_BYTES,"Explicit fresh pose field budget required")
        allocated=0
        for name,ordinal in ordinals.items():
            clone=cap.clones[name]
            self.validate_clone(clone,name)
            mesh=clone.data
            row=dict(topology=topology(mesh,name=name,ordinal=ordinal),schema=field_schema(mesh),
                ray=ray_key(cap.clones[name]),
                position=fetch(mesh.vertices,"co","f4",3),normal=fetch(mesh.corner_normals,"vector","f4",3),
                material_index=fetch(mesh.polygons,"material_index","i4")[:,0].copy(),fields=fields(mesh))
            arrays=[v for v in row["topology"].values() if isinstance(v,np.ndarray)]
            arrays += [row[k] for k in ("position","normal","material_index")]
            arrays += [value[2] for value in row["fields"].values()]
            allocated+=sum(value.nbytes for value in arrays)
            need(allocated<=self.maximum_bytes,"Fresh pose fields exceed shared numeric budget")
            need(all(np.isfinite(value).all() for value in arrays if value.dtype.kind=="f"),"Nonfinite current source field")
            self.rows[ordinal]=row
        self.bytes=allocated

    @staticmethod
    def validate_clone(clone,name):
        need(clone.type=="MESH" and clone.parent is None and not len(clone.constraints) and not len(clone.modifiers),
            "Current snapshot must be an evaluated unparented unconstrained Mesh: "+name)

    def coordinate(self,name,key):
        identity=(name,key)
        if identity not in self.coordinate_cache:
            inverse=np.array(self.cap.coordinate_matrices[key].inverted())
            values=self.cap.points[name]@inverse[:3,:3].T+inverse[:3,3]
            values=values.astype(np.float32)
            self.bytes+=values.nbytes
            need(self.bytes<=self.maximum_bytes and np.isfinite(values).all(),"Fresh coordinate field exceeds budget/is nonfinite")
            self.coordinate_cache[identity]=values
        return self.coordinate_cache[identity]

    def topology_matches(self,ordinal,key):
        identity=(ordinal,key)
        if identity not in self.topology_results:
            self.topology_results[identity]=matches_topology(self.rows[ordinal]["topology"],key)
        return self.topology_results[identity]


def case_contract(cap):
    return tuple((key,case["role"],tuple(sorted(case["objects"])),tuple(sorted(case["groups"].items())),
        tuple(sorted((name,material_ids(slots)) for name,slots in case["slots"].items())))
        for key,case in sorted(cap.base_cases.items()))


class PieceRecipe:
    def __init__(self,cap,record,ordinals,pose,semantic,*,remaining):
        self.record=record;self.mesh=record.prototype.data
        self.members={ordinals[name]:name for name,_ in record.logical_assignments}
        need(len(self.members)==len(record.logical_assignments),"A joined recipe cannot contain one source twice")
        member_topology=[pose.rows[ordinal]["topology"] for ordinal in self.members]
        if len(self.members)==1:
            self.layout=identity_layout(member_topology[0],maximum_bytes=remaining)
        else:
            self.layout=compile_layout(member_topology,topology(self.mesh),
                face_source=attribute(self.mesh.attributes[TAGS[0]])[:,0].copy(),
                corner_source_loop=attribute(self.mesh.attributes[TAGS[1]])[:,0].copy(),maximum_bytes=remaining)
        self.source_schema={ordinal:pose.rows[ordinal]["schema"] for ordinal in self.members}
        self.source_ray={ordinal:pose.rows[ordinal]["ray"] for ordinal in self.members}
        self.output_schema=field_schema(self.mesh)
        self.output_topology=exact_topology(topology(self.mesh))
        self.materials=material_ids(self.mesh.materials)
        self.fill={name:(domain,kind,np.frombuffer(value.tobytes(),value.dtype).reshape(value.shape))
            for name,(domain,kind,value) in fields(self.mesh).items()}
        self.coordinates={};self.slot_maps={}
        union_semantic=tuple(semantic.get(value,value) for value in self.materials)
        for name,mats in record.logical_assignments:
            ordinal=ordinals[name]
            cases=[case for case in cap.base_cases.values() if name in case["objects"] and material_key(case,name)==mats]
            need(bool(cases),"Current material assignment disappeared during cold compile")
            case=cases[0];needed=set()
            for source in case["slots"][name]:
                if source:
                    for node in cap.material(source).node_tree.nodes:
                        if node.type=="TEX_COORD" and node.object and node.outputs["Object"].is_linked:
                            needed.add(cap.coordinate_by_copy[node.object.as_pointer()])
            self.coordinates[ordinal]=tuple(sorted(needed,key=str))
            remap=[]
            for source in mats:
                matches=[index for index,value in enumerate(union_semantic) if value==source]
                remap.append(matches[0] if matches else -1)
            self.slot_maps[ordinal]=np.asarray(remap,np.int32)
        self.bytes=self.layout.allocated_bytes+sum(v[2].nbytes for v in self.fill.values())
        need(self.bytes<=remaining,"Compiled join mappings/fills exceed total128MiB budget")
        self.prove(pose)

    def expected_fields(self,pose):
        result={}
        for name,(domain,kind,fill) in self.fill.items():
            values=fill.copy();mapping=self.layout.maps[domain]
            for ordinal,source_name in self.members.items():
                row=pose.rows[ordinal];source=row["fields"].get(name)
                prefix="attr:CAT_Native_Coord_"
                matches=[key for key in self.coordinates[ordinal] if name==prefix+str(key)]
                if matches:
                    need(len(matches)==1 and domain=="POINT" and kind=="FLOAT_VECTOR","Ambiguous baked coordinate field")
                    source=(domain,kind,pose.coordinate(source_name,matches[0]))
                if source is None:continue  # Cold native missing-field fill is retained exactly.
                need(source[:2]==(domain,kind),"Current source typed field changed")
                mask=mapping[:,0]==ordinal
                values[mask]=source[2][mapping[mask,1]]
            result[name]=(domain,kind,values)
        return result

    def expected_materials(self,pose):
        mapping=self.layout.maps["FACE"];result=np.empty(len(mapping),np.int32)
        for ordinal in self.members:
            mask=mapping[:,0]==ordinal;indices=pose.rows[ordinal]["material_index"][mapping[mask,1]]
            remap=self.slot_maps[ordinal]
            need(not len(indices) or (indices.min()>=0 and indices.max()<len(remap)),"Current face material index exceeds recipe")
            values=remap[indices]
            need((values>=0).all(),"Current material slot needs an uncompiled union binding")
            result[mask]=values
        return result

    def validate_sources(self,pose):
        for ordinal in self.members:
            row=pose.rows[ordinal]
            need(pose.topology_matches(ordinal,self.layout.source_topology_keys[ordinal]),"Source topology changed; recompile required")
            need(row["schema"]==self.source_schema[ordinal],"Source normal/UV/attribute schema changed; recompile required")
            need(row["ray"]==self.source_ray[ordinal],"Source ray/Cycles/instance state changed; recompile required")

    def prove(self,pose):
        self.validate_sources(pose)
        mesh=self.mesh
        need(matches_topology(topology(mesh),self.output_topology) and field_schema(mesh)==self.output_schema,
            "Persistent output topology/normal/UV schema changed")
        need(material_ids(mesh.materials)==self.materials,"Persistent output material bindings changed")
        expected=self.layout.gather("POINT",{ordinal:pose.rows[ordinal]["position"] for ordinal in self.members})
        require_array("local_position",fetch(mesh.vertices,"co","f4",3),expected)
        normals=self.layout.gather("CORNER",{ordinal:pose.rows[ordinal]["normal"] for ordinal in self.members})
        require_array("local_corner_normal",fetch(mesh.corner_normals,"vector","f4",3),normals)
        current=fields(mesh);expected_fields=self.expected_fields(pose)
        need(set(current)==set(expected_fields),"Persistent typed field population changed")
        for name,(_,_,values) in expected_fields.items():
            require_array(name,current[name][2],values)
        # Material identity is the renderer contract; equivalent duplicate slots
        # may use different raw indices in Blender's native union.
        expected_indices=self.expected_materials(pose)
        current_indices=fetch(mesh.polygons,"material_index","i4")[:,0]
        ids=np.asarray(self.materials,np.uint64)
        need(np.array_equal(ids[current_indices],ids[expected_indices]),"Persistent face material identity differs")

    def refresh(self,pose):
        self.validate_sources(pose);mesh=self.mesh
        mesh.vertices.foreach_set("co",self.layout.gather("POINT",{o:pose.rows[o]["position"] for o in self.members}).ravel())
        for name,(domain,kind,values) in self.expected_fields(pose).items():
            if name.startswith("uv:"):
                mesh.uv_layers[name[3:]].data.foreach_set("uv",values.ravel())
            else:
                attr=mesh.attributes[name[5:]];field=LAYOUT[kind][0]
                if kind=="BYTE_COLOR":values=values.astype(np.float32)/255
                attr.data.foreach_set(field,values.ravel())
        mesh.polygons.foreach_set("material_index",self.expected_materials(pose))
        mesh.update();mesh.calc_loop_triangles()
        self.record.prototype.matrix_world=self.cap_anchor(pose).matrix_world
        self.prove(pose)

    def cap_anchor(self,pose):return pose.cap.clones[self.record.facing_anchor]


class PoseLease:
    """Own no native IDs; the arena owns its persistent prototypes/materials."""
    def __init__(self,arena,phase):
        self.arena,self.phase=arena,phase
        self.render_descriptors=self.case_descriptors=None

    def build(self):
        receipt=self.arena.prepare(self.phase)
        self.render_descriptors=self.arena.records;self.case_descriptors=self.arena.cases
        return receipt

    def close(self,*,preserved_ids=None):
        self.arena.release(self.phase)
        self.render_descriptors=self.case_descriptors=None
        return dict(complete=True,remaining_owned_ids=0,persistent_arena_retained_ids=self.arena.owned_count())


class PersistentJoinArena:
    def __init__(self,cap,*,bpy,constructor=OccluderJoin):
        need(cap.phase is None and not cap.clones,"Persistent owner must precede the first snapshot")
        self.cap,self.bpy,self.constructor=cap,bpy,constructor
        materials={pointer(m):m for case in cap.base_cases.values() for slots in case["slots"].values() for m in slots if m}
        self.source_materials=tuple(materials.values())
        self.ids=OwnedIDs(bpy,preserved_ids={"materials":self.source_materials})
        self.contract=case_contract(cap);self.builder=None;self.recipes={};self.records={};self.cases={}
        self.ordinals={};self.active_phase=None;self.closed=False;self.bytes=0;self.refreshes=0
        self.last_failure=None;self.timings=[]

    def owned_count(self):return sum(map(len,self.ids.owned.values()))

    def lease(self,cap,*,preserved_ids):
        need(cap is self.cap and not self.closed,"Persistent arena capture identity changed")
        return PoseLease(self,cap.phase)

    def _compile(self,records,ordinals):
        self.ordinals=dict(ordinals);pose=PoseFields(self.cap,self.ordinals)
        for key,record in records.items():
            try:recipe=PieceRecipe(self.cap,record,self.ordinals,pose,self.builder.semantic,remaining=MAX_BYTES-self.bytes-pose.bytes)
            except BaseException as error:
                self.last_failure=dict(phase=self.cap.phase,descriptor=key,error=repr(error),diagnostic=getattr(error,"diagnostic",None))
                raise
            self.recipes[key]=recipe;self.bytes+=recipe.bytes
            need(self.bytes+pose.bytes<=MAX_BYTES,"Cold mappings and current fields exceed shared128MiB budget")

    def prepare(self,phase):
        need(not self.closed and self.active_phase is None and self.cap.phase==phase,"One parked current pose is required")
        need(case_contract(self.cap)==self.contract,"Appearance/cohort assignments changed; recompile required")
        began=time.monotonic()
        if self.builder is None:
            self.builder=self.constructor(self.cap,render_keys=self.cap.render_keys,bpy=self.bpy,allow_hue=True,
                owner=self.ids,recipe_sink=self._compile)
            result=self.builder.build()
            self.records=dict(self.builder.render_descriptors);self.cases=dict(self.builder.case_descriptors)
            need(set(self.recipes)==set(self.records),"Cold recipe omitted a persistent descriptor")
            mode="cold-native-join"
        else:
            for record in self.records.values():
                anchor=record.facing_anchor
                current=matrix_key(self.cap.clones[anchor].matrix_world)
                snapshot=matrix_key(self.cap.matrices[anchor])
                need(all(matrix_key(self.cap.clones[name].matrix_world)==current
                    and matrix_key(self.cap.matrices[name])==snapshot for name,_ in record.logical_assignments),
                    "Original member frames changed cohort; recompile required")
            pose=PoseFields(self.cap,self.ordinals,maximum_bytes=MAX_BYTES-self.bytes)
            # Validate EVERY recipe before changing any persistent geometry.
            for recipe in self.recipes.values():recipe.validate_sources(pose)
            for key,recipe in self.recipes.items():
                try:recipe.refresh(pose)
                except BaseException as error:
                    self.last_failure=dict(phase=phase,descriptor=key,error=repr(error),diagnostic=getattr(error,"diagnostic",None))
                    raise
            self.refreshes+=1;mode="warm-native-mesh-refresh"
            result=dict(complete=True,native_geometry_verified=True,geometry_not_duplicated=True,render_calls=0,source_frame=phase)
        for record in self.records.values():record.prototype.hide_render=True
        self.active_phase=phase
        self.timings.append(dict(phase=phase,mode=mode,seconds=time.monotonic()-began))
        need(len(self.timings)<=2048,"Persistent action pose limit exceeded")
        return dict(result,persistent_mode=mode,persistent_numeric_bytes=self.bytes,
            persistent_refreshes=self.refreshes,persistent_native_mesh_reallocated=False,
            seconds=time.monotonic()-began,quality_equivalence_verified=False)

    def release(self,phase):
        need(self.active_phase in (None,phase),"Persistent pose lease crossed a snapshot")
        self._parked()
        for record in self.records.values():
            need(record.prototype.data.users==1,"Persistent prototype remains borrowed after pool parking")
        self.active_phase=None

    def _parked(self):
        # Pool slots hold COMPLETE mesh copies, not prototype mesh users. Both
        # the cache and actual Object.data parking boundary must be checked.
        need(not self.cap.tile_geometry,"Persistent lease still has cached pool geometry")
        for slot in self.cap._slots:
            for obj in slot["objects"]:
                need(self.cap._parking is not None and obj.data==self.cap._parking and obj.hide_render,
                    "Persistent pool Object is not parked and hidden")

    def close(self,clients):
        need(self.active_phase is None,"Persistent arena must park before final cleanup")
        self._parked()
        preserved={kind:tuple(values) for kind,values in clients.items()}
        materials={pointer(m):m for m in (*self.source_materials,*preserved.get("materials",()))}
        preserved["materials"]=tuple(materials.values())
        # Snapshots were created AFTER this owner's baseline and are explicit
        # caller-owned clients, never inferred from arbitrary current Main IDs.
        preserved["objects"]=tuple(preserved.get("objects",()))+tuple(self.cap.clones.values())
        preserved["meshes"]=tuple(preserved.get("meshes",()))+tuple(obj.data for obj in self.cap.clones.values())
        result=self.ids.close(preserved_ids=preserved)
        self.closed=True;self.records.clear();self.cases.clear();self.recipes.clear();self.builder=None
        return result


class PersistentJoinedRenderCatalog(JoinedRenderCatalog):
    """Explicit default-off factory for one action-lifetime persistent arena."""
    def __init__(self,cap,*,bpy=None,constructor=OccluderJoin):
        if bpy is None:import bpy
        self.arena=PersistentJoinArena(cap,bpy=bpy,constructor=constructor)
        super().__init__(cap,owner_factory=self.arena.lease,bpy=bpy)

    def close(self):
        self.release_pose()
        # This owner predates EVERY snapshot. End the caller's final snapshot
        # lifetime before checking its original material user-count baseline.
        # Per-pose owners include current snapshots in their baseline instead.
        self.arena._parked()
        self.capture._release_snapshots()
        cleanup=self.arena.close(self._preserved_ids())
        self.closed=True;self.external_materials.clear()
        return dict(complete=True,remaining_owned_ids=0,persistent_arena_cleanup=cleanup)

    def report(self):
        result=super().report()
        result["persistent_arena"]=dict(cold_native_joins=1 if self.arena.builder is not None else 0,
            warm_refreshes=self.arena.refreshes,numeric_bytes=self.arena.bytes,
            owned_ids=self.arena.owned_count(),last_failure=self.arena.last_failure,timings=list(self.arena.timings))
        return result
