"""Record actual inspected preview without inventing author or live approval."""
import hashlib,json,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent;UNIT=HERE.parents[1];REPO=HERE.parents[3]
ROOT=Path('D:/CodexArtReviews/sentinel_axe_acceleration_r71')
read=lambda p:json.loads(p.read_text())
write=lambda p,d:p.write_text(json.dumps(d,indent=2)+'\n')
def append(p,s):
    b=s.encode();data=p.read_bytes()
    if b.strip() not in data:p.write_bytes(data+b'\n'+b)

def main():
    receipt=read(ROOT/'preview_receipt.json')
    receipt.update(state='agent_inspected_complete_preview_pending_author_review',agent_review={
        'reviewer':'Sol (ChatGPT Codex), self-audit','decoded_phases':64,
        'complete_facings_inspected':[3,1,2,7],
        'fast_delivery_detail':'Side phases 23-30 inspected at full output size',
        'findings':'Full accelerated horizontal delivery and coordinated passing step/recovery visible; stable common pivot and unchanged shield/outfit. No static-pose or clipped-canvas frames. This is not continuous anatomy or live gameplay certification.'})
    write(ROOT/'preview_receipt.json',receipt);write(HERE/'preview_receipt.json',receipt)
    inputs=read(UNIT/'review/axe_varangian_r69/review_inputs.json')['inputs']
    paths=[*HERE.glob('*.py'),HERE/'README.md',HERE/'knots.json',HERE/'fitted.json',HERE/'preview_receipt.json',
        REPO/'art/reference_workflow/cases/sentinel-horizontal-pace-r71/preservation.json',
        ROOT/'Sentinel_Accelerating_Horizontal_R71.blend',ROOT/'retime.json',ROOT/'timing_audit.json',
        ROOT/'near_key_reproducer.json',ROOT/'pattern_1/raw/sweep/frames.json',
        ROOT/'pattern_1/raw/sweep/poses.json',ROOT/'pattern_1/finished/sweep/frames.json']
    paths+=list((ROOT/'pattern_1/finished/sweep').glob('*.png'))+[ROOT/o['file'] for o in receipt['outputs']]
    for p in paths:
        name=p.relative_to(REPO).as_posix() if p.is_relative_to(REPO) else p.as_posix()
        inputs[name]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
    frozen={'state':'frozen_complete_preview_pending_author_review','installed':False,'inputs':inputs}
    write(ROOT/'review_inputs.json',frozen);write(HERE/'review_inputs.json',frozen)
    current=read(UNIT/'CURRENT_REVIEW.json')
    current['horizontal_retime_r71'].update(state='complete_native_preview_pending_author_review',
        candidate_sha256=receipt['source_sha256'],preview=str(ROOT/'overhead_horizontal_comparison_40fps.gif'),
        receipt='review/axe_acceleration_r71/preview_receipt.json',facings_rendered=8,original_finger_controls=40)
    write(UNIT/'CURRENT_REVIEW.json',current)
    checklist=read(UNIT/'ANIMATION_CHECKLIST.json');row=next(r for r in checklist['rows'] if r['id']=='melee_swing')
    row['current_correction']='R71 complete horizontal pace preview ready: accelerating cut and full recovery at overhead-equivalent 1.6 s; 64 native phases/all eight facings rendered. Original 40 fingers and all-channel pose checks pass. Author preview review pending; R70 remains installed.'
    write(UNIT/'ANIMATION_CHECKLIST.json',checklist)
    board=read(REPO/'PROJECT_WORK_ITEMS.json');parent=next(r for r in board['deliverables'] if r['id']=='U-SEN')
    parent['remaining']='Author review of R71 horizontal accelerating 1.6 s pace preview, subsequent release/install and corrected in-game melee/pace/role acceptance; actual shared dig/fill transfer and other required child acceptance remain.'
    row=next(r for r in parent['items'] if r['id']=='U-SEN-02')
    row['evidence']='Author clarified timing rejection concerns previews. R71 complete current-look horizontal preview ready: 1.6 s full action, acceleration and shortened settle, 64 native phases/eight facings, 650 channels/6083 pose-equivalence samples, 40 original fingers, original semantic keys and protected 106 inputs pass. Author preview approval pending; installed R70 / 0.1.50 unchanged by this task.'
    write(REPO/'PROJECT_WORK_ITEMS.json',board)
    append(UNIT/'APPROVALS.md','''### 2026-10-07 - R71 horizontal preview pace correction pending

Author rejects the side attack pace and clarifies: "I'm talking about from the previews". Historical R53 path/look approval is preserved; its 2.2-second timing is superseded by the requested overhead-equivalent pace. Complete R71 accelerating 1.6-second horizontal preview is ready, with native overhead comparison and full recovery. Author preview approval pending; no new live rejection inferred and R70 installation receipt unchanged. See review/axe_acceleration_r71/preview_receipt.json and INCIDENT.md.
''')
    append(HERE/'INCIDENT.md','''## Complete review candidate

All 512 native frames/eight facings finished with zero canvas-edge clipping; exact alpha/team masks and independent actual-action/40-digit export pose checks passed. Sol inspected all 64 decoded phases at front/side/quarter/rear, enlarged side delivery 23-30 and the overhead comparison. Full accelerating cut, passing step and recovery remain visible with stable common pivot; no static-pose failure was observed. GIFs contain 64 decoded frames totaling 1600 ms each. Source-look approval and R70 installed receipt remain historical facts; R71 author approval is pending. No sprite package or game installation was changed.
''')
    log=REPO/'WORK_LOG.md'
    claim=next(l.decode()+'\n' for l in log.read_bytes().splitlines() if b'CLAIM horizontal preview acceleration R71' in l)
    completion='| 2026-10-07 | Sol (ChatGPT Codex, Sentinel chat) | R71 complete preview ready | Sentinel pace preview/owned work items | 1.6 s full horizontal action matches overhead; 512 native frames/all eight facings, decoded 64 phases/four views and fast-cut detail inspected. Actual baseline RED/candidate GREEN for duration/settle; 650 channels/6083 pose samples, 40 original fingers, semantic-key retention, mesh/material preservation and 106 protected inputs pass. Original R53 path/approvals retained; preview approval pending. R70 installed bytes unchanged; no new live failure inferred. |\n'
    append(log,completion);write(ROOT/'own_addenda.json',{'WORK_LOG.md':claim+completion})
    print('Frozen',len(inputs),'inputs; complete review recorded, author approval pending.')
if __name__=='__main__':main()
