"""Nonshipping, read-only product checkout. Run on an owned Apple Silicon runner."""
from __future__ import annotations

import datetime
import json
import os
from pathlib import Path
import platform
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
SRC = HERE / 'product'
BUILD = HERE / 'build'
PROBE = HERE / 'scratch'
BASE = '555518104f02cfb8a5a0090a048792ba24354c81'
TREE = '8fe75a369e40c05581efba4eeb4cfbdf8868eb48'
PIN = 'ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a'
PATCH = 'e07e6e2783c3d13dfc132a4dc4cb46fd2eec4943f3f0d7a56322db05633f1015'
INVENTORY = 'dc97aa206262f70be97351c019b889dc943df09b728e6baa4a5f2a679945edab'
sys.path[:0] = [str(HERE), str(SRC / 'scripts')]
from observer import ARCH, FORMATS, audit, driver_routes, inspect_binding, link_command
from observer import read_symbols, require, sha, surface, units, variant


def emit(event, **facts):
    row = dict(event=event, utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), **facts)
    text = json.dumps(row, sort_keys=True, separators=(',', ':'), ensure_ascii=True)
    text = text.replace(str(HERE), '$LAB')
    with (HERE / 'observations.jsonl').open('a', encoding='ascii') as stream:
        stream.write(text + '\n')
    print('OBS ' + text, flush=True)


def process(*argv, wd=None, allow=False, limit=600):
    p = subprocess.run(argv, cwd=wd or BUILD, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, timeout=limit)
    if p.returncode and not allow:
        for part in (p.stdout, p.stderr):
            if part:
                print(part[-2200:].decode(errors='replace'), flush=True)
        raise RuntimeError(f'{Path(argv[0]).name} failed with {p.returncode}')
    return p


def out(*argv, wd=BUILD):
    return process(*argv, wd=wd).stdout.decode(errors='replace').strip()


def describe_objects(root):
    records = {}
    for obj in sorted(root.rglob('*')):
        if obj.is_file():
            require(not obj.is_symlink(), 'symbolic link instead of object')
            stat = obj.stat()
            raw = obj.read_bytes()
            records[str(obj)] = dict(arches=[a for a, _ in units(raw)], bytes=len(raw),
                                     mtime_ns=stat.st_mtime_ns, sha256=sha(raw))
    return records


def read_images(path, fmt):
    raw = path.read_bytes()
    items = {arch: read_symbols(blob, fmt, arch) for arch, blob in units(raw)}
    require(set(items) == set(ARCH), 'missing Mach-O slice')
    for arch, img in items.items():
        if not img['wrapper_nlists']:
            continue
        rows = out('xcrun', 'nm', '-arch', arch, '-gU', path).splitlines()
        for name in img['wrapper_nlists']:
            values = [int(r.split()[0], 16) for r in rows if r.split()[1:] == ['T', name]]
            require(values == [img['addresses'][name]], 'system nm mismatch for '+name)
    return items


def check_driver(cmd, expected):
    probe = process(cmd[0], '-###', *cmd[1:])
    trace = probe.stderr.decode(errors='replace')
    routes = driver_routes(trace)
    emit('driver', paths=routes, trace_sha256=sha(probe.stderr), argv=cmd)
    require(routes == {a: str(expected[a]) for a in ARCH}, 'unexpected per-slice driver result')


def root_units(dw, thin):
    p = process(dw, '--debug-info', '--recurse-depth=0', thin, allow=True)
    require(p.returncode == 0, 'unable to inspect DWARF roots')
    names = audit.compilation_units(p.stdout)
    return [Path(name).name for name in names if name], len(names)


def single_lookup(dw, thin, pc):
    p = process(dw, '--lookup='+hex(pc), thin, allow=True)
    text = p.stdout.decode(errors='replace')
    if p.returncode or not text.strip():
        return dict(exit=p.returncode, mapped=False)
    rows = re.findall(r"(?m)^Line info: file '([^']+)', line ([0-9]+)", text)
    if len(rows) != 1:
        return dict(exit=p.returncode, mapped=False, lookup_header=text.splitlines()[0][:150],
                    matches=len(rows))
    path, line = rows[0]
    return dict(exit=0, mapped=int(line) > 0, source=Path(path).name, line=int(line))


def evaluate(scenario, fmt, path, images, root, linked, dw, dsym):
    current = describe_objects(root)
    dest = PROBE / (scenario+'-'+fmt+'.dSYM')
    p = process(dsym, path, '-o', dest, allow=True)
    report = p.stderr.decode(errors='replace')
    emit('extract', scenario=scenario, fmt=fmt, status=p.returncode,
         first_warning=next((r[:300] for r in report.splitlines() if 'warning:' in r), None),
         warnings=report.count('warning:'), mismatch=report.count('timestamp mismatch'),
         wrong_arch=report.count('No object file for requested architecture'),
         missing_symbol=report.count('could not find symbol'), log_hash=sha(p.stderr))
    dwarf = dest / 'Contents/Resources/DWARF' / path.name
    data = dict(units(dwarf.read_bytes())) if dwarf.exists() else {}
    bad = {}
    for a in ARCH:
        img = images[a]
        bind = inspect_binding(img['oso'], current, a, linked)
        cell = {'scenario':scenario, 'fmt':fmt, 'arch':a, 'binding':bind, 'uuid':img['uuid']}
        if a not in data or p.returncode:
            faults = ['missing-dsym']
        else:
            debug = audit.describe(data[a], a, audit.MH_DSYM)
            sections = debug['sections']
            results, roots, count = {}, [], 0
            if sections.get('__debug_info'):
                with tempfile.TemporaryDirectory(dir=PROBE) as temp:
                    thin = Path(temp) / 'Anamorph'
                    thin.write_bytes(data[a])
                    roots, count = root_units(dw, thin)
                    for name, pc in img['addresses'].items():
                        results[name] = single_lookup(dw, thin, pc)
            clients = sorted({k for k in roots if k.startswith('juce_audio_plugin_client_')})
            cell.update(lines=results, roots=clients, n_units=count, dw_uuid=debug['uuid'],
                        debug_info=sections.get('__debug_info', 0), debug_line=sections.get('__debug_line', 0),
                        symbol_sha256=debug['slice_sha256'])
            faults = surface(fmt, img['uuid'], debug['uuid'], sections, roots, results)
        cell['faults'] = faults
        emit('cell', **cell)
        bad[a] = sorted(faults + bind)
    return bad


def generated_command(fmt, target):
    lines = out('ninja', '-t', 'commands', target).splitlines()
    return link_command(lines, fmt)


def setup():
    require(platform.system() == 'Darwin' and platform.machine() == 'arm64', 'native Apple Silicon required')
    require(out('git', 'rev-parse', 'HEAD', wd=SRC) == BASE, 'source')
    require(out('git', 'rev-parse', 'HEAD^{tree}', wd=SRC) == TREE, 'tree')
    require(not out('git', 'status', '--porcelain', wd=SRC), 'dirty checkout')
    pp = SRC / 'cmake/patches/juce-9.0.7-darwin-ordered-confirmation.patch'
    require(sha(pp.read_bytes()) == PATCH, 'overlay identity')
    BUILD.mkdir()
    PROBE.mkdir()
    cfg = ['cmake', '-S', str(SRC), '-B', str(BUILD), '-G', 'Ninja', '-DCMAKE_BUILD_TYPE=Release',
           '-DCMAKE_OSX_ARCHITECTURES=arm64;x86_64', '-DCMAKE_OSX_DEPLOYMENT_TARGET=10.13',
           '-DANAMORPH_BUILD_NUMBER=3481']
    emit('source', sha=BASE, tree=TREE, driver_branch=os.environ['GITHUB_SHA'],
         run=os.environ['GITHUB_RUN_ID'], job=os.environ['GITHUB_JOB'], attempt=os.environ['GITHUB_RUN_ATTEMPT'],
         image=os.getenv('ImageOS'), image_version=os.getenv('ImageVersion'), command=cfg,
         cpu=out('sysctl','-n','machdep.cpu.brand_string'), os=out('sw_vers'),
         compiler=out('xcrun','clang++','--version'), sdk=out('xcrun','--show-sdk-version'),
         linker=process('xcrun','ld','-v',allow=True).stderr.decode(errors='replace')[:260],
         xcode=out('xcodebuild', '-version'), cmake=out('cmake','--version').splitlines()[0])
    config = process(*cfg, wd=HERE, limit=1500)
    require(f'effective JUCE Darwin source {PIN} plus SHA-256 {PATCH}, inventory {INVENTORY}'.encode()
            in config.stdout, 'effective JUCE')
    require(out('git', '-C', '_deps/juce-src', 'rev-parse', 'HEAD') == PIN, 'upstream pin')
    cache = (BUILD/'CMakeCache.txt').read_text()
    keys = ('ANAMORPH_', 'CMAKE_CXX_FLAGS_RELEASE:', 'CMAKE_BUILD_TYPE:', 'CMAKE_OSX_')
    emit('configure', sha=sha(config.stdout), cache_sha=sha(cache.encode()),
         flags=[s for s in cache.splitlines() if s.startswith(keys) and len(s) < 230],
         dependency=PIN, overlay=PATCH, inventory=INVENTORY)
    return out('xcrun', '--find', 'dwarfdump'), out('xcrun', '--find', 'dsymutil')


def main():
    dw, dsym = setup()
    shared, unique = BUILD/'lto-objects', PROBE/'unique'
    baseline, corrected = {}, {}
    unique.mkdir()
    # Keep CMake's Release compiler, build flags and generated post-link stages untouched.
    # Serialize the three target requests, never the two slices within a universal link.
    for fmt, suffix in FORMATS.items():
        target = 'Anamorph_'+suffix
        cmd = generated_command(fmt, target)
        path = (BUILD/cmd[cmd.index('-o')+1]).resolve()
        require(path.is_relative_to(BUILD), 'image outside build')
        before = describe_objects(shared)
        emit('before-link', profile='as-generated', fmt=fmt, objects=before)
        start = time.monotonic()
        p = process('cmake','--build',str(BUILD),'--target',target,'--config','Release','--verbose',
                    wd=HERE,limit=2600)
        require(cmd == link_command(p.stdout.decode(errors='replace').splitlines(), fmt),
                'actual CMake link differs from generated link')
        after = describe_objects(shared)
        check_driver(cmd, {a:shared for a in ARCH})
        images = read_images(path, fmt)
        emit('link', profile='as-generated', fmt=fmt, seconds=round(time.monotonic()-start,3),
             command_output=sha(p.stdout), image_sha=sha(path.read_bytes()), slices=images, objects=after)
        baseline[fmt] = (path, images, after, cmd)
        evaluate('immediate', fmt, path, images, shared, after, dw, dsym)
    failures = {}
    for fmt, (path, images, after, _) in baseline.items():
        failures[fmt] = evaluate('shared', fmt, path, images, shared, after, dw, dsym)
    # Only the LTO diagnostic path and separate scratch output differ in this relink.
    for fmt, (path, previous, _, cmd) in baseline.items():
        target = unique / 'Release' / fmt
        target.mkdir(parents=True)
        paths = {a:target/(a+'.o') for a in ARCH}
        dest = PROBE / 'isolated-images' / fmt / path.name
        dest.parent.mkdir(parents=True)
        alt = variant(cmd, paths, dest)
        check_driver(alt, paths)
        emit('before-link', profile='separate', fmt=fmt, objects=describe_objects(unique))
        start = time.monotonic()
        p = process(*alt)
        after = describe_objects(unique)
        images = read_images(dest, fmt)
        emit('link', profile='separate', fmt=fmt, seconds=round(time.monotonic()-start,3),
             command_output=sha(p.stdout), image_sha=sha(dest.read_bytes()), slices=images, objects=after,
             text_equal={a:previous[a]['text']==images[a]['text'] for a in ARCH})
        corrected[fmt] = (dest, images, after, paths)
    all_objects = describe_objects(unique)
    require(len(all_objects)==6 and len({v['sha256'] for v in all_objects.values()})==6,
            'expected six distinct retained files')
    matrix = {}
    for fmt, (path, images, after, paths) in corrected.items():
        matrix[fmt] = evaluate('separate', fmt, path, images, unique, after, dw, dsym)
    # Use the very same new VST3 image to prove missing arm64 and stale client inputs.
    path, images, after, paths = corrected['vst3']
    vault = PROBE / 'parked'
    vault.mkdir()
    for a in ARCH:
        os.rename(paths[a], vault/paths[a].name)
    try:
        shutil.copy2(corrected['standalone'][3]['x86_64'], paths['x86_64'])
        neg = evaluate('omission', 'vst3', path, images, unique, after, dw, dsym)
    finally:
        for a in ARCH:
            os.replace(vault/paths[a].name, paths[a])
    require(describe_objects(unique)==all_objects, 'test objects not restored')
    require(not out('git','status','--porcelain',wd=SRC), 'source changed')
    emit('result', shared=failures, separate=matrix, omitted=neg, product_unchanged=True)
    require('missing-object' in neg['arm64'] and 'changed-since-link' in neg['x86_64'],
            'negative control did not detect missing and changed objects')
    require('empty-dwarf' in neg['arm64'] and 'client-root' in neg['x86_64']
            and any(t.startswith('entry:') for t in neg['x86_64']), 'negative line control failed')
    require(not any(m[a] for m in matrix.values() for a in ARCH), 'inspect per-slice coverage')
    require(all(corrected[f][1][a]['text']==baseline[f][1][a]['text'] for f in FORMATS for a in ARCH),
            'inspect machine code differences')


if __name__ == '__main__':
    main()
