"""Use the original scripts with inert payloads, no product build or installation."""
from pathlib import Path
import hashlib
import json
import os
import platform
import plistlib
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial import require,emit,call,sha,NAME,HERE
from shapes import inno,mac,swap

BASE='555518104f02cfb8a5a0090a048792ba24354c81'
VERSION='0.11.1'
WIN='packaging/windows/Anamorph.iss'
MAC='packaging/macos/build-pkg.sh'
SOURCE={
    'CMakeLists.txt':'1547a240fc0514ba800196cedc3f36709e9301668b0563ac8f3f564f401f4a84',
    WIN:'28a0fac4970688dfa416263c371fc62dc631bb845c371199e0ca143b81a7be1f',
    MAC:'b5e78e5e54bc9f36d6f34c2d80ef7f38f7128a5acf15860d6768b767c34887ab',
    'resources/icons/windows/Anamorph.ico':'17c2f958e07de4d0e1bcfd8d6e67f1e254368b7ea11764e12eca8da2742fbdf1',
    'scripts/check-product-identity.py':'f8e2ee01e971140c54cab0ae9d28dd9bf75b0845f2e53ccec4e67aad04d97aef',
}
# Dollar-free ASCII, multiline, wrapped text with both head and tail markers.
TEXT=(b'ANAMORPH-TEST-ONLY\n'+
      b''.join(('Line %03d. This is an inert test. It grants no rights. No installation.\n'%i).encode()
               for i in range(1,92))+b'END-OF-OBSERVATION\n')

def copy_at(repo,work):
    for rel,digest in SOURCE.items():
        b=call(['git','-C',repo,'show',BASE+':'+rel]).stdout
        require(sha(b)==digest,'pinned blob '+rel)
        dest=work/rel
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(b)
    emit(base=BASE,source=SOURCE,marker_sha=sha(TEXT),marker_bytes=len(TEXT))

def windows_witness(s):
    # Compile the original privilege and path configuration separately. Only run
    # a lowest-privilege, distinct, non-installing disposable dialog.
    s=swap(s,'PrivilegesRequired=admin','PrivilegesRequired=lowest\nUninstallable=no\nUsePreviousAppDir=no')
    s=swap(s,'AppId={{D1E3D8F8-C9CE-415C-AC73-A6AA842987BD}','AppId=DisposableWizardCheck')
    s=swap(s,r'DefaultDirName={autopf}\Anamorph',r'DefaultDirName={tmp}\DisposableWizardCheck')
    f=(HERE/'fixture.iss').read_text(encoding='utf-8')
    probe=f[f.index('procedure CancelButtonClick'):]
    probe=swap(probe,'procedure CurPageChanged','procedure SeePage')
    probe=swap(probe,"if Pos('ANAMORPH-TEST-ONLY', WizardForm.LicenseMemo.Lines.Text) > 0 then",
               """if (Pos('ANAMORPH-TEST-ONLY', WizardForm.LicenseMemo.Lines.Text) > 0)
       and (Pos('END-OF-OBSERVATION', WizardForm.LicenseMemo.Lines.Text) > 0) then""")
    probe=swap(probe,"  else if CurPageID = wpReady then\n    Log('OBS:ready')",
        """  else if CurPageID = wpSelectComponents then
  begin
    Log('OBS:components');
    PostMessage(WizardForm.NextButton.Handle, $00F5, 0, 0);
    Exit;
  end
  else if CurPageID = DestPage.ID then
  begin
    if DestPage.Edits[0].Enabled then Log('OBS:path-vst3');
    if DestPage.Edits[1].Enabled then Log('OBS:path-standalone');
  end""")
    s=swap(s,'procedure CurPageChanged',probe+'\nprocedure CurPageChanged')
    return swap(s,'  end;\nend;\n\nfunction NextButtonClick',
                  '  end;\n  SeePage(CurPageID);\nend;\n\nfunction NextButtonClick')

def windows(work):
    iscc=Path(os.environ['ProgramFiles(x86)'])/'Inno Setup 6/ISCC.exe'
    src=work/WIN
    sample=inno(src.read_bytes().decode('utf-8'),sha(TEXT))
    expected={
        'CompileOnly':'d9d91cd1c547912a1908018f6b9344940752d34c71c29ee5126331712f7d97fd',
        'Wizard':'e8669d4d722f8cfd2aa9928da19513a1b7477b44340390875f8659f49dbc62df',
    }
    prior=inno(src.read_bytes().decode('cp1252'),sha(TEXT))
    require(sha(prior.encode())=='e7104e177e0fc37afb79b932055bc513441041565a2a1cc7cb377310c0635019',
            'did not reproduce previous input')
    def executable_lines(text):
        return [l for l in text.splitlines() if not l.strip().startswith((';','//'))]
    require(executable_lines(prior)==executable_lines(sample) and sha(prior.encode())!=expected['CompileOnly'],
            'unexpected code change')
    diffs=sum(x!=y for x,y in zip(prior.splitlines(),sample.splitlines()))
    require(diffs==5 and len(prior.splitlines())==len(sample.splitlines()),'unexpected line count')
    emit(case='locale-control',reconstructed=sha(prior.encode()),changed_comments=diffs,active_lines_identical=True)
    (src.parent/NAME).write_bytes(TEXT)
    stage=work/'inert payload'
    bundle=stage/'Anamorph.vst3'
    bundle.mkdir(parents=True)
    (bundle/'inert.txt').write_bytes(b'No plug-in here.')
    (stage/'Anamorph.exe').write_bytes(b'Not an executable.')
    def build(s,label):
        src.write_bytes(s.encode('utf-8'))
        require(sha(src.read_bytes())==expected[label], 'unexpected source bytes '+label)
        p=call([iscc,'/DAppVersion='+VERSION,'/DStagingDir='+str(stage),'/O'+str(work),
                '/F'+label,src])
        exe=work/(label+'.exe')
        emit(case=label,script=sha(src.read_bytes()),code=p.returncode,
             compiler=sha(iscc.read_bytes()),exe_sha=sha(exe.read_bytes()))
        return exe
    build(sample,'CompileOnly')
    exe=build(windows_witness(sample),'Wizard')
    for case in ('cancel','vst3','standalone','both'):
        selection={'both':'vst3,standalone','cancel':'vst3,standalone'}.get(case,case)
        log=work/(case+'.log')
        args=[exe,'/NORESTART','/SP-','/LOG='+str(log),'/TYPE=custom','/COMPONENTS='+selection]
        if case!='cancel':args.append('/TrialCase=Advance')
        p=call(args,False)
        trace=[line.split('OBS:',1)[1] for line in log.read_text(encoding='utf-8-sig').splitlines()
               if 'OBS:' in line]
        emit(case=case,exit=p.returncode,observations=trace,log_sha=sha(log.read_bytes()))
        expected=['init-welcome','page','text','initial-closed','accept-enabled','decline-closed']
        if case!='cancel':
            expected+=['second-accept','components']+['path-'+c for c in selection.split(',')]
        require(p.returncode==2 and trace==expected,'page or destination sequence '+case)
    emit(result='Stock component and custom destination callbacks after the built-in page. Cancelled before installation.')

def apple(work):
    script=work/MAC
    script.write_bytes(mac(script.read_text(),sha(TEXT)).encode())
    (script.parent/NAME).write_bytes(TEXT)
    stage=work/'inert payload'
    for ext in ('vst3','component','app'):
        content=stage/('Anamorph.'+ext)/'Contents'
        (content/'MacOS').mkdir(parents=True)
        (content/'Info.plist').write_bytes(plistlib.dumps({
            'CFBundleIdentifier':'tech.rolly.anamorph','CFBundleVersion':'1',
            'CFBundleName':'Anamorph','CFBundleShortVersionString':VERSION,
            'CFBundlePackageType':'APPL' if ext=='app' else 'BNDL',
            'CFBundleExecutable':'Anamorph','CFBundleInfoDictionaryVersion':'6.0'}))
        binary=content/'MacOS'/'Anamorph'
        binary.write_bytes(b'#!/bin/sh\nexit 1\n')
        binary.chmod(0o755)
    package=work/'test-only.pkg'
    emit(case='packaging',script=sha(script.read_bytes()))
    result=call(['/bin/bash',script,stage,VERSION,package])
    expanded=work/'observations'
    call(['pkgutil','--expand',package,expanded])
    distribution=ET.parse(expanded/'Distribution').getroot()
    choices=[(c.get('id'),c.get('start_selected')) for c in distribution.findall('./choice')]
    entries=[item.attrib for item in distribution.findall('./license')]
    data=(expanded/'Resources'/NAME).read_bytes()
    emit(case='metadata',code=result.returncode,check_output_sha=sha(result.stdout),
         choices=choices,refs=entries,package_sha=sha(package.read_bytes()),resource=sha(data))
    require(data==TEXT and entries==[{'file':NAME,'mime-type':'text/plain'}],
            'wrong embedded resource')
    require(choices==[(suffix,'true') for suffix in ('vst3','au','app')],'changed components')
    emit(result='All three component checks with inert bundles. No installation or GUI observations.')

if __name__=='__main__':
    emit(sha=os.environ['GITHUB_SHA'],run=os.environ['GITHUB_RUN_ID'],attempt=os.environ['GITHUB_RUN_ATTEMPT'],
         system=platform.system(),release=platform.release(),arch=platform.machine(),
         image=os.getenv('ImageVersion'),observer=sha(Path(__file__).read_bytes()),adapter=sha((HERE/'shapes.py').read_bytes()))
    with tempfile.TemporaryDirectory(dir=os.environ['RUNNER_TEMP'],prefix='layout review ') as tmp:
        work=Path(tmp)
        copy_at(HERE/'reference',work)
        {'win32':windows,'darwin':apple}[sys.platform](work)
