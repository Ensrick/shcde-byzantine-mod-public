"""Reuse accepted GUI layout with the torso-only R2 icon."""
from pathlib import Path
import preview_gui_r1 as layout

HERE=Path(__file__).resolve().parent
layout.ART=HERE/'review/gui_r2'
layout.OUT=HERE/'_native/gui_r2'
layout.RECEIPT=HERE/'gui_r2_layout_receipt.json'
if __name__=='__main__':
    layout.OUT.mkdir(parents=True,exist_ok=True)
    layout.main()
