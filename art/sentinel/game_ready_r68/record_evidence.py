"""Freeze implemented candidate evidence and append this turn's process lessons."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
ROOT=Path('D:/CodexArtReviews/sentinel_game_ready_r68')
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,x):p.write_text(json.dumps(x,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

receipt=read(ROOT/'review_receipt.json')
receipt['agent_pixel_review']='complete_decoded_motion_and_multiview_inspected'
receipt['agent_pixel_review_coverage']={
    'side_view':'Every overhead/horizontal phase in ten decoded strips',
    'front_side_quarter_rear':'Entry, largest movement neighborhoods, cut, follow-through and recovery in six multiview sheets',
    'guard_joins':'Both paired transitions at outgoing endpoint, first/last interpolated guard and incoming endpoint',
    'finding':'One overhead action and one horizontal cut with continuous recovery. Guard transitions remove the measured 15-degree forearm jump. Existing kit, team red and 85-percent appearance preserved.',
    'limitations':'Four facings and one shield pattern rendered for this review; complete seven-pattern/eight-facing release export and author live-game test are pending.'}
write(ROOT/'review_receipt.json',receipt)
write(HERE/'review_receipt.json',receipt)

inputs=read(HERE.parent/'game_ready_r66/export_inputs.json')['inputs']
for name,row in inputs.items():
    p=Path(name) if Path(name).is_absolute() else REPO/name
    assert p.exists() and sha(p)==row['sha256'],('approved render input changed',name)
own=list(HERE.glob('*.py'))+list(HERE.glob('*.ps1'))+[HERE/'playback_contract.json']+[
    REPO/'runtime/units/src/SentinelMeleeAnimation.cs',REPO/'runtime/units/src/SentinelSlots.cs',
    REPO/'runtime/units/src/UnitSprites.cs',REPO/'runtime/units/sentinel-melee-checks/Program.cs',
    REPO/'runtime/units/sentinel-melee-checks/Checks.csproj',
    REPO/'tools/check_animation_playback.py',REPO/'tools/test_animation_playback.py']
for p in own:inputs[p.relative_to(REPO).as_posix()]={'sha256':sha(p)}
for name in ('chop','sweep','chop_to_sweep','sweep_to_chop'):
    p=ROOT/'pattern_1'/'raw'/name/'poses.json';inputs[p.as_posix()]={'sha256':sha(p)}
write(ROOT/'review_inputs.json',{'status':'candidate_pending_author_playback_review','inputs':inputs})
write(HERE/'review_inputs.json',{'status':'candidate_pending_author_playback_review','inputs':inputs})

current=read(HERE.parent/'CURRENT_REVIEW.json')
current['staged_export_r68']['guard_transitions']={'phases_each':8,'duration_s_each':.2,'paired_cycle_s':4.2,'maximum_bone_step_degrees':max(r['max_bone_step_degrees'] for r in receipt['guard_join_checks'])}
current['staged_export_r68']['checks']={'compiled_selector_assertions':75735,'playback_gate_regressions':15,'rendered_native_review_frames':672,'production_checks':412,'build':'zero warnings/errors','release':'blocked as expected: full banks and author playback approval pending'}
write(HERE.parent/'CURRENT_REVIEW.json',current)

addenda={
 'art/ART_PROCESS.md':'''\n## Sentinel sparse playback failure and release gate (2026-10-07)\n\nThe author rejected R67's choppy melee sprites despite passing atlas coverage,\nmask, native-hook and stats checks. Six complete-action samples were played\nthrough a forward/backward carrier table; a 2.2-second sweep was compressed into\n0.6 seconds with a jump from 43% source time to recovery. Static sheet inspection\nfailed to reject this obvious temporal loss. Source approval and populated slots\ndo not establish correct exported playback.\n\nFor animation export, record the actual simulated tick/slot/source-time sequence,\nincluding holds, reverse tables, variants and action joins. Render the review\nfrom that sequence, with the installed camera, materials, scale and ground pivot.\nInspect the entire decoded action and its fastest neighborhoods from multiple\nviews. Record duration and sampling density against the approved source,\nseparately from atlas coverage and source-motion approval. A new native playback\nsequence needs its own author verdict before installation.\n\nImplemented Sentinel safeguard: [R68](sentinel/game_ready_r68/README.md),\n`tools/check_animation_playback.py`, its regression suite, and the compiled\n`sentinel-melee-checks` harness. They reject sparse/reversed/accelerated playback,\nmissing recovery, wrong selected slots and stale frozen inputs. The R68 release\npreflight also requires all eight facings/seven patterns and explicit playback\napproval bound to the compiled trace and both attack/paired review-media hashes.\nThe rejected R67 installer blocks deployment. Replacement Sentinel installers\nmust call `art/sentinel/game_ready_r68/release_preflight.ps1` before game mutation.\nA passing numeric report never substitutes for pixel inspection or author review.\nThese are exercised Sentinel checks, not automatic certification of every unit.\n\nThe dense review also exposed a 15-degree resting forearm jump between approved\nactions. Eight intermediate guards now connect each pair, with equipped mount\ninterpolation; source strike/recovery clips remain unchanged. Both transitions\nwere measured and inspected. Current candidate playback and live-game acceptance\nremain pending; the installed R67 receipt is retained as historical evidence.\n''',
 'DESIGN.md':'''\n## Sentinel playback rejection and process correction (2026-10-07)\n\nThe author rejected both installed melee previews as choppy/low-framerate,\nquestioned repeated vertical chops and missing horizontal readability, and\nrequested: "Make sure we harden our process against this failure". Preserve the\napproved R51/R53 source actions; correct their complete exported playback and\nreview both before replacement installation. Source approval, release checks\nand author approval of native playback are separate. R68's dense 40 fps timing\nand short guard transitions are candidates pending the author's verdict.\n''',
 'WORK_LOG.md':'''\n| 2026-10-07 | Sol (ChatGPT Codex, Sentinel chat) | Dense melee playback R68 and process hardening | art/sentinel/game_ready_r68/, own review/checklist/handoff rows, SentinelMeleeAnimation, Sentinel-only UnitSprites refresh, SentinelSlots maximum, melee checks, playback gate/tests, R67 deployment rejection, own ART_PROCESS/DESIGN/WORK_LOG addenda | REVIEW READY; R67 native playback rejected. Complete unchanged R51/R53 at 64/88 frames, 40 Hz; eight guard-transition frames each. 672 native review frames inspected at four facings/current kit/red team/85% size. 75,735 compiled selector assertions, 15 gate regressions, 412 production checks; builds zero warnings/errors. Release gate intentionally fails without full banks and author playback approval. No new installation or game launch. |\n'''}
for name,addition in addenda.items():
    # Shared historical logs contain mixed encodings. Append bytes without
    # decoding or rewriting another chat's existing text.
    p=REPO/name;text=p.read_bytes();encoded=addition.encode('utf-8')
    if encoded.strip() not in text:p.write_bytes(text+encoded)
write(ROOT/'own_addenda.json',addenda)
print('R68 inspected candidate evidence and frozen inputs recorded; author approval pending.')
