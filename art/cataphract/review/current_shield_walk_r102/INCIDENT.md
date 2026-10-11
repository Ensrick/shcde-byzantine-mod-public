# R102 read failure, before native work

The first read-only work-item query used `Path.read_text()` without an encoding.
It stopped at the UTF-8 board with a Windows cp1252 `UnicodeDecodeError` at byte
294933 (`0x9d`). Source receipts/catalogs read before it were unchanged. No
Blender job, model, board, runtime or game mutation occurred. The tool output is
preserved in `_work/read_failure.txt`.

ENGINEERING_REVIEW.md and FAILED_CHANGE_REVIEW.md were reread before correcting
the query. The corrected query explicitly uses UTF-8 and reads all nine U-CAT
children. Also resolve modeling/animation instructions through the actual
`AI_MODELING_WORKFLOW.md` and `AI_ANIMATION_WORKFLOW.md` names; guessed PLAYBOOK
paths do not supply those instructions. No source approval changes.

The proposed R102 attachment study is independent of runtime/installation.
Failures from native fitting/contact checks must remain diagnostic evidence;
never move an arm or shield to make a reported count disappear in this study.
