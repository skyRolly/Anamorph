import collections
import json
from pathlib import Path
import sys

for directory in sys.argv[1:]:
    root = Path(directory)
    receipt = json.loads((root / "receipt.json").read_text(encoding="ascii"))
    events = json.loads((root / "events.json").read_text(encoding="ascii"))
    starts = {}
    intervals = {}
    calls = collections.Counter()
    for event in events:
        key = (event.get("case"), event.get("variant"))
        if event["kind"] == "start":
            if key in starts:
                raise SystemExit("duplicate task start")
            starts[key] = event["elapsed"]
        elif event["kind"] == "end":
            intervals[key] = (starts[key], event["elapsed"])
        elif event["kind"] == "cli_end":
            calls[(event["mode"], event["exit"])] += 1
    expected = {("--check", 0): 6, ("--fix", 0): 6, ("--check", 2): 33, ("--fix", 2): 33}
    if dict(calls) != expected or len(intervals) != 39 or receipt["failure"] is not None:
        raise SystemExit(f"unexpected matrix result: {receipt}, {dict(calls)}")
    points = sorted([(a, 1, key) for key, (a, b) in intervals.items()] +
                    [(b, -1, key) for key, (a, b) in intervals.items()])
    active = set()
    peak = 0
    durations = collections.defaultdict(float)
    last = points[0][0]
    for when, delta, key in points:
        durations[len(active)] += when - last
        last = when
        if delta == 1:
            if any(other[1] == key[1] for other in active):
                raise SystemExit("overlapping repository tasks")
            active.add(key)
            peak = max(peak, len(active))
        else:
            active.remove(key)
    if peak > 2:
        raise SystemExit("worker bound exceeded")
    print(json.dumps({"directory": directory, "driver_sha256": receipt["driver_sha256"],
                      "checker_sha256": receipt["checker_sha256"], "elapsed": receipt["elapsed_seconds"],
                      "tasks": len(intervals), "cli": [[k[0], k[1], v] for k, v in sorted(calls.items())],
                      "peak_workers": peak, "active_seconds": dict(durations)}, sort_keys=True))
