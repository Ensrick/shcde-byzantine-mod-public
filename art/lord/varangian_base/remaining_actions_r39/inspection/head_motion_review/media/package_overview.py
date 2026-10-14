"""Offline three-angle overview only after all declared banks have completed."""
import importlib.util
import itertools
import json
from pathlib import Path
import numpy as np
from PIL import Image
from adapter import UNIT,ROOT,OWN,c

basis=UNIT/'media/review_reel_v1/timing_fix_v3/build.py'
c.require(c.sha(basis)=='663d9339ecac744f02ce231a9ebecb647a9e55041d470b313eca7e8af4fc972d','Pinned overview helper changed')
module=importlib.util.spec_from_file_location('_scan_overview_transport',basis)
b=importlib.util.module_from_spec(module);module.loader.exec_module(b)
out=ROOT/'overview_v1';c.require(not out.exists(),'Prior overview immutable')
inputs={};banks={};clips=[];capture_status={}
order=('front_quarter','rear_quarter','right_side')
for view in order:
    bank,spec,freeze=c.verify_bank('slow_scan_'+view+'_v1')
    media=c.read(bank/'review/MEDIA.json');render=c.read(bank/'RENDER.json')
    c.require(set(media['views'])=={view} and media['frames']==spec['frames'] and len(spec['frames'])==173,'Actual full package required')
    c.require(media['render_sha256']==c.sha(bank/'RENDER.json') and media['source']==spec['scene'],'Actor/render package mismatch')
    clip=Path(media['views'][view]['video']);c.require(c.sha(clip)==media['views'][view]['sha256'],'Component movie changed')
    if view=='rear_quarter':
        recovery=media['recovery_authority']
        c.require(recovery['proof_sha256']=='c8de28e62a78c0658d140ca96c46153be23cfde64e9fecf8a42c08f10df67fa4'
                  and c.sha(recovery['proof'])==recovery['proof_sha256']
                  and c.sha(recovery['failed_wrapper'])==recovery['failed_wrapper_sha256']
                  and recovery['failed_wrapper_status']=='REFUSED/INCOMPLETE'
                  and recovery['native_exit_code'].startswith('UNKNOWN;')
                  and recovery['export_allowed'] is False,'Actual disclosed G59 recovery proof required')
        capture_status[view]=recovery
        inputs[recovery['proof']]=recovery['proof_sha256']
        inputs[recovery['failed_wrapper']]=recovery['failed_wrapper_sha256']
    else:
        terminal=bank.parent/(bank.name+'_dispatch')/'COMPLETED.json'
        launch=c.read(terminal)
        c.require(launch['caller_exit_code']==launch['exit_code']==0
                  and launch['freeze_sha256']==c.sha(bank/'FREEZE.json'),'Original clean completed camera required')
        capture_status[view]={'native_exit_code':0,'original_wrapper_status':launch['status'],
                              'receipt':str(terminal),'sha256':c.sha(terminal)}
        inputs[str(terminal)]=c.sha(terminal)
    b.probe(clip,(480,576),173)
    banks[view]=(bank,spec,render);clips.append(clip)
    for path in [bank/'review/MEDIA.json',bank/'RENDER.json',bank/'SPEC.json',bank/'FREEZE.json',clip]:inputs[str(path)]=c.sha(path)
out.mkdir();b.OUT=out
labels=out/'LABELS.png'
b.create_caption(labels,48,'SLOW INSPECTION | BODY / NO CAPE / EEVEE | REAR: RECOVERED OUTPUT REVIEW')
movie=out/'Lord_Inspection_Slow_Scan_Three_Angles.mp4'
command=[str(b.FF),'-hide_banner','-loglevel','error','-nostdin','-n']
for clip in clips:command+=['-threads','2','-i',str(clip)]
command+=['-loop','1','-framerate','30','-i',str(labels),'-filter_complex_threads','1',
  '-filter_complex','[0:v][1:v][2:v]hstack=inputs=3:shortest=1[body];[3:v]format=yuv420p[label];[label][body]vstack=inputs=2:shortest=1[review]',
  '-map','[review]','-frames:v','173','-r','30','-enc_time_base','1:30','-fps_mode','cfr','-an','-c:v','libx264','-threads','2','-preset','medium','-crf','18',
  '-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-movflags','+faststart',str(movie)]
b.run(command);probe=b.probe(movie,(1440,624),173)
source_generators=[b.decode(clip,(480,576),173) for clip in clips]
clock=banks[order[0]][1]['frames'];errors={v:[] for v in order};native_errors={v:[] for v in order};bindings=[]
labels_frames=[f'Scan output{i}; scene{row["scene_frame"]};30fps; cape absent' for i,row in enumerate(clock)]
for index,(actual,*originals) in enumerate(zip(b.sheet_frames(b.decode(movie,(1440,624),173),'slow_scan',labels_frames),*source_generators,strict=True)):
    for column,view in enumerate(order):
        pixels=actual[48:,column*480:(column+1)*480]
        errors[view].append(float(np.abs(pixels.astype(np.int16)-originals[column].astype(np.int16)).mean()))
        bank,spec,render=banks[view];phase=float(clock[index]['scene_frame']);row=render['views'][view][str(phase)]
        png=Path(row['path']);c.require(c.sha(png)==row['sha256'],'Original PNG changed');c.validate_png(png,spec,view,phase)
        with Image.open(png) as image:reference=np.asarray(image.convert('RGB'),np.uint8)
        native_errors[view].append(float(np.abs(pixels.astype(np.int16)-reference.astype(np.int16)).mean()))
        bindings.append({'view':view,'output_index':index,'scene_frame':phase,'png':str(png),'sha256':row['sha256'],'is_final_hold':bool(clock[index].get('is_final_hold'))})
for path,digest in inputs.items():c.require(c.sha(path)==digest,'Original completed bank changed')
c.write_new(out/'OVERVIEW.json',{'status':'COMPLETE ACTUAL3VIEW TRANSPORT; MOTION/CONTACT/CAPE/AUTHOR VERDICT PENDING',
  'video':str(movie),'video_sha256':c.sha(movie),'probe':probe,'sources':inputs,'frames':173,'fps':30,'seconds':173/30,
  'source_action_seconds':4.75,'explicit_endpoint_hold_frames':30,'body_panels_unchanged_size':[480,576],'order':list(order),
  'component_checks':{v:b.validate_errors(x,v) for v,x in errors.items()},'original_png_checks':{v:b.validate_errors(x,v) for v,x in native_errors.items()},
  'native_png_bindings':bindings,'panels_checked':len(bindings),'sheets':b.sheet_frames.last_sheets,'recipe_sha256':c.sha(__file__),
  'native_capture_status':capture_status,'limitations':['G59 original wrapper FAILED; native exit UNKNOWN. Revalidated original rear pixels are included only for offline visual review; original failure remains immutable.','Cape absent; different EEVEE32 lighting. Contact, sprite/game cadence and author acceptance pending.'],
  'export_allowed':False,'native_launches':0,'source_saves':0,'cape_absent':True,'EEVEE_different_lighting':True,'native_cadence_approved':False})
print(json.dumps({'ready':str(movie),'sha256':c.sha(movie),'receipt_sha256':c.sha(out/'OVERVIEW.json'),'panels':len(bindings)},indent=2))
