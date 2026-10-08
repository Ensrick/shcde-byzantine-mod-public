from pathlib import Path
ROOT=Path(__file__).absolute().parents[3]
H=ROOT/'art/varangian/review_tools/sword_disease_r1';H.mkdir(exist_ok=True)
for name in ('cloth.py','render.py','package.py','encode_video.py','check_video.py'):
    s=(H.parent/'sword_celebrate_r2'/name).read_text()
    s=s.replace('sword_celebrate_r2','sword_disease_r1').replace('sword_celebrate_','sword_disease_').replace('_r2.mp4','_r1.mp4').replace('_r2.gif','_r1.gif')
    if name=='cloth.py':
        s=s.replace("END=manifest_record['frames'][1]+10;ACTIVE=manifest_record['body_active_frames'][1]","END=manifest_record['frames'][1];ACTIVE=132")
        s=s.replace('sc.frame_set(25)','sc.frame_set(0)').replace("'Sword Celebration R2 cloak | '","'Sword Disease R1 cloak | '")
        s=s.replace('c.point_cache.frame_start=1','c.point_cache.frame_start=0').replace('sc.frame_start=1','sc.frame_start=0')
        s=s.replace('range(1,END+1)','range(0,END+1)').replace('enumerate(cloth_samples[o.name],1)','enumerate(cloth_samples[o.name],0)')
        s=s.replace("sc.frame_start=25;sc.frame_end=END","sc.frame_start=0;sc.frame_end=END")
        s=s.replace("collision_names=('Varangian_Armour_Torso'","collision_names=('Ground','Male_Peasant_Feet','Male_Peasant_Legs','Varangian_Armour_Torso'")
        s=s.replace('Varangian_Sword_Celebration_R2.blend','Varangian_Sword_Disease_R1.blend').replace("'frames':[25,END]","'frames':[0,END]").replace("'body_active_frames':[25,ACTIVE]","'body_active_frames':[0,ACTIVE]")
    elif name=='render.py':
        s=s[:s.index("if True:")]+s[s.index("if True:"):s.index("    assert before==")]+"    print('DEATH_RENDER_READY',flush=True)\n"
        s=s.replace('SAMPLES=2*(END-25)+1','SAMPLES=2*END+1').replace("focus=Vector((0,-.04,1.25))","focus=Vector((0,.3,.95))")
        s=s.replace("('quarter',2,12,3.5),('side',1,10,3.5),('game',2,30,3.6)","('quarter',2,15,4.8),('side',1,15,4.8),('game',2,30,4.8)")
        s=s.replace('3.5)','4.8)').replace('[25,41,57,69,77,85,93,105,125,145]','[0,12,18,24,36,48,60,78,102,132,162]').replace('range(25,END+1)','range(0,END+1)')
    elif name=='package.py':
        s=s.replace("len(files)!=manifest['frames'][1]-24","len(files)!=manifest['frames'][1]+1").replace('int(f.stem)-24','int(f.stem)')
    elif name=='encode_video.py':s=s.replace("count=r['frames'][1]-24","count=r['frames'][1]+1")
    (H/name).write_text(s)
print('HELPERS_PREPARED',H)
