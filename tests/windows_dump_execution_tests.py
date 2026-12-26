#!/usr/bin/env python3
"""Exercise the Windows A/B step through its real PowerShell boundary."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import textwrap


HEADER = ('      - name: Blocking A/B twin dump -- baseline vs the shipped '
          '/arch:AVX2 configuration (ADR-0032)\n'
          '        shell: pwsh\n'
          '        run: |\n')
STUB = r'''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(int argc, char **argv) {
    char kind = strstr(argv[0], "build-a") ? 'a' : (strstr(argv[0], "build-b") ? 'b' : 'c');
    int transitions = 0, self = 0;
    for (int i = 1; i < argc; ++i) {
        if (strcmp(argv[i], "--transitions") == 0) transitions = 1;
        else if (strcmp(argv[i], "--self-check") == 0) self = 1;
        else return 64;
    }
    const char *suite = transitions ? "transitions" : "steady";
    FILE *log = fopen("events", "a");
    if (!log) return 65;
    fprintf(log, "dump %c %s %s\n", kind, suite, self ? "self-check" : "run");
    if (fclose(log) != 0) return 66;
    const char *mode = getenv("ANAMORPH_DUMP_CASE");
    if (!self && kind == 'b' && mode && strcmp(mode, "producer exit") == 0) return 17;
    FILE *output = stdout;
    int status = 0;
    if (self && kind == 'b' && !transitions && mode) {
        if (strcmp(mode, "self-check b steady stderr only") == 0) output = stderr;
        if (strcmp(mode, "self-check b steady exit 3") == 0) status = 3;
        if (status || strcmp(mode, "self-check b steady stderr") == 0)
            fputs("dsp-dump self-check FAILED: fixture diagnostic\n", stderr);
    }
    char path[64];
    snprintf(path, sizeof(path), "%c-%s%s.txt", kind, suite, self ? "-check" : "");
    FILE *input = fopen(path, "r");
    if (!input) return 67;
    char row[256];
    while (fgets(row, sizeof(row), input)) {
        if (fputs(row, output) == EOF) return 68;
    }
    return fclose(input) == 0 && fflush(output) == 0 ? status : 69;
}
'''
WRAPPER = r'''
$ErrorActionPreference = 'stop'
if ($env:ANAMORPH_DUMP_CASE -eq 'self-check b steady launch error') {
  # Withdraw the test-owned executable after the real identity check.
  function Get-FileHash([string]$LiteralPath) {
    $hash = Microsoft.PowerShell.Utility\Get-FileHash -LiteralPath $LiteralPath
    if ($LiteralPath -like 'build-b*') {
      Rename-Item -LiteralPath $LiteralPath -NewName 'unavailable.exe'
      Add-Content -LiteralPath events -Value 'withdrew B'
    }
    return $hash
  }
}
function cmake {
  $operation, $dir = $args[0], $args[1]
  if ($operation -eq '-B') {
    if ($dir -eq 'build-c' -and $env:ANAMORPH_DUMP_CASE -eq 'c summary unavailable') {
      Move-Item -LiteralPath $env:GITHUB_STEP_SUMMARY -Destination "${env:GITHUB_STEP_SUMMARY}-required"
      New-Item -ItemType Directory -Path $env:GITHUB_STEP_SUMMARY | Out-Null
    }
    New-Item -ItemType Directory -Path $dir | Out-Null
    'CMAKE_CXX_COMPILER:FILEPATH=C:/fixture/MSVC/14.52.37032/bin/cl.exe' | Set-Content "$dir/CMakeCache.txt"
    $marker = if ($dir -eq 'build-a') { '<fixture/>' } else { '<fixture>/arch:AVX2</fixture>' }
    Set-Content -LiteralPath "$dir/fixture.vcxproj" -Value $marker
  } elseif ($operation -eq '--build') {
    $release = "$dir/AnamorphDspDump_artefacts/Release"
    if ($dir -eq 'build-c') {
      New-Item -ItemType Directory -Path $release | Out-Null
    } else {
      # Exercise the actual flag checker with inert build records and the
      # compiled fixture executable. The real builds run later in this job.
      & $env:ANAMORPH_DUMP_PYTHON fixture-build.py $dir
      if ($LASTEXITCODE -ne 0) { throw 'Could not prepare the test-owned target records' }
      'CMAKE_CXX_COMPILER:FILEPATH=C:/fixture/MSVC/14.52.37032/bin/cl.exe' | Add-Content "$dir/CMakeCache.txt"
    }
    Copy-Item -LiteralPath $env:ANAMORPH_DUMP_STUB -Destination "$release/AnamorphDspDump.exe"
  } else { throw "Unexpected build fixture arguments: $args" }
  $global:LASTEXITCODE = 0
}
function python {
  if ($args -contains 'scripts/check-msvc-dump-flags.py') {
    Add-Content -LiteralPath events -Value 'flag check'
    & $env:ANAMORPH_DUMP_PYTHON @args
    if ($LASTEXITCODE -eq 0 -and $env:ANAMORPH_DUMP_CASE -eq 'changed executable') {
      Add-Content -LiteralPath 'build-b/AnamorphDspDump_artefacts/Release/AnamorphDspDump.exe' -Value 'changed'
    }
    return
  }
  if ($args -contains 'scripts/verify-dsp-dump-report.py') {
    $mode = $args[[array]::IndexOf($args, 'scripts/verify-dsp-dump-report.py') + 1]
    $suite = $args[[array]::IndexOf($args, '--suite') + 1]
    & $env:ANAMORPH_DUMP_PYTHON @args
    $verified = $LASTEXITCODE
    Add-Content -LiteralPath events -Value "verifier $mode $suite exit $verified"
    $global:LASTEXITCODE = $verified
    return
  }
  $mode = $args[1]
  $suite = 'steady'
  if ($args -contains '--suite') { $suite = $args[[array]::IndexOf($args, '--suite') + 1] }
  Add-Content -LiteralPath events -Value "checker $mode $suite attempt"
  $case = $env:ANAMORPH_DUMP_CASE
  if ($case -eq "unstarted $mode $suite") {
    & (Join-Path $PWD 'fixture-missing-python.exe') @args
    return
  }
  if ($mode -eq 'ab' -and $suite -eq 'steady') {
    if ($case -eq 'empty success') { & $env:ANAMORPH_DUMP_PYTHON -c 'pass'; return }
    if ($case -eq 'unexpected exit') { & $env:ANAMORPH_DUMP_PYTHON -c 'raise SystemExit(17)'; return }
  }
  & $env:ANAMORPH_DUMP_PYTHON @args
  if ($LASTEXITCODE -eq 0 -and $mode -eq 'ab' -and $suite -eq 'steady') {
    $path = $args[[array]::IndexOf($args, '--report') + 1]
    if ($case -in @('wrong suite', 'wrong digest', 'wrong exit')) {
      $value = Get-Content -LiteralPath $path -Raw | ConvertFrom-Json -AsHashtable
      if ($case -eq 'wrong suite') { $value.schema_version = 2; $value.suite = 'transitions' }
      if ($case -eq 'wrong digest') { $value.inputs.A.sha256 = '0' * 64 }
      if ($case -eq 'wrong exit') { $value.exit_code = 1 }
      $value | ConvertTo-Json -Depth 20 | Set-Content -LiteralPath $path
    }
  }
  if ($case -like "receipt $mode $suite *") {
    $path = $args[[array]::IndexOf($args, '--report') + 1]
    $before = $LASTEXITCODE
    $after = & $env:ANAMORPH_DUMP_PYTHON change-receipt.py $path $before
    if ($LASTEXITCODE -ne 0) { throw 'Could not exercise the selected receipt fault' }
    Add-Content -LiteralPath events -Value "receipt $mode $suite exit $before to $after"
    $global:LASTEXITCODE = [int]$after
  }
  Add-Content -LiteralPath events -Value "checker $mode $suite completed"
}
& $env:ANAMORPH_DUMP_PYTHON -c 'pass'
if ($LASTEXITCODE -ne 0) { throw 'Prior completed native success was not established' }
. ./step.ps1
if (Test-Path -LiteralPath variable:\LASTEXITCODE) { exit $LASTEXITCODE }
'''


# Each mutation interposes only after the real producer exits. No raw
# input is changed at this boundary. The recorded exit makes the compound
# false-success cases distinct from simple receipt corruption.
RECEIPT_MUTATIONS = tuple(
    f"receipt ab {suite} {fault}"
    for suite in ("steady", "transitions")
    for fault in ("status", "record hash", "scenario key", "errors", "concealed mismatch")
) + (
    "receipt ab steady duplicate difference",
    "receipt ab steady missing difference",
    "receipt ab steady wrong label",
    "receipt ab steady swapped values",
    "receipt ab steady both records",
    "receipt ab steady source line",
    "receipt ab steady value type",
    "receipt ab steady duplicate object member",
    "receipt ab steady latency evidence",
    "receipt ab transitions missing mixed trace",
    "receipt ab transitions wrong digest",
    "receipt c steady status",
)

SELF_CHECK_CASES = tuple(
    f'self-check b {suite} {fault}'
    for suite in ('steady', 'transitions')
    for fault in ('empty', 'failed', 'duplicate', 'wrong suite', 'both', 'wrong count',
                  'truncated', 'unterminated')
) + (
    'self-check a steady empty', 'self-check a transitions empty',
    'self-check b steady stale', 'self-check b steady launch error', 'self-check b steady exit 3',
    'self-check b steady stderr', 'self-check b steady stderr only',
    'self-check c steady failed', 'self-check c transitions empty',
)

CASES = ('valid', 'unstarted ab steady', 'unstarted ab transitions', 'empty success',
             'unexpected exit', 'stale report', 'stale dump', 'wrong suite', 'wrong digest', 'wrong exit',
             'incorrect flags', 'changed executable', 'producer exit', 'truncated dump', 'steady latency', 'steady hash',
             'transition latency', 'transition trace', 'transition hash', 'mixed transitions',
             'unstarted c steady', 'c summary unavailable', 'reordered input',
             'receipt ab steady reverse rows', *RECEIPT_MUTATIONS, *SELF_CHECK_CASES, 'restored')

CHANGE_RECEIPT = r'''
import json
import os
from pathlib import Path
import sys

path, code = Path(sys.argv[1]), int(sys.argv[2])
fault = os.environ["ANAMORPH_DUMP_CASE"].split(" ", 3)[3]
raw = path.read_bytes()
value = json.loads(raw)
if value["exit_code"] != code:
    raise RuntimeError("fixture did not observe the completed producer exit")
a, b = ("A", "B") if value["mode"] == "ab" else ("B", "C")
records_a, records_b = (value["inputs"][label]["records"] for label in (a, b))
row = next(iter(records_b))
diff = value["hashes"]["differences"]

if fault == "status":
    value["hashes"]["status"] = "NOT_COMPARED"
elif fault == "record hash":
    records_b[row]["hash"] = "ff00112233445566"
elif fault == "scenario key":
    records_b["unknown-scenario"] = records_b.pop(row)
elif fault == "errors":
    value["errors"].append("invented error")
elif fault == "wrong digest":
    value["inputs"][b]["sha256"] = "0" * 64
elif fault == "concealed mismatch" and code == 1 and diff:
    diff.clear()
    value["hashes"]["status"] = value["classification"] = "IDENTICAL"
    value["exit_code"] = code = 0
elif fault == "duplicate difference" and len(diff) == 2:
    diff[1] = diff[0]
elif fault == "missing difference" and len(diff) == 2:
    diff.pop()
elif fault == "wrong label" and diff:
    diff[0]["C"] = diff[0].pop(b)
elif fault == "swapped values" and diff:
    diff[0][a], diff[0][b] = diff[0][b], diff[0][a]
elif fault == "both records":
    records_a[row]["hash"] = records_b[row]["hash"] = "ff00112233445566"
elif fault == "source line":
    records_b[row]["line"] += 1
elif fault == "value type":
    records_b[row]["latency"] = float(records_b[row]["latency"])
elif fault == "latency evidence" and value["latency"]["differences"]:
    value["latency"]["differences"][0][b] += 1
elif fault == "missing mixed trace" and diff and value["latency_trace"]["differences"]:
    value["latency_trace"]["differences"].clear()
elif fault == "reverse rows" and len(value["latency"]["differences"]) == 2:
    value["latency"]["differences"].reverse()
elif fault != "duplicate object member":
    raise RuntimeError(f"unreached receipt fixture: {fault}")

encoded = json.dumps(value, indent=2) + chr(10)
if fault == "duplicate object member":
    encoded = '{"mode": "ab",' + encoded[1:]
if encoded.strip() == raw.decode("utf-8").strip():
    raise RuntimeError("receipt fixture did not change the producer evidence")
path.with_suffix(".before").write_bytes(raw)
path.write_text(encoded, encoding="utf-8")
print(code)
'''


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def extract(workflow):
    job = workflow.split('\n  windows-avx2-ab:\n', 1)[1].split('\n  linux-lto-tests:\n', 1)[0]
    require(job.count(HEADER) == 1, 'Comparison workflow step must be unique')
    block = []
    for line in job.split(HEADER, 1)[1].splitlines():
        if line and not line.startswith(' ' * 10):
            break
        block.append(line)
    require(len(block) > 50, 'Comparison step extraction is incomplete')
    return textwrap.dedent('\n'.join(block))


def run(command, cwd, env=None):
    return subprocess.run(command, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                          capture_output=True, encoding='utf-8', errors='replace', timeout=120)


def build_stub(directory):
    (directory / 'stub.c').write_text(STUB, encoding='ascii')
    (directory / 'CMakeLists.txt').write_text('cmake_minimum_required(VERSION 3.20)\n'
                                             'project(DumpControl C)\n'
                                             'add_executable(DumpControl stub.c)\n', encoding='ascii')
    for command in (['cmake', '-S', '.', '-B', 'stub'], ['cmake', '--build', 'stub', '--config', 'Release']):
        completed = run(command, directory)
        require(completed.returncode == 0, f'Compiled native fixture failed: {completed}')
    executables = list((directory / 'stub').rglob('DumpControl.exe'))
    require(len(executables) == 1, 'Expected one compiled fixture executable')
    return executables[0]


def edit_first_row(source, prefix, column, value):
    lines = source.splitlines()
    index = next(i for i, line in enumerate(lines) if line.startswith(prefix))
    fields = lines[index].split()
    fields[column] = value
    lines[index] = ' '.join(fields)
    return '\n'.join(lines) + '\n'


def prepare_case(root, repository, case):
    scripts = root / 'scripts'
    scripts.mkdir()
    shutil.copyfile(repository / 'scripts/check-dsp-dump.py', scripts / 'check-dsp-dump.py')
    shutil.copyfile(repository / 'scripts/check-msvc-dump-flags.py', scripts / 'check-msvc-dump-flags.py')
    verifier = repository / 'scripts/verify-dsp-dump-report.py'
    if verifier.is_file():
        shutil.copyfile(verifier, scripts / verifier.name)
    (root / 'change-receipt.py').write_text(CHANGE_RECEIPT, encoding='utf-8')
    (root / 'fixture-build.py').write_text("""
import os
from pathlib import Path
from runpy import run_path
import sys

build = Path(sys.argv[1]).resolve()
profile = build.name[-1].upper()
data = run_path('scripts/check-msvc-dump-flags.py')['fixture'](build, build.parent, build, profile)
if os.getenv('ANAMORPH_DUMP_CASE') == 'incorrect flags' and profile == 'B':
    data['cl'].write_text(''.join(data['rows']).replace('/arch:AVX2', '/arch:SSE2', 1), encoding='utf-16')
""", encoding='utf-8')
    fixtures = repository / 'scripts/fixtures/dsp-dump'
    steady = (fixtures / 'valid.txt').read_text(encoding='utf-8')
    transitions = (fixtures / 'transitions.txt').read_text(encoding='utf-8')
    other = steady
    other_transitions = transitions
    stimulus = case
    if case.startswith('receipt '):
        _, _, suite, fault = case.split(' ', 3)
        if fault in {'concealed mismatch', 'wrong label', 'swapped values'}:
            stimulus = f'{suite} hash'
        elif fault in {'duplicate difference', 'missing difference'}:
            stimulus = 'two steady hashes'
        elif fault == 'latency evidence':
            stimulus = 'steady latency'
        elif fault == 'missing mixed trace':
            stimulus = 'mixed transitions'
        elif fault == 'reverse rows':
            stimulus = 'two steady latencies'
    if stimulus == 'truncated dump':
        other = '\n'.join(steady.splitlines()[:-1]) + '\n'
    elif stimulus in {'steady latency', 'two steady latencies'}:
        other = edit_first_row(steady, 'haas-', 2, '987')
        if stimulus == 'two steady latencies':
            other = edit_first_row(other, 'velvet-', 2, '988')
    elif stimulus in {'steady hash', 'two steady hashes'}:
        other = edit_first_row(steady, 'haas-', 1, 'abcdef0123456789')
        if stimulus == 'two steady hashes':
            other = edit_first_row(other, 'velvet-', 1, 'abcdef1123456789')
    elif stimulus == 'transition latency':
        other_transitions = edit_first_row(transitions, 'transition-', 2, '987')
    elif stimulus == 'transition trace':
        other_transitions = edit_first_row(transitions, 'transition-', 3, 'abcdef0123456789')
    elif stimulus in {'transitions hash', 'transition hash'}:
        other_transitions = edit_first_row(transitions, 'transition-', 1, 'abcdef0123456789')
    elif stimulus == 'mixed transitions':
        other_transitions = edit_first_row(transitions, 'transition-', 1, 'abcdef0123456789')
        other_transitions = edit_first_row(other_transitions, 'transition-', 2, '987')
        other_transitions = edit_first_row(other_transitions, 'transition-', 3, 'abcdef0123456789')

    def reformatted(source, prefix, hash_fields):
        headers = []
        rows = []
        for line in source.splitlines():
            if line.startswith(prefix):
                fields = line.split()
                for index in hash_fields:
                    fields[index] = fields[index].upper()
                rows.append(' '.join(fields))
            else:
                headers.append(line)
        return ('\r\n'.join(headers + rows[::-1]) + '\r\n').encode('utf-8-sig')

    for build, records, traces in (('a', steady, transitions), ('b', other, other_transitions),
                                    ('c', steady, transitions)):
        # The later rows remain valid even when the separate self-check is defective.
        for suite, source, wrong in (('steady', steady, transitions), ('transitions', transitions, steady)):
            marker = source.splitlines()[0] + '\n'
            failed = marker.replace('passed:', 'FAILED:')
            fault = case.partition(f'self-check {build} {suite} ')[2]
            output = {
                'empty': '', 'failed': failed, 'duplicate': marker * 2,
                'wrong suite': wrong.splitlines()[0] + '\n', 'both': failed + marker,
                'wrong count': marker.replace('32 scenarios', '31 scenarios').replace('5 scenarios', '4 scenarios'),
                'truncated': marker[:-2] + '\n', 'unterminated': marker[:-1],
            }.get(fault, marker)
            (root / f'{build}-{suite}-check.txt').write_text(output, encoding='ascii')
        paths = root / f'{build}-steady.txt', root / f'{build}-transitions.txt'
        if case == 'reordered input' and build == 'b':
            paths[0].write_bytes(reformatted(records, ('haas-', 'velvet-', 'chorus-', 'dimensional-'), (1,)))
            paths[1].write_bytes(reformatted(traces, 'transition-', (1, 3)))
        else:
            paths[0].write_text(records, encoding='ascii')
            paths[1].write_text(traces, encoding='ascii')
    if case == 'stale report':
        stale = run([sys.executable, 'scripts/check-dsp-dump.py', 'ab', '--left', 'a-steady.txt',
                     '--right', 'b-steady.txt', '--report', 'dsp-dump-ab.json'], root)
        require(stale.returncode == 0, 'The stale report premise must be a valid earlier result')
    if case == 'stale dump':
        (root / 'd-a.txt').write_text(steady, encoding='ascii')
    if case == 'self-check b steady stale':
        shutil.copyfile(root / 'b-steady-check.txt', root / 'd-b.txt.self-check')


def observe(root, executable, case, step, repository):
    root.mkdir()
    prepare_case(root, repository, case)
    (root / 'step.ps1').write_text(step, encoding='utf-8')
    (root / 'wrapper.ps1').write_text(WRAPPER, encoding='utf-8')
    env = dict(os.environ, GITHUB_STEP_SUMMARY=str(root / 'summary'),
               GITHUB_SHA='test-owned-source', GITHUB_RUN_ID='test-owned-run', GITHUB_JOB='test-owned-job',
               ANAMORPH_DUMP_STUB=str(executable), ANAMORPH_DUMP_PYTHON=sys.executable,
               ANAMORPH_DUMP_CASE=case)
    process = run(['pwsh', '-NoProfile', '-NonInteractive', '-Command', '. ./wrapper.ps1'], root, env)
    if case == 'self-check b steady stale':
        require((root / 'd-b.txt.self-check').read_bytes() == (root / 'b-steady-check.txt').read_bytes(),
                'A previous self-check was overwritten')
    events = (root / 'events').read_text(encoding='utf-8').splitlines() if (root / 'events').is_file() else []
    summary_path = root / ('summary-required' if case == 'c summary unavailable' else 'summary')
    summary = summary_path.read_text(encoding='utf-8-sig') if summary_path.is_file() else ''
    reports = {}
    for name in ('ab', 'transitions-ab', 'c', 'transitions-c'):
        report = root / f'dsp-dump-{name}.json'
        reports[name] = json.loads(report.read_text(encoding='utf-8-sig')) if report.is_file() else None
    return process, events, summary, reports


def check_old(case, process, events, summary, reports):
    suite = case.removeprefix('unstarted ab ')
    missing = 'ab' if suite == 'steady' else 'transitions-ab'
    require(process.returncode == 0 and reports[missing] is None and
            f'checker ab {suite} attempt' in events and f'checker ab {suite} completed' not in events and
            'fixture-missing-python.exe' in process.stderr and 'INFRASTRUCTURE failure' not in summary,
            f'Original fixture did not reproduce the accepted unstarted call: {process}, {events}')


def check_fixed(case, process, events, summary, reports):
    good = case.startswith('self-check c ') or case in {
        'valid', 'restored', 'steady latency', 'unstarted c steady', 'c summary unavailable',
        'reordered input', 'receipt ab steady reverse rows', 'receipt c steady status',
    }
    require((process.returncode == 0) == good, f'{case}: unexpected exit: {process}, {events}')
    if case in {'valid', 'restored'}:
        expected = [f'dump {build} {suite} {action}'
                    for builds in ('ab', 'c') for suite in ('steady', 'transitions') for build in builds
                    for action in ('self-check', 'run')]
        require([event for event in events if event.startswith('dump ')] == expected,
                f'{case}: missing or out-of-order self-check or run: {events}')
    if case.startswith('self-check '):
        _, build, suite, fault = case.split(' ', 3)
        mode = 'c' if build == 'c' else 'ab'
        slot = mode if suite == 'steady' else 'transitions-' + mode
        reason = {'stale': 'stale self-check', 'launch error': 'launch error',
                  'exit 3': 'self-check exit 3'}.get(fault, 'invalid self-check output')
        launches = 0 if fault in {'stale', 'launch error'} else 1
        require(events.count(f'dump {build} {suite} self-check') == launches and
                f'dump {build} {suite} run' not in events and f'checker {mode} {suite} attempt' not in events and
                reports[slot] is None and f'({reason})' in process.stdout,
                f'{case}: wrong failure or trusted a later dump: {events}, {process}')
        if fault in {'stderr', 'exit 3'}:
            require('FAILED: fixture diagnostic' in process.stdout, f'{case}: lost stderr diagnostic')
        if fault == 'launch error':
            require('withdrew B' in events, f'{case}: did not exercise the real launch failure')
        if mode == 'c':
            require('::warning::informational' in process.stdout and 'INFRASTRUCTURE failure' not in summary,
                    f'{case}: optional C must warn and preserve both A/B verdicts')
    if good:
        require(events.count('flag check') == 1, f'Missing or duplicated target verification: {events}')
        required = [event for event in events if event.startswith('checker ab')]
        require(required == ['checker ab steady attempt', 'checker ab steady completed',
                             'checker ab transitions attempt', 'checker ab transitions completed'],
                f'{case}: missing or duplicated comparison: {events}')
        require(reports['ab']['hashes']['compared_scenarios'] == 32 and
                reports['transitions-ab']['hashes']['compared_scenarios'] == 5,
                f'{case}: incorrect suite report counts')
        for suite in ('steady', 'transitions'):
            require(events.count(f'verifier ab {suite} exit 0') == 1,
                    f'{case}: missing verified comparison for {suite}')
        if case in {'steady latency', 'receipt ab steady reverse rows'}:
            require(reports['ab']['latency']['status'] == 'DIFFERENT' and 'METADATA:' in summary,
                    'A steady latency difference must remain a recorded warning')
        if case == 'receipt ab steady reverse rows':
            require('receipt ab steady exit 0 to 0' in events and
                    len(reports['ab']['latency']['differences']) == 2,
                    'Reordered complete evidence did not reach the verifier')
        if case == 'receipt c steady status':
            require('verifier c steady exit 2' in events and 'receipt c steady exit 0 to 0' in events and
                    'informational C checker did not complete' in process.stdout and
                    'INFRASTRUCTURE failure' not in summary and not any(
                        line.startswith('informational C: B/C hashes') and '/32 scenario hashes differ' in line
                        for line in summary.splitlines()),
                    'Invalid C evidence must not affect or misstate the completed A/B gate')
        if case == 'unstarted c steady':
            require('checker c steady attempt' in events and 'checker c steady completed' not in events and
                    'informational C checker did not complete' in process.stdout and reports['c'] is None,
                    'Missing or mishandled informational launch failure')
        if case == 'c summary unavailable':
            require('checker c steady completed' in events and
                    'informational C could not retain evidence' in process.stdout and
                    'informational C: B/C hashes' not in process.stdout,
                    'A failed C evidence sink must leave the completed A/B verdict intact')
    elif case in {'steady hash', 'transition latency', 'transition trace', 'transition hash', 'mixed transitions'}:
        classification = 'NUMERICAL' if case in {'steady hash', 'transition hash', 'mixed transitions'} else 'TRANSITION_LATENCY'
        slot = 'ab' if case == 'steady hash' else 'transitions-ab'
        require(reports[slot]['classification'] == classification and classification + ':' in summary and
                'INFRASTRUCTURE failure' not in summary and not reports['c'],
                f'{case}: wrong numerical disposition')
        suite = 'steady' if case == 'steady hash' else 'transitions'
        require(f'verifier ab {suite} exit 0' in events, f'{case}: genuine difference was not verified')
        if case == 'mixed transitions':
            require('TRANSITION_LATENCY:' in summary and reports[slot]['exit_code'] == 1,
                    'The hash verdict must take precedence while retaining transition metadata')
    else:
        require('INFRASTRUCTURE failure' in summary and 'NUMERICAL:' not in summary and not reports['c'],
                f'{case}: wrong failure disposition: {summary}')
        if case in RECEIPT_MUTATIONS:
            _, mode, suite, fault = case.split(' ', 3)
            changed_exit = 1 if fault in {'duplicate difference', 'missing difference', 'wrong label',
                                          'swapped values', 'missing mixed trace'} else 0
            original_exit = 1 if fault == 'concealed mismatch' else changed_exit
            require(f'receipt {mode} {suite} exit {original_exit} to {changed_exit}' in events and
                    f'checker {mode} {suite} completed' in events and
                    f'verifier {mode} {suite} exit 2' in events and
                    'DSP dump report verification failed:' in summary and
                    'TRANSITION_LATENCY:' not in summary and
                    f'/{"32" if suite == "steady" else "5"} scenario hashes differ' not in summary and
                    not any(event.startswith('checker c ') for event in events),
                    f'{case}: selected receipt fault was not refused before a verdict: {events}, {summary}')
        if case in {'incorrect flags', 'changed executable'}:
            require(events.count('flag check') == 1 and not any(event.startswith('checker ab') for event in events),
                    f'Unverified target reached the comparison: {events}')
            expected = 'recorded Release' if case == 'incorrect flags' else 'executable identity'
            require(expected in summary, f'Unexpected target verification failure: {summary}')
        elif case.startswith('unstarted ab '):
            suite = case.removeprefix('unstarted ab ')
            slot = 'ab' if suite == 'steady' else 'transitions-ab'
            require(f'checker ab {suite} attempt' in events and
                    f'checker ab {suite} completed' not in events and reports[slot] is None and
                    'fixture-missing-python.exe' in summary, f'{case}: original launch failure not witnessed')
        elif case == 'stale report':
            require('checker ab steady attempt' not in events and 'report already exists' in summary,
                    'Existing evidence was not refused before invocation')
        elif case in {'empty success', 'wrong suite', 'wrong digest', 'wrong exit', 'unexpected exit'}:
            require('checker ab steady attempt' in events and 'checker ab transitions attempt' not in events and
                    'scenario hashes differ' not in summary, f'{case}: unsupported evidence reached a verdict')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    repo = Path(__file__).resolve().parents[1]
    parser.add_argument('--repository', type=Path, default=repo)
    parser.add_argument('--workflow', type=Path)
    parser.add_argument('--original', type=Path)
    parser.add_argument('--case', action='append', choices=CASES)
    args = parser.parse_args()
    require(sys.platform == 'win32', 'The control requires native Windows and PowerShell')
    repository = args.repository.resolve()
    candidate = extract((args.workflow or repository / '.github/workflows/build.yml').read_text(encoding='utf-8'))
    parser_check = run([sys.executable, 'scripts/check-dsp-dump.py', '--self-test'], repository)
    require(parser_check.returncode == 0, f'Existing parser fixture failed: {parser_check}')
    with tempfile.TemporaryDirectory(prefix='anamorph-windows-dump-') as directory:
        root = Path(directory)
        executable = build_stub(root)
        if args.original:
            original = extract(args.original.read_text(encoding='utf-8'))
            for index, case in enumerate(CASES[1:3]):
                result = observe(root / f'original-{index}', executable, case, original, repository)
                check_old(case, *result)
                print(f'ORIGINAL {case}: outer exit {result[0].returncode}, missing selected report')
        for index, case in enumerate(args.case or CASES):
            result = observe(root / f'fixed-{index}', executable, case, candidate, repository)
            check_fixed(case, *result)
            print(f'CANDIDATE {case}: outer exit {result[0].returncode}, observed expected route')


if __name__ == '__main__':
    main()
