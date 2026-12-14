# JUCE 9.0.7 release attribution evidence

This is a bounded engineering inventory, not a legal opinion, full transitive
binary census, native-host test or release acceptance. The target integrated
main at inspection was `4c585246ba0812ba76e3c0d9692d40d7ab9733db`, tree
`42d64a3bbd494dc2644deced42b33405c535d397`; CMake selects JUCE 9.0.7 commit
`ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a`. It remains product version 0.10.1.
The sources under `src/`, `tests/`, `cmake/` and `CMakeLists.txt` are identical
between that main, main `98232689b7dd689b61ff3c56a1842a3d79ed9d25` and the
reviewed JUCE head `0b0a0290004f62c34b33bf05d801d81e8ecf36c5`. The latter is
not the integrated source and the output binaries are not assumed identical.
Two analysis workflow files changed after `0b0a029`; no shipping build flag
change is inferred from that comparison.

## Evidence and classifications

| Evidence | Compiled or linked observation | Boundary |
| --- | --- | --- |
| [Windows job 151250944040](https://github.com/skyRolly/Anamorph/actions/runs/49167681691/job/151250944040), main `98232689` | The exact Release VST3 and Standalone PEs match their respective PDB GUID and age. Each PDB's LTCG compile record, pinned-source translation-unit checksums, same-address module procedures and executable section ranges identify selected FLAC, Ogg, Vorbis, JPEG, PNG, SheenBidi, HarfBuzz, PlutoVG and zlib code. Pinned LunaSVG source and all three stb headers have source-hash-bound code ranges in each image. | This Windows job passed, but its overall run failed on macOS Test 61 and translated State did not run. PDB source-file entries for three FreeType-derived files match the pin but do not by themselves prove that their code survived LTO. The exact `4c585246` Windows run is a separate pending result. |
| [Integrated Linux job 151362619929](https://github.com/skyRolly/Anamorph/actions/runs/49202352620/job/151362619929), main `4c585246` | The loose VST3 and Standalone images each match their split-debug GNU build ID. Their defined code symbols include LunaSVG, PlutoVG, stb truetype and stb image witnesses. | Selected stb image-write and several other named witnesses were not found; LTO, inlining or stripping means that is not proof of exclusion. This is not the later versioned 0.11.0 candidate. |
| [Integrated macOS job 151362620221](https://github.com/skyRolly/Anamorph/actions/runs/49202352620/job/151362620221), main `4c585246` | VST3, AU and Standalone images each match their dSYM UUIDs on both arm64 and x86_64. Each slice has selected LunaSVG, PlutoVG, stb truetype and stb image code symbols. Native and translated DSP/State steps passed in this job. | Selected stb image-write and other names were not observed. They may have been inlined, stripped or removed; symbol absence alone does not prove which. The future 0.11.0 candidate has separate identities. Earlier reviewed-head `0b0a029` macOS evidence is retained separately. |
| Source and configuration | The pinned source and `NOTICE` match the selected upstream texts, including LunaSVG, PlutoVG and all three stb MIT alternatives. The configured JUCE MP3, Opus and WebP flags are zero, and the relevant pinned JUCE sources guard those implementations. Representative disabled names were not found in the inspected final debug symbol records. | The flag and guard establish the stated JUCE paths, not the absence of every independently supplied decoder or all optimized code. Existing Linux object and macOS/Windows configuration receipts remain separately identified in the earlier upgrade record. |
| Redistribution and direct imports | The inspected loose Linux, Windows and macOS ZIPs contain product binaries and resources, not separate Windows runtime DLLs or bundled third-party dynamic libraries identified by filename. The Windows PE imports Microsoft C++ runtime DLLs as well as system DLLs; the installer source does not list those runtime DLLs as files. | A ZIP listing or direct-import table is not a legal determination or proof of every transitive dependency. Installer payloads and the final release assets require their own validation. `NOTICE` and `THIRD_PARTY_LICENSES.md` must accompany binary distribution under release policy. |

The Windows analysis used the matching PDB and PE from the original Release
job; no compiler, linker, `/GL`, optimization or product source setting was
changed. `llvm-pdbutil` and `llvm-readobj` 19.1.7 were run on Linux against the
Windows artifacts. This is cross-platform inspection of native Windows debug
records, not a Windows-host test. The Debian package used to obtain the tools
matched the SHA-256 in the Debian trixie package index; the signed index had
two valid signatures from installed Debian trixie keys and one additional
signature whose key was unavailable. Tool hashes and full input/output
identities are in the JSON reports, except the PDB parser itself:
`llvm-pdbutil` SHA-256
`091425f26f7f625d53cfbf1ac5c40ecab13efcf8ecd21a813413c239e5a403ab`;
`llvm-readobj` SHA-256
`e513bd45eb2b0f4d3740dfa312416a250c2e95c5dd5d4713c0e04d253c89b4eb`.

## Retained artifacts

- Main `98232689` Windows loose artifact `16699494597`, SHA-256
  `0d4691c575693e699b8c4e30e65655ad962445eab158b417d03a1e4c61410f5a`;
  Windows debug artifact `16699704561`, SHA-256
  `161831b2a7a9208d4367f1e65a31c4e9f75711d07a9051ca06781237efa8049c`.
- Main `98232689` Linux artifact `16699372349`, SHA-256
  `5e274d1214face65e01d26d755049803cdb98e35ad80a601c0e8535ee3437748`;
  Linux debug artifact `16699736132`, SHA-256
  `6c2f78b8b3ef2f724a37aa8212446694f65ed50b3d6b1dee41e5527250afe2f0`.
- Main `4c585246` Linux artifact `16713204617`, SHA-256
  `f9729ffe4eaf0a8feb6fcd10d19a4ecd9ae1ab0a26cb8842b9ebd82830c114ab`;
  Linux debug artifact `16714330977`, SHA-256
  `75d3d7b56790ad483b5c0e10193bf5247e132c15ad882f05c59f8c80b59dcf07`.
- Main `4c585246` macOS artifact `16714329414`, SHA-256
  `0f83d5d61ae4485566350cfe414ab982ca8ebba23390d3e3141c5e64cdfedc9b`;
  macOS debug artifact `16714389214`, SHA-256
  `f40e34a132d7ecaf819bda28f3702ece61645ee729442f8630a7d1d4edcea20e`.
- Reviewed head `0b0a029` macOS artifact `16695078509`, SHA-256
  `9f2cc65a72173dbba05f40ed20d329e9ff4de0e75c61061fb73ffe555f83a22e`;
  macOS debug artifact `16694898761`, SHA-256
  `c8a992ed04972088736b6c6823ec80dd72b8287b8a4f12942512ee51efeec1b5`.

All ten retrieved ZIPs matched their Actions digests and passed ZIP integrity.
The JSON reports preserve each examined image/debug hash, matching identity,
selected evidence and explicit limitations. Actions artifacts have retention
limits; their IDs do not imply indefinite availability.

## Reproduction and controls

From the repository root with a clean pinned JUCE checkout and LLVM tools:

```sh
python3 scripts/verify_juce_attribution.py --self-test --juce /path/to/clean/JUCE-9.0.7
python3 scripts/audit_juce_windows_pdb.py --self-test
python3 scripts/audit_juce_binary_debug.py --self-test
```

To reproduce the selected audits, first verify the Action artifact ZIP
digests above and extract the matching images and debug files into a private
working directory. Run the Windows command once for each format, using a
different output directory each time: the PDB auditor writes fixed-name dumps
and `report.json`, so reusing a directory would overwrite the earlier audit.
The combined Linux/macOS audit uses a third, separate output directory.

```sh
# Windows VST3
python3 scripts/audit_juce_windows_pdb.py \
  --image /path/to/Anamorph.vst3/Contents/x86_64-win/Anamorph.vst3 \
  --pdb /path/to/Anamorph.vst3.pdb --juce /path/to/clean/JUCE-9.0.7 \
  --pdbutil /path/to/llvm-pdbutil --readobj /path/to/llvm-readobj \
  --output /path/to/private/output/windows-vst3

# Windows Standalone
python3 scripts/audit_juce_windows_pdb.py \
  --image /path/to/Anamorph.exe \
  --pdb /path/to/Anamorph.standalone.pdb --juce /path/to/clean/JUCE-9.0.7 \
  --pdbutil /path/to/llvm-pdbutil --readobj /path/to/llvm-readobj \
  --output /path/to/private/output/windows-standalone

# Combined Linux and macOS debug-symbol audit
python3 scripts/audit_juce_binary_debug.py \
  --linux /path/to/linux-artifact.zip --linux-debug /path/to/linux-debug.zip \
  --mac /path/to/macos-artifact.zip --mac-debug /path/to/macos-debug.zip \
  --tools /path/to/llvm/bin --output /path/to/private/output/linux-macos
```

The image/PDB paths above are placeholders, not evidence of an extraction
location. Each binary/debug pair must come from the identified job. Either
platform pair may be supplied separately to the second script. Both inspection
self-tests pass under ordinary and optimized Python; a real mismatched
Windows PE/PDB pair was rejected, as were mismatched Linux build IDs and macOS
UUID sets. The notice control rejects removal of the stb grant from its own
section even when an identical grant remains elsewhere. A missing symbol is
reported as unobserved rather than treated as proof of absence.

Owner/legal decisions remain open for the JUCE licence tier, Anamorph's own
licence and proposed EULA, applicable VST3 trademark/SDK terms, Microsoft
runtime distribution and whether internal per-push artifacts need accompanying
notices. No license choice or approval is
inferred from this engineering evidence.
