"""Offline control for the measurement logic. Does not link or load a product."""
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
sys.path[:0] = [str(here), str(here/'product/scripts')]
from observer import ARCH, FORMATS, audit, driver_routes, inspect_binding, link_command
from observer import external_address, require, surface, variant, COMMON

def refused(call, message):
    try:
        call()
    except ValueError as ex:
        require(message in str(ex), 'wrong refusal: '+str(ex))
        return
    raise ValueError('missing refusal: '+message)

def main():
    require(external_address([(0x24, 4), (0xf, 4)]) == 4, 'N_FUN with external')
    require(external_address([(0xe, 3), (0xf, 4)]) == 4, 'local with external')
    refused(lambda:external_address([(0x24, 4)]), 'exactly one')
    refused(lambda:external_address([(0xf, 4), (0xf, 4)]), 'exactly one')
    refused(lambda:external_address([(0xf, 4), (0x24, 5)]), 'N_FUN address')
    refused(lambda:external_address([(0x1f, 4)]), 'exactly one')
    routes = {'arm64':'/lab/arm64.o', 'x86_64':'/lab/x86_64.o'}
    plan = '\n'.join(f' "/bin/ld" "-arch" "{a}" "-object_path_lto" "{routes[a]}"' for a in ARCH)
    require(driver_routes(plan)==routes, 'universal driver')
    refused(lambda:driver_routes(plan.splitlines()[0]), 'missing ld routes')
    refused(lambda:driver_routes(plan+'\n'+plan), 'duplicate architecture')
    for fmt in FORMATS:
        path = audit.MAC[fmt][0]
        line = f': && /usr/bin/clang++ -arch arm64 -arch x86_64 -flto -Wl,-object_path_lto,/lab -o "{path}" x.o && cd foo'
        cmd = link_command(['[100/100] '+line], fmt)
        require(cmd[-1]=='x.o' and cmd[0]=='/usr/bin/clang++', 'wrong command')
        alt = variant(cmd, routes, 'dest')
        require('dest' in alt and path not in alt and '-flto' in alt, 'relink output')
        refused(lambda:link_command([line, line],fmt), 'one format link')
        refused(lambda:link_command([line.replace('-flto','')],fmt), 'expected LTO')
        refused(lambda:variant(cmd,dict.fromkeys(ARCH,'one.o'),'dest'), 'must differ')
    good = {'mtime_ns':6500000001, 'sha256':'old', 'arches':['arm64']}
    path = routes['arm64']
    refs = [(path, 6)]
    files = {path:good}
    require(not inspect_binding(refs,files,'arm64',files), 'matched object')
    require(inspect_binding(refs,{},'arm64')==['missing-object'], 'missing')
    require(inspect_binding(refs,files,'x86_64')==['wrong-cpu'], 'wrong CPU')
    require(inspect_binding([(path,5)],files,'arm64')==['map-time'], 'map time')
    require(inspect_binding(refs,{path:dict(good,sha256='new')},'arm64',files)==['changed-since-link'],
            'same-seconds content change')
    require(inspect_binding(refs*2,files,'arm64')==['map-cardinality'], 'duplicate')
    for fmt in FORMATS:
        src = audit.WRAPPERS[fmt][0]
        hits = {name:dict(source=src,line=8) for name in audit.EXPORTS[fmt] or ('LC_MAIN',)}
        hits.update({name:dict(source=where,line=5) for name,(_,where) in COMMON.items()})
        def check(uuid='a',roots=(src,),sections=None,lines=None):
            if sections is None: sections=dict(__debug_info=340,__debug_line=123)
            return surface(fmt,'a',uuid,sections,roots,hits if lines is None else lines)
        require(not check(),'good slice')
        require(check(uuid='b')==['uuid'],'UUID mismatch')
        require(check(sections={'__debug_info':42})==['empty-dwarf'],'UUID but no line information')
        require(check(roots=['juce_audio_plugin_client_wrong.cpp'])==['client-root'],'wrong wrapper')
        name = next(iter(hits))
        require(check(lines={k:v for k,v in hits.items() if k!=name})==['entry:'+name],'unmapped entry')
        require(check(lines=dict(hits,paint=dict(source='wrong.cpp',line=2)))==['shared:paint'],'wrong source')
    print('Offline command, binding, UUID, client and source controls passed')

if __name__ == '__main__':
    main()
