#!/usr/bin/env python3
"""Exercise parked-evidence failure paths without audio or third-party modules."""
import argparse
import ast
from contextlib import redirect_stdout
import csv
import gzip
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
BENCHMARK = ROOT / 'scripts/benchmark-chorus-parked.py'
HOSTED = ROOT / 'worklogs/chorus-production-parked/hosted_compare.py'
GATE = ROOT / 'scripts/run-chorus-parked-gate.sh'
APPROVED_SHA = 'df4bcb869ae0e920fdd64f1628eb794e7634b74a'


class EvidenceRegressions(unittest.TestCase):
    def test_archive_gate_rejects_missing_or_moved_reference(self):
        # Real, local Git refs; Python commands are inert so this tests routing.
        with tempfile.TemporaryDirectory(prefix='chorus-archive-gate-') as td:
            root = Path(td)
            source, remote, client, binaries = (root / x for x in ('source', 'remote.git', 'client', 'bin'))
            for directory in (source, client, binaries):
                directory.mkdir()
            subprocess.run(['git', 'init', '--quiet', str(source)], check=True)
            subprocess.run(['git', 'init', '--bare', '--quiet', str(remote)], check=True)
            subprocess.run(['git', 'init', '--quiet', str(client)], check=True)

            def git(where, *args):
                return subprocess.run(['git', *args], cwd=where, check=True, capture_output=True, text=True).stdout.strip()

            (source / 'fixture').write_text('approved\n')
            git(source, 'add', 'fixture')
            config = ('-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid')
            git(source, *config, 'commit', '--quiet', '-m', 'approved fixture')
            good = git(source, 'rev-parse', 'HEAD')
            (source / 'fixture').write_text('not approved\n')
            git(source, 'add', 'fixture')
            git(source, *config, 'commit', '--quiet', '-m', 'other fixture')
            bad = git(source, 'rev-parse', 'HEAD')
            branch = 'refs/heads/archive/chorus-production-pre-parked-df4bcb8'
            git(source, 'push', '--quiet', str(remote), f'{good}:{branch}', f'{bad}:refs/heads/fixture-other')
            git(client, 'remote', 'add', 'origin', str(remote))
            gate_text = GATE.read_text()
            self.assertEqual(gate_text.count(APPROVED_SHA), 1)
            gate = root / 'gate.sh'
            gate.write_text(gate_text.replace(APPROVED_SHA, good))
            fake_python = binaries / 'python3'
            fake_python.write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$CHORUS_GATE_LOG"\n')
            fake_python.chmod(0o755)
            log = root / 'calls'
            env = dict(os.environ, PATH=str(binaries) + os.pathsep + os.environ['PATH'], CHORUS_GATE_LOG=str(log))

            def run_gate():
                log.unlink(missing_ok=True)
                result = subprocess.run(['bash', str(gate)], cwd=client, env=env, capture_output=True, text=True)
                return result, log.read_text().splitlines()

            result, calls = run_gate()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(calls, ['scripts/test-chorus-review-regressions.py', 'scripts/verify-chorus-parked.py'])
            git(root, '--git-dir', str(remote), 'update-ref', branch, bad)
            result, calls = run_gate()
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('does not point to the approved commit', result.stderr)
            self.assertEqual(calls, ['scripts/test-chorus-review-regressions.py'])
            git(root, '--git-dir', str(remote), 'update-ref', '-d', branch)
            result, calls = run_gate()
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(calls, ['scripts/test-chorus-review-regressions.py'])

    def test_missing_lscpu_keeps_completed_results(self):
        # Stub compilation/timing, not the actual benchmark's result handling.
        spec = importlib.util.spec_from_file_location('chorus_benchmark_fixture', BENCHMARK)
        benchmark = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(benchmark)
        benchmark.ROOT = ROOT

        def fake_run(command, **kwargs):
            if command[0] == 'lscpu':
                raise FileNotFoundError('fixture: lscpu unavailable')
            if command[0] == 'fixture-cxx':
                return subprocess.CompletedProcess(command, 0)
            if Path(command[0]).name == 'bench':
                kwargs['stdout'].write(f'{command[1]},{command[4]},48000,1,64,1,0,0,123\n')
                return subprocess.CompletedProcess(command, 0)
            raise AssertionError(f'unexpected command: {command!r}')

        def fake_output(command, **kwargs):
            if command == ['fixture-cxx', '--version']:
                return 'fixture compiler\n'
            if command == ['git', 'rev-parse', 'HEAD']:
                return 'fixture-head\n'
            raise AssertionError(f'unexpected output command: {command!r}')

        with tempfile.TemporaryDirectory(prefix='chorus-benchmark-regression-') as td:
            output = Path(td) / 'new-results'
            args = ['benchmark', '--output', str(output), '--rounds', '6', '--iterations', '1']
            with mock.patch.object(sys, 'argv', args), mock.patch.dict('os.environ', {'CXX': 'fixture-cxx'}), \
                 mock.patch.object(benchmark, 'git_source', return_value=b'fixture source'), \
                 mock.patch.object(benchmark.subprocess, 'run', side_effect=fake_run), \
                 mock.patch.object(benchmark.subprocess, 'check_output', side_effect=fake_output), \
                 mock.patch.object(benchmark.platform, 'platform', return_value='fixture platform'), \
                 redirect_stdout(io.StringIO()):
                benchmark.main()
            metadata = json.loads((output / 'metadata.json').read_text())
            self.assertIn('unavailable', metadata['cpu'].lower())
            with gzip.open(output / 'timing.csv.gz', 'rt', newline='') as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 18)
            self.assertEqual({row['candidate'] for row in rows}, {'REF8', 'APPROVED', 'OPTIMIZED'})
            with (output / 'summary.csv').open(newline='') as f:
                self.assertEqual(len(list(csv.DictReader(f))), 3)

    def hosted_capture(self, collision):
        # Run the real script's publication path. A separate process claims
        # the output after its initial exists() check, before final publication.
        path = HOSTED.resolve()
        tree = ast.parse(path.read_text(), filename=str(path))
        loops = [node for node in tree.body if isinstance(node, ast.For)
                 and isinstance(node.iter, ast.Name) and node.iter.id == 'settings']
        self.assertEqual(len(loops), 1, 'hosted comparison loop must remain identifiable')
        loop_line = loops[0].lineno
        fake_modules = {'numpy': types.ModuleType('numpy')}
        for name, symbol in [('hosted_validation', 'plugin'),
                             ('hosted_safety', 'with_os'),
                             ('hosted_os_transitions', 'current')]:
            fake_modules[name] = types.ModuleType(name)
            setattr(fake_modules[name], symbol, lambda *args, **kwargs: None)

        with tempfile.TemporaryDirectory(prefix='chorus-publish-regression-') as td:
            root = Path(td)
            reference, candidate = root / 'reference', root / 'candidate'
            for bundle in (reference, candidate):
                binary = bundle / 'Contents/x86_64-linux/Anamorph.so'
                binary.parent.mkdir(parents=True)
                binary.write_bytes(b'fixture binary')
            output = root / 'result.json'
            sentinel = b'pre-existing evidence\n'
            invoked = False

            def trace(frame, event, arg):
                nonlocal invoked
                if event == 'line' and frame.f_code.co_filename == str(path) and frame.f_lineno == loop_line:
                    if not invoked:
                        invoked = True
                        frame.f_globals['settings'] = []  # no plugin or audio is needed
                        if collision:
                            subprocess.run([sys.executable, '-c',
                                            'import pathlib,sys; pathlib.Path(sys.argv[1]).open("xb").write(bytes.fromhex(sys.argv[2]))',
                                            str(output), sentinel.hex()], check=True)
                return trace

            args = [str(path), '--reference', str(reference), '--candidate', str(candidate),
                    '--output', str(output), '--reference-source', 'old', '--candidate-source', 'new']
            old_trace = sys.gettrace()
            try:
                with mock.patch.object(sys, 'argv', args), mock.patch.object(sys, 'path', sys.path.copy()), \
                     mock.patch.dict(sys.modules, fake_modules), redirect_stdout(io.StringIO()):
                    sys.settrace(trace)
                    if collision:
                        with self.assertRaisesRegex(SystemExit, 'refusing to overwrite'):
                            runpy.run_path(str(path), run_name='__main__')
                    else:
                        runpy.run_path(str(path), run_name='__main__')
            finally:
                sys.settrace(old_trace)
            self.assertTrue(invoked, 'the competing writer must run after the initial check')
            data = output.read_bytes()
            if collision:
                self.assertEqual(data, sentinel, 'the first writer\'s bytes must not change')
            else:
                self.assertTrue(data.endswith(b'\n') and not data.endswith(b'\n\n'))
                result = json.loads(data)
                self.assertEqual(result['rows'], [])
                self.assertEqual(result['baseline_binary_sha256'], hashlib.sha256(b'fixture binary').hexdigest())
                self.assertEqual(data, (json.dumps(result, indent=2) + '\n').encode())

    def test_hosted_publication_format(self):
        self.hosted_capture(collision=False)

    def test_hosted_competing_writer_is_preserved(self):
        self.hosted_capture(collision=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--benchmark-script', type=Path, default=BENCHMARK)
    parser.add_argument('--hosted-script', type=Path, default=HOSTED)
    options, remaining = parser.parse_known_args()
    BENCHMARK, HOSTED = options.benchmark_script, options.hosted_script
    unittest.main(argv=[sys.argv[0], *remaining])
