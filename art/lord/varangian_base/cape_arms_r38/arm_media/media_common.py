"""Scoped Arm V2 carry review contract. No cape, native save or physics solve."""
from pathlib import Path
import hashlib,json,os
OWN=Path(__file__).resolve().parent
REPO=OWN.parents[4]
SOURCE=Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend')
SOURCE_SHA='33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'
ACTOR_PHASES=Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/pattern_v5_native_v2/source_actor_phases.json')
ROOT=Path('D:/CodexArtWork/Lord_Cape_Arms_R38/arm_media')
FRAMES=tuple(range(240,360,2));FRAME_COUNT=60;FPS=30;SECONDS=2;SIZE=(480,576);MAX_BYTES=5_000_000
VIEWS={'front':(0,-4,.1),'right_quarter':(-3,-4,.1),'rear_quarter':(-3,4,.1)}
LOCAL=Path(os.environ['LOCALAPPDATA'])
BLENDER=Path('C:/Program Files/Blender Foundation/Blender 4.4/blender.exe')
FF=LOCAL/'Programs/Python/Python313/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v7.1.exe'
PROBE=LOCAL/'Programs/youtube-dl-gui/resources/app.asar.unpacked/binaries/ffprobe.exe'
require=lambda value,message:None if value else (_ for _ in ()).throw(RuntimeError(message))
sha=lambda path:hashlib.sha256(Path(path).read_bytes()).hexdigest()
read_json=lambda path:json.loads(Path(path).read_text())

def write_new(path,record):
    with Path(path).open('x',encoding='utf-8') as f:json.dump(record,f,indent=2);f.write('\n')

def guard():
    freeze=read_json(OWN/'FREEZE.json')
    require(sha(SOURCE)==SOURCE_SHA and sha(ACTOR_PHASES)==freeze['actor_phase_sha256'],'Protected actor source changed')
    for p,h in freeze['repo_files'].items():require(sha(REPO/p)==h,'Frozen recipe/dependency changed: '+p)
    for p,h in freeze['executables'].items():require(sha(p)==h,'Frozen runtime changed: '+p)
    return freeze
