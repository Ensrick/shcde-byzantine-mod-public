"""R40 paths and exact inputs around unchanged R39 garment/physics helpers.

Existing walking samples are never inputs. Only the accepted flat pattern,
initial garment placement, eight local bindings and physical recipe are reused.
"""
from pathlib import Path
import importlib.util, sys
OWN=Path(__file__).resolve().parent; REPO=OWN.parents[5]
PIPE=OWN.parents[1]/'cloth_pipeline'
WORK=Path('D:/CodexArtWork/Lord_Inspection_Cape_R40')
NATIVE=Path('D:/CodexArtBackups/lord-varangian/inspection_cape_r40')
CODE=('case_common.py','prepare_case.py','dispatch.py','audit_dispatch.py','native_bootstrap.py','material_readback.py','owned_process.py')

def load(name,path,text=None):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module
    if text is None:spec.loader.exec_module(module)
    else:exec(compile(text,str(path),'exec'),module.__dict__)
    return module

def install():
    path=PIPE/'contract.py';text=path.read_text(encoding='utf-8')
    old_work='D:/CodexArtWork/Lord_Remaining_Actions_R39/cloth_pipeline'
    old_native='D:/CodexArtBackups/lord-varangian/remaining_actions_r39/cloak'
    assert text.count(old_work)==1 and text.count(old_native)==1
    text=text.replace(old_work,str(WORK).replace('\\','/')).replace(old_native,str(NATIVE).replace('\\','/'))
    c=load('contract',path,text)
    base_dependencies=c.dependencies
    def dependencies():
        deps,colliders=base_dependencies()
        # Fixed explicit set: later render/audit files do not invalidate a solve.
        for filename in CODE:
            p=OWN/filename;deps[str(p)]=c.sha(p)
        binding=c.read(OWN/'ACTOR_BINDING.json')
        c.require(binding['approved_body_sha256']=='38ba9e8d92010353ef5d7e895b332c5757b7f2ddc7531825f168ed36f2a0eaef','Wrong approved body authority')
        c.verify_files(binding['authorities'])
        deps.update(binding['authorities']);deps[str(OWN/'ACTOR_BINDING.json')]=c.sha(OWN/'ACTOR_BINDING.json')
        return deps,colliders
    c.dependencies=dependencies
    sys.path.insert(0,str(PIPE))
    return c

c=install()
