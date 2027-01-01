"""Native compiler/generator checks using one tiny executable, without JUCE."""
from pathlib import Path
import sys, tempfile, traceback

sys.path.insert(0,str(Path(__file__).resolve().parent))
from measure import emit, process, require, out, SRC, HERE, sha
import check_macos_lto as gate


def trial(src,build,gen,arch,config):
    opts=['cmake','-S',src,'-B',build,'-G',gen,'-DCMAKE_BUILD_TYPE='+config]
    if arch:
        opts.append('-DCMAKE_OSX_ARCHITECTURES='+';'.join(arch))
    process(*opts,wd=HERE)
    p=process('cmake','--build',build,'--config',config,'--target','Sample','--verbose',wd=HERE)
    product=build / config / 'Sample' if gen in ('Xcode','Ninja Multi-Config') else build / 'Sample'
    archlist=out('lipo','-archs',product,wd=HERE).split()
    if arch: require(set(archlist)==set(arch),'selected architectures')
    paths=[build/'lto-objects'/(config+'-Sample-'+a+'.o') for a in archlist]
    if gen=='Xcode':
        paths=[build/'build/Sample.build'/config/'Objects-normal'/a/'Sample_lto.o' for a in archlist]
    require(not any(src.rglob('*.o')), 'object leaked to source tree')
    emit('example',generator=gen,settings=arch,actual=archlist,config=config,paths=[str(x) for x in paths],
         objects=[str(p) for p in (build/'lto-objects').glob('*')],recipe=sha(p.stdout))
    for path,cpu in zip(paths,archlist):
        gate.retained(path,cpu,0)
        nm=out('xcrun','nm','-arch',cpu,'-ap',product,wd=HERE)
        osos=[line for line in nm.splitlines() if ' OSO ' in line]
        emit('example-oso',gen=gen,cpu=cpu,refs=osos)
        require(any(line.endswith(' '+str(path)) for line in osos), 'unbound sample OSO')
    debug=build/(config+'.dSYM')
    dsym=process('xcrun','dsymutil',product,'-o',debug,wd=HERE)
    payload=debug/'Contents/Resources/DWARF/Sample'
    for cpu in archlist:
        lines=out('xcrun','dwarfdump','--arch='+cpu,'--debug-info','--recurse-depth=0',payload,wd=HERE)
        require('sample.cpp' in lines and 'DW_TAG_compile_unit' in lines,'no sample source from outside working directory')
    emit('example-dwarf',generator=gen,config=config,cpus=archlist,stderr=dsym.stderr.decode(errors='replace')[:350])


def main():
    text=(SRC/'CMakeLists.txt').read_text()
    block=text[text.index('        # dsymutil follows'):text.index('    else()\n        target_link_options(AnamorphHardening INTERFACE\n            -Wl,--gc-sections')]
    failures=0
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder).resolve()
        src=root/'src'
        src.mkdir()
        (src/'sample.cpp').write_text('int main(int argc,char**) {return argc;}\n')
        (src/'CMakeLists.txt').write_text('''cmake_minimum_required(VERSION 3.22)
project(AppleLTO LANGUAGES CXX)
add_library(AnamorphHardening INTERFACE)
'''+block+'''
add_executable(Sample sample.cpp)
target_compile_options(Sample PRIVATE -flto -g)
target_link_options(Sample PRIVATE -flto -g)
target_link_libraries(Sample PRIVATE AnamorphHardening)
''')
        dual=['arm64','x86_64']
        plans=[('Ninja',["arm64"]),('Ninja',["x86_64"]),('Ninja',[]),('Ninja',dual),
               ('Ninja Multi-Config',dual[::-1]),('Unix Makefiles',dual),('Xcode',dual),('Xcode',[])]
        for i,(gen,arch) in enumerate(plans):
            build=root/('tree, path '+str(i))
            for config in (['Release','Debug'] if gen=='Ninja Multi-Config' else ['Release']):
                try:trial(src,build,gen,arch,config)
                except Exception as ex:
                    traceback.print_exc()
                    emit('example-failed',gen=gen,config=config,arch=arch,error=str(ex)[:300])
                    failures+=1
    require(failures==0,'generator failures '+str(failures))
    emit('examples-complete',cases=9)

if __name__=='__main__':
    main()
