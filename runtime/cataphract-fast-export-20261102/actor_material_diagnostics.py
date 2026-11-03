"""Bounded read-only incident evidence for explicit source-material borrowing.

This is not an ownership allowlist. It records native Main incoming references
only for materials obtained from known capture sources and case assignments.
"""
import json


def need(value,message):
    if not value:raise RuntimeError(message)


def pointer(item):return item.as_pointer()


def identity(item):
    return dict(pointer=pointer(item),name=str(item.name),python_type=type(item).__name__,
        session_uid=getattr(item,"session_uid",None))


def material_state(cap,bpy,*,maximum_ids=4096,maximum_references=65536,maximum_bytes=4*1024**2):
    """Detached primitive receipt; caller keeps no additional native ID owners."""
    materials={};provenance={};references=0
    def add(material,where):
        nonlocal references
        if material is None:return
        key=pointer(material)
        need(key not in materials or materials[key] is material,"Aliased diagnostic source material")
        materials[key]=material;provenance.setdefault(key,set()).add(where)
        references+=1
        need(len(materials)<=maximum_ids and references<=maximum_references,"Source material diagnostic bound exceeded")
    for name,obj in cap.sources.items():
        for index,material in enumerate(obj.data.materials):add(material,("source_data",name,index))
        for index,slot in enumerate(obj.material_slots):add(slot.material,("source_effective",name,index,slot.link))
    for key,case in cap.cases.items():
        for name,slots in case["slots"].items():
            for index,material in enumerate(slots):add(material,("case",key,name,index))
    roots=set(materials.values());incoming=bpy.data.user_map(subset=roots)
    need(set(incoming)<=roots,"Unexpected material diagnostic user-map target")
    labels={}
    def label(item,value):labels.setdefault(pointer(item),set()).add(value)
    for name,obj in cap.sources.items():
        label(obj,("source_object",name));label(obj.data,("source_mesh",name))
    for name,obj in cap.clones.items():
        label(obj,("snapshot_object",name));label(obj.data,("snapshot_mesh",name))
    arena=cap.render_catalog.arena
    registered={pointer(material) for material in arena.source_materials}
    owned=set().union(*arena.ids.owned.values())
    rows=[]
    for key,material in sorted(materials.items()):
        users=[]
        for user in sorted(incoming.get(material,()),key=lambda item:(type(item).__name__,pointer(item))):
            references+=1
            need(references<=maximum_references,"Native incoming material diagnostic bound exceeded")
            users.append(dict(identity(user),roles=[list(value) for value in sorted(labels.get(pointer(user),()))],
                arena_owned=pointer(user) in owned))
        rows.append(dict(identity(material),users=material.users,use_fake_user=material.use_fake_user,
            registered_source_material=key in registered,provenance=[list(value) for value in sorted(provenance[key])],
            incoming=users))
    result=dict(schema="cat-actor-source-material-borrowing/1",materials=rows,
        material_count=len(rows),source_objects=len(cap.sources),snapshot_objects=len(cap.clones),
        native_incoming_references=sum(len(row["incoming"]) for row in rows),
        ownership_policy_changed=False)
    # Match the existing receipt writer's actual pretty-printed byte budget.
    need(len((json.dumps(result,allow_nan=False,indent=2)+"\n").encode())<=maximum_bytes,
        "Material diagnostic primitive byte bound exceeded")
    return result


def changed_materials(before,after):
    left={row["pointer"]:row for row in before["materials"]};right={row["pointer"]:row for row in after["materials"]}
    need(set(left)==set(right),"Source material diagnostic identity domain changed")
    rows=[]
    for key,old in left.items():
        current=right[key]
        need(all(old[field]==current[field] for field in ("name","python_type","session_uid","use_fake_user","provenance")),
            "Source material diagnostic identity/provenance changed")
        if old["users"]==current["users"] and old["incoming"]==current["incoming"]:continue
        old_refs={row["pointer"]:row for row in old["incoming"]};new_refs={row["pointer"]:row for row in current["incoming"]}
        rows.append(dict(pointer=key,name=current["name"],use_fake_user=current["use_fake_user"],
            registered_source_material=current["registered_source_material"],
            users_before=old["users"],users_after=current["users"],provenance=current["provenance"],
            incoming_added=[new_refs[p] for p in sorted(new_refs.keys()-old_refs.keys())],
            incoming_removed=[old_refs[p] for p in sorted(old_refs.keys()-new_refs.keys())]))
    return dict(material_domain=len(left),changed=len(rows),rows=rows,ownership_policy_changed=False)
