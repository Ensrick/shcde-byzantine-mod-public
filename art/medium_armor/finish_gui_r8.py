"""Preserve full render; distinct native normal, hover and checked button states."""
from pathlib import Path
import json
from PIL import Image,ImageChops,ImageFilter,ImageDraw
import finish_gui_r2 as finish
import preview_gui_r1 as layout
HERE=Path(__file__).resolve().parent;OUT=HERE/'review/gui_r8';LOCAL=HERE/'_native/gui_r8'
LOCAL.mkdir(parents=True,exist_ok=True)
finish.OUT=OUT;finish.LOCAL=LOCAL;finish.REVISION='R8';finish.RECEIPT=HERE/'gui_r8_icon_receipt.json';finish.main()
receipt=json.loads(finish.RECEIPT.read_text());receipt['selected_view']='Chest only, 5% smaller and centered; 30-degree turn, FOV 90 degrees, camera elevation 6 degrees';finish.RECEIPT.write_text(json.dumps(receipt,indent=2))
layout.ART=OUT;layout.OUT=LOCAL
paper=layout.native('UI-HUD 003').crop((450,100,536,186))
for name in ['heavy','medium']:
    for state in ['normal','hover','selected']:
        frame=layout.native('UI-Buttons N002' if state=='selected' else 'UI-Buttons N001')
        frame.paste(paper,(14,14))
        body=layout.icon(name.title(),'normal' if state=='normal' else 'hover')
        if state=='selected':
            a=body.getchannel('A').point(lambda v:255 if v>96 else 0)
            edge=ImageChops.subtract(a.filter(ImageFilter.MaxFilter(5)),a)
            halo=Image.new('RGBA',body.size,(255,225,125,0));halo.putalpha(edge)
            frame.alpha_composite(halo,(7,7))
        frame.alpha_composite(body,(7,7));frame.save(LOCAL/f'{name}_button_{state}.png')
for state in ['normal','hover']:
    im=Image.open(OUT/f'medium_armor_{state}.png').convert('RGBA');im.save(LOCAL/f'medium_armor_{state}.png')
im=Image.open(OUT/'medium_armor_hover.png').convert('RGBA')
a=im.getchannel('A').point(lambda v:255 if v>96 else 0);edge=ImageChops.subtract(a.filter(ImageFilter.MaxFilter(5)),a)
selected=Image.new('RGBA',im.size,(255,225,125,0));selected.putalpha(edge);selected.alpha_composite(im);selected.save(LOCAL/'medium_armor_selected.png')
sheet=Image.new('RGB',(760,400),finish.BG[:3]);d=ImageDraw.Draw(sheet)
for i,state in enumerate(['normal','hover','selected']):
    im=Image.open(LOCAL/f'medium_button_{state}.png').convert('RGBA')
    sheet.paste(finish.panel(im,2),(20+i*250,45));d.text((20+i*250,14),state.title(),font=finish.FONT,fill='white')
    sheet.paste(finish.panel(im.resize((57,57),Image.Resampling.LANCZOS)),(105+i*250,300))
sheet.save(OUT/'button_states.png')
layout.armorer().save(LOCAL/'armorer_panel.png');layout.armory().save(LOCAL/'armory_panel.png')
