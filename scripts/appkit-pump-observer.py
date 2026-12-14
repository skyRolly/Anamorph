#!/usr/bin/env python3
"""One nonshipping native replay and a crash-preserving event-pump trace."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

MAGIC = 0x31504D5550544B41
CAPACITY = 16384
HEADER = struct.Struct('<QIIIIQ')
EVENT = struct.Struct('<QQII')
POINTS = ('', 'setup-start', 'case-start', 'setup-complete', 'post-start',
          'post-result', 'wait-start', 'cf-start', 'cf-end', 'next-start',
          'next-end', 'send-start', 'send-end', 'callback-start',
          'insert-start', 'insert-end', 'publish-start', 'publish-end',
          'callback-end', 'observed', 'wait-end', 'test-end', 'cf-cpu-start',
          'cf-cpu-end', 'cf-activity')
PAIRS = {'post-start': 'post-result', 'wait-start': 'wait-end',
         'cf-start': 'cf-end', 'next-start': 'next-end',
         'send-start': 'send-end', 'callback-start': 'callback-end',
         'insert-start': 'insert-end', 'publish-start': 'publish-end'}
FAILURE = 'AppKit Save replay failed at check 23: same-window text input reached its native receiver'


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as source:
        for block in iter(lambda: source.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def decode(raw):
    if len(raw) != HEADER.size + CAPACITY * EVENT.size:
        raise ValueError('trace file has an incorrect size')
    magic, version, slots, count, dropped, _ = HEADER.unpack_from(raw)
    if (magic, version, slots) != (MAGIC, 1, CAPACITY) or count > slots:
        raise ValueError('invalid trace header')
    events = []
    previous = 0
    for index in range(count):
        ns, value, point, case = EVENT.unpack_from(raw, HEADER.size + index * EVENT.size)
        if point < 1 or point >= len(POINTS) or ns < previous or case > 4:
            raise ValueError('invalid or nonmonotonic committed event')
        events.append({'index': index, 'ns': ns, 'point': POINTS[point],
                       'value': value, 'case': case})
        previous = ns
    return events, dropped


def summarize(events, dropped):
    start = events[0]['ns'] if events else 0
    cases = []
    for number in range(1, 5):
        selected = [event for event in events if event['case'] == number]
        if not selected:
            continue
        stack, completed, errors = [], [], []
        for event in selected:
            point = event['point']
            if point in PAIRS:
                stack.append(event)
            elif point in PAIRS.values():
                if not stack or PAIRS[stack[-1]['point']] != point:
                    errors.append('unmatched ' + point)
                else:
                    begin = stack.pop()
                    completed.append({'operation': begin['point'][:-6],
                                      'start_ns': begin['ns'], 'end_ns': event['ns'],
                                      'duration_ms': (event['ns'] - begin['ns']) / 1e6,
                                      'result': event['value']})
        values = {event['point']: event['value'] for event in selected}
        seen = {event['point'] for event in selected}
        cpu_starts = [event for event in selected if event['point'] == 'cf-cpu-start']
        cpu_ends = [event for event in selected if event['point'] == 'cf-cpu-end']
        cf_starts = sum(event['point'] == 'cf-start' for event in selected)
        cf_ends = sum(event['point'] == 'cf-end' for event in selected)
        cpu_valid = (bool(cpu_starts) and len(cpu_starts) == len(cpu_ends) == cf_starts == cf_ends
                     and all(a['value'] != (1 << 64) - 1 and b['value'] != (1 << 64) - 1
                             and a['ns'] <= b['ns'] and a['value'] <= b['value']
                             for a, b in zip(cpu_starts, cpu_ends)))
        phases = sum(event['point'] == 'cf-activity' for event in selected)
        required = {'post-result', 'callback-start', 'insert-start', 'insert-end',
                    'publish-start', 'publish-end', 'callback-end', 'observed', 'wait-end'}
        complete = (not dropped and not errors and not stack and required <= seen
                    and values.get('post-result') == 1 and values.get('observed') == 1
                    and values.get('wait-end') == 1 and values.get('callback-start', 0) & 1)
        cases.append({'case': number, 'key_code': values.get('case-start'),
                      'setup_flags': values.get('setup-complete'),
                      'callback_flags': values.get('callback-start'),
                      'post_accepted': values.get('post-result'),
                      'callback_entered': 'callback-start' in seen,
                      'insert_entered': 'insert-start' in seen,
                      'insert_returned': 'insert-end' in seen,
                      'publication_recorded': 'publish-end' in seen,
                      'observation': values.get('observed'),
                      'thread_cpu_pairs_valid': cpu_valid, 'runloop_phase_records': phases,
                      'last_event': selected[-1]['point'],
                      'last_completed_operation': completed[-1] if completed else None,
                      'open_operations': [item['point'] for item in stack],
                      'matching_errors': errors, 'complete': bool(complete),
                      'operations': completed})
    return {'trace_events': len(events), 'dropped': dropped, 'cases': cases,
            'test_end': any(event['point'] == 'test-end' for event in events),
            'relative_start_ns': start}


def outcome(code, timeout, output, summary):
    if timeout:
        return 'timeout-partial-evidence'
    if code != 0:
        if FAILURE in output and any(case['observation'] == 0 for case in summary['cases']):
            return 'check-23-reproduced'
        return 'different-failure-or-incomplete-observation'
    if (summary['dropped'] or len(summary['cases']) != 4
            or not all(case['complete'] for case in summary['cases'])
            or not all(case['thread_cpu_pairs_valid'] and case['runloop_phase_records']
                       for case in summary['cases'])
            or not summary['test_end']
            or '635 checks, 0 failure(s) in test-owned AppKit peer replay' not in output):
        return 'observer-incomplete'
    return 'inconclusive-nonreproduction'


def status(code, timed_out, result):
    if timed_out:
        return 124
    if code < 0:
        return min(255, 128 - code)
    if code:
        return code
    return 0 if result == 'inconclusive-nonreproduction' else 3


def self_test():
    def check(condition, label):
        if not condition:
            raise AssertionError(label)

    def e(name, number=1, value=0, tick=[0]):
        tick[0] += 1
        return {'index': tick[0], 'ns': tick[0], 'point': name, 'value': value, 'case': number}
    good = []
    for case in range(1, 5):
        for point, value in [('case-start', 0x24), ('post-start', 0), ('post-result', 1),
                             ('wait-start', 0), ('cf-cpu-start', 100), ('cf-start', 0),
                             ('cf-activity', 4), ('callback-start', 7),
                             ('insert-start', 0), ('insert-end', 0), ('publish-start', 0),
                             ('publish-end', 0), ('callback-end', 0), ('cf-end', 4), ('cf-cpu-end', 200),
                             ('observed', 1), ('wait-end', 1)]:
            good.append(e(point, case, value))
    good.append(e('test-end', 4, 635))
    passing = '635 checks, 0 failure(s) in test-owned AppKit peer replay'
    check(outcome(0, False, passing, summarize(good, 0)) == 'inconclusive-nonreproduction', 'complete')
    missing_callback = [event for event in good if event['point'] != 'callback-start']
    check(outcome(0, False, passing, summarize(missing_callback, 0)) == 'observer-incomplete', 'missing callback')
    missing_insert = [event for event in good if event['point'] != 'insert-end']
    check(outcome(0, False, passing, summarize(missing_insert, 0)) == 'observer-incomplete', 'missing insert return')
    missing_cpu = [event for event in good if event['point'] != 'cf-cpu-end']
    check(outcome(0, False, passing, summarize(missing_cpu, 0)) == 'observer-incomplete', 'missing CPU evidence')
    missing_phase = [event for event in good if event['point'] != 'cf-activity']
    check(outcome(0, False, passing, summarize(missing_phase, 0)) == 'observer-incomplete', 'missing phase evidence')
    unobserved = [dict(event, value=0) if event['point'] == 'observed' and event['case'] == 1
                  else event for event in good]
    check(outcome(1, False, FAILURE, summarize(unobserved, 0)) == 'check-23-reproduced', 'observed failure')
    check(outcome(0, False, passing, summarize(good, 1)) == 'observer-incomplete', 'overflow')
    check(outcome(-9, True, '', summarize(good[:5], 0)) == 'timeout-partial-evidence', 'timeout')
    check(summarize(good[:6], 0)['cases'][0]['open_operations'] == ['wait-start', 'cf-start'], 'partial operation')
    check(status(1, False, 'check-23-reproduced') == 1, 'failure exit')
    check(status(-9, True, 'timeout-partial-evidence') == 124, 'timeout exit')
    check(status(0, False, 'observer-incomplete') == 3, 'missing evidence exit')
    try:
        decode(b'truncated')
    except ValueError:
        pass
    else:
        raise AssertionError('truncated trace accepted')
    print('AppKit pump observer: 12 status, missing-stage, CPU, phase, overflow and partial-trace controls passed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    parser.add_argument('--verify-partial', type=Path)
    parser.add_argument('--executable', type=Path)
    parser.add_argument('--report-dir', type=Path)
    args = parser.parse_args()
    if args.self_test:
        self_test()
        if args.executable is None and args.report_dir is None:
            return 0
    if args.verify_partial:
        events, dropped = decode(args.verify_partial.read_bytes())
        partial = summarize(events, dropped)
        if (len(events) != 6 or dropped or len(partial['cases']) != 1
                or partial['cases'][0]['open_operations'] != ['wait-start', 'cf-start']):
            raise SystemExit('mapped partial trace did not retain the in-progress CF operation')
        print('Mapped trace parser: active wait and CF operation recovered')
        return 0
    if args.executable is None or args.report_dir is None or sys.platform != 'darwin':
        parser.error('the actual replay requires macOS, --executable and --report-dir')
    executable = args.executable.resolve(strict=True)
    directory = args.report_dir.resolve()
    directory.mkdir(parents=True, exist_ok=True)
    trace_path = directory / 'appkit-pump-trace.bin'
    log_path = directory / 'appkit-pump-output.log'
    result_path = directory / 'appkit-pump-result.json'
    marker_path = directory / 'appkit-pump-attempt.json'
    for path in (trace_path, log_path, result_path, marker_path):
        if path.exists():
            raise SystemExit('refusing to overwrite ' + str(path))
    before = digest(executable)
    command = [str(executable), '--editor-darwin-return-key-probe']
    started = datetime.now(timezone.utc).isoformat()
    marker_path.write_text(json.dumps({'start_utc': started, 'command': command,
                                      'executable_sha256': before}) + '\n', encoding='utf-8')
    timed_out = False
    with tempfile.TemporaryDirectory(prefix='anamorph-appkit-pump-') as temp:
        env = dict(os.environ, TMPDIR=temp, ANAMORPH_APPKIT_PUMP_TRACE=str(trace_path))
        with log_path.open('xb') as log:
            process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, env=env)
            try:
                code = process.wait(timeout=120)
            except subprocess.TimeoutExpired:
                timed_out = True
                process.kill()
                code = process.wait()
    output = log_path.read_text(encoding='utf-8', errors='replace')
    trace_error = None
    try:
        events, dropped = decode(trace_path.read_bytes())
        summary = summarize(events, dropped)
    except (OSError, ValueError) as error:
        events, summary = [], {'cases': [], 'dropped': 0, 'test_end': False}
        trace_error = str(error)
    result = outcome(code, timed_out, output, summary)
    after = digest(executable)
    if before != after:
        result = 'executable-changed'
    if trace_error and not timed_out:
        result = 'observer-incomplete'
    rendered = directory / 'appkit-pump-trace.txt'
    with rendered.open('x', encoding='utf-8') as stream:
        origin = events[0]['ns'] if events else 0
        for event in events:
            print(f"{event['index']:05d} +{(event['ns'] - origin) / 1e6:12.3f} ms "
                  f"case={event['case']} {event['point']} value={event['value']}", file=stream)
    report = {'start_utc': started, 'end_utc': datetime.now(timezone.utc).isoformat(),
              'command': command, 'timeout_seconds': 120, 'timed_out': timed_out,
              'process_exit_code': code, 'executable_sha256_before': before,
              'executable_sha256_after': after, 'output_sha256': digest(log_path),
              'raw_trace_sha256': digest(trace_path) if trace_path.exists() else None,
              'trace_error': trace_error, 'outcome': result, 'trace': summary,
              'limitations': ['Instrumentation changes timing; no heartbeat precedes the test.',
                              'A newly built observer is not either original failing binary.',
                              'Constructed replay is not physical keyboard or named-host acceptance.']}
    result_path.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2), flush=True)
    return status(code, timed_out, result)


if __name__ == '__main__':
    sys.exit(main())
