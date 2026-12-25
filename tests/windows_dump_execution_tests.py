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
    if (self) return 0;
    const char *mode = getenv("ANAMORPH_DUMP_CASE");
    if (kind == 'b' && mode && strcmp(mode, "producer exit") == 0) return 17;
    char path[64];
    snprintf(path, sizeof(path), "%c-%s.txt", kind, suite);
    FILE *input = fopen(path, "r");
    if (!input) return 67;
    char row[256];
    while (fgets(row, sizeof(row), input)) {
        if (fputs(row, stdout) == EOF) return 68;
    }
    return fclose(input) == 0 && fflush(stdout) == 0 ? 0 : 69;
}
'''
WRAPPER = r'''
$ErrorActionPreference = 'stop'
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
  Add-Content -LiteralPath events -Value "checker $mode $suite completed"
}
& $env:ANAMORPH_DUMP_PYTHON -c 'pass'
if ($LASTEXITCODE -ne 0) { throw 'Prior completed native success was not established' }
. ./step.ps1
if (Test-Path -LiteralPath variable:\LASTEXITCODE) { exit $LASTEXITCODE }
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
    if case == 'truncated dump':
        other = '\n'.join(steady.splitlines()[:-1]) + '\n'
    elif case == 'steady latency':
        other = edit_first_row(steady, 'haas-', 2, '987')
    elif case == 'steady hash':
        other = edit_first_row(steady, 'haas-', 1, 'abcdef0123456789')
    elif case == 'transition latency':
        other_transitions = edit_first_row(transitions, 'transition-', 2, '987')
    elif case == 'transition trace':
        other_transitions = edit_first_row(transitions, 'transition-', 3, 'abcdef0123456789')
    for build, records, traces in (('a', steady, transitions), ('b', other, other_transitions),
                                    ('c', steady, transitions)):
        (root / f'{build}-steady.txt').write_text(records, encoding='ascii')
        (root / f'{build}-transitions.txt').write_text(traces, encoding='ascii')
    if case == 'stale report':
        stale = run([sys.executable, 'scripts/check-dsp-dump.py', 'ab', '--left', 'a-steady.txt',
                     '--right', 'b-steady.txt', '--report', 'dsp-dump-ab.json'], root)
        require(stale.returncode == 0, 'The stale report premise must be a valid earlier result')
    if case == 'stale dump':
        (root / 'd-a.txt').write_text(steady, encoding='ascii')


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
    good = case in {'valid', 'restored', 'steady latency', 'unstarted c steady', 'c summary unavailable'}
    require((process.returncode == 0) == good, f'{case}: unexpected exit: {process}, {events}')
    if good:
        require(events.count('flag check') == 1, f'Missing or duplicated target verification: {events}')
        required = [event for event in events if event.startswith('checker ab')]
        require(required == ['checker ab steady attempt', 'checker ab steady completed',
                             'checker ab transitions attempt', 'checker ab transitions completed'],
                f'{case}: missing or duplicated comparison: {events}')
        require(reports['ab']['hashes']['compared_scenarios'] == 32 and
                reports['transitions-ab']['hashes']['compared_scenarios'] == 5,
                f'{case}: incorrect suite report counts')
        if case == 'steady latency':
            require(reports['ab']['latency']['status'] == 'DIFFERENT' and 'METADATA:' in summary,
                    'A steady latency difference must remain a recorded warning')
        if case == 'unstarted c steady':
            require('checker c steady attempt' in events and 'checker c steady completed' not in events and
                    'informational C checker did not complete' in process.stdout and reports['c'] is None,
                    'Missing or mishandled informational launch failure')
        if case == 'c summary unavailable':
            require('checker c steady completed' in events and
                    'informational C could not retain evidence' in process.stdout and
                    'informational C: B/C hashes' not in process.stdout,
                    'A failed C evidence sink must leave the completed A/B verdict intact')
    elif case in {'steady hash', 'transition latency', 'transition trace'}:
        classification = 'NUMERICAL' if case == 'steady hash' else 'TRANSITION_LATENCY'
        slot = 'ab' if case == 'steady hash' else 'transitions-ab'
        require(reports[slot]['classification'] == classification and classification + ':' in summary and
                'INFRASTRUCTURE failure' not in summary and not reports['c'],
                f'{case}: wrong numerical disposition')
    else:
        require('INFRASTRUCTURE failure' in summary and 'NUMERICAL:' not in summary and not reports['c'],
                f'{case}: wrong failure disposition: {summary}')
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
    cases = ('valid', 'unstarted ab steady', 'unstarted ab transitions', 'empty success',
             'unexpected exit', 'stale report', 'stale dump', 'wrong suite', 'wrong digest', 'wrong exit',
             'incorrect flags', 'changed executable', 'producer exit', 'truncated dump', 'steady latency', 'steady hash',
             'transition latency', 'transition trace', 'unstarted c steady', 'c summary unavailable', 'restored')
    parser = argparse.ArgumentParser(description=__doc__)
    repo = Path(__file__).resolve().parents[1]
    parser.add_argument('--repository', type=Path, default=repo)
    parser.add_argument('--workflow', type=Path)
    parser.add_argument('--original', type=Path)
    parser.add_argument('--case', action='append', choices=cases)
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
            for index, case in enumerate(cases[1:3]):
                result = observe(root / f'original-{index}', executable, case, original, repository)
                check_old(case, *result)
                print(f'ORIGINAL {case}: outer exit {result[0].returncode}, missing selected report')
        for index, case in enumerate(args.case or cases):
            result = observe(root / f'fixed-{index}', executable, case, candidate, repository)
            check_fixed(case, *result)
            print(f'CANDIDATE {case}: outer exit {result[0].returncode}, observed expected route')


if __name__ == '__main__':
    main()
