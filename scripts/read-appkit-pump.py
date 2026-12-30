#!/usr/bin/env python3
"""Offline readback of an already verified Intel replay. Never run the payload."""

import argparse
import json
from pathlib import Path
import struct

# tests/appkit_pump_trace.h. V2 (e.g. 68d402ce) predates cfActivity.
HEADER = struct.Struct("<8sIIIIQ")
EVENT = struct.Struct("<QQQII")
POINTS = ("unknown capturedView caseBegin postBegin postResult waitBegin cfBegin cfEnd "
          "dequeueBegin dequeueEnd sendBegin sendEnd callbackEntry callbackThread "
          "receiverGuard insertBegin insertEnd publishBegin publishEnd waitResult cfActivity").split()
ACTIVITY = {1: "entry", 2: "beforeTimers", 4: "beforeSources",
            32: "beforeWaiting", 64: "afterWaiting", 128: "exit"}
START = {"cfEnd": "cfBegin", "dequeueEnd": "dequeueBegin", "sendEnd": "sendBegin",
         "insertEnd": "insertBegin", "publishEnd": "publishBegin", "waitResult": "waitBegin"}
CF_POINTS = ("cfBegin", "cfActivity", "cfEnd")
APPKIT_ENDS = ("dequeueEnd", "sendEnd")
APPKIT_POINTS = APPKIT_ENDS + tuple(START[end] for end in APPKIT_ENDS)
MISSING = (1 << 64) - 1
PHASE_LIMIT = 16384


def summarize(events, version, dropped):
    """Pair nested spans within one case. No inference across incomplete coverage."""
    spans = []
    issues = []
    depth = 0
    observer = None
    last_cf_cpu = None
    cf_cpu_ordered = True
    last_callback = None
    post = None
    callback_delay = wait = post_result = wait_result = None
    for event in events:
        point, value = event["point"], event["value"]
        if point == "unknown":
            issues.append(f"unknown point {event['code']} at record {event['index']}")
        if point == "postBegin":
            post = event
        if point == "postResult":
            post_result = value
        if point == "waitResult":
            wait_result = value
        if point in ("callbackThread", "waitBegin") and post:
            if value and post["value"] and post["value"] != value:
                issues.append(f"thread identity differs at record {event['index']}")
        if point == "callbackEntry" and post:
            callback_delay = event["wall_ns"] - post["wall_ns"]
        if 12 <= event["code"] <= 18:
            last_callback = point

        if point == "cfBegin" and version >= 3:
            if value not in (0, 1):
                raise ValueError("invalid observer flag")
            observer = event["observer_installed"] = bool(value)
            depth = 0
        elif point == "cfActivity":
            activity = value & 0xffffffff
            event.update(depth=value >> 32, activity=ACTIVITY.get(activity, "unknown"))
            if event["activity"] == "unknown":
                issues.append(f"unknown activity {activity} at record {event['index']}")
            if activity == 1:
                depth += 1
            if not dropped and (not observer or depth == 0 or depth != event["depth"]):
                raise ValueError("activity outside observed CF depth")
            if activity == 128:
                depth -= 1
        elif point == "cfEnd":
            if not dropped and depth != 0:
                raise ValueError("unbalanced CF depth")
            observer = None

        if version >= 3 and not dropped and point in CF_POINTS:
            if point == "cfBegin":
                last_cf_cpu = None
                cf_cpu_ordered = True
            if event["cpu_ns"] is not None:
                if last_cf_cpu is not None and event["cpu_ns"] < last_cf_cpu["cpu_ns"]:
                    event["cpu_clock_backwards_from"] = last_cf_cpu["index"]
                    cf_cpu_ordered = False
                last_cf_cpu = event

        if point in START.values():
            spans.append(event)
        elif point in START:
            if not spans or spans[-1]["point"] != START[point]:
                raise ValueError(f"unpaired {point} at record {event['index']}")
            start = spans.pop()
            event["start"] = start["index"]
            if dropped or issues:
                continue
            event["elapsed_ns"] = event["wall_ns"] - start["wall_ns"]
            if point == "waitResult":
                wait = event["elapsed_ns"]
            if point == "cfEnd" or (version >= 4 and point in APPKIT_ENDS):
                before, after = start["cpu_ns"], event["cpu_ns"]
                if before is not None and after is not None:
                    if after < before:
                        span = "CF" if point == "cfEnd" else START[point]
                        raise ValueError(f"{span} thread CPU clock went backwards")
                    if point != "cfEnd" or cf_cpu_ordered:
                        event["thread_cpu_ns"] = after - before

    return dict(case=events[0]["case"], last=events[-1]["point"],
                post_result=post_result, wait_result=wait_result,
                last_callback_marker=last_callback, open_spans=[e["point"] for e in spans],
                issues=issues, post_to_callback_ns=None if dropped or issues else callback_delay,
                wait_ns=wait, observed_excess_ns=None if wait is None else max(0, wait - 3_000_000_000),
                events=events)


def decode(data):
    if len(data) < HEADER.size:
        raise ValueError("short trace header")
    magic, version, slots, count, dropped, reserved = HEADER.unpack_from(data)
    if (magic, version, slots) not in ((b"AKTPUMP2", 2, 16384), (b"AKTPUMP3", 3, 32768),
                                       (b"AKTPUMP4", 4, 32768)):
        raise ValueError("unsupported trace layout")
    if len(data) != HEADER.size + slots * EVENT.size or reserved or count > slots:
        raise ValueError("invalid trace extent, reserved field or committed count")

    cases = []
    phases = missing_cpu = previous = 0
    end = HEADER.size + count * EVENT.size
    for index, (wall, cpu, value, code, case) in enumerate(
            EVENT.iter_unpack(data[HEADER.size:end]), 1):
        if wall < previous:
            raise ValueError("elapsed clock went backwards")
        previous = wall
        if code == 2:
            cases.append([])
        if not cases or case != len(cases):
            raise ValueError("inconsistent case boundary")
        point = POINTS[code] if code < (20 if version == 2 else 21) else "unknown"
        if point == "cfActivity":
            phases += 1
            if phases > PHASE_LIMIT:
                raise ValueError("CF phase limit exceeded")
        if version >= 4 and point == "dequeueEnd" and value not in (0, 1):
            raise ValueError("invalid AppKit dequeue result")
        if cpu == MISSING and (point in CF_POINTS or (version >= 4 and point in APPKIT_POINTS)):
            missing_cpu += 1
        cases[-1].append(dict(index=index, case=case, point=point, code=code, value=value,
                              wall_ns=wall, cpu_ns=None if cpu == MISSING else cpu))

    # A kill may interrupt a store before publication. Never decode the suffix.
    return dict(version=version, slots=slots, count=count, dropped=dropped, nonzero_tail=any(data[end:]),
                missing_cpu=missing_cpu, phases=phases,
                cases=[summarize(events, version, dropped) for events in cases])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="directory containing the verified result.json and trace")
    root = parser.parse_args().directory
    try:
        result = json.loads((root / "result.json").read_bytes())
        if not isinstance(result, dict) or not {"process_exit", "timed_out", "evidence_errors"} <= result.keys():
            raise ValueError("missing launch result fields")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    report = {"result": result}
    try:
        with (root / "appkit-pump.bin").open("rb") as stream:
            report["trace"] = decode(stream.read(HEADER.size + 32768 * EVENT.size + 1))
    except (OSError, ValueError) as exc:
        report["trace_error"] = str(exc)
    print(json.dumps(report, indent=2))
    return 2 if "trace_error" in report else 0


if __name__ == "__main__":
    raise SystemExit(main())
