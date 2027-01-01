"""Record final compiler arguments and actual N_OSO targets in a disposable Xcode project."""
from pathlib import Path
import sys,tempfile,shlex,os
sys.path.insert(0,str(Path(__file__).resolve().parent))
from measure import emit, process, out, require, SRC, HERE, sha
import check_macos_lto as gate

def trial(build, src, mode, arches):
    config='Release'
    opts=['cmake','-S',src,'-B',build,'-G','Xcode','-DFORM='+mode]
    if arches:opts+=['-DCMAKE_OSX_ARCHITECTURES='+';'.join(arches)]
    process(*opts,wd=HERE)
    p=process('cmake','--build',build,'--config',config,'--target','Sample','--verbose',wd=HERE)
    lines=p.stdout.decode(errors='replace').splitlines()
    settings=out('xcodebuild','-target','Sample','-configuration',config,'-showBuildSettings',wd=build)
    emit('xcode-layout',mode=mode,compiler=[l[-2300:] for l in lines if '-object_path_lto' in l][-5:],
         relevant=[l for l in settings.splitlines() if 'LTO' in l or 'LD_ORD' in l or 'OTHER_LDFLAGS' in l],
         files=[str(q) for q in build.rglob('*.o') if 'lto' in q.name.lower()])
    product=build/config/'Sample'
    debug=build/'test.dSYM'
    dsym=process('xcrun','dsymutil',product,'-o',debug,wd=HERE)
    for arch in out('lipo','-archs',product,wd=HERE).split():
        records=out('xcrun','nm','-arch',arch,'-ap',product,wd=HERE)
        lines=out('xcrun','dwarfdump','--arch='+arch,'--debug-info','--recurse-depth=0',debug/'Contents/Resources/DWARF/Sample',wd=HERE)
        emit('mapping',mode=mode,arch=arch,map=[l for l in records.splitlines() if 'OSO' in l],
             mapped='sample.cpp' in lines and 'DW_TAG_compile_unit' in lines,
             messages=dsym.stderr.decode(errors='replace')[-500:])

def main():
    text=(SRC/'CMakeLists.txt').read_text()
    block=text[text.index('        # dsymutil follows'):text.index('    else()\n        target_link_options(AnamorphHardening INTERFACE\n            -Wl,--gc-sections')]
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp).resolve()
        src=root/'src'
        src.mkdir()
        (src/'sample.cpp').write_text('int main(int argc,char**) {return argc;}\n')
        (src/'CMakeLists.txt').write_text('''cmake_minimum_required(VERSION 3.22)
project(AppleLTO LANGUAGES CXX)
add_library(AnamorphHardening INTERFACE)
if(FORM STREQUAL "explicit")
'''+block+'''
else()
    target_link_options(AnamorphHardening INTERFACE -Wl,-dead_strip)
endif()
add_executable(Sample sample.cpp)
target_compile_options(Sample PRIVATE -flto -g)
target_link_options(Sample PRIVATE -flto -g)
target_link_libraries(Sample PRIVATE AnamorphHardening)
''')
        for i,(mode,arch) in enumerate([('explicit',['arm64','x86_64']),('default',['arm64','x86_64']),('default',[])]):
            trial(root/('tree, path '+str(i)),src,mode,arch)

if __name__=='__main__':main()
