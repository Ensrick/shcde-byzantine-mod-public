"""Locate real contacts instead of widening an exclusion until a count passes."""
exec(compile((__import__('pathlib').Path(__file__).parent/'validate.py').read_text().split("if __name__=='__main__':")[0],__file__,'exec'))
sen=c.setup();sel=c.regions(sen)
rest={n:c.evaluated(sen,n)[0] for n in c.ARM_OBJECTS}
fs=c.frames(sen);rows=[]
for f in [{'block':'neutral','phase':0,'pose':sen.pose0,'bow':fs[0]['bow'],'nock':fs[0]['nock'],'arrow':None}]+[fs[i] for i in (0,2,3,5,7)]:
    sen.show(f);cores=c.core_trees(sen)
    for n in ('CC0_Head_Only','Look2_Helmet','Look2_Helmet_Skirt'):
        p,t,w=c.evaluated(sen,n);cores[n]=(BVHTree.FromPolygons(p,t,all_triangles=True),p,t)
    row={'label':f'{f["block"]}_{f["phase"]}','contacts':check(sen,sel)[0],'details':{}}
    for side in 'lr':
        data={}
        for n in c.ARM_OBJECTS:
            co,tr,w=c.evaluated(sen,n);reg=sel[n]['sides'][side]
            ts=[tr[i] for i in reg['triangles']];tree=BVHTree.FromPolygons(co,ts,all_triangles=True)
            for core,(ct,_,_) in cores.items():
                pairs=tree.overlap(ct)
                if not pairs:continue
                ids={v for a,b in pairs for v in ts[a]}
                sh=sen.pose0.head('upperarm_'+side);upper=sen.pose0.axis('upperarm_'+side,1)
                data[n+' vs '+core]={'pairs':len(pairs),'original_shoulder_distance_mm':[min((rest[n][i]-sh).length for i in ids)*1000,max((rest[n][i]-sh).length for i in ids)*1000],
                    'along_original_upper_arm_mm':[min((rest[n][i]-sh).dot(upper) for i in ids)*1000,max((rest[n][i]-sh).dot(upper) for i in ids)*1000],
                    'posed_shoulder_distance_mm':[min((co[i]-f['pose'].head('upperarm_'+side)).length for i in ids)*1000,max((co[i]-f['pose'].head('upperarm_'+side)).length for i in ids)*1000]}
            volume,receipt=closed_volume(cores['Byzantine_Quilted_Cuirass'][1],cores['Byzantine_Quilted_Cuirass'][2])
            ids=[i for i in reg['ids'] if inside(volume,co[i])]
            if ids:
                sh=sen.pose0.head('upperarm_'+side)
                data[n+' inside cuirass']={'points':len(ids),'original_shoulder_distance_mm':[min((rest[n][i]-sh).length for i in ids)*1000,max((rest[n][i]-sh).length for i in ids)*1000]}
        row['details'][side]=data
    rows.append(row);print('## LOCATION',row,flush=True)
c.json_write('contact_locations.json',rows)
report={}
for n in c.CORE:
    _,_,w=c.evaluated(sen,n);counts=collections.Counter(max(row,key=row.get) for row in w if row)
    report[n]=dict(counts)
c.json_write('surface_roles.json',report)
