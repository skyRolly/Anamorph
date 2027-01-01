"""Exercise the actual candidate paths in a disposable build with no uploads of executables."""
import sys
from pathlib import Path
import json, shutil, shlex, tempfile, os, subprocess

sys.path.insert(0, str(Path(__file__).resolve().parent))
from measure import (ARCH, BUILD, FORMATS, HERE, PROBE, SRC, audit, check_driver,
                     describe_objects, emit, generated_command, out, process,
                     read_images, require, setup, sha)
import check_macos_lto as gate


def shared(cmd, dest, old):
    trial = []
    i = 0
    selected = []
    while i < len(cmd):
        if cmd[i].startswith('-Xarch_') and cmd[i+1].startswith('-Wl,-object_path_lto,'):
            selected.append(cmd[i])
            if len(selected) == 1:
                trial.append('-Wl,-object_path_lto,' + str(old))
            i += 2
        else:
            trial.append(cmd[i])
            i += 1
    require(sorted(selected) == sorted('-Xarch_'+cpu for cpu in ARCH), 'driver pair')
    trial[trial.index('-o')+1] = str(dest)
    return trial


def verify_entries(stage, capture, intent=None):
    p = process(sys.executable, '-B', HERE/'check_macos_lto.py', '--verify', stage, capture,
                wd=HERE, allow=True)
    emit('verify', code=p.returncode, intent=intent, lines=p.stdout.decode(errors='replace'),
         stderr=p.stderr.decode(errors='replace')[-1800:])
    if intent is not None:
        require(p.returncode and intent.encode() in p.stderr, 'wrong omission signature')
    else:
        require(p.returncode == 0 and p.stdout.count(b'"locations":') == 6,'candidate locations')


def stage_all(rows, dsym, stage):
    for fmt, (path, images, cmd) in rows.items():
        app, debug = audit.MAC[fmt]
        dest = stage / 'Anamorph-macOS' / app
        dest.parent.mkdir(parents=True)
        syms = stage / 'Anamorph-macOS-debug' / Path(debug).parts[0]
        syms.parent.mkdir(parents=True,exist_ok=True)
        p = process(dsym,path,'-o',syms,wd=HERE)
        shutil.copy2(path,dest)
        process('strip','-x',dest)
        process('codesign','--force','--sign','-',dest)
        emit('extract',fmt=fmt,warnings=p.stderr.decode(errors='replace')[:450],
             dwarf=sha((stage/'Anamorph-macOS-debug'/debug).read_bytes()),
             stripped=sha(dest.read_bytes()))


def dumps(shared_dir):
    target='AnamorphDspDump'
    recipes=out('ninja','-t','commands',target).splitlines()
    row,=[shlex.split(r) for r in recipes if 'object_path_lto' in r and 'AnamorphDspDump_artefacts/Release/AnamorphDspDump' in r]
    command=row[row.index('&&')+1:]
    command=command[:command.index('&&')]
    candidate=(BUILD/command[command.index('-o')+1]).resolve()
    dest=PROBE/'AnamorphDspDump'
    process(*shared(command,dest,shared_dir))
    for args in ([],['--transitions']):
        for executable in (dest,candidate):
            process(executable,*args,'--self-check')
        a,b=[process(x,*args).stdout for x in (dest,candidate)]
        require(a==b and len(a)>150,'DSP dump not identical')
        emit('arm64-dump',args=args,old=sha(dest.read_bytes()),new=sha(candidate.read_bytes()),
             stdout=sha(a),lines=a.decode(errors='replace').splitlines())


def main():
    # The checker lives in the diagnostic checkout, while its unchanged
    # imports live in the pinned product checkout alongside the real script.
    os.environ['PYTHONPATH']=str(SRC/'scripts')
    dw,dsym=setup()
    work=PROBE/'old-objects'
    work.mkdir()
    targets=['Anamorph_'+suffix for suffix in FORMATS.values()]
    targets.append('AnamorphDspDump')
    p=process('cmake','--build',BUILD,'--config','Release','--parallel','3','--verbose','--target',*targets,limit=2700)
    emit('build',command_sha=sha(p.stdout),targets=targets)
    clean=gate.capture(BUILD)
    emit('clean',receipt=clean)
    rows={}
    for fmt,suffix in FORMATS.items():
        cmd=generated_command(fmt,'Anamorph_'+suffix)
        path=(BUILD/cmd[cmd.index('-o')+1]).resolve()
        check_driver(cmd,{cpu:Path(clean[fmt+'/'+cpu]['path']) for cpu in ARCH})
        im=read_images(path,fmt)
        rows[fmt]=(path,im,cmd)
        dest=PROBE/'previous'/fmt/path.name
        dest.parent.mkdir(parents=True)
        previous=shared(cmd,dest,work)
        process(*previous)
        was=read_images(dest,fmt)
        for a in ARCH:
            require(im[a]['text']==was[a]['text'],'different code section')
            emit('text',fmt=fmt,arch=a,old=was[a]['text'],new=im[a]['text'],
                 old_uuid=was[a]['uuid'],new_uuid=im[a]['uuid'])
    dumps(work)
    # Force only this owned build's AU link to execute a second time.
    rows['au'][0].unlink()
    p=process('cmake','--build',BUILD,'--config','Release','--target','Anamorph_AU','--verbose')
    after=gate.capture(BUILD)
    for key,row in clean.items():
        if key.startswith('au/'):
            require(row['retained']!=after[key]['retained'],'AU did not relink')
            require(row['text']==after[key]['text'],'AU relink changed text')
        else:
            require(row==after[key],'unrelated link disturbed '+key)
    emit('one-affected-target',receipt=after,command_sha=sha(p.stdout))
    stage=PROBE/'staged'
    capture=PROBE/'receipt.json'
    process(sys.executable,'-B',HERE/'check_macos_lto.py','--capture',BUILD,capture,wd=HERE)
    require(json.loads(capture.read_text())==after,'CLI capture')
    stage_all(rows,dsym,stage)
    verify_entries(stage,capture)
    obj=Path(after['vst3/arm64']['path'])
    old=PROBE/'saved-obj'
    obj.rename(old)
    try:
        verify_entries(stage,capture,'missing or indirect')
        shutil.copyfile(after['vst3/x86_64']['path'],obj)
        stamp=old.stat().st_mtime_ns
        os.utime(obj,ns=(stamp,stamp))
        verify_entries(stage,capture,'wrong object CPU/type')
        shutil.copyfile(after['standalone/arm64']['path'],obj)
        os.utime(obj,ns=(stamp,stamp))
        verify_entries(stage,capture,'object changed since capture')
    finally:
        old.replace(obj)
    verify_entries(stage,capture)
    emit('qualification-complete',receipt=sha(capture.read_bytes()))


if __name__=='__main__':
    main()
