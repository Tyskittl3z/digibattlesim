"""Resume the EX13 suspension checkpoint full suite across restarts.

Run from the repository root with PYTHONPATH=SOURCE. The shared runner pins
tracked SOURCE bytes and writes a receipt after each passing batch.
"""
from pathlib import Path

import run_full_suite_batches as batches


RUN = Path(__file__).resolve().parent / 'full-suite-ex13-suspend-2026-12-03'
RUN.mkdir(exist_ok=True)
base = RUN / 'base.log'
base.touch(exist_ok=True)
batches.ARTIFACTS = RUN
batches.BASE_LOG = base
batches.MANIFEST = RUN / 'manifest.json'


if __name__ == '__main__':
    batches.main()
