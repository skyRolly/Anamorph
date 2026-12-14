#!/usr/bin/env python3
"""Bounded JUCE 9.0.7 production-object attribution evidence; no DSP tests."""
from __future__ import annotations
import argparse, hashlib, json, os, platform, re, shutil, subprocess, sys
from pathlib import Path

CHECKS = {
 'FLAC': ('juce_audio_formats_flac_2.c', r'FLAC__stream_decoder_init_stream'),
 'Ogg': ('juce_audio_formats_ogg.c', r'ogg_sync_init'),
 'Vorbis': ('juce_audio_formats_vorbis.c', r'vorbis_synthesis'),
 'JPEG': ('juce_graphics_libjpg_1.c', r'jcopy_block_row'),
 'PNG': ('juce_graphics_libpng.c', r'png_create_read_struct'),
 'SheenBidi': ('juce_graphics_Sheenbidi.c', r'SBAlgorithmCreate'),
 'HarfBuzz': ('juce_graphics_Harfbuzz.cpp', r'hb_buffer_create'),
 'LunaSVG': ('juce_graphics.cpp', r'lunasvg'),
 'PlutoVG': ('juce_graphics_lunasvg.c', r'juce_plutovg_canvas_create'),
 'PlutoVG FreeType': ('juce_graphics_lunasvg.c', r'PVG_FT_'),
 'PlutoVG stb': ('juce_graphics_lunasvg.c', r'stbtt_|stbi_'),
 'zlib': ('juce_core_zlib.c', r'deflateInit2_'),
}

def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for x in iter(lambda:f.read(1024*1024),b''): h.update(x)
 return h.hexdigest()

def run(args):
 try:
  p=subprocess.run([str(x) for x in args],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=180,check=False)
  return p.returncode,p.stdout.decode('utf-8',errors='replace')
 except (OSError,subprocess.TimeoutExpired) as e: return None,repr(e)

def main():
 ap=argparse.ArgumentParser(); ap.add_argument('--platform',choices=('macos','windows'),required=True);ap.add_argument('--build',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
 a.out.mkdir(parents=True,exist_ok=True); build=a.build.resolve()
 entries=[p for p in build.rglob('*') if p.is_file() and p.suffix.lower() in ('.o','.obj') and 'anamorph.dir' in str(p).lower()]
 roots=[p for p in build.glob('juce-*/juce-src/anamorph-effective-juce.txt')]
 if len(roots)!=1: raise SystemExit(f'expected one effective JUCE receipt, found {len(roots)}')
 effective=roots[0].read_text().splitlines()
 if len(effective)!=3 or effective[0]!='ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a': raise SystemExit('wrong JUCE identity')
 rev=run(['git','rev-parse','HEAD']); tree=run(['git','rev-parse','HEAD^{tree}'])
 receipt={'source':rev[1].strip(),'tree':tree[1].strip(),'build':str(build),'platform':a.platform,'host':platform.platform(),'machine':platform.machine(),'run_id':os.getenv('GITHUB_RUN_ID'),'run_attempt':os.getenv('GITHUB_RUN_ATTEMPT'),'image':os.getenv('ImageVersion'),'effective_juce':effective,'objects_found':len(entries),'checks':{},'limitations':[]}
 (a.out/'object-paths.txt').write_text('\n'.join(sorted(str(p) for p in entries))+'\n')
 wrappers=[p for p in build.rglob('*') if p.is_file() and p.suffix.lower() in ('.o','.obj') and re.search(r'juce_audio_plugin_client_(VST3|AU)',p.name,re.I)]
 receipt['format_wrapper_objects']=[{'path':str(p),'sha256':sha(p)} for p in wrappers]
 binaries=[p for p in build.rglob('*') if p.is_file() and ('Anamorph_artefacts' in str(p)) and (p.name in ('Anamorph','Anamorph.exe','Anamorph.vst3'))]
 receipt['product_binaries']=[{'path':str(p),'sha256':sha(p)} for p in binaries]

 if a.platform=='windows':
  programfiles=os.environ.get('ProgramFiles(x86)','C:/Program Files (x86)')
  vswhere=Path(programfiles)/'Microsoft Visual Studio/Installer/vswhere.exe'
  code,vs=run([vswhere,'-latest','-products','*','-requires','Microsoft.VisualStudio.Component.VC.Tools.x86.x64','-property','installationPath'])
  tools=sorted((Path(vs.strip())/'VC/Tools/MSVC').glob('*/bin/Hostx64/x64/dumpbin.exe')) if code==0 else []
  if not tools: raise SystemExit('MSVC dumpbin unavailable')
  dumpbin=tools[-1];receipt['dumpbin']=str(dumpbin)
  libraries=[p for p in build.rglob('*SharedCode.lib') if 'Release' in str(p)]
  receipt['libraries']=[{'path':str(p),'sha256':sha(p)} for p in libraries]
  outputs=[]
  for i,lib in enumerate(libraries):
   rc,text=run([dumpbin,'/linkermember:1',lib]);(a.out/f'archive-symbols-{i}.txt').write_text(text)
   outputs.append(text if rc==0 else '');receipt.setdefault('archive_exit',[]).append(rc)
  archive='\n'.join(outputs)
  receipt['limitations'].append('MSVC /GL objects may not expose /symbols; archive-index matches are supplemental and do not prove final linked contents.')
 else:
  dumpbin=None;archive=''
 for label,(stem,pattern) in CHECKS.items():
  expected = (stem.lower()+'.o') if a.platform=='macos' else (Path(stem).stem.lower()+'.obj')
  found=[p for p in entries if p.name.lower() == expected]
  item={'objects':[{'path':str(p),'sha256':sha(p)} for p in found],'results':[]}
  if len(found)!=1: item['status']='BLOCKED: expected one production object'
  else:
   obj=found[0]
   if a.platform=='macos':
    for arch in ('arm64','x86_64'):
     rc,text=run(['nm','-arch',arch,'-U',obj]);(a.out/f'{stem}-{arch}.nm.txt').write_text(text)
     item['results'].append({'arch':arch,'exit':rc,'matched':bool(re.search(pattern,text))})
    item['status']='PASS' if all(x['exit']==0 and x['matched'] for x in item['results']) else 'BLOCKED: missing symbol or nm failure'
   else:
    rc,text=run([dumpbin,'/symbols',obj]);(a.out/f'{stem}.dumpbin.txt').write_text(text)
    item['results'].append({'tool':'dumpbin /symbols','exit':rc,'matched':bool(re.search(pattern,text,re.I))})
    item['archive_match']=bool(re.search(pattern,archive,re.I))
    item['status']='PASS per-object symbol' if rc==0 and re.search(pattern,text,re.I) else ('PARTIAL archive-index only' if item['archive_match'] else 'BLOCKED: no symbol proof')
  receipt['checks'][label]=item
 disabled=[]
 for p in entries:
  if re.search(r'(juce_graphics_libwebp|juce_audio_formats_opus)',p.name,re.I): disabled.append(p)
 receipt['disabled_objects']=[{'path':str(p),'sha256':sha(p)} for p in disabled]
 if a.platform=='macos':
  bad=[]
  allowed={'juce_audioFormatsOpusPlaceholder','juce_audioFormatsOpusfilePlaceholder'}
  for p in disabled:
   for arch in ('arm64','x86_64'):
    rc,text=run(['nm','-arch',arch,'-U','-j',p]);name=f'disabled-{p.name}-{arch}.txt';(a.out/name).write_text(text)
    names=[x.strip().lstrip('_') for x in text.splitlines() if x.strip() and not x.endswith(':')]
    unexpected=[x for x in names if x not in allowed]
    if rc!=0 or unexpected: bad.append({'object':str(p),'arch':arch,'exit':rc,'unexpected':unexpected[:20]})
  receipt['disabled_symbol_result']='PASS' if disabled and not bad else 'BLOCKED';receipt['disabled_symbol_bad']=bad
 else:
  receipt['disabled_symbol_result']='PARTIAL: require per-object or final-link proof'
 for key in ('JUCE_USE_MP3AUDIOFORMAT','JUCE_USE_OPUS','JUCE_USE_WEBP'):
  lines=[]
  for f in (a.out/'build.log',a.out/'commands.txt'):
   if f.exists():
    lines += [x for x in f.read_text(errors='replace').splitlines() if key in x]
  receipt.setdefault('build_definition_lines',{})[key]={'lines':len(lines),'matching_zero':sum(bool(re.search(key+r'(=|#)0',x)) for x in lines)}
 receipt['status']='PARTIAL' if any(not x['status'].startswith('PASS') for x in receipt['checks'].values()) or receipt['disabled_symbol_result']!='PASS' else 'BOUNDED PASS'
 (a.out/'report.json').write_text(json.dumps(receipt,indent=2)+'\n')
 print(json.dumps(receipt,indent=2));return 0
if __name__=='__main__': sys.exit(main())
