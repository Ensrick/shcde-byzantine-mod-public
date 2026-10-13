"""Three original-speed component MP4s and lossless-layout H264 overview; full decode QA."""
from pathlib import Path
import sys,json
import numpy as np
from PIL import Image,ImageDraw
from media_common import *
from video_io import run,probe,decode,encode_options,frame_error,validate_errors
import pixel_guard

def main():
    freeze=guard();intent=read_json(ROOT/'intent.json');videos={}
    body=read_json(ROOT/'BODY_PHASES.json');require(body['source_sha256']==SOURCE_SHA and body['source_actor_phases_checked']==121,'Full121originalsource phase proof missing')
    for view in VIEWS:
        folder=ROOT/view;record=read_json(folder/'render.json')
        require(record['intent_sha256']==sha(ROOT/'intent.json') and len(record['images'])==60,'Render contract incomplete')
        for index,row in enumerate(record['images']):
            path=folder/f'{index:03d}.png';require(sha(path)==row['sha256'] and row['scene_frame']==FRAMES[index] and row['cape_absent'],'Source frame identity changed')
            pixel_guard.pillow_png(path,SIZE)
        output=ROOT/f'{view}_walk.mp4';require(not output.exists(),'Preserve existing video')
        command=[str(FF),'-hide_banner','-loglevel','error','-nostdin','-n','-framerate',str(FPS),'-start_number','0','-i',str(folder/'%03d.png'),
                 '-filter_threads','1','-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709',*encode_options(),str(output)]
        run(command);info=probe(output,SIZE);errors=[]
        for index,frame in enumerate(decode(output,SIZE)):
            pixel_guard.uint8_rgb(frame)
            with Image.open(folder/f'{index:03d}.png') as image:errors.append(frame_error(frame,np.asarray(image.convert('RGB'),np.uint8)))
            if index%20==0:sheet=Image.new('RGB',(SIZE[0]*5,(SIZE[1]+20)*4),(35,35,35));draw=ImageDraw.Draw(sheet)
            cell=index%20;x=(cell%5)*SIZE[0];y=(cell//5)*(SIZE[1]+20);sheet.paste(Image.fromarray(frame),(x,y));draw.text((x+5,y+SIZE[1]+2),f'{view} source{FRAMES[index]}',fill='white')
            if index%20==19:sheet.save(ROOT/f'{view}_decoded_{index//20+1}.jpg',quality=90,optimize=True);sheet.close()
        videos[view]={'path':str(output),'sha256':sha(output),'probe':info,'transport':validate_errors(errors,view),'frames':60,'fps':30,'seconds':2,'dimensions':list(SIZE),'bytes':output.stat().st_size}
        print('R38 ARM video complete',view,flush=True)
    overview=ROOT/'all_angles_carry_walk.mp4';require(not overview.exists(),'Preserve existing overview')
    command=[str(FF),'-hide_banner','-loglevel','error','-nostdin','-n','-filter_complex_threads','1']
    for view in VIEWS:command.extend(['-threads','2','-i',videos[view]['path']])
    command.extend(['-filter_complex','[0:v][1:v][2:v]hstack=inputs=3,setsar=1[out]','-map','[out]','-fps_mode','passthrough',*encode_options(),str(overview)])
    run(command);info=probe(overview,(SIZE[0]*3,SIZE[1]));checks={}
    for column,view in enumerate(VIEWS):
        errors=[];wide_frames=decode(overview,(SIZE[0]*3,SIZE[1]));component_frames=decode(videos[view]['path'],SIZE)
        try:
            for wide,component in zip(wide_frames,component_frames,strict=True):
                part=wide[:,column*SIZE[0]:(column+1)*SIZE[0]];pixel_guard.uint8_rgb(part);errors.append(frame_error(part,component))
        finally:wide_frames.close();component_frames.close()
        checks[view]=validate_errors(errors,view)
    guard();write_new(ROOT/'MEDIA.json',{'status':'COMPLETE capeless ArmV2 original-speed three-view transport; full visual review pending',
             'intent_sha256':sha(ROOT/'intent.json'),'freeze_sha256':sha(OWN/'FREEZE.json'),'source_sha256':SOURCE_SHA,'videos':videos,
             'overview':{'path':str(overview),'sha256':sha(overview),'bytes':overview.stat().st_size,'probe':info,'comparison':checks,'layout':list(VIEWS)},
             'source_and_decoded_frames_checked':180,'native_saves':0,'native_solves':0,'cape_absent':True,
             'limits':'Source/transport fidelity does not certify every contact, naturality, other actions, game readiness or author acceptance.'})
    print('R38 ARM all-angle overview complete',overview,flush=True)

if __name__=='__main__':main()
