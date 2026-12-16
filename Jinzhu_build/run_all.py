"""Rebuild everything in Jinzhu_build: every RAW download, every PROCESSED step in order, then the output check.

    python run_all.py                  download, process, check
    python run_all.py --skip-download  reuse the files already in RAW/
    python run_all.py --check-only     only PROCESSED/Feedlot_gain_share/check_outputs.py

Each script runs in its own folder, with the Python running this file. The run stops at the first step that fails
and names it. A downloaded data file (PDF, xlsx, image) whose sha256 differs from the committed sha256sums.tsv is
reported as WARN by its download script; check_outputs.py decides PASS / FAIL.
"""
import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent

DOWNLOADS = [
    'MLA_ALFA_feedlot_survey',
    'ABS_cattle_herd_2024-25',
    'ABS_livestock_products_Sep2026',
    'DOF_turnoff_charts',
    'Feedlot_performance_papers',
    'Dressing_coefficients',
]
PROCESSING = [                      # in dependency order: Feedlot_gain_share reads all the others
    'MLA_ALFA_feedlot_survey',
    'ABS_cattle_herd_2024-25',
    'ABS_livestock_products_Sep2026',
    'DOF_turnoff_charts',
    'Feedlot_band_parameters',
    'Dressing_coefficients',
    'Feedlot_gain_share',
]


def run(script):
    """Run one script in its folder; stop the whole run if it fails."""
    started = time.time()
    print(f'\n=== {script.relative_to(HERE)}', flush=True)
    result = subprocess.run([sys.executable, '-I', script.name], cwd=script.parent)
    if result.returncode != 0:
        sys.exit(f'\nSTOPPED: {script.relative_to(HERE)} failed (exit code {result.returncode}). Fix it and rerun.')
    print(f'--- done in {time.time() - started:.0f} s', flush=True)


if __name__ == '__main__':
    options = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    options.add_argument('--skip-download', action='store_true', help='reuse the files already in RAW/')
    options.add_argument('--check-only', action='store_true', help='only check the outputs')
    arguments = options.parse_args()
    started = time.time()

    if not arguments.check_only:
        if not arguments.skip_download:
            for name in DOWNLOADS:
                run(HERE / 'RAW' / name / f'download_{name}.py')
        if shutil.which('pdftotext') is None:
            sys.exit('STOPPED: pdftotext not found. Install poppler (conda-forge), e.g. conda env create -f environment.yml')
        for name in PROCESSING:
            run(HERE / 'PROCESSED' / name / f'process_{name}.py')
    run(HERE / 'PROCESSED' / 'Feedlot_gain_share' / 'check_outputs.py')
    print(f'\nAll steps done in {(time.time() - started) / 60:.1f} min.')
