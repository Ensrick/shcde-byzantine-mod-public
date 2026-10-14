"""Narrow transactional staging delta on the exact frozen V21 producer."""
from pathlib import Path
import ast,hashlib
OWN=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    original=OWN/'resume_overhead_preview_v21.py';assert sha(original)=='30aa7ceacb9783079b3d87bc073a2b3e5c25b5e28a6ebee92cd49adbb0b14d96'
    text=original.read_text().replace('OVERHEAD_V21_FREEZE.json','OVERHEAD_V22_FREEZE.json')
    source_anchor="    require(not rig.animation_data or not rig.animation_data.action,'Current approved arms already animated')"
    source_capture="    from pending_stage_v22 import capture_source\n    capture_source(out,SOURCE_SHA,source_bindings,constraint_seals,rest_seals)\n"
    assert text.count(source_anchor)==1;text=text.replace(source_anchor,source_capture+source_anchor)
    anchor='        # Reevaluate keyed native action at every181 phase before saving.'
    insert='''        # Preserve an explicitly untrusted transaction stage before the long
        # readback. Exact frame0 guard is additional; the original181 loop below
        # remains unchanged and still cannot confer saved-reopen acceptance.
        stage_rows=len(rows);stage_matrices=len(actual_matrices)
        actual_phase(0,set_unkeyed_pose=False)
        frame0=dict(row=rows[-1],matrices=actual_matrices[-1])
        del rows[stage_rows:];del actual_matrices[stage_matrices:]
        from pending_stage_v22 import publish
        pending=publish(out,body,rig,mace,before,required,curves,curve_signature,params,SOURCE_SHA,sha(PLAN),Path(__file__),OWN/'OVERHEAD_V22_FREEZE.json',frame0)
'''
    assert text.count(anchor)==1;text=text.replace(anchor,insert+anchor)
    text=text.replace("status='UNACCEPTED diagnostic only; exact full181 actual keyed geometry identity'","status='PENDING-AUDIT; full181 inprocess keyed geometry only, independent saved reopening still required'")
    start=text.index('        scene.frame_set(240);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0')
    end=text.index('    except Exception as error:',start)
    replacement='''        require(sha(pending['candidate'])==pending['candidate_sha256'],'Private pending bytes changed during original full181 inprocess checks')
        completion=dict(status='PENDING-AUDIT only; complete181 inprocess checks, saved-reopen audit still required',
            source_sha256=SOURCE_SHA,plan_sha256=sha(PLAN),pending=str(out/'PENDING.json'),pending_sha256=sha(out/'PENDING.json'),
            prekey_samples=prekey_count,keyed_samples=len(rows)-prekey_count,review_eligible=False,saved_reopen_complete181=False,
            keyed_readback=str(out/'KEYED_ACTUAL_READBACK.json'),keyed_readback_sha256=sha(out/'KEYED_ACTUAL_READBACK.json'))
        (out/'INPROCESS_COMPLETE.json').write_text(json.dumps(completion,indent=2)+'\\n',encoding='utf-8')
        print('COMPLETE_INPROCESS_CHECKS_PENDING_SAVED_AUDIT',flush=True)
'''
    text=text[:start]+replacement+text[end:]
    text=text.replace('native_saved=False),indent=2)',"native_saved=bool((out/'PENDING.json').exists()),pending_audit_only=True),indent=2)")
    target=OWN/'stage_overhead_pending_v22.py';ast.parse(text)
    if target.exists():
        assert sha(target)=='5712e6057000b9bdcb00831c727288e4bbf79c45c5937624f073af3807601a77','Only own previously recorded unfrozen draft may be refreshed'
    target.write_text(text,encoding='utf-8');print(target.name,sha(target))
if __name__=='__main__':main()
