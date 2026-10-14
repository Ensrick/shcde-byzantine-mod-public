"""Complete unresized original-clock three-angle greeting; offline review only."""
import argparse
import importlib.util
from pathlib import Path
import numpy as np
from PIL import Image
from adapter import UNIT, ROOT, c


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--bank-label',default='v1')
    a = p.parse_args(); c.bank_path(a.bank_label)
    basis = UNIT/'media/review_reel_v1/timing_fix_v3/build.py'
    c.require(c.sha(basis) == '663d9339ecac744f02ce231a9ebecb647a9e55041d470b313eca7e8af4fc972d',
              'Original bounded overview helper changed')
    module = importlib.util.spec_from_file_location('_r41_overview_transport',basis)
    b = importlib.util.module_from_spec(module); module.loader.exec_module(b)
    order = ('front_quarter','rear_quarter','right_side'); out = ROOT/('overview_'+a.bank_label)
    c.require(not out.exists(), 'Previous overview immutable')
    banks = {}; inputs = {}; clips = []; clock = None
    for view in order:
        bank, spec, freeze = c.verify_bank('caped_greeting_'+view+'_'+a.bank_label)
        media = c.read(bank/'review/MEDIA.json'); render = c.read(bank/'RENDER.json')
        terminal = bank.parent/(bank.name+'_dispatch')/'COMPLETED.json'; launch = c.read(terminal)
        c.require(launch['caller_exit_code'] == launch['exit_code'] == 0
                  and launch['freeze_sha256'] == c.sha(bank/'FREEZE.json'), 'Original clean camera completion required')
        c.require(set(media['views']) == {view} and media['frames'] == spec['frames']
                  and media['source'] == spec['scene'] and media['render_sha256'] == c.sha(bank/'RENDER.json'),
                  'Actual complete caped component package required')
        if clock is None: clock = spec['frames']; scene = spec['scene']; source_action = spec['source_action']
        c.require(clock == spec['frames'] and scene == spec['scene'] and source_action == spec['source_action'],
                  'All three views must bind identical source and phase clock')
        clip = Path(media['views'][view]['video'])
        c.require(c.sha(clip) == media['views'][view]['sha256'], 'Component changed')
        b.probe(clip,(480,576),len(clock)); banks[view] = (bank,spec,render); clips.append(clip)
        for path in [bank/'review/MEDIA.json',bank/'RENDER.json',bank/'SPEC.json',bank/'FREEZE.json',terminal,clip]:
            inputs[str(path)] = c.sha(path)
    out.mkdir(); b.OUT = out; count = len(clock)
    labels = out/'LABELS.png'
    b.create_caption(labels,48,'LORD GREETING | FRESH CLOTH PHYSICS | ORIGINAL SOURCE CLOCK / AUTHOR REVIEW')
    movie = out/'Lord_Greeting_Cloak_Three_Angles.mp4'
    command = [str(b.FF),'-hide_banner','-loglevel','error','-nostdin','-n']
    for clip in clips: command += ['-threads','2','-i',str(clip)]
    command += ['-loop','1','-framerate','30','-i',str(labels),'-filter_complex_threads','1',
        '-filter_complex','[0:v][1:v][2:v]hstack=inputs=3:shortest=1[body];[3:v]format=yuv420p[label];[label][body]vstack=inputs=2:shortest=1[review]',
        '-map','[review]','-frames:v',str(count),'-r','30','-enc_time_base','1:30','-fps_mode','cfr','-an',
        '-c:v','libx264','-threads','2','-preset','medium','-crf','18','-pix_fmt','yuv420p',
        '-color_range','tv','-colorspace','bt709','-movflags','+faststart',str(movie)]
    b.run(command); probe = b.probe(movie,(1440,624),count)
    errors = {v:[] for v in order}; native_errors = {v:[] for v in order}; bindings = []
    sources = [b.decode(clip,(480,576),count) for clip in clips]
    notes = [f'Greeting output{i}; scene{row["scene_frame"]};30fps; actual cloth replay' for i,row in enumerate(clock)]
    for index, (actual,*originals) in enumerate(zip(
        b.sheet_frames(b.decode(movie,(1440,624),count),'caped_greeting',notes),*sources,strict=True)):
        for column, view in enumerate(order):
            pixels = actual[48:,column*480:(column+1)*480]
            errors[view].append(float(np.abs(pixels.astype(np.int16)-originals[column].astype(np.int16)).mean()))
            bank, spec, render = banks[view]; phase = float(clock[index]['scene_frame']); row = render['views'][view][str(phase)]
            png = Path(row['path']); c.require(c.sha(png) == row['sha256'], 'Native source pixels changed')
            c.validate_png(png,spec,view,phase)
            with Image.open(png) as image: reference = np.asarray(image.convert('RGB'),np.uint8)
            native_errors[view].append(float(np.abs(pixels.astype(np.int16)-reference.astype(np.int16)).mean()))
            bindings.append(dict(view=view,output_index=index,scene_frame=phase,png=str(png),sha256=row['sha256'],
                                 is_final_hold=bool(clock[index].get('is_final_hold'))))
    for path, digest in inputs.items(): c.require(c.sha(path) == digest, 'Original input changed during packaging')
    c.write_new(out/'OVERVIEW.json',dict(
        status='COMPLETE ACTUAL THREE-VIEW CAPED TRANSPORT; AUTHOR/PIXEL/CLOTH NATURALNESS/EXPORT PENDING',
        video=str(movie),video_sha256=c.sha(movie),probe=probe,sources=inputs,frames=count,fps=30,seconds=count/30,
        source_action_seconds=(source_action['frame_end']-source_action['frame_start'])/source_action['fps'],
        source_action=source_action,explicit_endpoint_hold_frames=30,body_panels_unchanged_size=[480,576],order=list(order),
        component_checks={v:b.validate_errors(x,v) for v,x in errors.items()},
        original_png_checks={v:b.validate_errors(x,v) for v,x in native_errors.items()},native_png_bindings=bindings,
        panels_checked=len(bindings),sheets=b.sheet_frames.last_sheets,recipe_sha256=c.sha(__file__),native_launches=0,
        source_saves=0,cape_fresh_physics_replayed=True,EEVEE_same_approved_R40_lighting=True,
        native_cadence_approved=False,export_allowed=False))
    print(dict(ready=str(movie),sha256=c.sha(movie),receipt_sha256=c.sha(out/'OVERVIEW.json'),panels=len(bindings)))


if __name__ == '__main__': main()
