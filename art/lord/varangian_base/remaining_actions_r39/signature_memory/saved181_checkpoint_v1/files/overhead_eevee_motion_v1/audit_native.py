"""Only saved181 readback. No rendering, scene save, pose fitting or producer import."""
import argparse
import os
from pathlib import Path
import sys
import uuid
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import common_eevee as c
from audit_saved import audit_saved
from render_eevee import actor_observation,source_context,source_dependency_and_evaluation_check
from saved181_contract import tag


def main():
    p=argparse.ArgumentParser();p.add_argument('--bank',required=True);p.add_argument('--expected-freeze-sha256',required=True)
    p.add_argument('--resource-grant',required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    bank,spec,freeze=c.verify_bank(a.bank);run=tag(a.resource_grant)
    c.require(c.sha(bank/'FREEZE.json')==a.expected_freeze_sha256,'Immutable native entry freeze changed')
    c.require(Path(bpy.app.binary_path).resolve()==c.BLENDER.resolve() and
              Path(bpy.data.filepath).resolve()==Path(spec['scene']['path']).resolve(),'Wrong actual binary/candidate')
    lock=bank/'AUDIT_LOCK.json';c.require(not lock.exists(),'Prior audit lock lacks caller-proved owned closure')
    token=uuid.uuid4().hex
    c.write_new(lock,dict(pid=os.getpid(),token=token,resource_grant=a.resource_grant,
                         freeze_sha256=a.expected_freeze_sha256,candidate_sha256=spec['scene']['sha256']))
    entry_path=bank/('AUDIT_ENTRY.'+run+'.json')
    entry=dict(opened_file=bpy.data.filepath,candidate_sha256=spec['scene']['sha256'],
               freeze_sha256=a.expected_freeze_sha256,resource_grant=a.resource_grant,native_saves=0,native_solves=0)
    c.write_new(entry_path,entry);entry_sha=c.sha(entry_path)
    try:
        dependencies=source_dependency_and_evaluation_check(spec)
        c.require(not any(mod.type=='CLOTH' and (mod.show_viewport or mod.show_render)
                          for obj in bpy.data.objects for mod in obj.modifiers),'Saved body audit must not solve cloth')
        receipt=audit_saved(spec,bank,a.expected_freeze_sha256,a.resource_grant,actor_observation,source_context)
        c.verify_bank(a.bank)
        c.require(c.sha(bank/'FREEZE.json')==a.expected_freeze_sha256 and c.sha(entry_path)==entry_sha,
                  'Immutable native-entry snapshot changed during audit')
        c.require(source_context()==receipt['source_context'],'Actual source context changed during audit')
        c.write_new(bank/('AUDIT_ONLY.'+run+'.json'),dict(freeze_sha256=a.expected_freeze_sha256,
            candidate_sha256=spec['scene']['sha256'],resource_grant=a.resource_grant,
            spec_sha256=c.sha(bank/'SPEC.json'),native_entry_sha256=entry_sha,
            completion_receipt=receipt['completion_receipt'],completion_sha256=receipt['completion_sha256'],
            source_context_exact=True,dependencies=dependencies,native_saves=0,native_solves=0))
    except BaseException as error:
        c.write_new(bank/('AUDIT_REFUSAL.'+run+'.json'),dict(error=repr(error),native_saves=0,native_solves=0,
                     candidate_sha256_after=c.sha(spec['scene']['path'])))
        raise
    finally:
        c.require(c.read(lock)['token']==token,'Native lock ownership changed');lock.unlink()


if __name__=='__main__':main()
