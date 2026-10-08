"""Candidate integration on an isolated copy of the actual installed source.

Never build/deploy the shared dirty checkout or mutate the frozen R72 package.
This is a preview-stage compile, not an installer or an author-approved export.
"""
import argparse,hashlib,json,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def replace_once(text,old,new):
    assert text.count(old)==1,(old,text.count(old));return text.replace(old,new)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--baseline',type=Path,required=True);ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args();assert not a.out.exists(),'Preserve previous isolated candidates'
    shutil.copytree(a.baseline,a.out,ignore=shutil.ignore_patterns('bin','obj'))
    src=a.out/'runtime/units/src';p=src/'UnitSprites.cs';old=p.read_text();new=old
    needle='''                artSlot = SentinelMeleeAnimation.ArtSlot(ref binding.SentinelMelee,
                    Interlocked.Read(ref simulationTick), global, owner, binding.Image - 1,
                    facing, artSlot, art.HasFrameAt);'''
    new=replace_once(new,needle,needle+'''
                artSlot = SentinelRangedAnimation.ArtSlot(ref binding.SentinelRanged,
                    Interlocked.Read(ref simulationTick), global, owner, binding.Image - 1,
                    facing, route.SentinelAimBand(binding.UnitId, global), artSlot, art.HasFrameAt);''')
    needle='''                        artSlot = SentinelMeleeAnimation.ArtSlot(ref binding.SentinelMelee,
                            Interlocked.Read(ref simulationTick), global, aiState, slot,
                            facing, artSlot, art.HasFrameAt);'''
    new=replace_once(new,needle,'''                    {
'''+needle+'''
                        if (!cheer)
                            artSlot = SentinelRangedAnimation.ArtSlot(ref binding.SentinelRanged,
                                Interlocked.Read(ref simulationTick), global, aiState, slot,
                                facing, route.SentinelAimBand(binding.UnitId, global), artSlot, art.HasFrameAt);
                    }''')
    new=replace_once(new,'internal SentinelMeleeAnimation.State SentinelMelee;','internal SentinelMeleeAnimation.State SentinelMelee;\n            internal SentinelRangedAnimation.State SentinelRanged;')
    # Existing refresh loop already observes held images and live facing for Sentinel.
    # Bounded one-time route readiness output describes capabilities, not live success.
    needle='''            RefreshSentinelMeleeAnimations();'''
    new=replace_once(new,needle,needle+'''
            if (loggedOnce.Add("sentinel-r73-capability"))
                log?.LogInfo("Sentinel R73 cosmetic firing/idle selector active; private art checked per request; native arrow cadence unchanged. Startup does not establish live output.");''')
    p.write_text(new,encoding='utf-8')
    p=src/'SentinelSlots.cs';oldSlots=p.read_text()
    p.write_text(replace_once(oldSlots,'MaxSlot = SentinelMeleeAnimation.MaxSlot','MaxSlot = SentinelRangedAnimation.MaxSlot'),encoding='utf-8')
    shutil.copy2(REPO/'runtime/units/src/SentinelRangedAnimation.cs',src/'SentinelRangedAnimation.cs')
    protected=[]
    for baseline in (a.baseline/'runtime/units/src').glob('*.cs'):
        if baseline.name in ('UnitSprites.cs','SentinelSlots.cs'):continue
        assert sha(baseline)==sha(src/baseline.name),baseline.name
        protected.append(baseline.name)
    result={'state':'isolated_candidate_not_installed','baseline':'Actual installed 0.1.53 source snapshot supplied by caller',
        'changed_existing_files':['UnitSprites.cs','SentinelSlots.cs'],'new_file':'SentinelRangedAnimation.cs',
        'unchanged_source_files':protected,'production_entrypoints':['SetBodySpriteHook','RemapChanged held-image refresh'],
        'current_shared_UnitSprites_modified':False,'R72_frozen_files_modified':False,'sprite_export_approved':False,
        'integration_gap':'Compiled integration plus selector fixtures; no Unity hook execution or new atlas loaded in game.'}
    (a.out.parent/'integration_receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
if __name__=='__main__':main()
