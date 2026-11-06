"""Pure preflight of frozen 14/30/30-by-facing films; no scene or staging API."""
from dataclasses import dataclass
from types import MappingProxyType
import json

WIDTH=1536
MAX_PIXELS=2*2**20
FROZEN_PACK_PIXELS=8*2**20
GROUPS=((0,14),(14,44),(44,74))


def need(value,message):
    if not value:raise ValueError(message)


@dataclass(frozen=True)
class OriginalFilm:
    facing:int
    group:int
    cases:tuple
    plan:object

    @property
    def offsets(self):
        return tuple((entry,100.*index)for index,(entry,x,y)in enumerate(self.plan.placements))


class OriginalFacingGroupPlanner:
    """Compile ALL films before callers may stage any of their entries.

    The injected function is the existing source-pinned frozen plan_batches.
    Its original bare case keys decide XY; the result is restored to frozen
    case order so ordinary offset_index*100 assigns the original depth planes.
    """
    def __init__(self,render_keys,entry_views,high_boxes,plan_batches,*,
                 full_source,mode,max_contexts,max_pixels):
        need(full_source is True and mode=='pbr2x'and type(max_contexts)is int and max_contexts==30
            and type(max_pixels)is int and max_pixels==MAX_PIXELS,
            'Full source PBR2x,30 contexts and2Mi-pixel role required')
        need(callable(plan_batches),'Existing frozen planner required')
        keys=tuple(render_keys)
        need(len(keys)==74 and len(set(keys))==74 and all(type(k)is str and 0<len(k)<=128 for k in keys),
            'Ordered complete74 render keys required')
        views=dict(entry_views);boxes={key:tuple(value)for key,value in high_boxes.items()}
        need(len(views)==592 and views.keys()==boxes.keys(),'Exactly592 matching view/box identities required')
        by_pair={}
        for entry,pair in views.items():
            need(type(entry)is str and 0<len(entry)<=192 and type(pair)is tuple and len(pair)==2
                and pair[0]in keys and type(pair[1])is int and 0<=pair[1]<8 and pair not in by_pair,
                'Unique exact case/facing entries required')
            box=boxes[entry]
            need(len(box)==4 and all(type(v)is int for v in box)and box[0]>=2 and box[1]>=2
                and 0<box[2]<=2048 and 0<box[3]<=2048,'Exact positive original crop boxes required')
            by_pair[pair]=entry
        need(set(by_pair)=={(key,face)for key in keys for face in range(8)},'Complete eight facings required')
        compiled=[];dimensions=[]
        for face in range(8):
            for group,(begin,end)in enumerate(GROUPS):
                cases=keys[begin:end]
                bare={case:boxes[by_pair[case,face]]for case in cases}
                # Pack at frozen capacity, then reject the whole original film
                # if it exceeds the reviewed limit. Never accept a repacked split.
                packed=tuple(plan_batches(bare,width=WIDTH,max_pixels=FROZEN_PACK_PIXELS,max_entries=30))
                need(len(packed)==1,'Original full group split; no staging or repacking allowed')
                source=packed[0]
                need(type(source.width)is int and source.width==WIDTH and type(source.height)is int
                    and source.height>0,'Invalid original complete-film dimensions')
                dimensions.append(dict(facing=face,group=group,cases=len(cases),width=source.width,
                    height=source.height,pixels=source.width*source.height))
                positions={}
                for case,x,y in source.placements:
                    need(case in bare and case not in positions and type(x)is int and type(y)is int
                        and x>=4 and y>=4 and x+bare[case][2]<=source.width-4
                        and y+bare[case][3]<=source.height-4,'Invalid original full-film placement')
                    positions[case]=(x,y)
                need(positions.keys()==bare.keys(),'Original full-group coverage changed')
                placements=tuple((by_pair[case,face],*positions[case])for case in cases)
                plan=type(source)(source.width,source.height,placements)
                need(plan.width==source.width and plan.height==source.height and plan.placements==placements,
                    'Existing frozen plan constructor changed')
                compiled.append(OriginalFilm(face,group,cases,plan))
        need(len(compiled)==24 and len({entry for film in compiled for entry,x,y in film.plan.placements})==592,
            'Exact24-film592-view coverage required')
        oversized=[row for row in dimensions if row['pixels']>MAX_PIXELS]
        if oversized:
            detail=dict(schema='cat-original-film-preflight/1',film_limit_pixels=MAX_PIXELS,
                frozen_packing_limit_pixels=FROZEN_PACK_PIXELS,films=dimensions,
                over_limit=oversized,staging_performed=False)
            raw=json.dumps(detail,allow_nan=False,sort_keys=True,separators=(',',':'))
            need(len(raw.encode())<=16384,'Original film preflight diagnostic exceeds16KiB')
            raise ValueError('Original complete film exceeds2Mi pixels; '+raw)
        # Preserve each original film; change only traversal to retain group bindings.
        compiled.sort(key=lambda film:(film.group,film.facing))
        self.films=tuple(compiled)
        self.plans=tuple(film.plan for film in compiled)
        self.boxes=MappingProxyType(boxes)

    def record(self):
        return dict(films=24,views=592,facings=8,group_sizes=[14,30,30],width=WIDTH,
            film_pixels=[plan.width*plan.height for plan in self.plans],
            maximum_contexts=30,maximum_film_pixels=MAX_PIXELS,
            packing='Frozen bare-case-key XY; original unsorted case order controls depth offsets',
            native_quality_verified=False,staging_performed=False)
