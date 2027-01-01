"""Isolated checks with the two installer tools already used in CI."""
from pathlib import Path
import datetime
import hashlib
import json
import os
import platform
import plistlib
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

HERE=Path(__file__).resolve().parent
MARKER=b'ANAMORPH-TEST-ONLY\n\nNo agreement or installation. Inert local sample.\n'
NAME='Anamorph-EULA.txt'
def sha(b):
    return hashlib.sha256(b).hexdigest()
def require(ok,case):
    if not ok:
        raise RuntimeError(case)
def emit(**facts):
    facts['utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
    print("OBS "+json.dumps(facts,sort_keys=True),flush=True)
def call(args,success=True):
    p=subprocess.run(args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=65)
    if success and p.returncode:
        raise RuntimeError(str(args[0])+' '+p.stdout.decode(errors='replace')[-1500:])
    return p

def windows(work):
    iscc=Path(os.environ['ProgramFiles(x86)'])/'Inno Setup 6'/'ISCC.exe'
    emit(compiler_sha=sha(iscc.read_bytes()))
    iss=work/'sample.iss'
    sample=(HERE/'fixture.iss').read_text().replace('@DIGEST@',sha(MARKER))
    rule='LicenseFile={#SourcePath}'+NAME
    require(sample.count(rule)==1,'unexpected marker count')
    def compile_case(source):
        iss.write_text(source,encoding='ascii')
        return call([iscc,"/O"+str(work),iss],False)
    text=work/NAME
    text.write_bytes(MARKER)
    good=compile_case(sample)
    print(good.stdout.decode(errors='replace')[:900],flush=True)
    require(good.returncode==0,'fixture compilation')
    exe=work/'Check.exe'
    def launch(label,switches):
        log=work/(label+'.log')
        result=call([exe,'/NORESTART','/SP-','/LOG='+str(log),*switches],False)
        lines=log.read_text(encoding='utf-8-sig',errors='replace').splitlines() if log.exists() else []
        observations=[x[x.index('OBS:'):] for x in lines if 'OBS:' in x]
        refused=any('An interactive licence decision is required.' in line for line in lines)
        emit(case=label,exe_sha=sha(exe.read_bytes()),exit=result.returncode,
             observations=observations,silent_refused=refused,
             log_digest=sha(log.read_bytes()) if log.exists() else None)
        require('OBS:unexpected-install' not in observations,'unexpected installation')
        if '/SUPPRESSMSGBOXES' in switches:
            require(refused and result.returncode==1 and not observations,'silent path unexpectedly available')
        else:
            require(result.returncode==2,'expected cancellation before installing')
        return observations
    for switch in ('/SILENT','/VERYSILENT'):
        launch(switch[1:], [switch,'/SUPPRESSMSGBOXES'])
    live=launch('original-page',[])
    advance=launch('advance', ['/TrialCase=Advance'])
    text.write_bytes(MARKER+b'X')
    invalid=compile_case(sample)
    require(invalid.returncode and b'Missing or mismatched installer agreement' in invalid.stdout,'wrong text not detected')
    emit(case='text mutation',compiler_exit=invalid.returncode)
    text.write_bytes(MARKER)
    require(compile_case(sample.replace(rule,'')).returncode==0,'omission compilation')
    omission=launch('no-native-license-page',[])
    require(omission==['OBS:init-welcome','OBS:ready'],'missing page control not discriminating')
    require(live==['OBS:init-welcome','OBS:page','OBS:text','OBS:initial-closed','OBS:accept-enabled','OBS:decline-closed'],
            'unexpected built-in wizard observation')
    require(advance==live+['OBS:second-accept','OBS:ready'], 'fresh acceptance must advance to Ready')
    emit(result='native wizard controls only, no installation')

def mac(work):
    root=work/'placeholder';root.mkdir()
    (root/'fixture.txt').write_bytes(b'Inert test resource only.')
    resources=work/'licence';resources.mkdir()
    (resources/NAME).write_bytes(MARKER)
    ident='invalid.review.fixture'
    component=work/'Part.pkg'
    call(['pkgbuild','--root',root,'--identifier',ident,'--install-location',str(work/'unused'),component])
    include='<license file="Anamorph-EULA.txt" mime-type="text/plain"/>'
    def inspect(name,entry):
        xml=work/(name+'.xml')
        xml.write_text('''<?xml version="1.0" encoding="utf-8"?>
<installer-gui-script minSpecVersion="1">
<title>Inert local fixture</title>
'''+entry+'''
<options customize="allow" require-scripts="false"/>
<domains enable_localSystem="true"/>
<choices-outline><line choice="item"/></choices-outline>
<choice id="item" title="Fixture" start_selected="true">
<pkg-ref id="invalid.review.fixture"/></choice>
<pkg-ref id="invalid.review.fixture">Part.pkg</pkg-ref>
</installer-gui-script>
''')
        pkg=work/(name+'.pkg')
        call(['productbuild','--resources',resources,'--distribution',xml,'--package-path',work,pkg])
        expanded=work/('inspect-'+name)
        call(['pkgutil','--expand',pkg,expanded])
        dist=(expanded/'Distribution').read_bytes()
        script=ET.fromstring(dist)
        rows=[el.attrib for el in script.findall('license')]
        payload=expanded/'Resources'/NAME
        match=payload.is_file() and payload.read_bytes()==MARKER
        emit(case=name,distribution=sha(dist),entries=rows,resource_exact=match,
             resource_sha=sha(payload.read_bytes()) if payload.is_file() else None,
             package_sha=sha(pkg.read_bytes()))
        require(script.find('choices-outline/line').get('choice')=='item','choice changed')
        return len(rows)==1 and rows[0].get('file')==NAME and rows[0].get('mime-type')=='text/plain' and match
    require(inspect('licensed',include),'missing page or text')
    require(not inspect('resource-only',''),'missing XML link not detected')
    (resources/NAME).write_bytes(MARKER[:-2])
    require(not inspect('changed-text',include),'wrong agreement not detected')
    require(not (work/'unused').exists(),'unexpected installation')
    emit(result='resource and Distribution only, no GUI or installation')

if __name__=='__main__':
    emit(sha=os.environ['GITHUB_SHA'],run=os.environ['GITHUB_RUN_ID'],attempt=os.environ['GITHUB_RUN_ATTEMPT'],
         system=platform.system(),release=platform.release(),arch=platform.machine(),
         image=os.getenv('ImageVersion'),marker_sha=sha(MARKER),observer_sha=sha(Path(__file__).read_bytes()))
    with tempfile.TemporaryDirectory(dir=os.environ['RUNNER_TEMP'],prefix='wizard check ') as tmp:
        {'win32':windows,'darwin':mac}[sys.platform](Path(tmp))
