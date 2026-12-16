"""Copy the feed rations of the food demand model, for script_8_Feedlot_feed_and_GHG.py.

    python RAW/FoodDemand_feed_rations.py /path/to/au.food.demand

    au.food.demand, Feed_module/Feed_rations_AUS.xlsx: feed conversion ratio of each livestock product (sheet FCR;
        script_8 reads FCR_BAU, FCR_High, Crop_fraction and LW_DW of Beef) and the split of feed among commodities
        (sheet Composition). Last changed in commit 2ccb8a1 (2023-12-22, Michalis Hadjikakou); copy used from branch
        xinhao, commit c3a5280 (2026-03-11).
        PRIVATE: au.food.demand is a private repository of the LUTO team, so the file cannot be downloaded. It is copied
        from a local clone and checked against the sha256 below. Ask the repository owners before sharing it outside
        the team.

The file is saved in RAW/FoodDemand_feed_rations/, and RAW/FoodDemand_feed_rations/sha256sums.tsv records the copy.
"""
import hashlib
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

SOURCES = {
    'au.food.demand (private), Feed_module/Feed_rations_AUS.xlsx, commit c3a5280': 'Feed_module/Feed_rations_AUS.xlsx',
}
SHA256 = {'Feed_rations_AUS.xlsx': '80f09fc83ba7533fc292265d11101b8398fa601bffdeba7b76bd081803fe9dda'}
OUT = Path(__file__).resolve().parent / 'FoodDemand_feed_rations'

if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    OUT.mkdir(parents=True, exist_ok=True)
    records = ['key\tsource\tfile\tsize\tsha256\taccess_time']
    for key, relative in SOURCES.items():
        source = Path(sys.argv[1]) / relative
        name = source.name
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        if digest != SHA256[name]:
            raise SystemExit(f'{source} has sha256 {digest}, expected {SHA256[name]}')
        shutil.copy2(source, OUT / name)
        records.append(f'{key}\t{source}\t{name}\t{source.stat().st_size}\t{digest}\t{datetime.now(timezone.utc):%Y-%m-%dT%H:%M:%SZ}')
        print('copied', source)
    (OUT / 'sha256sums.tsv').write_text('\n'.join(records) + '\n')
