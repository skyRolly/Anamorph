#!/usr/bin/env python3
"""Compile isolated leaf mutants and require the candidate regression to reject them."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

root = Path(__file__).resolve().parents[2]
source = (root / 'src/dsp/ChorusEngine.cpp').read_text()
mutants = {
    'missing_guard': [('std::max (-0.5, std::min (0.5, ctl.stateL - ctl.readL))', '(ctl.stateL - ctl.readL)'),
                      ('std::max (-0.5, std::min (0.5, ctl.stateR - ctl.readR))', '(ctl.stateR - ctl.readR)')],
    'incorrect_filter_order': [('0.75f * nowL + 0.125f * nextL', '0.125f * nowL + 0.75f * nextL')],
    'double_state_advance': [('tick (chorusControl); // the authoritative timeline advances exactly once',
                              'tick (chorusControl); tick (chorusControl); // mutant: twice')],
    'incorrect_os_base': [('chorusBase = factor * (std::floor (100.0 * hostRate / 44100.0) + 2.0);',
                           'chorusBase = (std::floor (100.0 * hostRate / 44100.0) + 2.0);')],
    'reset_leaves_control': [('    chorusControl = {};\n    chorusWetL.fill', '    /* mutant: control survived */\n    chorusWetL.fill')],
    'forecast_commits_state': [('const float nextL = readCubic (bufL, writeL, chorusFactor, chorusBase + forecast.readL);',
                                'chorusControl = forecast;\n        const float nextL = readCubic (bufL, writeL, chorusFactor, chorusBase + forecast.readL);')],
}
main='''#include <cstdio>\nstatic int failures=0;\nstatic void check(bool ok,const char* why){if(!ok){++failures;std::printf("FAIL: %s\\n",why);}}\n#include "tests/lrv2_g50_tests.h"\nint main(){lrv2_g50_tests::test(); return failures?1:0;}\n'''
results=[]
with tempfile.TemporaryDirectory(prefix='lrv2-mutants-') as td:
    t=Path(td);(t/'src/dsp').mkdir(parents=True);(t/'tests').mkdir()
    shutil.copy(root/'src/dsp/ChorusEngine.h', t/'src/dsp/ChorusEngine.h')
    shutil.copy(root/'tests/lrv2_g50_tests.h',t/'tests/lrv2_g50_tests.h')
    (t/'main.cpp').write_text(main)
    for name,changes in mutants.items():
        text=source
        for old,new in changes:
            if text.count(old)!=1: raise RuntimeError(f'{name}: mutation anchor is not unique')
            text=text.replace(old,new,1)
        (t/'src/dsp/ChorusEngine.cpp').write_text(text)
        subprocess.run(['c++','-std=c++17','-O2','-ffp-contract=off','-I',str(t),'-I',str(t/'src'),
                        str(t/'main.cpp'),str(t/'src/dsp/ChorusEngine.cpp'),'-o',str(t/'mutant')],check=True)
        run=subprocess.run([str(t/'mutant')],text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        if run.returncode!=1 or 'FAIL:' not in run.stdout:
            raise AssertionError(f'{name}: mutant not rejected as a test failure: {run.returncode}, {run.stdout}, {run.stderr}')
        results.append(dict(mutant=name,rejected=True,failures=[line for line in run.stdout.splitlines() if line.startswith('FAIL:')]))
        print(name, results[-1]['failures'], flush=True)
path=Path(__file__).with_name('mutation-results.json');path.write_text(json.dumps(results,indent=2)+'\n')
