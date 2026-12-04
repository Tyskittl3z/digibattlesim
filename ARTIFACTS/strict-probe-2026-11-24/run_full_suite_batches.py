"""Resume the interrupted unittest discovery run without losing finished tests.

Run from the repository root with PYTHONPATH=SOURCE. This script pins tracked
SOURCE bytes, validates the already finished verbose prefix, and writes an
atomic receipt after each successful batch. A failed or interrupted batch is
rerun from its first test on the next invocation.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import unittest


ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS = Path(__file__).resolve().parent
BASE_LOG = ARTIFACTS / 'full-suite-2026-12-01.log'
MANIFEST = ARTIFACTS / 'full-suite-batches-2026-12-01.json'
BATCH_SIZE = 20


def sha(data):
    return hashlib.sha256(data).hexdigest()


def source_hash():
    paths = subprocess.check_output(['git', 'ls-files', '-z', 'SOURCE'], cwd=ROOT)
    digest = hashlib.sha256()
    for raw in paths.split(b'\0'):
        if raw:
            digest.update(raw + b'\0')
            digest.update(sha((ROOT / raw.decode()).read_bytes()).encode() + b'\0')
    return digest.hexdigest()


def test_ids():
    sys.path.insert(0, str(ROOT / 'SOURCE'))
    suite = unittest.TestLoader().discover(str(ROOT / 'SOURCE'), pattern='test_*.py')

    def flatten(node):
        for item in node:
            if isinstance(item, unittest.TestSuite):
                yield from flatten(item)
            else:
                yield item.id()

    return list(flatten(suite))


def save_manifest(value):
    temporary = MANIFEST.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')
    temporary.replace(MANIFEST)


def main():
    ids = test_ids()
    prefix = [match.group(1) for line in BASE_LOG.read_text().splitlines()
              if (match := re.fullmatch(r'\S+ \(([^)]+)\) \.\.\. ok', line))]
    if ids[:len(prefix)] != prefix:
        raise SystemExit('Interrupted verbose prefix differs from current discovery order')
    basis = {'schema': 'resumable-full-unittest-v1',
             'source_tree_sha256': source_hash(),
             'total_tests': len(ids),
             'base_passed_count': len(prefix),
             'base_log_sha256': sha(BASE_LOG.read_bytes())}
    if MANIFEST.exists():
        manifest = json.loads(MANIFEST.read_text())
        if {key: manifest[key] for key in basis} != basis:
            raise SystemExit('Source, discovery, or interrupted prefix changed')
    else:
        manifest = {**basis, 'batches': [], 'status': 'RUNNING'}
        save_manifest(manifest)
    cursor = len(prefix)
    for batch in manifest['batches']:
        selected = ids[cursor:cursor + len(batch['test_ids'])]
        log = ARTIFACTS / batch['log']
        if (batch['test_ids'] != selected or not log.is_file()
                or sha(log.read_bytes()) != batch['log_sha256']):
            raise SystemExit('Completed batch receipt differs from saved log or test list')
        cursor += len(selected)
    while cursor < len(ids):
        if source_hash() != basis['source_tree_sha256']:
            raise SystemExit('SOURCE changed during full suite')
        selected = ids[cursor:cursor + BATCH_SIZE]
        filename = f'full-suite-batch-{cursor:04d}-{cursor + len(selected) - 1:04d}.log'
        path = ARTIFACTS / filename
        print(f'RUN {cursor + 1}-{cursor + len(selected)}/{len(ids)}', flush=True)
        started = time.monotonic()
        environment = dict(os.environ)
        environment['PYTHONPATH'] = str(ROOT / 'SOURCE')
        with path.open('w') as output:
            process = subprocess.run([sys.executable, '-m', 'unittest', '-v', *selected],
                                     cwd=ROOT, env=environment, stdout=output,
                                     stderr=subprocess.STDOUT)
        elapsed = round(time.monotonic() - started, 3)
        log = path.read_bytes()
        if (process.returncode or not re.search(rb'Ran ' + str(len(selected)).encode()
                                              + rb' tests? in ', log)
                or not re.search(rb'^OK(?: \([^\n]+\))?\s*$', log, re.M)):
            print(f'FAILED batch {cursor + 1}-{cursor + len(selected)}; see {path}', flush=True)
            raise SystemExit(process.returncode or 1)
        manifest['batches'].append({'test_ids': selected, 'log': filename,
                                    'log_sha256': sha(log), 'seconds': elapsed})
        cursor += len(selected)
        if cursor == len(ids):
            manifest['status'] = 'PASSED'
        save_manifest(manifest)
        print(f'PASSED {cursor}/{len(ids)} ({elapsed}s)', flush=True)
    print(f"{manifest['status']}: {cursor} tests on source {basis['source_tree_sha256']}", flush=True)


if __name__ == '__main__':
    main()
