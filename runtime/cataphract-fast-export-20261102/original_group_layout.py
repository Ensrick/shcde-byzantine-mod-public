"""Original shelf algorithm on current pose inputs, eight or thirty slots.

This is not a recovered historical XY record. Only the explicitly selected
original group is planned; native staging remains caller-owned and unqualified.
Import after START alongside the existing pool and its native dependencies.
"""
from render_catalog import SourceRenderCatalog
from view_batch import BatchPlan, plan_batches

ENTRIES=('shield_19_black__face_5','shield_19_yellow__face_5','shield_20__face_5',
         'shield_20_black__face_5','shield_20_yellow__face_5','shield_21__face_5',
         'shield_21_black__face_5','shield_21_yellow__face_5')


def need(value,message):
    if not value:raise RuntimeError(message)


class OriginalGroupLayout:
    def __init__(self,capture):
        self.capture=capture

    def replay(self,*,full_group=False):
        need(type(full_group)is bool,'Full-group replay requires an exact bool')
        cap=self.capture;order=tuple(cap.render_keys)
        contexts=30 if full_group else 8
        need(type(cap.phase)is int and cap.phase==0 and cap.full_source is True
             and cap.max_contexts==contexts and cap.max_pixels==1024**2 and cap.tile_width==1024
             and type(cap.render_catalog)is SourceRenderCatalog,
             'Original full-source phase0/selected-context defaults required')
        need(len(order)==74 and len(set(order))==74,'Complete original74-case order required')
        keys=order[44:];entries=tuple(key+'__face_5' for key in keys)
        need(len(keys)==30 and all(cap.entry_views.get(entry)==(key,5) for key,entry in zip(keys,entries))
             and all(entry in entries for entry in ENTRIES),'Original third30-case facing5 group required')
        # _boxes is the unchanged floor(min)-6/ceil(max)+6 source-point formula.
        by_entry=cap._boxes(entries)
        boxes={key:by_entry[entry] for key,entry in zip(keys,entries)}
        plans=plan_batches(boxes,width=1536,max_pixels=8*1024**2,max_entries=32)
        need(len(plans)==1,'Frozen full group must remain one original shelf film')
        full=plans[0];pixels=full.width*full.height
        forecast=84*pixels+32*1024**2
        if full_group:
            archive_raw=56*pixels
            _,_,target_w,target_h=by_entry['shield_20__face_5']
            components=dict(
                archive_bytes=archive_raw+(archive_raw//16384+1)*5+65536,
                stock_fields_bytes=28*pixels+4*1024**2,
                witness_files_bytes=6*4*1024**2,
                report_bytes=2*1024**2,
                log_bytes=8*1024**2,
                other_owned_text_bytes=2*1024**2,
                target_packets_bytes=3*(12*target_w*target_h+65536+16))
            forecast=sum(components.values())
        need(pixels<=1024**2 and forecast<=96*1024**2,
             'Original full-film extent exceeds unchanged one-megapixel/96MiB diagnostic bounds')
        packing={key:(x,y)for key,x,y in full.placements}
        selected=entries if full_group else ENTRIES
        plan=BatchPlan(full.width,full.height,tuple((entry,*packing[entry.split('__face_')[0]])for entry in selected))
        selected_boxes={entry:by_entry[entry]for entry in selected}
        offsets={entry:100*keys.index(entry.split('__face_')[0])for entry in selected}
        expected=tuple(range(0,3000,100)) if full_group else tuple(range(1900,2700,100))
        need(tuple(offsets.values())==expected,'Frozen case-order offset map changed')
        record=dict(mode='original-algorithm-replay-current-inputs',historical_xy_independently_recorded=False,
            original_group=2,face=5,full_group_cases=30,staged_contexts=len(selected),
            width=full.width,height=full.height,pixels=pixels,worst_case_output_bytes=forecast,
            full_group_order=list(keys),full_group_boxes={key:list(box)for key,box in boxes.items()},
            full_group_placements=[list(row)for row in full.placements],
            selected_placements=[list(row)for row in plan.placements],offsets=offsets,clip_end=3400,
            omitted_contexts_can_change_secondary_rays=not full_group,quality_equivalence_verified=False)
        if full_group:
            record['full_group_native']=True
            record['full_group_participation']=True
            record['output_forecast_components']=components
            record['archive_raw_bytes']=archive_raw
            record['output_forecast_scope']='Bounded owned files; native heap and retained arrays excluded; actual OutputCensus remains authoritative'
            record['native_memory_fit_established']=False
        return plan,selected_boxes,offsets,record
