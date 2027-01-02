#!/usr/bin/env python3
"""Actual VST3 installer entry points in disposable Linux filesystem roots."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parent.parent
STAGED = None
LEGACY_ARCHIVE = None
NAME = 'tech.rolly.anamorph'
DESKTOP = f'applications/{NAME}.desktop'
PNG = f'icons/hicolor/16x16/apps/{NAME}.png'
MANAGED = (DESKTOP, *(f'icons/hicolor/{size}x{size}/apps/{NAME}.png'
                      for size in (16, 24, 32, 48, 64, 128, 256, 512)),
           f'icons/hicolor/scalable/apps/{NAME}.svg')
MODULE = 'Contents/x86_64-linux/Anamorph.so'
R2 = (ROOT / 'EULA.md').read_text().split('```text\n', 1)[1].split('```', 1)[0]
REQUIRED_METHODS = (
    'test_each_install_needs_a_terminal_decision',
    'test_decline_preserves_installed_files_and_privileges',
    'test_unseen_or_changed_terms_cannot_install',
    'test_fresh_user_reinstall_and_repeated_uninstall',
    'test_system_user_coexistence_and_root_selection',
    'test_vst3_install_without_standalone_payload',
    'test_portable_payload_at_legacy_bin_path_is_kept',
    'test_legacy_upgrade_without_permission_repair',
    'test_legacy_uninstall_without_permission_repair',
    'test_unverified_legacy_resources_are_preserved',
    'test_plugin_swap_failure_and_kill_recover',
    'test_module_permission_failure_preserves_previous_plugin',
    'test_invalid_module_preserves_previous_plugin',
    'test_private_extract_system_install',
    'test_occupied_probe_preservation',
    'test_parked_and_unknown_scratch_preservation',
    'test_symlink_destinations_preserve_unrelated_files',
    'test_xdg_roots_and_missing_sources',
    'test_clean_archive_roundtrip',
    'test_legacy_preservation_guard_is_live',
)


def entry(script, mode, extra, reply, terminal):
    args = ['/bin/sh', '/package/' + script, *(['--' + mode] if mode else []), *extra]
    if script != 'install.sh':
        return args
    driver = (ROOT / 'tests/linux_install_terminal.py').read_text()
    return ['/usr/bin/python3', '-I', '-c', driver, terminal, reply, *args]


class InstallCase(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='anamorph-install-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.sandbox = self.root / 'sandbox'; self.sandbox.mkdir()
        self.home = self.sandbox / 'home'; self.home.mkdir()
        self.system_local = self.sandbox / 'system-local'; self.system_local.mkdir()
        self.system_vst = self.sandbox / 'system-vst'; self.system_vst.mkdir()
        self.package = self.root / 'package'
        if STAGED:
            shutil.copytree(STAGED, self.package)
        else:
            self.package.mkdir()
            for name in ('install.sh', 'uninstall.sh', 'INSTALL.txt'):
                shutil.copy2(ROOT / 'packaging/linux' / name, self.package / name)
            (self.package / 'Anamorph').write_bytes(b'\x7fELF portable fixture; never executed')
            (self.package / 'Anamorph').chmod(0o755)
            module = self.package / 'Anamorph.vst3' / MODULE
            # Inert ELF64 little-endian ET_DYN / EM_X86_64 header, never loaded.
            header = b'\x7fELF\x02\x01\x01'.ljust(16, b'\0') + b'\x03\0\x3e\0\x01\0\0\0'
            # One 64-byte section header at offset 64, so truncation is observable.
            header = header.ljust(40, b'\0') + (64).to_bytes(8, 'little')
            header = header.ljust(58, b'\0') + b'\x40\0\x01\0'
            module.parent.mkdir(parents=True)
            module.write_bytes(header.ljust(128, b'\0'))
            module.chmod(0o755)
        self.fault = self.root / 'fault'; self.fault.mkdir()
        self.control = self.sandbox / 'control'; self.control.mkdir()

    @property
    def data(self): return self.home / '.local/share'

    @property
    def plugin(self): return self.home / '.vst3/Anamorph.vst3'

    def invoke(self, script='install.sh', mode='user', root=False, xdg=None,
               fault=None, command=None, extra=(), reply='y\n', terminal='terminal'):
        uid = '0' if root else str(os.getuid())
        gid = '0' if root else str(os.getgid())
        argv = ['bwrap', '--unshare-user', '--uid', uid, '--gid', gid,
                '--unshare-pid', '--die-with-parent', '--cap-drop', 'ALL',
                '--ro-bind', '/usr/bin', '/usr/bin', '--ro-bind', '/usr/share', '/usr/share',
                '--ro-bind', '/etc', '/etc',
                '--symlink', 'usr/bin', '/bin', '--symlink', 'usr/lib', '/lib',
                '--ro-bind', '/lib64', '/lib64', '--proc', '/proc', '--dev', '/dev',
                '--tmpfs', '/tmp', '--bind', str(self.sandbox), '/sandbox',
                '--ro-bind', str(self.package), '/package', '--ro-bind', str(self.fault), '/fault-bin',
                '--bind', str(self.system_local), '/usr/local',
                '--bind', str(self.system_vst), '/usr/lib/vst3', '--chdir', '/tmp',
                '--setenv', 'HOME', '/sandbox/home', '--unsetenv', 'XDG_DATA_HOME',
                '--setenv', 'PATH', '/fault-bin:/usr/bin:/bin' if fault else '/usr/bin:/bin']
        for path in Path('/usr/lib').iterdir():
            if path.name != 'vst3': argv += ['--ro-bind', str(path), str(path)]
        if Path('/usr/libexec').exists(): argv += ['--ro-bind', '/usr/libexec', '/usr/libexec']
        if xdg is not None: argv += ['--setenv', 'XDG_DATA_HOME', xdg]
        if fault: argv += ['--setenv', 'ANAMORPH_FAULT', fault]
        argv += command or entry(script, mode, extra, reply, terminal)
        return subprocess.run(argv, capture_output=True, text=True, timeout=40)

    def good(self, **options):
        result = self.invoke(**options)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def bad(self, message=None, **options):
        result = self.invoke(**options)
        self.assertNotEqual(result.returncode, 0, 'unsafe operation succeeded')
        if message: self.assertIn(message, result.stdout + result.stderr)
        return result

    def seed_plugin(self, system=False):
        plugin = self.system_vst / 'Anamorph.vst3' if system else self.plugin
        module = plugin / MODULE; module.parent.mkdir(parents=True)
        module.write_bytes(b'previous plug-in'); return module

    def seed_legacy(self, data=None):
        data = data or self.data
        state = data / '.tech.rolly.anamorph'; state.mkdir(parents=True); state.chmod(0o700)
        (state / 'format-v1').mkdir(mode=0o700)
        receipt = ['tech.rolly.anamorph desktop resources v1']
        for relative in MANAGED:
            target = data / relative; target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(('old owned resource: ' + relative).encode())
            receipt.append(hashlib.sha256(target.read_bytes()).hexdigest() + '  ' + relative)
        (state / 'receipt').write_text('\n'.join(receipt) + '\n')
        return state

    def assert_legacy_preserved(self, data=None):
        data = data or self.data
        state = data / '.tech.rolly.anamorph'
        self.assertTrue(state.is_dir())
        self.assertEqual(state.stat().st_mode & 0o777, 0o700)
        self.assertTrue((state / 'format-v1').is_dir())
        receipt = ['tech.rolly.anamorph desktop resources v1']
        for relative in MANAGED:
            expected = ('old owned resource: ' + relative).encode()
            self.assertTrue((data / relative).is_file(), relative)
            self.assertEqual((data / relative).read_bytes(), expected)
            receipt.append(hashlib.sha256(expected).hexdigest() + '  ' + relative)
        self.assertEqual((state / 'receipt').read_text(), '\n'.join(receipt) + '\n')

    def assert_installed(self, system=False):
        plugin = self.system_vst / 'Anamorph.vst3' if system else self.plugin
        module = plugin / MODULE
        self.assertEqual(module.read_bytes(), (self.package / 'Anamorph.vst3' / MODULE).read_bytes())
        self.assertEqual(module.stat().st_mode & 0o777, 0o755)
        app = self.system_local / 'bin/Anamorph' if system else self.home / '.local/bin/Anamorph'
        self.assertFalse(app.exists())

    def assert_decision(self, result, mode):
        prompt = f'Accept the licence and install ({mode})? [y/N] '
        self.assertEqual(result.stdout.count(R2), 1)
        self.assertEqual(result.stdout.count(prompt), 1)
        self.assertIn(R2 + '\n' + prompt, result.stdout)

    def test_each_install_needs_a_terminal_decision(self):
        preview = self.good(command=['/bin/sh', '/package/install.sh', '--license'])
        self.assertEqual(preview.stdout, R2)
        self.assertFalse(self.plugin.parent.exists())
        for reply, mode in [('y\n', None), ('Y\n', 'user'), ('yes\n', 'user'), ('YeS\n', 'system')]:
            with self.subTest(reply=reply, mode=mode):
                system = mode == 'system'
                result = self.good(reply=reply, mode=mode, root=system)
                self.assert_decision(result, mode or 'user')
                self.assert_installed(system=system)
        removed = self.good(script='uninstall.sh')
        self.assertNotIn(R2, removed.stdout)
        self.assertFalse(self.plugin.exists())

    def test_decline_preserves_installed_files_and_privileges(self):
        user = self.seed_plugin()
        system = self.seed_plugin(system=True)
        self.fault_tool('sudo', 'touch /sandbox/control/elevated; exit 1')
        for reply, mode, root in [('\n', 'user', False), ('n\n', 'user', False),
                                  ('NO\n', 'system', False), ('\x04', 'system', True),
                                  ('yes \n', 'user', False), ('Yup\n', 'user', False),
                                  ('\x04', 'user', False)]:
            with self.subTest(reply=reply, mode=mode, root=root):
                result = self.bad(reply=reply, mode=mode, root=root, fault='deny', message='Cancelled.')
                self.assert_decision(result, mode)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(user.read_bytes(), b'previous plug-in')
                self.assertEqual(system.read_bytes(), b'previous plug-in')
                self.assertFalse((self.control / 'elevated').exists())
                self.assertFalse(list(self.sandbox.rglob('.anamorph-install-stage')))

    def test_unseen_or_changed_terms_cannot_install(self):
        for kind in ('pipe', 'hidden', 'separate'):
            with self.subTest(terminal=kind):
                self.bad(terminal=kind, message='same terminal')
                self.assertFalse(self.plugin.parent.exists())
        path = self.package / 'install.sh'
        original = path.read_text()
        self.assertIn(R2, original)
        path.write_text(original.replace(R2, R2[:-32] + '\n'))
        failed = self.bad(message='Cannot verify the licence')
        self.assertNotIn('[y/N]', failed.stdout)
        self.assertFalse(self.plugin.parent.exists())

    def test_fresh_user_reinstall_and_repeated_uninstall(self):
        parent = self.data / Path(PNG).parent; parent.mkdir(parents=True); parent.chmod(0o775)
        unrelated = parent / 'Other.png'; unrelated.write_bytes(b'keep icon')
        settings = self.home / '.config/Anamorph/settings'; settings.parent.mkdir(parents=True)
        settings.write_bytes(b'keep settings')
        self.good(); self.assert_installed(); self.good(); self.assert_installed()
        self.assertFalse((self.data / DESKTOP).exists())
        self.good(script='uninstall.sh'); self.good(script='uninstall.sh')
        self.assertFalse(self.plugin.exists())
        self.assertEqual(parent.stat().st_mode & 0o777, 0o775)
        self.assertEqual(unrelated.read_bytes(), b'keep icon')
        self.assertEqual(settings.read_bytes(), b'keep settings')

    def test_system_user_coexistence_and_root_selection(self):
        self.good(); self.good(mode='system', root=True); self.assert_installed(system=True)
        self.good(mode='system', root=True)
        self.good(script='uninstall.sh', mode='system', root=True)
        self.good(script='uninstall.sh', mode='system', root=True)
        self.assert_installed()
        self.bad(root=True, message='--user cannot')
        self.bad(root=True, script='uninstall.sh', message='--user cannot')
        self.bad(extra=('--system',), message='different installs')
        self.good(script='uninstall.sh')

    def test_vst3_install_without_standalone_payload(self):
        (self.package / 'Anamorph').unlink()
        self.good(); self.assert_installed(); self.good(script='uninstall.sh')

    def test_portable_payload_at_legacy_bin_path_is_kept(self):
        destination = self.home / '.local/bin'
        destination.parent.mkdir(parents=True)
        shutil.move(self.package, destination); self.package = destination
        portable = self.package / 'Anamorph'
        if LEGACY_ARCHIVE:
            with zipfile.ZipFile(LEGACY_ARCHIVE) as archive: portable.write_bytes(archive.read('Anamorph'))
        expected = portable.read_bytes()
        self.good(); self.good(script='uninstall.sh')
        self.assertEqual(portable.read_bytes(), expected)

    def test_legacy_upgrade_without_permission_repair(self):
        previous = self.seed_plugin(); self.seed_legacy()
        parent = (self.data / PNG).parent; parent.chmod(0o775)
        unrelated = parent / 'Other.png'; unrelated.write_bytes(b'keep')
        legacy_app = self.home / '.local/bin/Anamorph'; legacy_app.parent.mkdir(parents=True)
        if LEGACY_ARCHIVE:
            with zipfile.ZipFile(LEGACY_ARCHIVE) as archive: legacy_app.write_bytes(archive.read('Anamorph'))
        else: legacy_app.write_bytes(b'unverified standalone')
        expected_app = legacy_app.read_bytes()
        staged_app = legacy_app.with_name('.Anamorph.new'); staged_app.write_bytes(expected_app)
        self.good()
        self.assertEqual(previous.read_bytes(), (self.package / 'Anamorph.vst3' / MODULE).read_bytes())
        self.assert_legacy_preserved()
        self.assertEqual(parent.stat().st_mode & 0o777, 0o775)
        self.assertEqual(unrelated.read_bytes(), b'keep')
        self.assertEqual(legacy_app.read_bytes(), expected_app)
        self.assertEqual(staged_app.read_bytes(), expected_app)
        self.good(script='uninstall.sh')
        self.assert_legacy_preserved()
        self.assertEqual(legacy_app.read_bytes(), expected_app)
        self.assertEqual(staged_app.read_bytes(), expected_app)

    def test_legacy_uninstall_without_permission_repair(self):
        self.seed_plugin(); self.seed_legacy()
        parent = (self.data / PNG).parent; parent.chmod(0o777)
        self.good(script='uninstall.sh'); self.good(script='uninstall.sh', extra=('--discard-parked',))
        self.assertFalse(self.plugin.exists())
        self.assert_legacy_preserved()
        self.assertEqual(parent.stat().st_mode & 0o777, 0o777)

    def test_unverified_legacy_resources_are_preserved(self):
        for kind in ('changed', 'no-receipt', 'no-state', 'bad-state', 'malformed',
                     'symlink', 'dangling-link', 'parent-link', 'inaccessible-parent', 'hardlink', 'journal'):
            with self.subTest(kind=kind):
                case = InstallCase(); case.setUp(); self.addCleanup(case.doCleanups)
                case.seed_plugin(); state = case.seed_legacy(); resource = case.data / PNG
                original_bytes = resource.read_bytes()
                if kind == 'changed': resource.write_bytes(b'unrelated edited icon')
                elif kind == 'no-receipt': (state / 'receipt').unlink()
                elif kind == 'no-state': shutil.rmtree(state)
                elif kind == 'bad-state': state.chmod(0o777)
                elif kind == 'malformed': (state / 'receipt').write_text('unrecognized receipt\n')
                elif kind in ('symlink', 'dangling-link'):
                    resource.unlink(); resource.symlink_to('/sandbox/home/' + ('keep' if kind == 'symlink' else 'missing'))
                elif kind == 'parent-link':
                    parent = resource.parent
                    parent.rename(parent.with_name('original-apps'))
                    parent.symlink_to('/sandbox/home/.local/share/icons/hicolor/16x16/original-apps')
                elif kind == 'inaccessible-parent': resource.parent.chmod(0)
                elif kind == 'hardlink': os.link(resource, case.home / 'hardlink.keep')
                else: (state / 'transaction').mkdir(); (state / 'transaction/foreign.keep').write_bytes(b'keep')
                keep = case.home / 'keep'; keep.write_bytes(b'keep')
                result = case.good(script='uninstall.sh')
                self.assertNotIn('legacy Anamorph', result.stderr)
                self.assertFalse(case.plugin.exists()); self.assertEqual(state.exists(), kind != 'no-state')
                self.assertEqual(keep.read_bytes(), b'keep')
                if kind == 'parent-link':
                    self.assertEqual((resource.parent.with_name('original-apps') / resource.name).read_bytes(), original_bytes)
                elif kind == 'inaccessible-parent':
                    self.assertEqual(resource.parent.stat().st_mode & 0o777, 0)
                    resource.parent.chmod(0o755)  # Restore only this disposable fixture for inspection.
                    self.assertEqual(resource.read_bytes(), original_bytes)
                    self.assertTrue((state / 'receipt').exists())
                elif kind == 'journal': self.assertEqual((state / 'transaction/foreign.keep').read_bytes(), b'keep')
                else: self.assertTrue(resource.exists() or resource.is_symlink())

    def fault_tool(self, tool, body):
        path = self.fault / tool
        path.write_text('#!/bin/sh\n' + body + '\nexec /usr/bin/' + tool + ' "$@"\n')
        path.chmod(0o755)

    def test_plugin_swap_failure_and_kill_recover(self):
        for action in ('fail', 'kill', 'TERM', 'HUP', 'INT'):
            with self.subTest(action=action):
                case = InstallCase(); case.setUp(); self.addCleanup(case.doCleanups)
                previous = case.seed_plugin()
                case.fault_tool('mv', '''case "$1" in */.anamorph-install-stage/Anamorph.vst3)
 if [ ! -e /sandbox/control/cut ]; then
  : > /sandbox/control/cut
  case "$ANAMORPH_FAULT" in
   kill) kill -KILL "$PPID" ;;
   fail) ;;
   *) kill -"$ANAMORPH_FAULT" "$PPID" ;;
  esac
  exit 1
 fi;; esac''')
                case.bad(fault=action)
                self.assertTrue((case.control / 'cut').exists())
                if action != 'kill': self.assertEqual(previous.read_bytes(), b'previous plug-in')
                case.good(); case.assert_installed(); case.good(script='uninstall.sh')

    def test_module_permission_failure_preserves_previous_plugin(self):
        previous = self.seed_plugin()
        self.fault_tool('chmod', 'case "$*" in *Anamorph.so*) exit 1 ;; esac')
        self.bad(fault='fail')
        self.assertEqual(previous.read_bytes(), b'previous plug-in')
        self.good(); self.assert_installed(); self.good(script='uninstall.sh')

    def test_invalid_module_preserves_previous_plugin(self):
        module = self.package / 'Anamorph.vst3' / MODULE
        original = module.read_bytes()
        invalid = (
            ('empty', b''),
            ('text', b'Incomplete download'.ljust(64)),
            ('short', original[:63]),
            ('truncated module', original[:len(original) // 2]),
            # Keep the offset valid. Only the last byte of the advertised
            # section falls outside the copy, independent of linker padding.
            ('incomplete section table',
             original[:40] + (64).to_bytes(8, 'little') + original[48:58]
             + b'\x40\0\x01\0' + original[62:127]),
            ('other architecture', original[:18] + (183).to_bytes(2, 'little') + original[20:]),
            ('directory', None),
        )
        for system in (False, True):
            options = dict(root=system, mode='system' if system else 'user')
            previous = self.seed_plugin(system)
            for case, payload in invalid:
                with self.subTest(system=system, payload=case):
                    if payload is None:
                        module.unlink()
                        module.mkdir()
                    else:
                        module.write_bytes(payload)
                    result = self.invoke(**options)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn('Anamorph.so', result.stderr)
                    self.assertTrue(previous.is_file())
                    self.assertEqual(previous.read_bytes(), b'previous plug-in')
            module.rmdir()
            module.write_bytes(original)
            # Good source, failed extraction in the staged copy only.
            self.fault_tool('cp', '''/usr/bin/cp "$@" || exit 1
: > "$3/Contents/x86_64-linux/Anamorph.so" || exit 1
echo "truncated staged copy" >&2
exit 0''')
            with self.subTest(system=system, payload='empty staged copy'):
                result = self.bad('Anamorph.so', fault='empty-stage', **options)
                self.assertIn('truncated staged copy', result.stderr)
                self.assertEqual(previous.read_bytes(), b'previous plug-in')
                self.assertEqual(module.read_bytes(), original)
            self.good(**options)
            self.assert_installed(system)

    def test_private_extract_system_install(self):
        source = self.package / 'Anamorph.vst3'
        info = Path('Contents/Resources/moduleinfo.json')
        if not STAGED:
            (source / info).parent.mkdir()
            (source / info).write_bytes(b'{}')
        for item in (source, *source.rglob('*')):
            item.chmod(0o700 if item.is_dir() else 0o600)
        self.good(mode='system', root=True)
        self.assert_installed(system=True)
        installed = self.system_vst / 'Anamorph.vst3'
        for folder in ('.', 'Contents', 'Contents/x86_64-linux', info.parent):
            self.assertEqual((installed / folder).stat().st_mode & 0o777, 0o755)
            self.assertEqual((source / folder).stat().st_mode & 0o777, 0o700)
        self.assertEqual((installed / info).stat().st_mode & 0o777, 0o644)
        self.assertEqual((installed / info).read_bytes(), (source / info).read_bytes())
        self.assertEqual((source / info).stat().st_mode & 0o777, 0o600)
        self.good(script='uninstall.sh', mode='system', root=True)

    def test_occupied_probe_preservation(self):
        for system in (False, True):
            options = dict(mode='system' if system else 'user', root=system)
            previous = self.seed_plugin(system)
            folder = previous.parents[3]
            dest = folder / '.anamorph-probe'
            dest.write_bytes(b'keep')
            with self.subTest(system=system, probe='destination'):
                self.bad('occupied staging probe', **options)
                self.assertEqual(dest.read_bytes(), b'keep')
                self.assertEqual(previous.read_bytes(), b'previous plug-in')
            dest.write_bytes(b'')
            # A parked bundle selects this stage before either empty alternative.
            stage = folder / '.anamorph-install-stage'
            stage.mkdir(mode=0o700)
            parked = stage / 'Anamorph.vst3.prev'
            parked.mkdir()
            (parked / 'copy').write_bytes(b'parked')
            probe = stage / '.probe'
            probe.write_bytes(b'keep')
            with self.subTest(system=system, probe='stage'):
                self.bad('occupied staging probe', **options)
                self.assertTrue(probe.is_file())
                self.assertEqual(probe.read_bytes(), b'keep')
                self.assertEqual((parked / 'copy').read_bytes(), b'parked')
                self.assertEqual(previous.read_bytes(), b'previous plug-in')
            with self.subTest(system=system, probe='uninstall'):
                self.good(script='uninstall.sh', **options)
                self.assertTrue(probe.is_file())
                self.assertEqual(probe.read_bytes(), b'keep')
                self.assertEqual((parked / 'copy').read_bytes(), b'parked')
            # A genuine empty probe left behind by interruption remains recoverable.
            stage.mkdir(mode=0o700, exist_ok=True)
            probe.write_bytes(b'')
            dest.write_bytes(b'')
            self.good(**options)
            self.assert_installed(system)
            with self.subTest(system=system, probe='interrupted link recovery'):
                self.assertFalse(dest.exists())
                self.assertFalse(probe.exists())
                self.assertFalse(parked.exists())
            # Without a parked copy, only the size check protects this file.
            stage.mkdir(mode=0o700, exist_ok=True)
            probe.write_bytes(b'keep')
            with self.subTest(system=system, probe='uninstall alone'):
                self.good(script='uninstall.sh', **options)
                self.assertTrue(probe.is_file())
                self.assertEqual(probe.read_bytes(), b'keep')

    def test_parked_and_unknown_scratch_preservation(self):
        stage = self.home / '.anamorph-install-stage'; stage.mkdir(mode=0o700)
        stage.chmod(0o2700)
        saved = stage / 'Anamorph.vst3.prev' / MODULE
        saved.parent.mkdir(parents=True); saved.write_bytes(b'previous')
        self.good(script='uninstall.sh'); self.assertEqual(saved.read_bytes(), b'previous')
        self.good(script='uninstall.sh', extra=('--discard-parked',)); self.assertFalse(stage.exists())
        stage.mkdir(mode=0o700); (stage / 'foreign.keep').write_bytes(b'keep')
        self.good(script='uninstall.sh', extra=('--discard-parked',))
        self.assertEqual((stage / 'foreign.keep').read_bytes(), b'keep')

    def test_symlink_destinations_preserve_unrelated_files(self):
        outside = self.home / 'keep'; outside.mkdir(); sentinel = outside / 'foreign.keep'
        sentinel.write_bytes(b'keep')
        self.plugin.parent.symlink_to('/sandbox/home/keep')
        self.bad(message='unsafe plug-in destination'); self.bad(script='uninstall.sh')
        self.plugin.parent.unlink(); self.plugin.parent.mkdir()
        self.plugin.symlink_to('/sandbox/home/keep')
        self.bad(message='unsafe plug-in destination'); self.bad(script='uninstall.sh')
        self.assertEqual(sentinel.read_bytes(), b'keep')

    def test_xdg_roots_and_missing_sources(self):
        data = self.sandbox / 'custom data'; self.seed_legacy(data)
        self.good(xdg='/sandbox/custom data/')
        self.assert_legacy_preserved(data)
        self.assertFalse(self.data.exists()); self.good(script='uninstall.sh', xdg='relative')
        self.assert_legacy_preserved(data)
        shutil.rmtree(self.package / 'Anamorph.vst3')
        self.bad(message='Anamorph.vst3 not found')

    def test_clean_archive_roundtrip(self):
        source = self.package; archive_path = self.root / 'customer.zip'
        with zipfile.ZipFile(archive_path, 'w') as archive:
            for path in source.rglob('*'):
                if path.is_file(): archive.write(path, path.relative_to(source))
        self.package = self.root / 'extracted'
        with zipfile.ZipFile(archive_path) as archive: archive.extractall(self.package)
        self.good(); self.assert_installed(); self.good(script='uninstall.sh')

    def test_legacy_preservation_guard_is_live(self):
        # Execute private mutants that reintroduce legacy deletion. The same
        # preservation assertion used for normal installs must detect it.
        for name in ('install.sh', 'uninstall.sh'):
            with self.subTest(script=name):
                case = InstallCase(); case.setUp(); self.addCleanup(case.doCleanups)
                case.seed_legacy(); case.seed_plugin()
                path = case.package / name; original = path.read_text()
                mutated = original.replace('    check_plugin_destination ',
                    '    rm -f "$HOME/.local/share/' + PNG + '"\n    check_plugin_destination ')
                self.assertNotEqual(original, mutated); path.write_text(mutated)
                case.good(script=name)
                with self.assertRaises(AssertionError): case.assert_legacy_preserved()


def main():
    global STAGED, LEGACY_ARCHIVE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--staged-dir', type=Path)
    parser.add_argument('--legacy-archive', type=Path)
    parser.add_argument('--report', type=Path)
    args, names = parser.parse_known_args()
    if not shutil.which('bwrap'): parser.error('Bubblewrap is required; no live-path fallback is permitted')
    STAGED = args.staged_dir.resolve() if args.staged_dir else None
    LEGACY_ARCHIVE = args.legacy_archive
    suite = (unittest.defaultTestLoader.loadTestsFromNames(names, sys.modules[__name__]) if names else
             unittest.defaultTestLoader.loadTestsFromTestCase(InstallCase))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps({'tests_run': result.testsRun, 'failures': len(result.failures),
            'errors': len(result.errors), 'native_real_uid_gate': False,
            'isolation': 'Bubblewrap private user/mount namespaces',
            'official_legacy_archive_tested': bool(LEGACY_ARCHIVE)}, indent=2) + '\n')
    raise SystemExit(0 if result.wasSuccessful() else 1)


if __name__ == '__main__': main()
