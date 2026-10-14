from pathlib import Path
O=Path(__file__).resolve().parent
exec(compile((O/'native_action_B.py').read_text(),str(O/'native_action_B.py'),'exec'),{'__name__':'__main__','__file__':str(O/'native_action_B.py'),'ACTION_INDEX':4})
