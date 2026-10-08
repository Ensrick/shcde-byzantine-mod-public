"""Apply only the current-model visual route and release metadata to a frozen source copy."""
import argparse, shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent

def replace(path,old,new):
    text=path.read_text(encoding='utf-8-sig'); assert text.count(old)==1,(path,old,text.count(old))
    path.write_text(text.replace(old,new),encoding='utf-8')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,required=True)
    ap.add_argument('--old-version',required=True);ap.add_argument('--version',required=True);a=ap.parse_args()
    units=a.source/'runtime/units'
    shutil.copy2(HERE/'VanguardAnimation.cs',units/'src/VanguardAnimation.cs')
    path=units/'src/UnitSprites.cs'
    replace(path,'route.VanguardMeleeVariant(binding.UnitId, global), -1, art.HasFrameAt);',
        'route.VanguardMeleeVariant(binding.UnitId, global), -1, art.HasFrameAt, Interlocked.Read(ref simulationTick));')
    replace(path,'route.VanguardMeleeVariant(binding.UnitId, global), vanguardCheer, art.HasFrameAt);',
        'route.VanguardMeleeVariant(binding.UnitId, global), vanguardCheer, art.HasFrameAt, Interlocked.Read(ref simulationTick));')
    replace(path,'if (art.IdleClipLengths != null)\n            {\n                int clipSlot',
        'if (art.IdleClipLengths != null && !(live.Key == "byzantine:vanguard" && VanguardAnimation.IsCurrentIdle(artSlot)))\n            {\n                int clipSlot')
    for rel in ('src/UnitsPlugin.cs','ByzantineUnits.csproj','info.json'):
        path=units/rel;text=path.read_text(encoding='utf-8-sig');assert a.old_version in text,rel
        path.write_text(text.replace(a.old_version,a.version),encoding='utf-8')
    changelog=units/'CHANGELOG.md'
    changelog.write_text((HERE/'CHANGELOG.md').read_text()+'\n'+changelog.read_text(),encoding='utf-8')
    print('Applied current-model visual route; no stats, identity or native hook edits')

if __name__=='__main__':main()
