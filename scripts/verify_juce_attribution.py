#!/usr/bin/env python3
"""Compare selected NOTICE text to the pinned JUCE source; not legal advice."""
from __future__ import annotations
import argparse
from pathlib import Path
import subprocess
import sys

PIN = 'ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a'
PATHS = {
    'apache_sheen': 'modules/juce_graphics/unicode/sheenbidi/LICENSE',
    'apache_au': 'modules/juce_audio_plugin_client/AU/AudioUnitSDK/LICENSE.txt',
    'harfbuzz': 'modules/juce_graphics/fonts/harfbuzz/COPYING',
    'gl': 'modules/juce_opengl/opengl/juce_gl.h',
    'png': 'modules/juce_graphics/image_formats/pnglib/LICENSE',
    'zlib': 'modules/juce_core/zip/zlib/LICENSE',
    'flac': 'modules/juce_audio_formats/codecs/flac/Flac Licence.txt',
    'ogg': 'modules/juce_audio_formats/codecs/ogg/COPYING',
    'vorbis': 'modules/juce_audio_formats/codecs/vorbis/COPYING',
    'vst': 'modules/juce_audio_processors_headless/format_types/VST3_SDK/LICENSE.txt',
}


def normalize(text: str) -> str:
    return ' '.join(text.split())


def inspect(notice: str, source: dict[str, str]) -> list[str]:
    failures = []
    def contains(label: str, text: str) -> None:
        if not text.strip() or normalize(text) not in normalize(notice):
            failures.append(label)

    if source['apache_sheen'] != source['apache_au']:
        failures.append('Apache source copies differ')
    contains('Apache 2.0 full text', source['apache_sheen'])
    contains('HarfBuzz full COPYING', source['harfbuzz'])
    contains('PNG full LICENSE', source['png'])
    contains('zlib full LICENSE', source['zlib'])
    try:
        gl = source['gl'].split('// BEGIN_GLEW_LICENSE', 1)[1].split('*/', 1)[0].split('/*', 1)[1]
    except IndexError:
        failures.append('OpenGL license markers')
    else:
        contains('OpenGL license block', gl)
    flac = source['flac'].splitlines()
    contains('FLAC copyright and license', '\n'.join(flac[1:]))
    ogg = source['ogg'].splitlines()
    contains('Ogg copyright', ogg[0] if ogg else '')
    contains('Ogg license body', '\n'.join(ogg[1:]))
    contains('Vorbis copyright and license', source['vorbis'])
    vst = source['vst'].splitlines()
    contains('VST3 MIT license', '\n'.join(x for x in vst if not x.lstrip().startswith('//-')))
    contains('IJG acknowledgement', 'This software is based in part on the work of the Independent JPEG Group.')
    contains('FreeType credit', 'This software is based in part on the work of the FreeType Team.')
    return failures


def self_test() -> None:
    source = {k: f'fixture-{k}' for k in PATHS}
    source['apache_au'] = source['apache_sheen']
    source['gl'] = '// BEGIN_GLEW_LICENSE\n/* fixture-opengl */\n// END_GLEW_LICENSE'
    source['flac'] = 'FLAC heading\nfixture-flac-body'
    source['ogg'] = 'fixture-ogg-copyright\nfixture-ogg-body'
    source['vst'] = '//-----\nfixture-vst\n//-----'
    pieces = [source['apache_sheen'], source['harfbuzz'], source['png'], source['zlib'],
              'fixture-opengl', 'fixture-flac-body', source['ogg'], source['vorbis'],
              'fixture-vst', 'This software is based in part on the work of the Independent JPEG Group.',
              'This software is based in part on the work of the FreeType Team.']
    notice = '\n'.join(pieces)
    if inspect(notice, source):
        raise SystemExit('attribution self-test: valid fixture failed')
    for token in pieces:
        if not inspect(notice.replace(token, '', 1), source):
            raise SystemExit(f'attribution self-test: omission not detected: {token}')
    changed = dict(source); changed['apache_au'] = 'different Apache copy'
    if 'Apache source copies differ' not in inspect(notice, changed):
        raise SystemExit('attribution self-test: differing Apache copies accepted')
    print(f'verify-juce-attribution: self-test passed ({len(pieces)} omissions and differing Apache copies)')


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--self-test', action='store_true')
    ap.add_argument('--juce', type=Path)
    ap.add_argument('--notice', type=Path, default=Path('NOTICE'))
    a = ap.parse_args()
    if a.self_test:
        self_test()
    if a.juce:
        root = a.juce.resolve(strict=True)
        head = subprocess.run(['git', '-C', str(root), 'rev-parse', 'HEAD'], capture_output=True, text=True, check=True).stdout.strip()
        status = subprocess.run(['git', '-C', str(root), 'status', '--porcelain=v1'], capture_output=True, text=True, check=True).stdout
        if head != PIN or status:
            raise SystemExit('JUCE checkout is not the clean pinned 9.0.7 commit')
        source = {name: (root / path).read_text(encoding='utf-8') for name, path in PATHS.items()}
        failures = inspect(a.notice.read_text(encoding='utf-8'), source)
        if failures:
            print('verify-juce-attribution: missing or mismatched:', ', '.join(failures), file=sys.stderr)
            return 1
        print(f'verify-juce-attribution: selected notice texts match clean JUCE {PIN}; legal and platform review remain separate')
    if not a.self_test and not a.juce:
        ap.error('supply --self-test and/or --juce')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
