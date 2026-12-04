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
import shlex
import shutil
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
APPROVED_SOURCE = 'c2aa81dec17b2a930b1543195ec437886d00ead4'
APPROVED_HEADER = '860c16298583dea556346837e1d39b09136838f8'
CANONICAL = 'https://github.com/skyRolly/Anamorph.git'


class EvidenceRegressions(unittest.TestCase):
    def test_reference_routing_local_first_and_fail_closed(self):
        # Real, isolated Git repositories; URL rewriting is confined to these
        # fixtures. Python calls are inert so this checks gate routing only.
        with tempfile.TemporaryDirectory(prefix='chorus-reference-gate-') as td:
            root = Path(td)
            binaries = root / 'bin'; binaries.mkdir()
            home = root / 'home'; home.mkdir()
            env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
            env.update(HOME=str(home), GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
                       GIT_ALLOW_PROTOCOL='file', GIT_TERMINAL_PROMPT='0')
            real_git = shutil.which('git')
            self.assertIsNotNone(real_git)

            def git(where, *args, check=True, input=None):
                return subprocess.run([real_git, *args], cwd=where, check=check, input=input,
                                      capture_output=True, text=True, env=env)

            config = ('-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
                      '-c', 'commit.gpgsign=false')
            archive = 'refs/heads/archive/chorus-production-pre-parked-df4bcb8'
            cpp = 'src/dsp/ChorusEngine.cpp'; header = 'src/dsp/ChorusEngine.h'

            def source_repo(name, include_header=True, source=b'approved source\n'):
                repo = root / name; repo.mkdir(); git(repo, 'init', '--quiet')
                (repo / cpp).parent.mkdir(parents=True)
                (repo / cpp).write_bytes(source)
                if include_header:
                    (repo / header).write_bytes(b'approved header\n')
                git(repo, 'add', 'src')
                git(repo, *config, 'commit', '--quiet', '-m', name)
                return repo, git(repo, 'rev-parse', 'HEAD').stdout.strip()

            good_repo, good = source_repo('approved')
            bad_repo, bad = source_repo('different', source=b'different source\n')
            incomplete_repo, incomplete = source_repo('missing-header', include_header=False)
            source_blob = git(good_repo, 'rev-parse', f'{good}:{cpp}').stdout.strip()
            header_blob = git(good_repo, 'rev-parse', f'{good}:{header}').stdout.strip()

            def bare_repo(name, source=None, revision=None):
                repo = root / (name + '.git'); git(root, 'init', '--bare', '--quiet', str(repo))
                if source is not None:
                    git(source, 'push', '--quiet', str(repo), f'{revision}:{archive}')
                return repo

            canonical = bare_repo('canonical', good_repo, good)
            wrong = bare_repo('wrong', bad_repo, bad)
            empty = bare_repo('empty')
            missing_source = bare_repo('missing-source', incomplete_repo, incomplete)
            (good_repo / 'later').write_text('archive moved forward\n')
            git(good_repo, 'add', 'later')
            git(good_repo, *config, 'commit', '--quiet', '-m', 'later archive tip')
            later = git(good_repo, 'rev-parse', 'HEAD').stdout.strip()
            moved = bare_repo('moved', good_repo, later)
            unavailable = root / 'unavailable.git'
            fake_python = binaries / 'python3'
            fake_python.write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$CHORUS_GATE_LOG"\n'
                                   'if [ "$*" = scripts/verify-chorus-parked.py ]; then\n'
                                   '  [ "$GIT_NO_REPLACE_OBJECTS" = 1 ] && [ "$GIT_NO_LAZY_FETCH" = 1 ] || exit 42\nfi\n')
            fake_python.chmod(0o755)
            git_wrapper = binaries / 'git'
            git_wrapper.write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$CHORUS_GIT_LOG"\n'
                                   'if [ "$1" = --version ] && [ -n "${CHORUS_GIT_VERSION:-}" ]; then\n'
                                   '  printf "%s\\n" "$CHORUS_GIT_VERSION"; exit 0\nfi\n'
                                   'if [ "$1" = fetch ] && [ -n "${CHORUS_DENY_SHA:-}" ]; then\n'
                                   '  for last do :; done\n'
                                   '  if [ "$last" = "$CHORUS_DENY_SHA" ]; then echo "fixture: direct SHA refused" >&2; exit 1; fi\n'
                                   'fi\nexec ' + shlex.quote(real_git) + ' "$@"\n')
            git_wrapper.chmod(0o755)
            run_env = dict(env, PATH=str(binaries) + os.pathsep + os.environ['PATH'])
            gate_text = GATE.read_text()
            for value in (APPROVED_SHA, APPROVED_SOURCE, APPROVED_HEADER, CANONICAL):
                self.assertEqual(gate_text.count(value), 1, value)

            def client(name, origin, upstream, seed=None, squash=False):
                repo = root / name; repo.mkdir(); git(repo, 'init', '--quiet')
                git(repo, 'remote', 'add', 'origin', str(origin))
                # Git performs this rewrite inside the disposable repository;
                # the actual gate still contains the fixed canonical URL.
                git(repo, 'config', f'url.{upstream.as_uri()}.insteadOf', CANONICAL)
                if seed:
                    git(repo, 'fetch', '--no-tags', str(seed[0]), seed[1])
                if squash:
                    (repo / 'squashed').write_text('independent post-squash tree\n')
                    git(repo, 'add', 'squashed')
                    git(repo, *config, 'commit', '--quiet', '-m', 'synthetic squash')
                return repo

            def run_gate(repo, revision=good, gate_source=None, deny_direct=False,
                         expected_source=source_blob, expected_header=header_blob, git_version=''):
                text = gate_text if gate_source is None else gate_source
                text = text.replace(APPROVED_SHA, revision).replace(APPROVED_SOURCE, expected_source).replace(APPROVED_HEADER, expected_header)
                gate = repo / 'fixture-gate.sh'; gate.write_text(text)
                calls, trace, internal_trace = repo / 'calls', repo / 'git-trace', repo / 'git-internal-trace'
                calls.unlink(missing_ok=True); trace.unlink(missing_ok=True); internal_trace.unlink(missing_ok=True)
                invocation_env = dict(run_env, CHORUS_GATE_LOG=str(calls), CHORUS_GIT_LOG=str(trace),
                                      CHORUS_DENY_SHA=revision if deny_direct else '', GIT_TRACE=str(internal_trace),
                                      CHORUS_GIT_VERSION=git_version)
                result = subprocess.run(['bash', str(gate)], cwd=repo, env=invocation_env, capture_output=True, text=True)
                fetches = [x for x in trace.read_text().splitlines() if x.startswith('fetch ')] if trace.exists() else []
                return result, calls.read_text().splitlines() if calls.exists() else [], fetches

            def expect_success(repo, *, fetch, deny_direct=False):
                result, calls, fetches = run_gate(repo, deny_direct=deny_direct)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(calls, ['scripts/test-chorus-review-regressions.py', 'scripts/verify-chorus-parked.py'])
                self.assertEqual(bool(fetches), fetch)
                if fetch:
                    self.assertTrue(all(CANONICAL in command and ' origin ' not in f' {command} ' for command in fetches), fetches)
                return fetches

            def expect_failure(repo, *, revision=good, **kwargs):
                result, calls, fetches = run_gate(repo, revision=revision, **kwargs)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('unavailable or invalid', result.stderr)
                self.assertEqual(calls, ['scripts/test-chorus-review-regressions.py'])
                self.assertTrue(fetches)
                self.assertTrue(all(CANONICAL in command and ' origin ' not in f' {command} ' for command in fetches), fetches)
                return fetches

            # Refuse unsupported Git before even running the same-job fixtures:
            # old Git can ignore GIT_NO_LAZY_FETCH on a partial clone.
            version_case = client('git-version', empty, unavailable, seed=(good_repo, good))
            for version in ('git version 2.44.9', 'unrecognized version'):
                with self.subTest(git_version=version):
                    result, calls, fetches = run_gate(version_case, git_version=version)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn('requires Git 2.45 or newer', result.stderr)
                    self.assertEqual(calls, [])
                    self.assertEqual(fetches, [])
            result, calls, fetches = run_gate(version_case, git_version='git version 2.45.0')
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(calls[-1], 'scripts/verify-chorus-parked.py')
            self.assertEqual(fetches, [])

            # Each local case works with network protocols disabled and no
            # fetch invocation, even when the archive is missing or moved.
            cases = [('canonical-local', canonical, unavailable),
                     ('fork-local-no-archive', empty, unavailable),
                     ('archive-missing-local', empty, empty),
                     ('archive-moved-local', wrong, wrong)]
            for name, origin, upstream in cases:
                with self.subTest(name=name):
                    repo = client(name, origin, upstream, seed=(good_repo, good))
                    expect_success(repo, fetch=False)

            for name, fork, squash in [('fork-fallback', empty, False),
                                       ('fork-wrong-archive', wrong, False),
                                       ('post-squash', empty, True)]:
                with self.subTest(name=name):
                    repo = client(name, fork, canonical, squash=squash)
                    self.assertNotEqual(git(repo, 'cat-file', '-e', good, check=False).returncode, 0)
                    if squash:
                        refs = git(repo, 'for-each-ref', '--format=%(refname)').stdout
                        self.assertNotIn('topic', refs)
                    expect_success(repo, fetch=True)
                    self.assertEqual(git(repo, 'cat-file', '-e', good, check=False).returncode, 0)

            for name, upstream in [('archive-fallback', canonical), ('moved-archive-fallback', moved)]:
                with self.subTest(name=name):
                    repo = client(name, wrong, upstream)
                    fetches = expect_success(repo, fetch=True, deny_direct=True)
                    self.assertEqual(len(fetches), 2)
                    self.assertIn(archive, fetches[-1])
                    self.assertEqual(git(repo, 'cat-file', '-e', good, check=False).returncode, 0)

            replacement = client('replacement-ref', wrong, unavailable, seed=(good_repo, good))
            git(replacement, 'fetch', '--no-tags', str(bad_repo), bad)
            git(replacement, 'replace', good, bad)
            expect_success(replacement, fetch=False)

            absent = client('upstream-unavailable', wrong, unavailable)
            expect_failure(absent)
            incorrect = client('upstream-wrong', wrong, wrong)
            fetches = expect_failure(incorrect)
            self.assertGreaterEqual(len(fetches), 2)  # wrong archive was attempted after the SHA
            self.assertEqual(git(incorrect, 'cat-file', '-e', bad, check=False).returncode, 0)
            self.assertNotEqual(git(incorrect, 'cat-file', '-e', good, check=False).returncode, 0)

            missing = client('source-path-missing', empty, missing_source, seed=(incomplete_repo, incomplete))
            expect_failure(missing, revision=incomplete)

            def seed_without_header(repo):
                for spec in (good, f'{good}^{{tree}}', f'{good}:src', f'{good}:src/dsp', f'{good}:{cpp}'):
                    oid = git(good_repo, 'rev-parse', spec).stdout.strip()
                    kind = git(good_repo, 'cat-file', '-t', oid).stdout.strip()
                    raw = subprocess.check_output([real_git, 'cat-file', kind, oid], cwd=good_repo, env=env)
                    written = subprocess.run([real_git, 'hash-object', '-w', '-t', kind, '--stdin'], cwd=repo,
                                             input=raw, check=True, capture_output=True, env=env).stdout.decode().strip()
                    self.assertEqual(written, oid)
                self.assertEqual(git(repo, 'cat-file', '-e', good, check=False).returncode, 0)
                self.assertNotEqual(git(repo, 'cat-file', '-e', f'{good}:{header}', check=False).returncode, 0)

            no_blob = client('missing-blob', empty, unavailable); seed_without_header(no_blob)
            expect_failure(no_blob)
            recovered = client('recover-blob', empty, canonical); seed_without_header(recovered)
            expect_success(recovered, fetch=True)
            self.assertEqual(git(recovered, 'cat-file', '-e', f'{good}:{header}', check=False).returncode, 0)
            promisor = client('promisor-recover', wrong, canonical); seed_without_header(promisor)
            git(promisor, 'config', 'extensions.partialClone', 'origin')
            git(promisor, 'config', 'remote.origin.promisor', 'true')
            git(promisor, 'config', 'remote.origin.partialclonefilter', 'blob:none')
            expect_success(promisor, fetch=True)
            self.assertNotIn('fetch origin', (promisor / 'git-internal-trace').read_text())
            corrupt = client('unreadable-blob', empty, unavailable); seed_without_header(corrupt)
            path = corrupt / '.git/objects' / header_blob[:2] / header_blob[2:]
            path.parent.mkdir(exist_ok=True); path.write_bytes(b'corrupt object')
            expect_failure(corrupt)

            # Both objects are readable and the commit is right; perturb only
            # one expected digest at a time. Each comparison must fail closed.
            incorrect_blob = git(bad_repo, 'rev-parse', f'{bad}:{cpp}').stdout.strip()
            self.assertNotIn(incorrect_blob, (source_blob, header_blob))
            for name, kwargs in [('source-digest-mismatch', {'expected_source': incorrect_blob}),
                                 ('header-digest-mismatch', {'expected_header': incorrect_blob})]:
                with self.subTest(name=name):
                    repo = client(name, empty, unavailable, seed=(good_repo, good))
                    for spec in (good, f'{good}:{cpp}', f'{good}:{header}'):
                        self.assertEqual(git(repo, 'cat-file', '-e', spec, check=False).returncode, 0)
                    expect_failure(repo, **kwargs)

                    check = ('[[ "${actual}" == "${approved_source}" ]] || return 1'
                             if 'expected_source' in kwargs else '[[ "${actual}" == "${approved_header}" ]]')
                    self.assertEqual(gate_text.count(check), 1)
                    mutant = gate_text.replace(check, ': # deliberate digest-bypass mutant', 1)
                    result, calls, _ = run_gate(repo, gate_source=mutant, **kwargs)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn('scripts/verify-chorus-parked.py', calls)

            # Liveness controls: the previous origin-only gate fails a valid
            # local case; bypassing identity reaches the verifier on a bad ref.
            old = ('#!/usr/bin/env bash\nset -euo pipefail\npython3 scripts/test-chorus-review-regressions.py\n'
                   "reference_ref='archive/chorus-production-pre-parked-df4bcb8'\n"
                   'git fetch --no-tags origin "+refs/heads/${reference_ref}:refs/remotes/origin/${reference_ref}"\n'
                   'if [[ "$(git rev-parse "refs/remotes/origin/${reference_ref}")" != '
                   + repr(APPROVED_SHA) + ' ]]; then\n  exit 1\nfi\npython3 scripts/verify-chorus-parked.py\n')
            old_case = client('old-origin-mutant', empty, unavailable, seed=(good_repo, good))
            result, calls, _ = run_gate(old_case, gate_source=old)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(calls, ['scripts/test-chorus-review-regressions.py'])
            self.assertEqual(gate_text.count('reference_available() {\n'), 1)
            mutant = gate_text.replace('reference_available() {\n', 'reference_available() {\n  return 0 # deliberate identity-bypass mutant\n', 1)
            mutant_case = client('identity-bypass-mutant', wrong, wrong)
            result, calls, _ = run_gate(mutant_case, gate_source=mutant)
            self.assertEqual(result.returncode, 0)
            self.assertIn('scripts/verify-chorus-parked.py', calls)
            wrong_tip = ('#!/usr/bin/env bash\nset -euo pipefail\npython3 scripts/test-chorus-review-regressions.py\n'
                         + 'export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1\n'
                         + f'git fetch --no-tags {shlex.quote(CANONICAL)} {archive}\n'
                         + 'python3 scripts/verify-chorus-parked.py\n')
            wrong_tip_case = client('wrong-tip-mutant', wrong, wrong)
            result, calls, fetches = run_gate(wrong_tip_case, gate_source=wrong_tip)
            self.assertEqual(result.returncode, 0)
            self.assertIn('scripts/verify-chorus-parked.py', calls)
            self.assertTrue(fetches and CANONICAL in fetches[0])
            self.assertEqual(git(wrong_tip_case, 'cat-file', '-e', bad, check=False).returncode, 0)
            self.assertNotEqual(git(wrong_tip_case, 'cat-file', '-e', good, check=False).returncode, 0)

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
