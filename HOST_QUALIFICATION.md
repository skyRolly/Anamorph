# Phase V production Linux VST3 host qualification

## Binding

Live integrated source fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4,
tree 86501163543510ecb0a8738e420f5b594345fd01. Production Release
VST3 from run 50517253295 attempt 1 Linux job 155874441306, artifact
17322136921, 6,167,010 bytes. The archive SHA-256 was
3d691492384bbe36a54d6d6b45c491eea5f65b141fc80a11a897b08062808e66,
with all six member CRCs passing. Only the VST3 bundle was extracted.
The process maps matched the read-only module at
/inputs/1/Anamorph.vst3/Contents/x86_64-linux/Anamorph.so. ELF SHA-256
9a41dd40adb6dbec8a389c7562700e5e5b9f00921d743c7f033059cda84c2dd8.
REAPER loaded VST3 Anamorph (RollyTech). Hosted compiler Clang
22.1.8, JUCE 9.0.7 ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a,
X11 patch 7f2dfe7fad1668fd2c450c01847a1daddc1a84f5cd95fb4f5423263b0d3cb97d,
effective inventory
2d6562e970195a269ec5dfbd9d37474d2019ef923aa3dcb88a75beb376a0aed6.
[Linux build](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/job/155874441306)

REAPER 7.86/Linux x86-64 f6d046. Verified official archive SHA-256
c2f9d8616bd1dc6175993b82451e1c6e352c6761e7ae6d72400a3f3dfb03bedb,
executable SHA-256
5a3e7719e21f1f29c18aabae13ea683108e1ffdfbbbbbe70f39590b340d44482.
Linux 6.18.64, virtual Intel Xeon Platinum 8573C, authenticated private
Xvfb and xfwm4. CPU cgroup quota 2 CPUs. Direct actual account uid
1000 and Python 3.13.5 ran integrated #287 preflight before every
host run. All eight controls passed including denied outside write,
read-only inputs, namespace refusal, cleanup order and SIGINT/SIGTERM.
A preliminary preflight in an extra user namespace was rejected as
expected because its UID mapping hid root ownership of /usr/bin/bwrap.
The protected direct launcher supplied the verified boundary.

Temporary space used a byte-identical pair of generated juceaide
objects, SHA-256
25125c678755471324e1ba7f95178536252e0e34a6120f47dee6da4e8995105a.
Both paths stayed readable. Their independent copies and destination
mtime were restored after removing only the owned scratch. The
account preset directory metadata matched before and after each run.

## KI-009 bounded nonreproduction

On December 19 2026 at 18:03-18:04 UTC the 73 logged actions ran on
the exact binary with Dummy Audio 44.1 kHz, 512 frames, one instance
and its editor visible. Initial text accepted Space without transport
movement. The intervening host-focused Space started transport.
One click restored the original text-field XID and editability. The
controller selected text and moved the caret to delete a trailing
character. Injected keypad Enter (104) and Return (36) promoted one
private .anamorph file each. Escape closed the reopened prompt and
left both file hashes and promotion counts intact. Native subprocess
exit 0, transfer exit 0. Controller actions used XTEST on an
authenticated display, with PID/UID/XID and exact module mapping
witnesses. This supports controlled nonreproduction. Internal Save
callback counts, native device focus with a physical keyboard and the
original reporter's configuration stay open.

The original wrapper exited 1 at its final bookkeeping mistake:
it expected 14 screenshots. The actual complete plan and retained
raw log show 15 named captures. The verifier had already checked file
XML/hash, focus, transport, promotion counts and outside metadata.
A second independent readback verified 73 rows, both promotion
cookies and all 15 expected names. Screenshot pixels were reclaimed
with the owned scratch, and no image-based assertion is inferred.
The replay itself was not repeated.

## Production wrapper and actual offline host compensation

Test-owned non-extreme stereo pulse frames 12000, 24000, 36000 at
48 kHz. REAPER 7.86 rendered one second of stereo WAV per condition
with distinct unprocessed left reference and right Anamorph track.
One instance, Mix 0, factory-default Velvet Noise with Drive and
Amount zero. Native VST3 state chunks supplied the existing hidden
oversampling setting. Chunk readback before and after render verified
each setting. After actual prepare/render the host pdc and unrounded
chain_pdc_reporting matched the contract. In chain_pdc_mode 1 the
rendered sides aligned exactly. In mode 2 the right side kept the
actual wrapper offset. Three pulses independently witnessed each row.

| Oversampling | Host pdc / chain report | PDC active R minus L | PDC ignored R minus L |
| --- | ---: | ---: | ---: |
| 1x | 0 / 0 | 0 | 0 |
| 2x | 4 / 4 | 0 | 4 |
| 4x | 6 / 6 | 0 | 6 |
| 8x | 6 / 6 | 0 | 6 |

The ignore-PDC rows at 2x/4x/8x discriminate the exact frame
comparison. The first attempt expected updated latency with a
stopped, unprepared device. It preserved the query at 0 for 2x and
terminated. The offline harness then captured the previously cached
value before processing and the updated actual report afterwards.
Launch and preflight on the completed eight-render run exited 0.
This is settled production offline host PDC. Real-time playback
offset, nonzero Drive, modulation, multiband and bypass cases, sample
rate changes and any future candidate wrapper remain separate.
[Host query contract](https://www.reaper.fm/sdk/reascript/reascripthelp.html#TrackFX_GetNamedConfigParm)

## Production session A to B to C to saved B

In a separate owned REAPER project, A was 1x, Mix 0 and reported
0 samples. B was 2x, Mix .25 and 4 samples. REAPER saved its actual
project containing B, 19,903 bytes, SHA-256
a1d47f52ad80541cae99714a90fdfc68763f841d2e96d549bda58910ea99f438.
C was 8x, Mix .75 and 6 samples. The actual REAPER open-project
route reopened the owned B path after C was observed. The restored
B reported 4 samples and Mix .25. Its captured VST3 state chunk
matched the original B byte for byte, SHA-256
60e36f22dfa5724b23f6f4ddcd988c271954904745318482fa18becfa3e59f5e.
All four 48 kHz compensated renders aligned all three pulse frames.
The B and restored B renders were byte-identical. Launcher/preflight
exit 0. This exercise covers actual reloading of a new project with
settled state and does not generalize to legacy session migration,
automation sweeps or multiple instances.

## Measurement boundary

The retained traces include offline render wall times, which include
host and I/O work and do not identify individual callback times.
No reassessment of actual callback percentiles, schedule slack or
worst-case 192 kHz/8x deadline follows from these controlled outputs.
A controlled earlier Dummy Audio playback verified transport and
focus at 44.1 kHz/512, independently of 48 kHz offline renders.
Native callback attribution, physical keys, accessibility, named-host
compatibility across other supported formats and new Level 5 approval
remain unverified. No LR4 selector or production source changed.
