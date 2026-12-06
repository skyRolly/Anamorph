"""Compile a diagnostic with the unmodified audit build's flags and objects."""
import argparse
import json
import shlex
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('build', type=Path)
parser.add_argument('suite', choices=('AnamorphTests', 'AnamorphStateTests'))
parser.add_argument('source', type=Path)
parser.add_argument('output', type=Path)
parser.add_argument('--engine-trace', type=Path)
parser.add_argument('--editor-checkout', type=Path)
parser.add_argument('--reuse-juce-from', type=Path)
opts = parser.parse_args()
root = Path(__file__).parent.resolve()
entries = json.loads((opts.build / 'compile_commands.json').read_text())
ninja = '/workspace/scratch/lrv2-tools/bin/ninja'
commands = subprocess.check_output([ninja, '-C', str(opts.build), '-t', 'commands', opts.suite], text=True)
link = next(shlex.split(p) for line in reversed(commands.splitlines()) for p in line.split(' && ')
            if p.startswith('/usr/bin/c++ ') and f' -o {opts.suite}_artefacts/' in p)
commands_used = []

def compile_source(old_suffix, new, result, extra):
    obj = next(part for part in link if part.startswith(f'CMakeFiles/{opts.suite}.dir/') and part.endswith(old_suffix))
    entry = next(e for e in entries if e.get('output') == obj or f' -o {obj} ' in e['command'])
    args = shlex.split(entry['command'])
    args[args.index('-o') + 1] = str(result)
    args[args.index('-c') + 1] = str(new.resolve())
    if '-MF' in args:
        args[args.index('-MF') + 1] = str(result) + '.d'
    args += extra
    commands_used.append(args)
    subprocess.run(args, cwd=opts.build, check=True)
    link[link.index(obj)] = str(result)

output = opts.output.resolve()
compile_source('dsp_tests.cpp.o' if opts.suite == 'AnamorphTests' else 'state_tests.cpp.o',
               opts.source, output.with_suffix('.main.o'),
               (['-iquote', str(opts.editor_checkout / 'src')] if opts.editor_checkout else [])
               + ['-O2', '-iquote', str(opts.build.parent / 'tests'), '-I/workspace/scratch/lrv2-apt/sysroot/usr/include'])
if opts.engine_trace:
    compile_source('AnamorphEngine.cpp.o', opts.engine_trace, output.with_suffix('.engine.o'), [])
if opts.editor_checkout:
    for component in ('PluginEditor', 'PluginProcessor'):
        compile_source(f'{component}.cpp.o', opts.editor_checkout / 'src' / f'{component}.cpp',
                       output.with_suffix(f'.{component}.o'), [])
link[link.index('-o') + 1] = str(output)
link = [v for v in link if not v.startswith('-Wl,--dependency-file=')]
if opts.reuse_juce_from:
    # JUCE-only compiled objects. The same pinned JUCE path and compiler are
    # locked by the two CMake configurations. First-party objects are current.
    src_cache = Path('/workspace/scratch/anamorph-chorus-candidates/juce')
    expected = '654bdbc7a9db0dae90849b44abe91f339e9f0768'
    assert subprocess.check_output(['git','-C',str(src_cache),'rev-parse','HEAD'],text=True).strip() == expected
    for i, part in enumerate(link):
        if part.startswith(f'CMakeFiles/{opts.suite}.dir/') and '/anamorph-chorus-candidates/juce/modules/' in part and part.endswith('.o'):
            reuse = opts.reuse_juce_from / part
            assert reuse.is_file() and reuse.stat().st_size > 0, reuse
            link[i] = str(reuse)
commands_used.append(link)
output.with_suffix('.commands.json').write_text(json.dumps(commands_used, indent=2) + '\n')
subprocess.run(link, cwd=opts.build, check=True)
