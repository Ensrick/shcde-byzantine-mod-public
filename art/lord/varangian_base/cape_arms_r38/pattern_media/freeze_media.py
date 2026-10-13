"""Freeze selected completed native input and media recipes before the first image."""
from pathlib import Path
from datetime import datetime,timezone
import json,sys,shutil
sys.path.insert(0,str(Path(__file__).resolve().parent))
import media_common as c

inputs=c.candidate_inputs(c.CANDIDATE)
dependencies=c.check_dependencies()
runtime=c.check_package_runtime()
c.check_executables(blender=True);c.check_executables()
# Old modules are read-only quality/provenance references, never rewritten.
provenance=c.read_json(c.OWN/'PORT_PROVENANCE.json')
for value in provenance.values():c.require(c.sha(c.REPO/value['source'])==value['source_sha256'],'Prior production reference changed')
free=shutil.disk_usage(c.BANK_ROOT.parent).free
c.require(free>700_000_000,'Insufficient owned D: space for bounded media bank')
record={'schema':'R38 tailored pattern media freeze v1','created_utc':datetime.now(timezone.utc).isoformat(),
        'status':'FROZEN before first image; root initially authorizes diagnostic triplet only',
        'production_recipes':c.recipe_hashes(),'native_inputs':inputs,'dependencies':dependencies,'package_runtime':runtime,
        'runtime_executables':{'Blender':c.BLENDER_SHA256,'ffmpeg':c.FF_SHA256,'ffprobe':c.PROBE_SHA256},
        'freeze_script_sha256':c.sha(__file__),'readme_sha256':c.sha(c.OWN/'README.md'),
        'guard_receipt_sha256':c.sha(c.OWN/'CONNECTIVITY_GUARDS.json'),
        'source_port_provenance_sha256':c.sha(c.OWN/'PORT_PROVENANCE.json'),
        'roots':{'native':str(c.ROOT),'bank':str(c.BANK_ROOT),'review':str(c.OUT)},
        'diagnostics':{'rear':240,'right_side':240,'rear_quarter':300,'dimensions':list(c.STILL_SIZE),'samples':16},
        'full_bank':{'views':list(c.VIEWS),'frames_each':60,'actor_phase':list(c.FRAMES),'fps':30,'seconds':2,'dimensions':list(c.SIZE),'samples':8},
        'storage':{'estimated_bank_bytes_upper_bound':500_000_000,'D_free_bytes_before_capture':free},
        'checks':'Exact candidate/build/source/input/gate/native dispatch recipe/setup/raw and actual triangle/clock/pin/seam receipts. Codec/render dependencies and runtimes checked. Saved actor121, cloth121integer/120half/UV/material/pixel checks run before capture.',
        'limits':'Natural folds, complete motion, contacts, accepted loop, author approval and game readiness remain separate. No saved source edits, solve, Downloads/game/UI/GIF/ZIP.'}
c.write_new_json(c.OWN/'FREEZE.json',record)
print('R38 selected final media freeze',c.sha(c.OWN/'FREEZE.json'),flush=True)
