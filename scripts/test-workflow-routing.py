#!/usr/bin/env python3
"""Check production Build/Release selection with inert event and command fixtures.

This is a small evaluator for the Boolean job-condition subset used here, not an
Actions emulator. It runs Release metadata and TSan environment bodies in private fixtures;
no installer, compiler, workflow dispatch, tag or release is executed/created.
"""
import argparse
import errno
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import shutil
import subprocess
import tempfile
import textwrap

TOKEN = re.compile(r"\s*(\|\||&&|==|!=|!|\(|\)|'[^']*'|\d+|[A-Za-z_][A-Za-z0-9_.-]*)")


def expression(source, context):
    source = source.strip()
    if source.startswith('${{'): source = source[3:-2].strip()
    tokens = []; cursor = 0
    while cursor < len(source):
        match = TOKEN.match(source, cursor)
        if not match: raise ValueError('unsupported expression: ' + source[cursor:])
        tokens.append(match[1]); cursor = match.end()
    index = 0
    def primary():
        nonlocal index
        token = tokens[index]; index += 1
        if token == '!': return not primary()
        if token == '(':
            value = either(); assert tokens[index] == ')'; index += 1; return value
        if token.startswith("'"): return token[1:-1]
        if token.isdigit(): return int(token)
        if token in ('true', 'false'): return token == 'true'
        return context.get(token, '')
    def equal():
        nonlocal index
        value = primary()
        if index < len(tokens) and tokens[index] in ('==', '!='):
            op = tokens[index]; index += 1; right = primary()
            value = value == right if op == '==' else value != right
        return value
    def both():
        nonlocal index
        value = equal()
        while index < len(tokens) and tokens[index] == '&&':
            index += 1; right = equal(); value = bool(value and right)
        return value
    def either():
        nonlocal index
        value = both()
        while index < len(tokens) and tokens[index] == '||':
            index += 1; right = both(); value = bool(value or right)
        return value
    value = either(); assert index == len(tokens), source
    return value


def jobs(source):
    return {m[1]: m[2] for m in re.finditer(
        r'^  ([a-z][a-z0-9-]*):\n(.*?)(?=^  [a-z][a-z0-9-]*:\n|\Z)',
        source.split('\njobs:\n', 1)[1], re.M | re.S)}


def field(body, name, default=''):
    match = re.search(r'^    ' + name + r':([^\n]*)\n((?:      [^\n]*\n)*)', body, re.M)
    if not match: return default
    return match[2].strip() if match[1].strip() in ('>-', '|') else match[1].strip()


class RoutingError(AssertionError):
    """A production routing assertion failed, rather than fixture parsing."""


def permissions(source, indent, inherited=None):
    """The explicit map subset used here; omitted scopes in a map mean none."""
    match = re.search(r'^' + ' ' * indent + r'permissions:([^\n]*)\n'
                      r'((?:' + ' ' * (indent + 2) + r'[^\n]*\n)*)', source, re.M)
    if not match:
        return dict(inherited or {})
    inline = match[1].split('#', 1)[0].strip()
    if inline == '{}': return {}
    if inline: raise RoutingError('review unsupported inline permissions: ' + inline)
    result = {}
    for line in match[2].splitlines():
        line = line.split('#', 1)[0].strip()
        if not line: continue
        scope, level = line.split(':', 1)
        level = level.strip()
        if level not in ('none', 'read', 'write'):
            raise RoutingError('review unsupported permission level: ' + level)
        result[scope.strip()] = level
    return result


def verify_reusable_permissions(build, release):
    caller = jobs(release)['build']
    granted = permissions(caller, 4, permissions(release.split('\njobs:\n', 1)[0], 0))
    defaults = permissions(build.split('\njobs:\n', 1)[0], 0)
    rank = {'none': 0, 'read': 1, 'write': 2}
    violations = []
    # GitHub validates every nested job before evaluating its if condition.
    for name, body in jobs(build).items():
        for scope, requested in permissions(body, 4, defaults).items():
            allowed = granted.get(scope, 'none')
            if rank[requested] > rank[allowed]:
                violations.append(f'{name} requests {scope}: {requested}, caller allows {allowed}')
    if violations: raise RoutingError('reusable permissions: ' + '; '.join(violations))
    return {'caller_permissions': granted, 'all_nested_jobs_checked': True}


def permission_self_test(build, release):
    verify_reusable_permissions(build, release)
    caller = jobs(release)['build']
    weakened = re.sub(r'^      actions: read[^\n]*\n', '', caller, flags=re.M)
    assert weakened != caller, 'review new Actions grant placement'
    broken = release.replace('  build:\n' + caller, '  build:\n' + weakened, 1)
    try: verify_reusable_permissions(build, broken)
    except RoutingError as error:
        assert 'macos-review-selections requests actions: read, caller allows none' in str(error)
        missing_grant = str(error)
    else: raise AssertionError('permission liveness: accepted the original missing grant')
    child = jobs(build)['macos-review-selections']
    stronger = child.replace('      actions: read', '      actions: write', 1)
    assert stronger != child
    stronger = re.sub(r'^    if:[^\n]*\n', '    if: false\n', stronger, count=1, flags=re.M)
    broken = build.replace('  macos-review-selections:\n' + child,
                           '  macos-review-selections:\n' + stronger, 1)
    try: verify_reusable_permissions(broken, release)
    except RoutingError as error:
        assert 'macos-review-selections requests actions: write, caller allows read' in str(error)
        disabled_write = str(error)
    else: raise AssertionError('permission liveness: skipped job escaped static validation')
    assert permissions('permissions:\n  actions: read\n', 0, {'contents': 'write'}) == {'actions': 'read'}
    return {'missing_grant_rejected': missing_grant,
            'disabled_write_request_rejected': disabled_write,
            'explicit_map_omitted_scopes_are_none': True}


def needs_field(body):
    # Match only the job-level field and its continuation lines. The workflow
    # scanner uses the repository's job indentation, not general YAML syntax.
    return re.search(r'^    needs:(?P<inline>[^\n]*)\n'
                     r'(?P<block>(?:(?: {5,}[^\n]*| {4}(?:-[ \t][^\n]*|\][ \t]*(?:#[^\n]*)?)'
                     r'| {0,4}(?:#[^\n]*)?)\n)*)', body, re.M)


def dependencies(body):
    match = needs_field(body)
    if match is None:
        return []
    lines = [re.split(r'^#|\s+#', line.strip(), maxsplit=1)[0].strip()
             for line in [match['inline'], *match['block'].splitlines()]]
    lines = [line for line in lines if line]
    if not lines:
        return []

    if lines[0].startswith('['):
        literal = ' '.join(lines)
        if not literal.endswith(']'):
            raise RoutingError('needs contains an unterminated flow list')
        members = [part.strip() for part in literal[1:-1].split(',')]
        if not members[-1]:
            members.pop()
    elif all(re.match(r'^-[ \t]+', line) for line in lines):
        members = [line[1:].strip() for line in lines]
    elif len(lines) == 1:
        members = lines
    else:
        raise RoutingError('needs must contain literal job IDs')

    ids = [item[1:-1] if len(item) >= 2 and item[0] == item[-1] and item[0] in "'\""
           else item for item in members]
    if any(not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_-]*', item) for item in ids):
        raise RoutingError('needs must contain literal job IDs')
    return ids


def selection(source, context, outcomes=None):
    # Only this repository's Boolean conditions and implicit success-of-needs
    # contract are modeled. Outcomes are inert fixture results, never job runs.
    data = jobs(source); ctx = dict(context); outcomes = outcomes or {}
    selected = []; states = {}
    while len(states) < len(data):
        before = len(states)
        for name, body in data.items():
            if name in states: continue
            needs = dependencies(body)
            if not all(n in states for n in needs): continue
            for need in needs: ctx['needs.'+need+'.result'] = states[need]
            permitted = all(states[n] == 'success' for n in needs)
            enabled = permitted and expression(field(body, 'if', 'true'), ctx)
            outcome = outcomes.get(name, 'success')
            assert outcome in ('success', 'failure', 'cancelled', 'skipped'), outcome
            if enabled and outcome != 'skipped':
                selected.append(name); states[name] = outcome
            else: states[name] = 'skipped'
        assert len(states) > before, 'unknown/cyclic dependency'
    return selected


def verify_selection(build, product):
    branches = [('codex/macos-installed-receipts', 174 if product == 'Anamorph' else 54),
                ('codex/linux-desktop-native-icon', 175) if product == 'Anamorph' else ('codex/windows-uninstall-icon-correctness', 53)]
    records = []
    def check(label, event, ref, number=999, fork=False, caller='Build'):
        ctx = {'github.repository': 'skyRolly/'+product, 'github.event_name': event,
               'github.ref': ('refs/pull/'+str(number)+'/merge' if event=='pull_request' else ref),
               'github.event.pull_request.head.repo.full_name': ('fork/' if fork else 'skyRolly/')+product,
               'github.event.pull_request.base.ref': 'main', 'github.event.pull_request.head.ref': ref.removeprefix('refs/heads/'),
               'github.event.pull_request.number': number, 'needs.preflight.outputs.ready': 'true', 'inputs.integration-review': ''}
        selected = selection(build, ctx)
        expected = {'merge-check'} if event == 'pull_request' and not fork else set(jobs(build)) - {'merge-check', 'validation-route', 'full-validation-pending', 'macos-review-selections', 'macos-review-coinstallation'}
        if caller == 'Release' and not {'linux', 'windows', 'macos'} <= set(selected):
            raise RoutingError(label + ': Release rehearsal skipped the build matrix: ' + repr(selected))
        if set(selected) != expected:
            raise RoutingError(label + ': incorrect normal job selection: ' + repr(selected))
        assert not {'validation-route', 'full-validation-pending'} & set(selected), label
        records.append({'case': label, 'caller': caller, 'event': event, 'ref': ctx['github.ref'], 'head_ref': ctx['github.event.pull_request.head.ref'], 'fork': fork, 'selected_jobs': selected})
    for branch, number in branches:
        check('release-review-dispatch-'+str(number), 'workflow_dispatch', 'refs/heads/'+branch, caller='Release')
        for event in ('push', 'pull_request', 'workflow_dispatch'):
            check('direct-build-'+event+'-'+str(number), event, 'refs/heads/'+branch, number)
        check('fork-pr-'+str(number), 'pull_request', 'refs/heads/'+branch, number, True)
    for branch in ('main', 'codex/unrelated'):
        for event in ('push', 'pull_request', 'workflow_dispatch'):
            check('direct-'+event+'-'+branch, event, 'refs/heads/'+branch)
        check('release-dispatch-'+branch, 'workflow_dispatch', 'refs/heads/'+branch, caller='Release')
    return records, branches, check


def routing_self_test(build, product, verifier=verify_selection):
    # Use the SAME production assertions. Seed only the exact manual caller/ref
    # collision, not a parser error or a generic unrelated tag/main failure.
    verifier(build, product)
    branch = 'codex/macos-installed-receipts'
    body = jobs(build)['linux']
    condition = ' '.join(field(body, 'if', 'true').split())
    collision = "github.event_name == 'workflow_dispatch' && github.ref == 'refs/heads/"+branch+"'"
    changed = re.sub(r'^    if:[^\n]*\n(?:      [^\n]*\n)*', '', body, count=1, flags=re.M)
    changed = '    if: ${{ !('+collision+') && ('+condition+') }}\n'+changed
    broken = build.replace('  linux:\n'+body, '  linux:\n'+changed, 1)
    assert broken != build
    try: verifier(broken, product)
    except RoutingError as error:
        assert str(error).startswith('release-review-dispatch-') and ': Release rehearsal skipped the build matrix:' in str(error), str(error)
        rejection = str(error)
    else: raise AssertionError('routing liveness: verifier accepted the seeded skipped Release build')
    fixture = """name: inert
jobs:
  parent:
    if: github.event_name != 'pull_request' && inputs.enabled == 'yes'
  child:
    needs: parent
    if: needs.parent.outputs.ready == 'true'
  independent:
    if: true
"""
    ctx = {'github.event_name':'push', 'inputs.enabled':'yes', 'needs.parent.outputs.ready':'true'}
    assert selection(fixture,ctx) == ['parent','child','independent']
    for output in ('false',''):
        assert selection(fixture,dict(ctx, **{'needs.parent.outputs.ready':output})) == ['parent','independent']
    assert selection(fixture,dict(ctx, **{'github.event_name':'pull_request'})) == ['independent']
    assert selection(fixture,dict(ctx, **{'inputs.enabled':'no'})) == ['independent']
    assert selection(fixture,ctx,{'parent':'failure'}) == ['parent','independent']
    assert selection(fixture,ctx,{'parent':'skipped'}) == ['independent']
    assert expression("!(false || true && false) && ('yes' != 'no')", {}) is True
    assert expression("true && (false || 'x' == 'y')", {}) is False
    return {'valid_control':True, 'seeded_review_branch_release_rejection':rejection,
            'expression_and_needs_controls':True, 'runs_before_production_check':True}


def verify_preflight(build):
    data = jobs(build)
    if 'preflight' not in data: return None
    body = data['preflight']
    assert 'ready: ${{ steps.check.outputs.ready }}' in body
    match = re.search(r'      - id: check\n        shell: bash\n        run: \|\n((?:          [^\n]*\n)+)', body)
    assert match, 'review changed preflight command contract'
    command = '\n'.join(line[10:] for line in match[1].splitlines())+'\n'
    records=[]
    with tempfile.TemporaryDirectory(prefix='preflight-routing-') as directory:
        root=Path(directory)
        for present in (True,False):
            cmake=root/'CMakeLists.txt'; cmake.unlink(missing_ok=True)
            if present: cmake.write_text('# inert presence fixture\n')
            output=root/'outputs';output.unlink(missing_ok=True)
            run=subprocess.run(['bash','-e','-o','pipefail','-c',command],cwd=root,
                               env=dict(os.environ,GITHUB_OUTPUT=str(output)),capture_output=True,text=True)
            assert run.returncode==0, run.stderr
            expected='true' if present else 'false'
            assert output.read_text()=='ready='+expected+'\n'
            records.append({'CMakeLists_present':present,'ready':expected,'actual_command_executed':True})
    ctx={'github.event_name':'push','needs.preflight.outputs.ready':'true','inputs.integration-review':''}
    normal=set(selection(build,ctx)); gated={name for name,job in data.items() if 'preflight' in dependencies(job)}
    assert {'linux','windows','macos'} <= gated
    cases=[]
    for ready,outcome in [('false','success'),(None,'success'),('true','failure'),('true','skipped')]:
        changed=dict(ctx); changed.pop('needs.preflight.outputs.ready')
        if ready is not None:changed['needs.preflight.outputs.ready']=ready
        selected=set(selection(build,changed,{'preflight':outcome}))
        assert not selected & gated, (ready,outcome,selected)
        expected=normal-gated-({'preflight'} if outcome=='skipped' else set())
        assert selected==expected,(ready,outcome,selected,expected)
        cases.append({'ready':ready,'preflight_outcome':outcome,'selected_jobs':sorted(selected)})
    return {'production_command_controls':records,'downstream_withheld_controls':cases}


def verify_tsan_workspace(build):
    def matches(text, path):
        expected = 'halt_on_error=1:exitcode=66:report_bugs=1:suppressions='+str(path)+':print_suppressions=1'
        return text == 'TSAN_OPTIONS='+expected+'\n'

    body = jobs(build)['tsan']
    match = re.search(r'      - name: Resolve TSan suppressions inside the container checkout\n        run: \|\n((?:          [^\n]*\n)+)', body)
    assert match, 'container TSan must resolve its suppression file from the real checkout'
    command = '\n'.join(line[10:] for line in match[1].splitlines())+'\n'
    with tempfile.TemporaryDirectory(prefix='tsan-workspace-') as directory:
        fixture = Path(directory)/'checkout with spaces'; (fixture/'tests').mkdir(parents=True)
        suppression = fixture/'tests/tsan-suppressions.txt'
        suppression.write_text('deadlock:inert_fixture\n')
        # The container uses pwd -P, even if TMPDIR or the checkout is a link.
        alias = Path(directory)/'checkout alias'
        paths = [fixture]
        try:
            alias.symlink_to(fixture.name, target_is_directory=True)
        except OSError as error:
            if (error.errno not in (errno.EPERM, errno.EACCES, errno.ENOSYS, errno.EOPNOTSUPP)
                    and getattr(error, 'winerror', None) != 1314):
                raise
        else:
            paths.append(alias)
        output = fixture/'environment'
        env = dict(os.environ, GITHUB_ENV=str(output), GITHUB_WORKSPACE='/unavailable/host/checkout',
                   TSAN_OPTIONS='suppressions=/unavailable/host/checkout/tests/tsan-suppressions.txt')
        for checkout in paths:
            physical = checkout.resolve(strict=True)/suppression.relative_to(fixture)
            good = f'TSAN_OPTIONS=halt_on_error=1:exitcode=66:report_bugs=1:suppressions={physical}:print_suppressions=1\n'
            if (not matches(good, physical)
                    or matches(good, physical.parent/'sibling'/physical.name)
                    or matches(good.replace('halt_on_error=1:exitcode=66', 'exitcode=66:halt_on_error=1'), physical)):
                raise AssertionError('TSAN_OPTIONS comparison controls failed')
            output.unlink(missing_ok=True)
            run = subprocess.run(['bash','-e','-o','pipefail','-c',command], cwd=checkout, env=env, capture_output=True, text=True)
            assert run.returncode == 0, run.stdout+run.stderr
            if not matches(output.read_text(), physical):
                raise RoutingError('TSAN_OPTIONS must use the physical checkout path and exact option order')
        return {'production_environment_body_executed': True, 'checkout_path_contains_spaces': True,
                'linked_checkout_exercised': alias in paths,
                'unavailable_host_path_rejected': True, 'sanitizer_or_compiler_executed': False,
                'sanitizer_flags_and_suppression_rules_changed': False}


def project_name(root):
    # Workflow comments must not switch off product-specific routing checks.
    names = re.findall(r'^project\((Anamorph|Anabasis) VERSION ', (root/'CMakeLists.txt').read_text(), re.M)
    if len(names) != 1:
        raise RoutingError("expected one supported CMake project declaration")
    return names[0]


def verify(build_path, release_path, root):
    build = build_path.read_text(); release = release_path.read_text()
    permission_contract = verify_reusable_permissions(build, release)
    product = project_name(root)
    records, branches, check = verify_selection(build, product)
    # Use the repository's actual release trigger and CMake version. Anamorph
    # uses bare version tags (ADR-0059); the sibling uses a v prefix.
    tag_glob = re.search(r'^    tags:\n      - "([^"]+)"', release, re.M)[1]
    assert tag_glob in ('[0-9]+.[0-9]+.[0-9]+', 'v[0-9]+.[0-9]+.[0-9]+'), 'review new release tag grammar'
    version = re.search(r'^project\(\S+ VERSION ([0-9]+\.[0-9]+\.[0-9]+)', (root/'CMakeLists.txt').read_text(), re.M)[1]
    tag = ('v' if tag_glob.startswith('v') else '') + version
    for event in ('push', 'workflow_dispatch'):
        check('release-tag-'+event, event, 'refs/tags/'+tag, caller='Release')
    assert re.search(r'^  workflow_call:\s*(?:#.*)?$', build, re.M), 'no reusable Build trigger'
    # Optional artifact consumers exist only on the macOS review branches.
    # Reusable Release calls declare/pass no inputs on any branch.
    call_block=build.split('  workflow_call:',1)[1].split('\npermissions:',1)[0]
    assert not re.search(r'^    (inputs|secrets):',call_block,re.M)
    optional='macos-review-selections' in jobs(build)
    if optional:
        assert "        default: ''" in build.split('\npermissions:',1)[0]
        for branch,_ in branches:
            ctx={'github.event_name':'workflow_dispatch','github.ref':'refs/heads/'+branch,
                 'inputs.integration-review':'fixture-manifest','needs.preflight.outputs.ready':'true'}
            selected=selection(build,ctx)
            assert 'macos-review-selections' in selected
            assert {'linux','windows','macos'} <= set(selected)
            if product=='Anamorph': assert 'macos-review-coinstallation' in selected
    else:
        assert not re.search(r'^    inputs:',build.split('\npermissions:',1)[0],re.M)

    assert not re.search(r'^    uses:', build, re.M), 'review new nested reusable calls'
    release_jobs = jobs(release)
    assert field(release_jobs['build'], 'uses') == './.github/workflows/build.yml'
    assert not re.search(r'^    with:', release_jobs['build'], re.M), 'review new caller inputs'
    assert field(release_jobs['draft-release'], 'if') == "needs.validate.outputs.is-release == 'true'"
    assert "permissions:\n  contents: read" in build and "permissions:\n  contents: read" in release
    assert 'SOURCE_PUBLICATION_ONLY' not in (root/'.github/workflows/codeql.yml').read_text()
    assert 'validation-route' not in build and 'full-validation-pending' not in build
    assert not re.search(r'\bsysctl\s+(?:-\S+\s+)*-w\b', build), 'workflow must not change kernel settings'
    meta = re.search(r'^        run: \|\n((?:          [^\n]*\n|\n)+)', release_jobs['validate'], re.M)[1]
    meta = '\n'.join(line[10:] if line.startswith('          ') else line for line in meta.splitlines())+'\n'
    assert 'GITHUB_EVENT_NAME' in meta and '== push' in meta
    rehearsals = []
    with tempfile.TemporaryDirectory(prefix='release-routing-') as directory:
        fixture = Path(directory); (fixture/'scripts').mkdir()
        for file in ('CMakeLists.txt','CHANGELOG.md','scripts/changelog-section.awk'):
            if (root/file).is_file(): (fixture/file).write_bytes((root/file).read_bytes())
        for ref in [*(f'refs/heads/{b}' for b,_ in branches),'refs/heads/main','refs/heads/codex/unrelated','refs/tags/'+tag]:
            output = fixture/'outputs'; output.unlink(missing_ok=True)
            env = dict(os.environ, GITHUB_EVENT_NAME='workflow_dispatch', GITHUB_REF=ref,
                       GITHUB_OUTPUT=str(output), RUNNER_TEMP=str(fixture), GITHUB_SHA='fixture')
            run = subprocess.run(['bash','-e','-o','pipefail','-c',meta],cwd=fixture,env=env,capture_output=True,text=True)
            assert run.returncode == 0, run.stdout+run.stderr
            values = dict(line.split('=',1) for line in output.read_text().splitlines())
            assert values['is-release'] == 'false', 'rehearsal could reach draft-release'
            rehearsals.append({'ref':ref,'metadata_outputs':values,'draft_release_selected':False})
    return {'context_cases':records, 'reusable_permission_contract':permission_contract,
            'preflight_contract':verify_preflight(build), 'real_metadata_body_fixtures':rehearsals,
            'release_tag_fixture': {'production_trigger_glob': tag_glob, 'CMake_version': version, 'tag': tag},
            'tsan_container_workspace_fixture': verify_tsan_workspace(build) if product == 'Anamorph' else None,
            'inputs_or_defaults':{'direct_dispatch_integration_review_default':'' if optional else None,'workflow_call_inputs':None,'release_inputs_passed':None}, 'nested_calls':'Release -> local Build only',
            'workflow_digests':{str(p.relative_to(root)) if p.is_relative_to(root) else str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (build_path,release_path)}}


def release_dependency_self_test(release):
    """Prove the Draft waits for metadata validation and the called Build result."""
    required = {'build': ['validate'], 'draft-release': ['build', 'validate']}

    def verify_dependencies(source):
        release_jobs = jobs(source)
        for job, expected in required.items():
            missing = sorted(set(expected) - set(dependencies(release_jobs[job])))
            if missing:
                raise RoutingError(f'Release {job} must depend on {", ".join(missing)}')

    def replace_needs(source, job, replacement):
        body = jobs(source)[job]
        match = needs_field(body)
        assert match is not None, job
        mutant = body[:match.start()] + replacement + body[match.end():]
        return source.replace(f'  {job}:\n{body}', f'  {job}:\n{mutant}', 1)

    verify_dependencies(release)

    def selected_release_jobs(source, context, outcomes=None):
        return [job for job in selection(source, context, outcomes)
                if job in ('validate', 'build', 'draft-release')]

    context = {'needs.validate.outputs.is-release': 'true'}
    assert selected_release_jobs(release, context) == ['validate', 'build', 'draft-release']
    assert selected_release_jobs(release, {'needs.validate.outputs.is-release': 'false'}) == ['validate', 'build']
    equivalent = {
        'comments': ('    needs: validate # metadata\n',
                     '    needs: [validate, build] # aggregate\n'),
        'block lists': ('    needs:\n      - validate\n',
                        '    needs: # prerequisites\n    - validate # metadata\n    - build\n'),
        'multiline flow list': ('    needs: [validate]\n',
                                '    needs: [\n      "validate", # metadata\n      build,\n    ]\n'),
    }
    variants = {'production': release}
    for label, (build_needs, draft_needs) in equivalent.items():
        variant = replace_needs(release, 'build', build_needs)
        variant = replace_needs(variant, 'draft-release', draft_needs)
        verify_dependencies(variant)
        assert selected_release_jobs(variant, context) == ['validate', 'build', 'draft-release'], label
        variants[label] = variant

    blocked = []
    for outcome in ('failure', 'cancelled', 'skipped'):
        for job in ('validate', 'build'):
            expected = ['validate'] if job == 'validate' else ['validate', 'build']
            if outcome == 'skipped':
                expected.remove(job)
            selected = selected_release_jobs(release, context, {job: outcome})
            assert selected == expected, (job, outcome, selected)
            blocked.append({'job': job, 'outcome': outcome, 'selected_jobs': selected})

    rejected = []
    for label, source in variants.items():
        for job, omitted in (('build', 'validate'), ('draft-release', 'build')):
            remaining = [need for need in dependencies(jobs(source)[job]) if need != omitted]
            new_needs = f'    needs: [{", ".join(remaining)}]\n' if remaining else ''
            broken = replace_needs(source, job, new_needs)
            assert broken != source and dependencies(jobs(broken)[job]) == remaining, (job, omitted)
            try:
                verify_dependencies(broken)
            except RoutingError as error:
                assert str(error) == f'Release {job} must depend on {omitted}', str(error)
                rejected.append({'form': label, 'job': job, 'omitted_dependency': omitted})
            else:
                raise AssertionError(f'Release {job} missing {omitted} escaped the dependency check')
    return {'required_dependencies': required, 'accepted_equivalent_forms': list(equivalent),
            'blocked_outcomes': blocked,
            'rejected_omissions': rejected}


def release_create_self_test(release):
    """Run the real draft-creation body against a recording gh, never GitHub."""
    block = jobs(release)['draft-release'].split('      - name: Create DRAFT GitHub Release\n', 1)[1]
    body = re.search(r'^        run: \|\n((?:          [^\n]*\n|\n)+)', block, re.M)[1]
    body = '\n'.join(line[10:] if line.startswith('          ') else line for line in body.splitlines())+'\n'
    body = body.replace('${{ needs.validate.outputs.version }}', '0.10.0')
    source_sha = '1234567890abcdef1234567890abcdef12345678'  # inert fixture, not a repository object
    expected_assets = ['dist/Anamorph-0.10.0-' + suffix for suffix in
                       ('Linux.zip', 'Windows.zip', 'macOS.zip', 'Windows-Installer.exe',
                        'macOS.pkg', 'UserManual.md', 'NOTICE.txt', 'THIRD_PARTY_LICENSES.md',
                        'SUPPORT.md')]
    expected_assets += ['dist/SHA256SUMS.txt', 'dist/RELEASE_MANIFEST.txt']

    def verify_arguments(args):
        assert args[:3] == ['release', 'create', '0.10.0']
        assert '--draft' in args and '--verify-tag' in args
        for flag, value in (('--target', source_sha), ('--title', 'Anamorph 0.10.0'),
                            ('--notes-file', 'notes.md')):
            assert flag in args and args[args.index(flag)+1] == value, flag
        assert args[-11:] == expected_assets

    with tempfile.TemporaryDirectory(prefix='release-create-') as directory:
        # An executable in a noexec temporary directory can be skipped by
        # PATH lookup. Keep the recorder in Bash itself. The fixture needs
        # only builtins, no external commands or inherited shell startup.
        fixture = Path(directory)
        capture = fixture / 'arguments'
        bash = shutil.which('bash')
        if not bash:
            raise RuntimeError('Bash is required for the offline routing fixture')
        env = {'PATH': str(fixture), 'CAPTURE_PATH': str(capture), 'GITHUB_SHA': source_sha}
        recorder = r"""gh() {
    printf '%s\0' "$#" "$@" >> "$CAPTURE_PATH"
}
readonly -f gh
"""

        def recorded(script):
            capture.unlink(missing_ok=True)
            run = subprocess.run([bash, '-e', '-o', 'pipefail', '-c', recorder + script], cwd=fixture,
                                 env=env, capture_output=True, text=True)
            assert run.returncode == 0, run.stderr
            args = capture.read_bytes().split(b'\0')
            # Boundaries matter: a second call with just the assets could
            # look like a single valid command after concatenation.
            assert args[-1] == b'' and args[0] == str(len(args) - 2).encode('ascii')
            return [arg.decode('utf-8') for arg in args[1:-1]]

        verify_arguments(recorded(body))
        controls = []
        for name, before, after in (
                ('separate asset invocation', 'dist/Anamorph-"${VERSION}"-Linux.zip',
                 '; gh dist/Anamorph-"${VERSION}"-Linux.zip'),
                ('repeated invocation', 'gh release create', 'gh release create ignored; gh release create'),
                ('missing target', '--target "${GITHUB_SHA}"', ''),
                ('mutable target', '--target "${GITHUB_SHA}"', '--target main'),
                ('missing draft', '--draft', ''),
                ('missing verified tag', '--verify-tag', '')):
            mutant = body.replace(before, after)
            assert mutant != body, name + ' control failed to modify production body'
            try:
                verify_arguments(recorded(mutant))
            except AssertionError:
                controls.append(name)
            else:
                raise AssertionError(name + ' escaped the creation contract')
    return {'production_body_recorded': True, 'negative_controls_rejected': controls,
            'source_target': 'GITHUB_SHA', 'draft': True, 'asset_count': 11}


def step_selected(source, context, status):
    # Actions adds implicit success() only if no status function occurs.
    functions = {'always()': True, 'success()': status == 'success',
                 'failure()': status == 'failure', 'cancelled()': status == 'cancelled'}
    explicit_status = any(name in source for name in functions)
    for name, value in functions.items():
        source = source.replace(name, 'true' if value else 'false')
    return bool(expression(source, context) and (explicit_status or status == 'success'))


def upload_condition(body, artifact):
    """Read one upload by artifact identity within the actual packaging job."""
    uploads = [step for step in re.finditer(r'^      - .*?(?=^      - |\Z)', body, re.M | re.S)
               if f'\n        with:\n          name: {artifact}\n' in step[0]]
    if len(uploads) != 1 or not re.search(r'^        uses: actions/upload-artifact@', uploads[0][0], re.M):
        raise RoutingError(f'{artifact}: expected one upload action')
    conditions = re.findall(r'^        if: ([^\n]*(?:\n {9,}[^\n]*)*)$', uploads[0][0], re.M)
    if len(conditions) != 1 or not re.fullmatch(r'\$\{\{.*\}\}', conditions[0]):
        raise RoutingError(f'{artifact}: expected a single-line upload condition')
    # Only conjunctions of status calls and string comparisons are supported.
    # Check the syntax before evaluation, including terms a prior false might mask.
    condition = conditions[0][3:-2].strip()
    ids = re.findall(r'^        id: ([\w-]+)$', body[:uploads[0].start()], re.M)
    for term in re.split(r'\s*&&\s*', condition):
        if re.fullmatch(r'!?(always|success|failure|cancelled)\(\)', term):
            continue
        step = re.fullmatch(r"steps\.([\w-]+)\.(?:(?:outcome|conclusion)\s*(?:==|!=)\s*'[a-z_]*'"
                            r"|outputs\.[\w-]+\s*==\s*'true')", term)
        if not step or ids.count(step[1]) != 1:
            raise RoutingError(f'{artifact}: unsupported term or undeclared step: {term}')
    return condition


def customer_upload_self_test(build):
    """Test step conditions independently of upstream steps that might also block."""
    data = jobs(build)
    common = ('tests', 'icon_resources', 'icon_staged')
    windows = common + ('windows_custody',)
    mac = common + ('tests_x86_64', 'test69_manifest', 'test69_evidence')
    # This inventory comes from the artifact contracts, never from if: text.
    required = {
        'Anamorph-Windows': ('windows', windows),
        'Anamorph-Windows-installer': ('windows', windows + ('package_windows', 'installer_behavior')),
        'Anamorph-macOS': ('macos', mac + ('package',)),
        'Anamorph-macOS-installer': ('macos', mac + ('package_macos_pkg', 'receipt_liveness',
                                                    'installed_receipts')),
    }

    def verify(artifact, source, cases):
        for label, context, status, expected in cases:
            if step_selected(source, context, status) != expected:
                raise RoutingError(f'{artifact}: incorrect upload selection for {label}')

    def failed_inputs(ready, keys, prior_status='success'):
        for key in keys:
            values = ('failure', 'skipped', 'cancelled') if key.endswith('.outcome') else ('false', '0', '', '1', 'yes')
            for value in (*values, None):
                context = ready.copy()
                if value is None:
                    del context[key]
                else:
                    context[key] = value
                status = 'failure' if value == 'failure' else prior_status
                yield f'{key}={value!r}', context, status, False

    report = {}
    for artifact, (job, ids) in required.items():
        prerequisites = {f'steps.{name}.outcome': 'success' for name in ids}
        if artifact == 'Anamorph-Windows':
            prerequisites['steps.stage_windows.outputs.public_ok'] = 'true'
        good = dict(prerequisites)
        # Even a green conclusion after continue-on-error must not mask a failed outcome.
        good.update({f'steps.{name}.conclusion': 'success' for name in ids})
        cases = [('valid', good, 'success', True),
                 ('pluginval-only failure', good, 'failure', True),
                 ('cancelled job', good, 'cancelled', False)]
        cases.extend(failed_inputs(good, prerequisites))
        if artifact == 'Anamorph-Windows':
            late_failure = {**good, 'steps.stage_windows.outcome': 'failure'}
            cases.append(('PDB failure after public checkpoint', late_failure, 'failure', True))
        elif artifact == 'Anamorph-macOS':
            failed_receipt = {**good, 'steps.installed_receipts.outcome': 'failure'}
            cases.append(('installer-only failure', failed_receipt, 'failure', True))

        # Same-run liveness: omit each prerequisite independently. Removing
        # !cancelled() restores implicit success() and loses the beta artifact.
        terms = ['!cancelled()', *(f"{k} == '{v}'" for k, v in prerequisites.items())]
        reference = ' && '.join(terms)
        verify(artifact, reference, cases)
        mutants = {term: ' && '.join(terms[:i] + terms[i+1:]) for i, term in enumerate(terms)}
        mutants['wrong step'] = reference.replace('steps.tests.', 'steps.icon_staged.')
        mutants['conclusion'] = reference.replace('steps.tests.outcome', 'steps.tests.conclusion')
        mutants['cancelled job'] = reference.replace('!cancelled()', 'always()')
        if artifact == 'Anamorph-Windows':
            mutants['nonempty output'] = reference.replace("== 'true'", "!= ''")
        for label, changed in mutants.items():
            try:
                verify(artifact, changed, cases)
            except RoutingError:
                continue
            raise RoutingError(f'{artifact}: survived mutation of {label}')
        verify(artifact, upload_condition(data[job], artifact), cases)
        report[artifact] = {'fixtures': len(cases), 'rejected_mutations': list(mutants)}

    # Diagnostic artifacts must still be selectable after failed validation,
    # subject to their own checkpoints. No installer or upload is executed.
    for artifact, job, checkpoint, value in (
            ('Anamorph-Windows-debug', 'windows', 'steps.stage_windows.outputs.debug_artifacts', 'true'),
            ('Anamorph-macOS-debug', 'macos', 'steps.package.outputs.debug_artifacts', 'true'),
            ('Anamorph-Windows-Save-custody', 'windows', 'steps.build.outcome', 'success'),
            ('Anamorph-macOS-Test69-attempt-${{ github.run_attempt }}', 'macos', 'steps.build.outcome', 'success')):
        failed = {'steps.tests.outcome': 'failure', 'steps.windows_custody.outcome': 'failure',
                  'steps.test69_manifest.outcome': 'failure', 'steps.package.outcome': 'failure'}
        ready = {**failed, checkpoint: value}
        cases = [('failed validation', ready, 'failure', True),
                 ('cancelled job', ready, 'cancelled', False)]
        cases.extend(failed_inputs(ready, (checkpoint,), 'failure'))
        if artifact == 'Anamorph-macOS-debug':
            skipped = {**ready, 'steps.package.outcome': 'skipped'}
            cases.append(('skipped package', skipped, 'failure', False))
        verify(artifact, upload_condition(data[job], artifact), cases)
        report[artifact] = {'fixtures': len(cases)}
    return report


def memcheck_upload_self_test(build):
    """Check the real upload predicate under ordinary/failure/cancellation states."""
    body = jobs(build)['sanitizers'].split('      - name: Retain individual memcheck logs and exit statuses\n', 1)[1]
    body = body.split('\n      - name:', 1)[0]
    match = re.search(r'^        if: ([^\n]*)\n((?:          [^\n]*\n)*)', body, re.M)
    condition = match[2].strip() if match[1].strip() == '>-' else match[1].strip()

    def verify_condition(source):
        records = []
        for status in ('success', 'failure', 'cancelled'):
            for outcome in ('success', 'failure', 'cancelled', 'skipped', ''):
                actual = step_selected(source, {'steps.memcheck.outcome': outcome}, status)
                assert actual == (outcome in ('success', 'failure', 'cancelled')), (status, outcome, source)
                records.append({'job_status': status, 'memcheck_outcome': outcome, 'upload': actual})
        return records

    records = verify_condition(condition)
    mutants = ["${{ !cancelled() && steps.memcheck.outcome != 'skipped' }}",
               'always()', "steps.memcheck.outcome != 'skipped'"]
    for mutant in mutants:
        try:
            verify_condition(mutant)
        except AssertionError:
            pass
        else:
            raise AssertionError('memcheck upload negative control escaped: ' + mutant)
    assert 'if-no-files-found: error' in body and 'path: build/valgrind-logs' in body
    return {'cases': records, 'rejected_controls': mutants}


LR4_SELECTOR = 'ANAMORPH_LR4_DIAGNOSTIC_TESTS'
LR4_MATRIX_VALUE = '${{matrix.lr4-diagnostic}}'
LR4_SUFFIX = '${{matrix.artifact-suffix}}'
LR4_CONFIGURES = {
    'sanitizers': (('Configure (Clang, ASan + UBSan + vptr)', 'build-san'),
                   ('Configure + build both suites (unsanitized, for valgrind)', 'build-vg')),
    'fuzz': (('Configure (Clang, libFuzzer + ASan + UBSan)', 'build-fuzz'),),
}
LR4_UPLOADS = {
    'sanitizers': ('Retain individual memcheck logs and exit statuses', 'Anamorph-memcheck-results'),
    'fuzz': ('Upload fuzz findings', 'Anamorph-fuzz-findings'),
}
# Ordered step names and exact argv after any configure command. These
# commands run under the runner's default fail-fast shell in both profiles.
LR4_EXECUTION = {
    'sanitizers': (
        (LR4_CONFIGURES['sanitizers'][0][0], ()),
        ('Build test targets (sanitized)', ('cmake --build build-san --target AnamorphTests AnamorphStateTests',)),
        ('Self-tests under ASan + UBSan', (
            './build-san/AnamorphTests_artefacts/RelWithDebInfo/AnamorphTests',
            './build-san/AnamorphStateTests_artefacts/RelWithDebInfo/AnamorphStateTests')),
        (LR4_CONFIGURES['sanitizers'][1][0], ('cmake --build build-vg --target AnamorphTests AnamorphStateTests',)),
        ('valgrind memcheck (both suites)', (
            'python3 scripts/run-memcheck.py --self-test',
            'exec python3 scripts/run-memcheck.py --build-dir build-vg --log-dir build/valgrind-logs')),
    ),
    'fuzz': (
        (LR4_CONFIGURES['fuzz'][0][0], ()),
        ('Build the fuzz target', ('cmake --build build-fuzz --target AnamorphFuzzState',)),
        ('Fuzz filesystem lifecycle controls', ('python3 tests/fuzz_isolation_tests.py ./build-fuzz/AnamorphFuzzState',)),
        ('Fuzz setStateInformation (bounded, fixed seed)', (
            'mkdir -p fuzz-findings',
            './build-fuzz/AnamorphFuzzState tests/fuzz-corpus -seed=20260818 -max_total_time=90 '
            '-rss_limit_mb=4096 -print_final_stats=1 -artifact_prefix=fuzz-findings/')),
    ),
}


def lr4_fields(text, indent):
    """Read fields at a single level of the repository's workflow indentation."""
    fields = {}
    matches = list(re.finditer(r'^' + ' ' * indent + r'([a-z][a-z0-9-]*): *([^\n]*)\n?', text, re.M))
    for index, match in enumerate(matches):
        name = match[1]
        if name in fields:
            raise RoutingError('LR4 workflow field appears more than once: ' + name)
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        lines = []
        for line in text[match.end():end].splitlines():
            if line.strip() and len(line) - len(line.lstrip(' ')) <= indent:
                if line.lstrip().startswith('#'):
                    continue
                break
            lines.append(line)
        fields[name] = (match[2], '\n'.join(lines))
    return fields


def lr4_scalar(field):
    """Read a scalar in the checked workflow subset, without executing it."""
    if field is None:
        return ''
    value, block = field
    value = value.strip()
    if value.startswith(("'", '"')):
        quoted = re.fullmatch(r"""("(?:[^"\\]|\\.)*"|'(?:[^']|'')*')(?:\s+#.*)?""", value)
        if not quoted:
            raise RoutingError('LR4 workflow scalar uses unsupported quoting')
        token = quoted[1]
        return json.loads(token) if token[0] == '"' else token[1:-1].replace("''", "'")
    value = re.split(r'^#|\s+#', value, maxsplit=1)[0].strip()
    if not re.fullmatch(r'[|>][-+]?', value):
        return value
    lines = textwrap.dedent(block).splitlines()
    if value.startswith('|'):
        return '\n'.join(lines)
    # YAML folding preserves blank and more-indented lines. In command
    # position any retained newline is significant to the shell.
    return ''.join(line + (' ' if line and next_line
                           and not line[0].isspace() and not next_line[0].isspace()
                           else '\n')
                   for line, next_line in zip(lines, lines[1:] + ['']))


def lr4_expression_spacing(text):
    """Normalize only interpolation spacing, preserving surrounding literals."""
    return re.sub(r'\$\{\{\s*([\w.-]+)\s*\}\}', lambda m: '${{' + m[1] + '}}', text)


def lr4_commands(step, name):
    """Only direct commands, one per logical line. Never execute workflow text."""
    for key in ('if', 'continue-on-error', 'run'):
        value, block = step.get(key, ('', ''))
        if block.strip() and not re.fullmatch(r'\s*[|>][-+]?(?:\s+#.*)?\s*', value):
            raise RoutingError(name + ': unsupported multiline ' + key)
    if 'if' in step and lr4_expression_spacing(lr4_scalar(step['if'])) not in ('true', '${{true}}'):
        raise RoutingError(name + ': step must run for both profiles')
    if ('continue-on-error' in step
            and lr4_expression_spacing(lr4_scalar(step['continue-on-error'])) not in ('false', '${{false}}')):
        raise RoutingError(name + ': step must propagate failure')
    if step.keys() - {'name', 'run', 'env', 'id', 'if', 'continue-on-error'} or 'run' not in step:
        raise RoutingError(name + ': unsupported LR4 run step')
    commands, args = [], []
    for line in lr4_expression_spacing(lr4_scalar(step['run'])).splitlines():
        # Strip only unambiguous comments. A backslash in a comment cannot
        # continue a command. Quoting must balance on each physical line.
        code = re.split(r'^#|\s+#', line, maxsplit=1)[0]
        if code != line and code.endswith('\\'):
            raise RoutingError(name + ': comment after LR4 line continuation')
        line = code
        continued = line.endswith((' \\', '\t\\'))
        if continued:
            line = line[:-1]
        if '\\' in line or '#' in line:
            raise RoutingError(name + ': unsupported LR4 shell syntax')
        # Only the literal cache reset can precede a configure invocation.
        # Quoted control operators are arguments, not shell control flow.
        if not commands and not args and name.startswith('Configure '):
            line = re.sub(r'^\s*ccache\s+--zero-stats\s*\|\|\s*true\s*(?:&&\s*|$)', '', line)
        tokens = shlex.shlex(line, posix=True, punctuation_chars=True)
        tokens.whitespace_split = True
        try:
            args.extend(tokens)
        except ValueError as exc:
            raise RoutingError(name + ': unsupported quoting in LR4 command') from exc
        if not continued and args:
            commands.append(args)
            args = []
    if args:
        raise RoutingError(name + ': incomplete LR4 command')
    return commands


LR4_IGNORELIST = '${{github.workspace}}/scripts/ubsan-ignorelist.txt'
LR4_ASAN = {
    'Self-tests under ASan + UBSan': ('detect_leaks=1:check_initialization_order=1:'
                                      'strict_init_order=1:strict_string_checks=1'),
    'Fuzz filesystem lifecycle controls': 'detect_leaks=0',
    'Fuzz setStateInformation (bounded, fixed seed)': 'detect_leaks=0',
}


def lr4_detector_options(directory):
    if directory == 'build-vg':
        return {'CMAKE_BUILD_TYPE': 'Release', 'CMAKE_CXX_FLAGS': '-DANAMORPH_NO_ALLOC_GUARD'}
    options = {'CMAKE_BUILD_TYPE': 'RelWithDebInfo',
               'CMAKE_C_COMPILER': 'clang-${{env.ANAMORPH_CLANG_VERSION}}',
               'CMAKE_CXX_COMPILER': 'clang++-${{env.ANAMORPH_CLANG_VERSION}}'}
    c = cxx = '-fsanitize=address,undefined'
    compile_only = ' -fno-omit-frame-pointer'
    # Clang 21 removed vptr from undefined. Keep it on C++ and the
    # executable link. The fuzzer driver itself remains target-scoped.
    if directory == 'build-san':
        extra = ',float-divide-by-zero,implicit-conversion,unsigned-shift-base,local-bounds,nullability'
        c += extra
        cxx += ',vptr' + extra
        compile_only = ' -fsanitize-ignorelist=' + LR4_IGNORELIST + compile_only
    else:
        options.update(ANAMORPH_BUILD_FUZZ='ON', ANAMORPH_BUILD_TESTS='OFF')
    return {**options, 'CMAKE_C_FLAGS': c + compile_only, 'CMAKE_CXX_FLAGS': cxx + compile_only,
            'CMAKE_EXE_LINKER_FLAGS': cxx}


def lr4_environment(field, indent):
    """Only the flat env maps used in the workflow. A nested decoy cannot set an option."""
    if field is None:
        return {}
    header, block = field
    if header.strip() and not header.lstrip().startswith('#'):
        raise RoutingError('expected a block LR4 environment')
    env = {}
    for line in block.splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        match = re.fullmatch(' ' * indent + r'([A-Za-z_][A-Za-z_0-9]*):[ \t]+(.+)', line)
        if not match:
            raise RoutingError('unsupported LR4 environment entry')
        key, value = match.groups()
        if key in env:
            raise RoutingError('duplicate LR4 environment variable ' + key)
        env[key] = lr4_expression_spacing(lr4_scalar((value, '')))
    return env


def lr4_check_environment(name, env):
    # Clang can append driver options even after CMake's recorded flags.
    if 'CCC_OVERRIDE_OPTIONS' in env:
        raise RoutingError(name + ': unexpected CCC_OVERRIDE_OPTIONS')
    # Only the Valgrind process may opt out of the DSP denormal assertion.
    ftz = '1' if name == 'valgrind memcheck (both suites)' else None
    if env.get('ANAMORPH_TESTS_NO_FTZ') != ftz:
        raise RoutingError(name + ': ANAMORPH_TESTS_NO_FTZ must be confined to Memcheck')
    if name == 'Build test targets (sanitized)' and env.get('CCACHE_EXTRAFILES') != LR4_IGNORELIST:
        raise RoutingError(name + ': CCACHE_EXTRAFILES must hash the sanitizer ignorelist')
    if name not in LR4_ASAN:
        return {}
    required = {'ASAN_OPTIONS': LR4_ASAN[name], 'UBSAN_OPTIONS': 'print_stacktrace=1:halt_on_error=1'}
    for key, value in required.items():
        # Compare all entries, including repeats and an appended exitcode=0.
        if sorted(env.get(key, '').split(':')) != sorted(value.split(':')):
            raise RoutingError(name + ': incorrect effective ' + key)
    if 'LSAN_OPTIONS' in env:
        raise RoutingError(name + ': unexpected LSAN_OPTIONS override')
    return {key: env[key] for key in required}


def lr4_configure_step(commands, directory):
    lookups, builds = [], []
    for args in commands:
        if args[0] != 'cmake' or any(re.fullmatch(r'[;&|<>]+', token) for token in args):
            raise RoutingError(directory + ': expected a direct LR4 configure command')
        if args[:3] == ['cmake', '--build', directory]:
            if not lookups:
                raise RoutingError(directory + ': build before configure')
            builds.append(args)
            continue
        lookups.append(args[1:])
    if len(lookups) != 1:
        raise RoutingError(directory + ': expected exactly one active LR4 configure command')

    selectors = []
    options = {}
    build_dirs = []
    arguments = iter(lookups[0])
    for arg in arguments:
        if arg.startswith('-B'):
            build_dirs.append(arg[2:] or next(arguments, ''))
        elif arg.startswith('-D'):
            key, sep, value = (arg[2:] or next(arguments, '')).partition('=')
            key = key.split(':', 1)[0]
            if key == LR4_SELECTOR:
                selectors.append(value if sep else None)
            elif key in options or not sep or not key.isidentifier():
                raise RoutingError(f'{directory}: duplicate or malformed {key}')
            else:
                options[key] = value
        elif not (arg.startswith('-G') and (arg[2:] or next(arguments, '')) == 'Ninja'):
            raise RoutingError(directory + ': unsupported LR4 configure option ' + arg)
    if len(build_dirs) != 1 or str(PurePosixPath(build_dirs[0])) != directory:
        raise RoutingError(directory + ': LR4 configure targets the wrong build directory')
    if selectors != [LR4_MATRIX_VALUE]:
        raise RoutingError(directory + ': expected one active LR4 selector from matrix.lr4-diagnostic')
    required = lr4_detector_options(directory)
    for key, value in required.items():
        actual = options.get(key, '')
        if key.endswith('_FLAGS'):
            actual, value = sorted(actual.split()), sorted(value.split())
        if actual != value:
            raise RoutingError(f'{directory}: missing or incorrect {key}')
    # A later configuration-specific variable can undo a correct global
    # flag, e.g. CMAKE_CXX_FLAGS_RELWITHDEBINFO=-fno-sanitize=all.
    for key, value in options.items():
        if key in ('CMAKE_C_COMPILER_LAUNCHER', 'CMAKE_CXX_COMPILER_LAUNCHER'):
            if value != '${{env.ANAMORPH_COMPILER_LAUNCHER}}':
                raise RoutingError(f'{directory}: unexpected {key}')
        elif key.startswith('CMAKE_') and key not in required and key != 'CMAKE_EXPORT_COMPILE_COMMANDS':
            raise RoutingError(f'{directory}: unexpected {key}')
    return builds


def verify_lr4_bindings(job, body, workflow_env=None):
    fields = lr4_fields(body, 4)
    if ('defaults' in fields or 'continue-on-error' in fields
            or re.search(r'^    (?![a-z][a-z0-9-]*:)[^ #\n]', body, re.M)):
        raise RoutingError(job + ': unexpected LR4 job execution override')
    steps_field = fields.get('steps')
    if not steps_field or lr4_scalar(steps_field):
        raise RoutingError(job + ': expected an active steps list')
    # A bare dash can introduce a command on a later line. Do not misread
    # it as the unused tail of the preceding step.
    if re.search(r'^      (?!- [a-z][a-z0-9-]*:)[^ #\n]', steps_field[1], re.M):
        raise RoutingError(job + ': unsupported LR4 step header')
    parts = re.split(r'^      - ', steps_field[1], flags=re.M)[1:]
    steps = []
    for part in parts:
        text = '        ' + part
        if re.search(r'^        (?![a-z][a-z0-9-]*:)[^ #\n]', text, re.M):
            raise RoutingError(job + ': unsupported LR4 step field')
        steps.append(lr4_fields(text, 8))

    def step_named(name):
        matches = [step for step in steps if lr4_scalar(step.get('name')) == name]
        if len(matches) != 1:
            raise RoutingError(job + ': missing or ambiguous active LR4 step ' + name)
        return matches[0]

    configure = dict(LR4_CONFIGURES[job])
    job_env = lr4_environment(fields.get('env'), 6)
    # An extra run step could reconfigure the same directory between the
    # inspected configure and build. The only other shell step reports stats.
    required = {name for name, _ in LR4_EXECUTION[job]}
    for step in steps:
        name = lr4_scalar(step.get('name'))
        if 'run' in step and name not in required:
            if (name != 'Compiler cache statistics'
                    or lr4_scalar(step['run']).split() != 'ccache --show-stats --verbose || true'.split()):
                raise RoutingError(job + ': unexpected LR4 run step ' + name)
    previous = -1
    environments = {}
    for name, expected in LR4_EXECUTION[job]:
        step = step_named(name)
        current = steps.index(step)
        if current <= previous:
            raise RoutingError(name + ': incorrect LR4 step order')
        previous = current
        commands = lr4_commands(step, name)
        local = {**job_env, **lr4_environment(step.get('env'), 10)}
        env = {**(workflow_env or {}), **local}
        if name in configure:
            commands = lr4_configure_step(commands, configure[name])
            if 'ANAMORPH_CLANG_VERSION' in local:
                raise RoutingError(name + ': must use the workflow Clang pin')
            for key in ('CFLAGS', 'CXXFLAGS', 'LDFLAGS', 'ANAMORPH_COMPILER_LAUNCHER'):
                if key in env:
                    raise RoutingError(name + ': unexpected environment override ' + key)
        checked = lr4_check_environment(name, env)
        if checked:
            environments[name] = checked
        if commands != [command.split() for command in expected]:
            raise RoutingError(name + ': expected direct LR4 commands in order')
        if name == 'valgrind memcheck (both suites)' and lr4_scalar(step.get('id')) != 'memcheck':
            raise RoutingError(name + ': missing memcheck evidence id')

    upload_step, upload_name = LR4_UPLOADS[job]
    cache = step_named('Restore the compiler cache')
    upload = step_named(upload_step)
    clang_key = 'ccache-ubuntu-' + job + LR4_SUFFIX + '-clang${{env.ANAMORPH_CLANG_VERSION}}-'
    rules = ((cache, 'actions/cache@', 'key', clang_key + '${{github.run_id}}'),
             (cache, 'actions/cache@', 'restore-keys', clang_key),
             (upload, 'actions/upload-artifact@', 'name', upload_name + LR4_SUFFIX))
    for step, action, field, expected in rules:
        with_fields = lr4_fields(step.get('with', ('', ''))[1], 10)
        value = lr4_expression_spacing(lr4_scalar(with_fields.get(field)).strip())
        if not lr4_scalar(step.get('uses')).startswith(action) or value != expected:
            raise RoutingError(job + ': LR4 ' + action.split('@')[0] + ' ' + field + ' must preserve the profile suffix')
    return {'configure_builds': [directory for _, directory in LR4_CONFIGURES[job]],
            'required_steps_in_order': [name for name, _ in LR4_EXECUTION[job]],
            'sanitizer_environments': environments,
            'separate_cache_key_restore_prefix_and_evidence_name': True}


def lr4_binding_controls():
    """Run good and bad inert workflow fragments through the same binding checker."""
    results = {}
    for job in LR4_CONFIGURES:
        upload_step, upload_name = LR4_UPLOADS[job]
        # Include the three distinct flag assignments in the folded bodies.
        # The controls below remove and alter each independently.
        target = LR4_CONFIGURES[job][0][1]
        options = lr4_detector_options(target)
        flags = ''.join(f'          -D{key}:STRING="{value}"\n' for key, value in options.items())
        asan = ('detect_leaks=1:check_initialization_order=1:strict_init_order=1:strict_string_checks=1'
                if job == 'sanitizers' else 'detect_leaks=0')
        runtime = ('        env:\n'
                   f'          ASAN_OPTIONS: "{asan}" # local\n'
                   "          UBSAN_OPTIONS: 'print_stacktrace=1:halt_on_error=1'\n")
        # Folded and literal bodies, escaping, quoting and an unrelated
        # option are valid variations of the active command.
        configure = [
            f'      - name: {name}\n'
            + ('        run: >- # folded configure\n'
               '          ccache --zero-stats || true &&\n'
               f'          cmake -B "{directory}"\n'
               f'          -D "{LR4_SELECTOR}:BOOL=${{{{ matrix.lr4-diagnostic }}}}"\n'
               + flags + '          -DCMAKE_EXPORT_COMPILE_COMMANDS=ON\n'
               if directory != 'build-vg'
               else '        run: |\n'
                    f'          cmake -B ./{directory} -DCMAKE_BUILD_TYPE=Release '
                    '-DCMAKE_CXX_FLAGS="-DANAMORPH_NO_ALLOC_GUARD" \\\n'
                    f'            -D{LR4_SELECTOR}=${{{{ matrix.lr4-diagnostic }}}}\n'
                    f'          cmake --build {directory} --target AnamorphTests AnamorphStateTests\n')
            for name, directory in LR4_CONFIGURES[job]
        ]
        clang = f'ccache-ubuntu-{job}${{{{ matrix.artifact-suffix }}}}-clang${{{{ env.ANAMORPH_CLANG_VERSION }}}}-'
        other = ('      - name: Restore the compiler cache\n'
                 '        uses: actions/cache@fixture\n'
                 '        with:\n'
                 f'          key: {clang}${{{{ github.run_id }}}}\n'
                 '          restore-keys: |-\n'
                 f'            {clang}\n'
                 f'      - name: {upload_step}\n'
                 '        uses: actions/upload-artifact@fixture\n'
                 '        with:\n'
                 f'          name: {upload_name}${{{{ matrix.artifact-suffix }}}}\n')
        if job == 'sanitizers':
            actions = (configure[0]
                       + '      - name: Build test targets (sanitized)\n'
                         '        run: cmake  --build "build-san" --target AnamorphTests AnamorphStateTests\n'
                         '      - name: Self-tests under ASan + UBSan\n'
                       + runtime
                       + '        run: |\n'
                         '          "./build-san/AnamorphTests_artefacts/RelWithDebInfo/AnamorphTests"\n'
                         '          ./build-san/AnamorphStateTests_artefacts/RelWithDebInfo/AnamorphStateTests\n'
                       + configure[1]
                       + '      - name: valgrind memcheck (both suites)\n'
                         '        id: memcheck\n'
                         '        env:\n'
                         '          ANAMORPH_TESTS_NO_FTZ: 1\n'
                         '        run: |\n'
                         '          python3 scripts/run-memcheck.py --self-test\n'
                         '          exec python3 scripts/run-memcheck.py --build-dir build-vg \\\n'
                         '            --log-dir build/valgrind-logs\n')
            launches = ('"./build-san/AnamorphTests_', './build-san/AnamorphStateTests_', 'exec python3')
        else:
            actions = (configure[0]
                       + '      - name: Build the fuzz target\n'
                         '        run: cmake --build build-fuzz --target AnamorphFuzzState\n'
                         '      - name: Fuzz filesystem lifecycle controls\n'
                       + runtime
                       + '        run: python3 tests/fuzz_isolation_tests.py ./build-fuzz/AnamorphFuzzState\n'
                         '      - name: Fuzz setStateInformation (bounded, fixed seed)\n'
                       + runtime
                       + '        run: |\n'
                         '          mkdir -p fuzz-findings\n'
                         "          './build-fuzz/AnamorphFuzzState' tests/fuzz-corpus \\\n"
                         '            -seed=20260818 -max_total_time=90 -rss_limit_mb=4096 \\\n'
                         '            -print_final_stats=1 -artifact_prefix=fuzz-findings/\n')
            launches = ("'./build-fuzz/AnamorphFuzzState'",)
        cache_env = ('    env:\n      CCACHE_EXTRAFILES: ${{ github.workspace }}/scripts/ubsan-ignorelist.txt\n'
                     if job == 'sanitizers' else '')
        good = cache_env + '    steps:\n' + actions + other
        verify_lr4_bindings(job, good)
        bad = {}
        selector_error = 'expected one active LR4 selector'
        for index, (_, directory) in enumerate(LR4_CONFIGURES[job]):
            section = configure[index]
            start = good.index(section)
            # Preserve a valid configure invocation when removing the flag.
            omitted = section.replace(' \\\n', '\n') if directory == 'build-vg' else section
            omitted = re.sub(r'^ +-D(?: "|ANAMORPH_LR4_DIAGNOSTIC_TESTS)[^\n]*\n', '',
                             omitted, count=1, flags=re.M)
            for label, broken in (
                    ('omitted', omitted),
                    ('forced OFF', section.replace('${{ matrix.lr4-diagnostic }}', 'OFF')),
                    ('forced ON', section.replace('${{ matrix.lr4-diagnostic }}', 'ON'))):
                bad[directory + ' ' + label] = (good[:start] + broken + good[start + len(section):],
                                                selector_error)
        for field, line in [('cache key', f'key: {clang}'), ('restore key', f'            {clang}\n'),
                            ('evidence name', f'name: {upload_name}${{{{ matrix.artifact-suffix }}}}')]:
            bad[field] = (good.replace(line, line.replace('${{ matrix.artifact-suffix }}', ''), 1),
                          'must preserve the profile suffix')
        argv = '-D "' + LR4_SELECTOR + ':BOOL='
        bad['override after valid option'] = (good.replace(
            '          -DCMAKE_EXPORT_COMPILE_COMMANDS', f'          -D{LR4_SELECTOR}=OFF\n'
            '          -DCMAKE_EXPORT_COMPILE_COMMANDS', 1), selector_error)
        bad_run = (f'      - name: {LR4_CONFIGURES[job][0][0]}\n'
                   '        run: |\n'
                   f'          cmake -B "{target}" -DCMAKE_EXPORT_COMPILE_COMMANDS=ON\n'
                   f'          # cmake -B "{target}" -D{LR4_SELECTOR}=${{{{ matrix.lr4-diagnostic }}}}\n')
        bad['commented decoy in literal body'] = (good.replace(configure[0], bad_run, 1), selector_error)
        bad['environment decoy'] = (good.replace(argv, '-D "OTHER_VAR:BOOL=', 1).replace(
            '        run: >- # folded configure\n',
            f'        env:\n          {LR4_SELECTOR}: ${{{{ matrix.lr4-diagnostic }}}}\n'
            '        run: >- # folded configure\n', 1), selector_error)
        bad['duplicate configure'] = (good.replace('          -DCMAKE_EXPORT_COMPILE_COMMANDS=ON\n',
            '          -DCMAKE_EXPORT_COMPILE_COMMANDS=ON\n\n'
            f'          cmake -B {target} -D{LR4_SELECTOR}=OFF\n', 1),
            'expected exactly one active LR4 configure command')
        bad['disabled configure'] = (good.replace('        run: >- # folded configure\n',
            '        if: false\n        run: >- # folded configure\n', 1), 'must run for both profiles')
        direct = 'expected direct LR4 commands'
        bad['late reconfigure'] = (good + '      - run: cmake -B ' + target + ' -D' + LR4_SELECTOR + '=OFF\n',
                                   'unexpected LR4 run step')
        bad['nested reconfigure'] = (good + '      - # configure\n'
                                     '          run: cmake -B ' + target + ' -D' + LR4_SELECTOR + '=OFF\n',
                                     'unsupported LR4 step header')
        bad['view only'] = (good.replace('cmake -B', 'cmake -N -B', 1), 'unsupported LR4 configure option')
        for name, _ in LR4_EXECUTION[job]:
            header = '      - name: ' + name + '\n'
            bad[name + ' OFF only'] = (good.replace(header, header + "        if: matrix.lr4-diagnostic == 'OFF'\n"),
                                       'must run for both profiles')
            bad[name + ' nonblocking'] = (good.replace(header, header + '        continue-on-error: true\n'),
                                          'must propagate failure')
        for launch in launches:
            for prefix in ('echo ', '# '):
                bad[prefix + launch] = (good.replace(launch, prefix + launch), direct)
        if job == 'sanitizers':
            build = '          cmake --build build-vg --target AnamorphTests AnamorphStateTests\n'
            chained = (build.rstrip() + f' && cmake -B build-vg -D{LR4_SELECTOR}=OFF'
                       ' && cmake --build build-vg --target AnamorphTests\n')
            bad['build followed by configure override'] = (
                good.replace(build, chained, 1), 'expected a direct LR4 configure command')
            bad['ignored State failure'] = (good.replace('/AnamorphStateTests\n', '/AnamorphStateTests || true\n'), direct)
            bad['no Memcheck liveness'] = (good.replace('          python3 scripts/run-memcheck.py --self-test\n', ''), direct)
            bad['only DSP for Memcheck'] = (good.replace(build, build.replace(' AnamorphStateTests', '')), direct)
            bad['wrong Memcheck directory'] = (good.replace('--build-dir build-vg', '--build-dir build-san'), direct)
            bad['continued comment'] = (good.replace('--build-dir build-vg ', '--build-dir build-vg \\ # '),
                                        'comment after LR4 line continuation')
            bad['different shell'] = (good.replace('        id: memcheck', '        shell: bash {0}\n        id: memcheck'),
                                      'unsupported LR4 run step')
        else:
            bad['wrong target'] = (good.replace('--target AnamorphFuzzState', '--target AnamorphTests'), direct)
            bad['no time limit'] = (good.replace(' -max_total_time=90', ''), direct)
            bad['inert lifecycle'] = (good.replace('run: python3', 'run: echo python3'), direct)
            start = actions.index('      - name: Fuzz filesystem')
            split = actions.index('      - name: Fuzz setStateInformation')
            reversed_steps = actions[:start] + actions[split:] + actions[start:split]
            bad['lifecycle too late'] = (good.replace(actions, reversed_steps), 'incorrect LR4 step order')
        for key in ('CMAKE_C_COMPILER', 'CMAKE_CXX_COMPILER', 'CMAKE_C_FLAGS', 'CMAKE_CXX_FLAGS',
                    'CMAKE_EXE_LINKER_FLAGS'):
            line = f'          -D{key}:STRING="{options[key]}"\n'
            bad['missing ' + key] = (good.replace(line, ''), 'missing or incorrect ' + key)
            bad['duplicate ' + key] = (good.replace(line, line + line), 'duplicate or malformed ' + key)
        build_step = '      - name: ' + LR4_EXECUTION[job][1][0] + '\n'
        override = '        env:\n          CCC_OVERRIDE_OPTIONS: "+-fno-sanitize=all"\n'
        bad['driver override'] = (good.replace(build_step, build_step + override), 'CCC_OVERRIDE_OPTIONS')
        bad['late override'] = (good.replace(flags, flags + '          -D CMAKE_CXX_FLAGS=-O2\n'),
                                'duplicate or malformed CMAKE_CXX_FLAGS')
        bad['per-config override'] = (good.replace(flags, flags +
            '          -DCMAKE_C_FLAGS_RELWITHDEBINFO=-fno-sanitize=all\n'), 'unexpected CMAKE_C_FLAGS_RELWITHDEBINFO')
        bad['omit frame pointer'] = (good.replace(' -fno-omit-frame-pointer', '', 1), 'incorrect CMAKE_C_FLAGS')
        bad['wrong compiler'] = (good.replace('clang++-', 'clang-', 1), 'incorrect CMAKE_CXX_COMPILER')
        bad['pin override'] = (good.replace('        run: >-', '        env:\n          ANAMORPH_CLANG_VERSION: 19\n'
                                             '        run: >-', 1), 'must use the workflow Clang pin')
        bad['linker decoy'] = (good.replace('-DCMAKE_EXE_LINKER_FLAGS:', '-DUNRELATED:', 1)
                               + '      # ' + flags.splitlines()[-1] + '\n', 'incorrect CMAKE_EXE_LINKER_FLAGS')
        leaks = 'detect_leaks=0' if job == 'sanitizers' else 'detect_leaks=1'
        for name in (('Self-tests under ASan + UBSan',) if job == 'sanitizers' else
                     ('Fuzz filesystem lifecycle controls', 'Fuzz setStateInformation (bounded, fixed seed)')):
            header = '      - name: ' + name + '\n'
            misplaced = good.replace(header + runtime, header).replace(other, other.replace(
                '        uses: actions/cache', runtime + '        uses: actions/cache'))
            bad[name + ' unrelated step'] = (misplaced, name + ': incorrect effective ASAN_OPTIONS')
            for label, changed, reason in (
                    ('leak policy', runtime.replace(asan.split(':')[0], leaks), 'ASAN_OPTIONS'),
                    ('continued UBSan', runtime.replace('halt_on_error=1', 'halt_on_error=0'), 'UBSAN_OPTIONS'),
                    ('zero exit', runtime.replace(asan, asan + ':exitcode=0'), 'ASAN_OPTIONS'),
                    ('later override', runtime.replace('halt_on_error=1', 'halt_on_error=1:halt_on_error=0'),
                     'UBSAN_OPTIONS'),
                    ('duplicate key', runtime + '          ASAN_OPTIONS: detect_leaks=0\n', 'duplicate LR4 environment'),
                    ('leak exit override', runtime + '          LSAN_OPTIONS: exitcode=0\n', 'LSAN_OPTIONS'),
                    ('commented option', runtime.replace('ASAN_OPTIONS:', '# ASAN_OPTIONS:'), 'ASAN_OPTIONS')):
                bad[name + ' ' + label] = (good.replace(header + runtime, header + changed), reason)
        if job == 'sanitizers':
            ftz = '          ANAMORPH_TESTS_NO_FTZ: 1\n'
            bad['job-wide FTZ exemption'] = (good.replace(cache_env, cache_env + ftz[4:]),
                                              'ANAMORPH_TESTS_NO_FTZ')
            bad['missing Memcheck FTZ setting'] = (good.replace(ftz, ''), 'ANAMORPH_TESTS_NO_FTZ')
            bad['vptr on C'] = (good.replace('undefined,', 'undefined,vptr,', 1), 'incorrect CMAKE_C_FLAGS')
            bad['no C++ vptr'] = (good.replace(',vptr,', ',', 1), 'incorrect CMAKE_CXX_FLAGS')
            bad['no ignorelist'] = (good.replace(' -fsanitize-ignorelist=' + LR4_IGNORELIST, '', 1),
                                    'incorrect CMAKE_C_FLAGS')
            bad['stale cached objects'] = (good.replace('CCACHE_EXTRAFILES:', '# CCACHE_EXTRAFILES:'),
                                           'CCACHE_EXTRAFILES must hash')
            bad['sanitized Memcheck'] = (good.replace('-DANAMORPH_NO_ALLOC_GUARD', '-fsanitize=address'),
                                         'build-vg: missing or incorrect CMAKE_CXX_FLAGS')
        else:
            bad['global libFuzzer'] = (good.replace('address,undefined', 'address,undefined,fuzzer', 1),
                                       'incorrect CMAKE_C_FLAGS')
            bad['disabled fuzzer'] = (good.replace('ANAMORPH_BUILD_FUZZ:STRING="ON"', 'ANAMORPH_BUILD_FUZZ=OFF'),
                                      'incorrect ANAMORPH_BUILD_FUZZ')
        for label, (fixture, reason) in bad.items():
            if fixture == good:
                raise AssertionError(job + ': unchanged LR4 fixture ' + label)
            try:
                verify_lr4_bindings(job, fixture)
            except RoutingError as exc:
                if reason in str(exc):
                    continue
                raise AssertionError(job + ': LR4 control failed for the wrong reason: ' + label) from exc
            raise AssertionError(job + ': LR4 binding liveness accepted ' + label)
        results[job] = list(bad)
    return results


def lr4_matrix_self_test(build, release):
    """Retain diagnostic checks on development runs and production gates on reused builds."""
    # The same run bodies can ignore exit statuses under a custom shell.
    # These jobs rely on the runner default and have no working-dir override.
    defaults = re.compile(r"""^['"]?defaults['"]?\s*:""", re.M)
    if not defaults.search('jobs:\n  example: {}\ndefaults:\n  run:\n    shell: bash {0}\n'):
        raise AssertionError('LR4 missed a workflow shell override')
    if defaults.search(build):
        raise RoutingError('review workflow defaults before relying on LR4 run steps')
    selectors = jobs(build)
    direct_caller = re.search(r'^name: (.+)$', build, re.M)[1]
    release_caller = re.search(r'^name: (.+)$', release, re.M)[1]
    checked = {}
    binding_controls = lr4_binding_controls()
    workflow_env = lr4_environment(lr4_fields(build.split('\njobs:\n', 1)[0], 0).get('env'), 2)
    if not workflow_env.get('ANAMORPH_CLANG_VERSION', '').isdigit():
        raise RoutingError('expected a single workflow Clang major')

    def matrix_include(body):
        return re.search(
            r'^    strategy:[ ]*\n(?: {6,}[^\n]*\n)*?'
            r'^      matrix:[ ]*\n(?: {8,}[^\n]*\n)*?'
            r'^(?P<include>        include: >-\n(?P<value>(?: {10,}[^\n]*\n)+))',
            body, re.M)

    for name in ('sanitizers', 'fuzz'):
        body = selectors[name]
        active = matrix_include(body)
        assert active, name + ' needs a strategy.matrix.include selector'
        match = re.fullmatch(
            r"\$\{\{\s*fromJSON\(\s*(.*?)\s*&&\s*'([^']+)'\s*\|\|\s*'([^']+)'\s*\)\s*\}\}",
            active['value'].strip(), re.S)
        assert match, name + ' needs an explicit profile matrix'
        condition, direct, reused = match.groups()
        standard = {'name': name, 'lr4-diagnostic': 'OFF', 'artifact-suffix': ''}
        diagnostic = {'name': name + ' (LR4 diagnostic)', 'lr4-diagnostic': 'ON',
                      'artifact-suffix': '-lr4-diagnostic'}

        def verify_profiles(test_condition, on_true, on_false):
            for caller, expected in ((direct_caller, [standard, diagnostic]),
                                     (release_caller, [standard])):
                chosen = on_true if expression(test_condition, {'github.workflow': caller}) else on_false
                assert json.loads(chosen) == expected, (name, caller, chosen)

        verify_profiles(condition, direct, reused)
        # Keep the expression visible in the job while removing it from the matrix.
        # A whole-job search would still accept this environment entry.
        literal = f'        include: {reused}\n'
        decoy = body[:active.start('include')] + literal + body[active.end('include'):]
        decoy = decoy.replace('    env:\n', '    env:\n      LR4_MATRIX_DECOY: >-\n'
                              + '        ' + ' '.join(active['value'].split()) + '\n', 1)
        assert 'LR4_MATRIX_DECOY:' in decoy and matrix_include(decoy) is None
        mutants = (('diagnostic release job', 'true', direct, reused),
                   ('missing release job', condition, direct, '[]'),
                   ('missing direct diagnostic job', condition, reused, reused))
        for label, test_condition, on_true, on_false in mutants:
            try:
                verify_profiles(test_condition, on_true, on_false)
            except AssertionError:
                continue
            raise AssertionError(name + ': ' + label + ' escaped the profile check')
        checked[name] = {'direct': json.loads(direct), 'reusable_release': json.loads(reused),
                         'rejected_controls': ['selector outside the active matrix', *(m[0] for m in mutants)],
                         'bindings': verify_lr4_bindings(name, body, workflow_env),
                         'rejected_binding_controls': binding_controls[name]}
    return checked


def citation_base_controls(build):
    step = jobs(build)['source-lint'].partition('      - name: Check documentation evidence anchors\n')[2]
    run = re.search(r'^        run: \|\n((?: {10}[^\n]*\n)+)', step, re.M)
    if not run:
        raise RoutingError('missing citation base command')
    shell = re.sub(r'^ {10}', '', run[1], flags=re.M)
    # Reproduce a two-commit first push from an older default-branch point.
    # The stub only records the arguments. The live gate still runs the checker.
    with tempfile.TemporaryDirectory(prefix='citation-base-') as path:
        env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
        env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull)

        def git(*args, stdin=None):
            return subprocess.run(['git', '-c', 'user.name=Fixture',
                                   '-c', 'user.email=fixture@example.invalid', *args],
                                  input=stdin, text=True, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, cwd=path, env=env,
                                  timeout=15, check=True).stdout.strip()

        git('init', '-q')
        tree = git('mktree', stdin='')
        older = git('commit-tree', tree, '-m', 'common base')
        default = git('commit-tree', tree, '-p', older, '-m', 'default advance')
        prev = git('commit-tree', tree, '-p', older, '-m', 'source edit')
        head = git('commit-tree', tree, '-p', prev, '-m', 'citation update')
        git('update-ref', 'HEAD', head)
        git('update-ref', 'refs/remotes/origin/main', default)
        Path(path, 'scripts').mkdir()
        Path(path, 'scripts', 'check-citations.py').write_text(
            'import sys\nprint("CHECK-BASE", *sys.argv[1:])\n', encoding='ascii')
        zero = '0' * 40
        cases = (
            ('first topic push', 'push', 'branch', 'topic', zero, 'main', older),
            ('incremental push', 'push', 'branch', 'topic', prev, 'main', prev),
            ('missing default ref', 'push', 'branch', 'topic', zero, 'missing', prev),
            ('lost predecessor', 'push', 'branch', 'topic', 'f' * 40, 'main', prev),
            ('default branch push', 'push', 'branch', 'main', zero, 'main', prev),
            ('tag push', 'push', 'tag', '1.2.3', zero, 'main', prev),
        )
        for label, event, kind, name, before, branch, expected in cases:
            result = subprocess.run(
                ['bash', '-c', shell], cwd=path, text=True, capture_output=True, timeout=15,
                env=dict(env, GITHUB_EVENT_NAME=event, GITHUB_REF_TYPE=kind, GITHUB_REF_NAME=name,
                         ANAMORPH_CITATION_BEFORE=before, ANAMORPH_CITATION_DEFAULT=branch))
            if result.returncode or f'CHECK-BASE --check --base {expected}' not in result.stdout.splitlines():
                raise RoutingError('citation base control failed for ' + label)
    return [case[0] for case in cases]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-test',action='store_true')
    parser.add_argument('--build',type=Path)
    parser.add_argument('--release',type=Path)
    parser.add_argument('--report',type=Path)
    args = parser.parse_args(); root = Path(__file__).resolve().parent.parent
    if not __debug__:
        parser.error('workflow routing requires Python assertions (disable -O and PYTHONOPTIMIZE)')
    build_path=args.build or root/'.github/workflows/build.yml'
    release_path = args.release or root/'.github/workflows/release.yml'
    build = build_path.read_text()
    release = release_path.read_text()
    product = project_name(root)
    liveness = routing_self_test(build, product)
    permission_liveness = permission_self_test(build, release)
    release_dependency_liveness = release_dependency_self_test(release)
    release_create_liveness = release_create_self_test(release) if product == 'Anamorph' else None
    memcheck_upload_liveness = memcheck_upload_self_test(build) if product == 'Anamorph' else None
    customer_liveness = customer_upload_self_test(build) if product == 'Anamorph' else None
    lr4_matrix_liveness = lr4_matrix_self_test(build, release) if product == 'Anamorph' else None
    citation_base_liveness = citation_base_controls(build) if product == 'Anamorph' else None
    if args.self_test: return
    result = verify(build_path, release_path, root)
    result['same_run_liveness']=liveness
    result['same_run_permission_liveness']=permission_liveness
    result['same_run_release_dependency_liveness']=release_dependency_liveness
    result['same_run_draft_creation_liveness']=release_create_liveness
    result['same_run_memcheck_upload_liveness']=memcheck_upload_liveness
    result['customer_upload_liveness']=customer_liveness
    result['lr4_profile_routing_liveness']=lr4_matrix_liveness
    result['citation_base_liveness'] = citation_base_liveness
    if args.report:
        args.report.parent.mkdir(parents=True,exist_ok=True)
        args.report.write_text(json.dumps(result,indent=2)+'\n')

if __name__ == '__main__': main()
