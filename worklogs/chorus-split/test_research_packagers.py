#!/usr/bin/env python3
"""Isolated safety checks for the two research archive exporters."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

SOURCE = Path(__file__).resolve().parents[1]


def invoke(script, archive, inputs=None):
    command = [sys.executable, str(script), str(archive)]
    if inputs is not None:
        command += ['--inputs-zip', str(inputs)]
    return subprocess.run(command, capture_output=True, text=True)


def fixture(root):
    logs = root / 'worklogs'
    for name in ('chorus-reference-v0', 'chorus-reference-v2'):
        dest = logs / name
        dest.mkdir(parents=True)
        shutil.copy2(SOURCE / name / 'package_research.py', dest / 'package_research.py')
        (dest / 'source.py').write_text('research source\n')
        (dest / 'SHA256SUMS.txt').write_text('original manifest\n')
    for name in ('CHORUS_REFERENCE_SYSTEM_IDENTIFICATION.md', 'CHORUS_REFERENCE_V1_V2_INVESTIGATION.md'):
        (logs / name).write_text('report\n')
    decisions = root / 'docs' / 'architecture' / 'design-decisions'
    decisions.mkdir(parents=True)
    for name in ('ADR-0003-oversampling-strategy.md', 'ADR-0077-chorus-temporal-fusion-voicing.md',
                 'ADR-0078-nonshipping-dsp-experiment-governance.md', 'ADR-0079-reference-inspired-chorus-research.md'):
        (decisions / name).write_text('decision\n')
    policies = root / 'docs' / 'policies'
    policies.mkdir(parents=True)
    for name in ('AI_AGENT_POLICY.md', 'DSP_POLICY.md', 'REALTIME_AUDIO_POLICY.md', 'THREADING_POLICY.md',
                 'ARCHITECTURE_REVIEW_GATE.md', 'COMPATIBILITY_POLICY.md', 'ADR_POLICY.md', 'TESTING_POLICY.md'):
        (policies / name).write_text('policy\n')
    inputs = root / 'inputs.zip'
    with zipfile.ZipFile(inputs, 'w') as z:
        z.writestr('stimulus.txt', 'input')
    return inputs


def main():
    for version in ('v0', 'v2'):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inputs = fixture(root)
            folder = root / 'worklogs' / ('chorus-reference-' + version)
            script = folder / 'package_research.py'
            argument = inputs if version == 'v2' else None
            manifest = folder / 'SHA256SUMS.txt'
            source = folder / 'source.py'
            before_source, before_manifest = source.read_bytes(), manifest.read_bytes()
            aliases = [source]
            hardlink = root / 'hardlink.py'
            os.link(source, hardlink)
            aliases.append(hardlink)
            symlink = root / 'symlink.py'
            symlink.symlink_to(source)
            aliases.append(symlink)
            for destination in aliases:
                result = invoke(script, destination, argument)
                assert result.returncode != 0, (version, destination, result.stdout, result.stderr)
                assert source.read_bytes() == before_source and manifest.read_bytes() == before_manifest
            if version == 'v2':
                result = invoke(script, inputs, inputs)
                assert result.returncode != 0 and manifest.read_bytes() == before_manifest
                missing = root / 'docs' / 'policies' / 'DSP_POLICY.md'
            else:
                missing = root / 'worklogs' / 'CHORUS_REFERENCE_SYSTEM_IDENTIFICATION.md'
            missing.unlink()
            destination = folder / 'bundle.zip'
            result = invoke(script, destination, argument)
            assert result.returncode != 0 and not destination.exists() and manifest.read_bytes() == before_manifest
            missing.write_text('restored\n')
            for _ in range(2):
                result = invoke(script, destination, argument)
                assert result.returncode == 0, (version, result.stdout, result.stderr)
                with zipfile.ZipFile(destination) as archive:
                    assert archive.testzip() is None
                    assert not any(n.endswith('/bundle.zip') for n in archive.namelist())
            assert source.read_bytes() == before_source
            print(version, 'PASS: file/alias collision, missing input, output replacement and self-exclusion')


if __name__ == '__main__':
    main()
