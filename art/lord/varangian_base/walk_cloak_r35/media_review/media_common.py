"""Small shared constants and validation; no native/UI/encoding side effects."""
from pathlib import Path
import hashlib
import json

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[4]
ROOT = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r35')
OUT = Path('C:/Users/danjo/Downloads/Lord_Cloak_Walk_R35')
ACTOR_SHA256 = '5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4'
CAPE = 'Lord_R35_Native_Cape_Replay'
VIEWS = {
    'quarter': (3, -4, .1),
    'right_side': (-4, 0, .1),
    'rear_quarter': (-3, 4, .1),
    'rear': (0, 4, .1),
}
FRAMES = tuple(range(240, 360, 2))
FRAME_COUNT = len(FRAMES)
SIZE = (480, 576)
STILL_SIZE = (640, 720)
FPS = 30
SECONDS = FRAME_COUNT / FPS
FF = Path('C:/Users/danjo/AppData/Local/Programs/Python/Python313/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v7.1.exe')
PROBE = Path('C:/Users/danjo/AppData/Local/Programs/youtube-dl-gui/resources/app.asar.unpacked/binaries/ffprobe.exe')
FF_SHA256 = '2ce797a0f88d7f067180338fb227f7b1928ea727bd9a4d7a1d022f7c52af71a3'
PROBE_SHA256 = 'ae5db42a4b7d7fa719a325082e447adb5df674a69935117eb9dff2292a1f23ec'


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def frame_names():
    return tuple(f'{index:03d}.png' for index in range(FRAME_COUNT))


def validate_manifest(record, view):
    assert view in VIEWS and record['view'] == view, 'Unrecognized view'
    assert record['frame_numbers'] == list(FRAMES), 'Incomplete/wrong actor phase window'
    assert record['dimensions'] == list(SIZE), 'Wrong frame dimensions'
    assert record['playback_fps'] == FPS and record['duration_seconds'] == SECONDS
    assert record['actor_source_sha256'] == ACTOR_SHA256, 'Actor authority changed'
    assert record['cape_object'] == CAPE and record['native_saves'] == 0
    assert set(record['frames']) == set(frame_names()), 'Missing/duplicate/unexpected input frame'
    assert len(record['frames']) == FRAME_COUNT
    for name in record['frames']:
        assert Path(name).name == name and Path(name).suffix == '.png', 'Unsafe frame path'


def ensure_owned_frame_folder(root, folder, view):
    root = Path(root).resolve()
    folder = Path(folder).resolve()
    assert root == ROOT.resolve(), 'Only the declared R35 external root is owned'
    assert view in VIEWS
    assert folder == root / ('review__' + view) / (view + '_walk')
    assert folder.parent.parent == root and not folder.is_symlink()
    return folder


def check_executables():
    assert sha(FF) == FF_SHA256, 'FFmpeg binary changed'
    assert sha(PROBE) == PROBE_SHA256, 'FFprobe binary changed'
