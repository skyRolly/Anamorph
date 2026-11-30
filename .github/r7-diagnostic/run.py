import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

out = Path(sys.argv[1])
out.mkdir(exist_ok=True)
original = Path(sys.argv[2]).resolve()
instrumented = Path(sys.argv[3]).resolve()
trials = [
    ('original-native-full', [str(original)], False, 600),
    ('original-rosetta-full', ['arch', '-x86_64', str(original)], False, 600),
    ('instrumented-rosetta-full', ['arch', '-x86_64', str(instrumented)], False, 600),
]
trials += [(f'instrumented-rosetta-focused-{i}',
            ['arch', '-x86_64', str(instrumented), '--scope-r7-diagnostic'], False, 120)
           for i in range(1, 5)]
trials.append(('instrumented-rosetta-injected',
               ['arch', '-x86_64', str(instrumented), '--scope-r7-diagnostic'], True, 120))
results = []
for name, command, inject, timeout in trials:
    env = dict(os.environ)
    env['ROSETTA_ADVERTISE_AVX'] = '1'
    env.pop('ANAMORPH_SCOPE_R7_INJECT', None)
    if inject:
        env['ANAMORPH_SCOPE_R7_INJECT'] = '1'
    before = datetime.datetime.now(datetime.timezone.utc).isoformat().replace('+00:00', 'Z')
    start = time.monotonic()
    timed_out = False
    try:
        proc = subprocess.run(command, capture_output=True, env=env, timeout=timeout)
        stdout, stderr, code = proc.stdout, proc.stderr, proc.returncode
    except subprocess.TimeoutExpired as error:
        stdout, stderr, code, timed_out = error.stdout or b'', error.stderr or b'', 124, True
    for suffix, data in [('stdout', stdout), ('stderr', stderr)]:
        with (out / f'{name}.{suffix}').open('xb') as f:
            f.write(data)
    output = stdout + stderr
    expected = 1 if inject else 0
    valid_negative = (not inject or (b'R7_DIAG injected=1' in output and
                      b'left_equal=0 right_evaluated=0' in output and b'mismatch=1' in output and
                      b'expectedL=3f800000' in output and b'actualL=40000000' in output))
    row = {'name': name, 'command': command, 'injection': inject, 'utc_start': before,
           'elapsed_seconds': time.monotonic() - start, 'timeout_seconds': timeout,
           'timed_out': timed_out, 'exit': code, 'expected_exit': expected,
           'negative_control_valid': valid_negative,
           'r7_diagnostic_seen': b'R7_DIAG' in output,
           'stdout_sha256': hashlib.sha256(stdout).hexdigest(),
           'stderr_sha256': hashlib.sha256(stderr).hexdigest()}
    results.append(row)
    print(json.dumps(row), flush=True)
with (out / 'trial-receipt.json').open('x', encoding='ascii') as f:
    json.dump({'budget': 'two original full, one instrumented full, four focused and one injected',
               'source_binary_sha256': hashlib.sha256(original.read_bytes()).hexdigest(),
               'instrumented_binary_sha256': hashlib.sha256(instrumented.read_bytes()).hexdigest(),
               'results': results}, f, indent=2)
if len(results) != len(trials) or any(x['exit'] != x['expected_exit'] or x['timed_out'] or
                                      not x['negative_control_valid'] for x in results):
    raise SystemExit(1)
