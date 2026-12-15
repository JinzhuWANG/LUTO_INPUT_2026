"""Copy Feed_rations_AUS.xlsx from a local clone of the au.food.demand repository, next to this script.

    python copy_FoodDemand_feed_rations.py /path/to/au.food.demand

The repository is private, so the file cannot be downloaded here. The sha256 is checked against README.md.
"""
import hashlib, shutil, sys
from pathlib import Path

SHA256 = '80f09fc83ba7533fc292265d11101b8398fa601bffdeba7b76bd081803fe9dda'
src = Path(sys.argv[1]) / 'Feed_module' / 'Feed_rations_AUS.xlsx'
digest = hashlib.sha256(src.read_bytes()).hexdigest()
assert digest == SHA256, f'{src} has sha256 {digest}, README.md records {SHA256}'
shutil.copy2(src, Path(__file__).resolve().parent / "Feed_rations_AUS.xlsx")
print('copied', src)
