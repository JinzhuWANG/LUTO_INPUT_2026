"""Copy the six livestock layers of the LUTO2 2010-base input data, next to this script.

    python copy_LUTO_2010_livestock_inputs.py /path/to/LUTO2/input

The 2010-base input data are not public, so they cannot be downloaded here. Each sha256 is checked against README.md.
"""
import hashlib, shutil, sys
from pathlib import Path

SHA256 = {
    'agec_lvstk.h5': '4ecebb315c5e6694cb67d4f12dfc99954356d866482808e1a95cb2595a610eed',
    'feed_req.h5': '7bd173c169ffbc3f3cfa0389528fd3eb11916ea805d8a7816b9642bd3b9a95c1',
    'pasture_kg_dm_ha.h5': 'c825aa92e001a9984367bcbc38a4e9b7e849861d23b6e2e5f5f0a38e926fc424',
    'safe_pur_natl.h5': 'f3cdb17957ead038f35d69ecacf4771485a44da93a1d569b368717f6e4bb42c5',
    'safe_pur_modl.h5': '15bac4ecfab3360c12475e0d4e2458c471bde7f4be29eb3429a7d4cac76a65a2',
    'water_delivery_price.h5': '4229a5ed0bb740d351efdae9344f6d5b3d957c694c64d503676fe524f3437d7e',
}
for name, sha in SHA256.items():
    src = Path(sys.argv[1]) / name
    h = hashlib.sha256()
    with open(src, 'rb') as f:
        for block in iter(lambda: f.read(1 << 24), b''):
            h.update(block)
    assert h.hexdigest() == sha, f'{src} has sha256 {h.hexdigest()}, README.md records {sha}'
    shutil.copy2(src, Path(__file__).resolve().parent / name)
    print('copied', src)
