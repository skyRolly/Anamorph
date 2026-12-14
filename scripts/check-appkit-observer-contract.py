#!/usr/bin/env python3
"""Check the bounded, nonshipping AppKit observer and its omission controls."""
from pathlib import Path
import subprocess
import sys

BASE = '4c585246ba0812ba76e3c0d9692d40d7ab9733db'
FILE = 'tests/editor_darwin_return_key_tests.mm'


def validate(source: str, original: str) -> None:
    def require(condition: bool, label: str) -> None:
        if not condition:
            raise ValueError(label)

    deadline = 'juce::Time::getMillisecondCounterHiRes() + 3000.0'
    assertion = '"same-window text input reached its native receiver"'
    result = 'test.require (field != nullptr && field->getText() == name,'
    dispatch = 'route (test.keyEvent (b, key, true), true);'
    for token in (deadline, assertion, result, dispatch):
        require(original.count(token) == 1 and source.count(token) == 1, 'original assertion or deadline')
    for token in ('CFRunLoopRunInMode (kCFRunLoopDefaultMode, 0.01, true)',
                  '[NSApp sendEvent: event]', 'NSDate.distantPast'):
        require(token in original and token in source, 'original event pump')
    start = source.index('const auto accept = [&]')
    end = source.index(dispatch, start)
    block = source[start:end]
    sequence = (
        'heartbeatAttempted', 'heartbeatCompleted', 'heartbeat-wait-finished',
        'textAttempted', 'const auto textPosted = juce::MessageManager::callAsync',
        'textEntered', 'fieldValid : appkit_observer::fieldInvalid', 'beforeInsert',
        '[(id<NSTextInputClient>) b insertText:', 'afterInsert',
        '*textDelivered = true;', 'appkit_observer::published', 'callbackTailReached',
        'if (textPosted) diagnostic->mark (appkit_observer::textAccepted)',
        'test.require (textPosted, "queued text for the actual same-window receiver")',
        assertion, result,
    )
    positions = [block.find(token) for token in sequence]
    require(all(value >= 0 for value in positions) and positions == sorted(positions),
            'stage ordering or missing observation')
    for token in ('heartbeatDeadline', 'heartbeat-wait-finished', 'diagnostic->pump',
                  'pumpReturnedAfterTail', 'text-wait-finished', 'pthread_threadid_np',
                  'isThisTheMessageThread', 'CFRunLoopCopyCurrentMode',
                  '[NSApp isRunning]', '[NSApp isActive]', '[NSApp keyWindow]',
                  '[window firstResponder]', 'std::fflush (stderr)'):
        require(token in source, 'missing context: ' + token)


def main() -> int:
    original = subprocess.check_output(['git', 'show', f'{BASE}:{FILE}'], text=True)
    source = Path(FILE).read_text()
    validate(source, original)
    mutations = (
        ('appkit_observer::beforeInsert', 'appkit_observer::missingBefore'),
        ('appkit_observer::afterInsert', 'appkit_observer::missingAfter'),
        ('appkit_observer::published', 'appkit_observer::missingPublish'),
        ('appkit_observer::callbackTailReached', 'appkit_observer::missingTail'),
        ('pumpReturnedAfterTail', 'missingPumpReturn'),
        ('heartbeat-wait-finished', 'heartbeat-missing'),
        ('juce::Time::getMillisecondCounterHiRes() + 3000.0',
         'juce::Time::getMillisecondCounterHiRes() + 3001.0'),
        ('"same-window text input reached its native receiver"', '"missing assertion"'),
    )
    for old, new in mutations:
        candidate = source.replace(old, new)
        if candidate == source:
            raise SystemExit('mutation not applied: ' + old)
        try:
            validate(candidate, original)
        except ValueError:
            continue
        raise SystemExit('mutation escaped: ' + old)
    print(f'AppKit observer contract: original deadline/assertion and {len(mutations)} omission controls passed')
    return 0


if __name__ == '__main__':
    sys.exit(main())
