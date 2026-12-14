#!/usr/bin/env python3
"""Run the focused nonshipping AppKit observer exactly once on native macOS."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

EXPECTED = ('heartbeat-post-result', 'heartbeat-entered', 'heartbeat-wait-finished',
            'text-post-result', 'text-entered', 'before-insert', 'after-insert',
            'text-published', 'text-wait-finished')
FAILURE = 'AppKit Save replay failed at check 23: same-window text input reached its native receiver'


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def evaluate(exit_code: int, timed_out: bool, text: str) -> tuple[str, dict[str, int]]:
    counts = {name: text.count('APPKIT_OBSERVER point=' + name + ' ') for name in EXPECTED}
    if timed_out:
        return 'timeout-partial-evidence', counts
    if exit_code != 0:
        if FAILURE in text and counts['text-wait-finished']:
            return 'check-23-reproduced', counts
        return 'different-failure-or-incomplete-observation', counts
    if any(counts[name] < 4 for name in EXPECTED):
        return 'observer-incomplete', counts
    if text.count('class=completed-and-observed observed=1') < 4:
        return 'observer-incomplete', counts
    if 'checks, 0 failure(s) in test-owned AppKit peer replay' not in text:
        return 'observer-incomplete', counts
    return 'inconclusive-nonreproduction', counts


def status_for(exit_code: int, timed_out: bool, outcome: str) -> int:
    if timed_out:
        return 124
    if exit_code > 0:
        return exit_code
    if exit_code < 0:
        return min(255, 128 - exit_code)
    return 0 if outcome == 'inconclusive-nonreproduction' else 3


def self_test() -> None:
    good = ''.join(('APPKIT_OBSERVER point=' + name + ' \n') * 4 for name in EXPECTED)
    good += ('class=completed-and-observed observed=1\n' * 4
             + '635 checks, 0 failure(s) in test-owned AppKit peer replay\n')
    controls = (
        (0, False, good, 'inconclusive-nonreproduction'),
        (0, False, good.replace('point=before-insert ', 'point=missing '), 'observer-incomplete'),
        (1, False, FAILURE + '\nAPPKIT_OBSERVER point=text-wait-finished ', 'check-23-reproduced'),
        (1, False, 'unrelated failure', 'different-failure-or-incomplete-observation'),
        (-9, True, good, 'timeout-partial-evidence'),
        (77, False, '', 'different-failure-or-incomplete-observation'),
    )
    for code, timeout, log, expected in controls:
        got, _ = evaluate(code, timeout, log)
        if got != expected:
            raise SystemExit(f'observer outcome control failed: {got} != {expected}')
    for code, timeout, outcome, expected in ((0, False, 'inconclusive-nonreproduction', 0),
                                              (0, False, 'observer-incomplete', 3),
                                              (77, False, 'failure', 77),
                                              (137, False, 'failure', 137),
                                              (-9, False, 'failure', 137),
                                              (-9, True, 'timeout', 124)):
        if status_for(code, timeout, outcome) != expected:
            raise SystemExit('observer exit-status propagation control failed')
    print(f'AppKit outcome controls: {len(controls)} positive and negative cases passed')


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    parser.add_argument('--executable', type=Path)
    parser.add_argument('--report-dir', type=Path)
    args = parser.parse_args()
    if args.self_test:
        self_test()
    if args.executable is None and args.report_dir is None and args.self_test:
        return 0
    if not args.executable or not args.report_dir:
        parser.error('supply --executable and --report-dir')
    if sys.platform != 'darwin':
        parser.error('actual AppKit replay requires macOS')

    executable = args.executable.resolve(strict=True)
    report_dir = args.report_dir.resolve()
    report_dir.mkdir(parents=True, exist_ok=True)
    log_path = report_dir / 'appkit-observer-output.log'
    report_path = report_dir / 'appkit-observer-result.json'
    marker_path = report_dir / 'appkit-observer-attempt.json'
    if log_path.exists() or report_path.exists() or marker_path.exists():
        raise SystemExit('refusing to overwrite an existing execution record')
    before = sha256(executable)
    command = [str(executable), '--editor-darwin-return-key-probe']
    start = datetime.now(timezone.utc).isoformat()
    with marker_path.open('x', encoding='utf-8') as marker:
        json.dump({'start_utc': start, 'command': command, 'executable_sha256': before}, marker)
        marker.write('\n')
    timed_out = False
    with tempfile.TemporaryDirectory(prefix='anamorph-darwin-key-replay-') as directory:
        with log_path.open('xb') as log:
            process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT,
                                       env=dict(os.environ, TMPDIR=directory))
            try:
                code = process.wait(timeout=120)
            except subprocess.TimeoutExpired:
                timed_out = True
                process.kill()
                code = process.wait()
    after = sha256(executable)
    text = log_path.read_text(encoding='utf-8', errors='replace')
    outcome, counts = evaluate(code, timed_out, text)
    if before != after:
        outcome = 'executable-changed'
    report = {'start_utc': start, 'end_utc': datetime.now(timezone.utc).isoformat(),
              'command': command, 'timeout_seconds': 120, 'timed_out': timed_out,
              'process_exit_code': code, 'executable_sha256_before': before,
              'executable_sha256_after': after, 'output_sha256': sha256(log_path),
              'outcome': outcome, 'stage_counts': counts,
              'limitations': ['The test-only heartbeat and stage logging alter timing.',
                              'A passing single execution does not establish the original cause.',
                              'Constructed-event replay is not physical-keyboard or named-host acceptance.']}
    report_path.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2), flush=True)
    return status_for(code, timed_out, outcome)


if __name__ == '__main__':
    sys.exit(main())
