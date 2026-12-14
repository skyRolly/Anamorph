#!/usr/bin/env python3
"""Check that the branch-only observer retains the original replay boundary."""
from pathlib import Path
import subprocess

BASE = '09c96912eba0e28cc5235232ff6d2608b159b27e'
path = Path('tests/editor_darwin_return_key_tests.mm')
observed = path.read_text(encoding='utf-8')
original = subprocess.check_output(['git', 'show', f'{BASE}:{path}'], text=True)


def conforms(source):
    necessary = (
        'getMillisecondCounterHiRes() + 3000.0',
        'CFRunLoopRunInMode (kCFRunLoopDefaultMode, 0.01, true)',
        '"same-window text input reached its native receiver"',
        '"native text input completed the name before confirmation"',
        '[(id<NSTextInputClient>) b insertText:',
        '*textDelivered = true;',
        'appkit_pump_trace::postStart', 'appkit_pump_trace::postResult',
        'appkit_pump_trace::cfStart', 'appkit_pump_trace::cfEnd',
        'appkit_pump_trace::nextStart', 'appkit_pump_trace::nextEnd',
        'appkit_pump_trace::sendStart', 'appkit_pump_trace::sendEnd',
        'appkit_pump_trace::callbackStart', 'appkit_pump_trace::callbackEnd',
        'appkit_pump_trace::insertStart', 'appkit_pump_trace::insertEnd',
        'appkit_pump_trace::publishStart', 'appkit_pump_trace::publishEnd',
        'appkit_pump_trace::observed', 'appkit_pump_trace::waitEnd',
        'appkit_pump_trace::cfCpuStart', 'appkit_pump_trace::cfCpuEnd',
        'appkit_pump_trace::cfActivity', 'CLOCK_THREAD_CPUTIME_ID',
        'CFRunLoopObserverCreate', 'CFRunLoopRemoveObserver',
    )
    return (all(part in source for part in necessary)
            and 'heartbeat' not in source.lower()
            and source.count('juce::MessageManager::callAsync') == original.count('juce::MessageManager::callAsync')
            and source.count('insertText:') == original.count('insertText:')
            and source.count('[NSApp sendEvent: event]') == original.count('[NSApp sendEvent: event]'))


if not conforms(observed):
    raise SystemExit('AppKit pump observer changed or omitted a required contract')
for token in ('appkit_pump_trace::cfEnd', 'appkit_pump_trace::nextEnd',
              'appkit_pump_trace::sendEnd', 'appkit_pump_trace::insertEnd',
              '*textDelivered = true;', 'getMillisecondCounterHiRes() + 3000.0'):
    if conforms(observed.replace(token, 'OMITTED', 1)):
        raise SystemExit('source-contract omission was not detected: ' + token)
print('AppKit pump source contract and six omission controls passed')
