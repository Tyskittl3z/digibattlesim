"""Resume the Rina to BT12 strict judge full suite across restarts."""
from pathlib import Path

import run_full_suite_batches as batches


RUN = Path(__file__).resolve().parent / 'full-suite-rina-bt12-2026-12-04'
RUN.mkdir(exist_ok=True)
base = RUN / 'base.log'
base.touch(exist_ok=True)
batches.ARTIFACTS = RUN
batches.BASE_LOG = base
batches.MANIFEST = RUN / 'manifest.json'


if __name__ == '__main__':
    batches.main()
