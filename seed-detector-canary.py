"""Insert an allocation witness in a disposable diagnostic checkout."""
from pathlib import Path
import sys

path = Path(sys.argv[1])
source = path.read_bytes()
include = b"#include <cstring>\n"
namespace = b"namespace anamorph\n{\n"
body = (b"void recover (int channel, float input, float& low, float& high, Fault* fault) noexcept\n"
        b"    {\n")
for marker in (include, namespace, body):
    if source.count(marker) != 1:
        raise SystemExit("The exact diagnostic recovery witness seam is missing")
probe = b"""
// One-off detector canary compiled only in this disposable test build.
inline void* volatile phase11RecoveryAllocation = nullptr;
[[gnu::noinline]] inline void diagnosticRecoveryCanary() noexcept
{
    auto* p = std::malloc(64);
    phase11RecoveryAllocation = p;
    std::free(p);
    phase11RecoveryAllocation = nullptr;
}
"""
source = source.replace(include, include + b"#include <cstdlib>\n")
source = source.replace(namespace, namespace + probe)
source = source.replace(body, body + b"        if constexpr (split && retainLastOutput)\n"
                                      b"            diagnosticRecoveryCanary();\n")
path.write_bytes(source)
