"""Unfiltered native samples, absolute-key timestamps and frozen playback."""
from pathlib import Path

source=Path(__file__).resolve().parent.parent/'foot_walk_r18/verify_cloth.py'
code=source.read_text()
changes={
    'cloth.settings.quality==10 and cloth.collision_settings.collision_quality==8':
        'cloth.settings.quality==16 and cloth.collision_settings.collision_quality==12',
    "raw=np.load(raw_path)":
        "raw=np.load(raw_path)\nbuild=json.loads(Path(r['body_build']).read_text())\nperiod=build['period']",
    "raw[g['role']][f+39]-raw[g['role']][f-1]":
        "raw[g['role']][f+period-1]-raw[g['role']][f-1]",
    "for f in (121,161,201)":
        "for f in range(r['start'],r['end'],period)",
    'assert not enabled':
        "assert not enabled\nsheath=bpy.data.objects['Foot R1 | short sheath']\nassert abs(sheath.collision.thickness_outer-r['contact_override']['sheath_outer'])<1e-6\nassert abs(sheath.collision.cloth_friction-r['contact_override']['sheath_friction'])<1e-6",
}
for before,after in changes.items():
    assert code.count(before)==1,before
    code=code.replace(before,after)
exec(compile(code,str(source),'exec'),dict(__file__=str(source),__name__='r20_native_verify'))
