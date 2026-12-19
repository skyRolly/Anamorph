#!/usr/bin/env python3
"""Decode an AKTPUMP2 capture from a verified AppKit evidence artifact."""
import argparse
import json
from pathlib import Path
import struct

HEADER = struct.Struct("<QIIIIQ")
RECORD = struct.Struct("<QQQII")
CAPACITY = 16384
SIZE = HEADER.size + RECORD.size * CAPACITY
MAGIC = int.from_bytes(b"AKTPUMP2", "little")
MISSING_CPU = (1 << 64) - 1
POINTS = (
    "capturedView", "caseBegin", "postBegin", "postResult", "waitBegin",
    "cfBegin", "cfEnd", "dequeueBegin", "dequeueEnd", "sendBegin", "sendEnd",
    "callbackEntry", "callbackThread", "receiverGuard", "insertBegin",
    "insertEnd", "publishBegin", "publishEnd", "waitResult",
)


def read_trace(path):
    if not path.is_file() or path.is_symlink():
        raise ValueError("trace must be a regular, non-link file")
    with path.open("rb") as stream:
        data = stream.read(SIZE + 1)
    if len(data) != SIZE:
        raise ValueError(f"expected {SIZE} bytes, read {len(data)}")
    magic, version, capacity, count, dropped, reserved = HEADER.unpack_from(data)
    if (magic, version, capacity, reserved) != (MAGIC, 2, CAPACITY, 0) or count > CAPACITY:
        raise ValueError("invalid AKTPUMP2 header")
    if dropped and count != CAPACITY:
        raise ValueError("drop count without a full committed prefix")

    rows = []
    case = 0
    previous = 0
    for i in range(count):
        time, cpu, value, point, owner = RECORD.unpack_from(data, HEADER.size + i * RECORD.size)
        if time < previous or not 1 <= point <= len(POINTS):
            raise ValueError(f"invalid record {i}")
        name = POINTS[point - 1]
        if name == "caseBegin":
            case += 1
        if owner != case or case == 0:
            raise ValueError(f"unexpected case {owner} at record {i}")
        previous = time
        rows.append({
            "case": case, "stage": name, "monotonic_ns": time,
            "thread_cpu_ns": None if cpu == MISSING_CPU else cpu, "value": value,
        })
    return rows, dropped


def summarize(rows, dropped):
    groups = {}
    for row in rows:
        groups.setdefault(row["case"], []).append(row)
    summaries = []
    for case, group in groups.items():
        markers = {}
        longest = {}
        for row in group:
            name = row["stage"]
            markers[name] = row
            for name_begin, name_end in (("cfBegin", "cfEnd"), ("dequeueBegin", "dequeueEnd"),
                                         ("sendBegin", "sendEnd"), ("insertBegin", "insertEnd")):
                if name != name_end or name_begin not in markers:
                    continue
                start = markers.pop(name_begin)
                wall = row["monotonic_ns"] - start["monotonic_ns"]
                if name_end not in longest or wall > longest[name_end]["wall_ns"]:
                    begin_cpu = start["thread_cpu_ns"]
                    end_cpu = row["thread_cpu_ns"]
                    cpu = end_cpu - begin_cpu if begin_cpu is not None and end_cpu is not None and end_cpu >= begin_cpu else None
                    longest[name_end] = {"wall_ns": wall, "thread_cpu_ns": cpu, "end_value": row["value"]}
        summaries.append({
            "case": case,
            "key": markers["caseBegin"]["value"],
            "last_recorded_stage": group[-1]["stage"],
            "recorded_boundaries": {
                name: markers.get(name) for name in (
                    "capturedView", "postBegin", "postResult", "callbackEntry", "callbackThread",
                    "receiverGuard", "publishBegin", "publishEnd", "waitBegin", "waitResult",
                )
            },
            "longest_recorded_spans": longest,
        })
    return {"committed_records": len(rows), "dropped_records": dropped, "cases": summaries}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    parser.add_argument("--all-records", action="store_true")
    args = parser.parse_args()
    try:
        rows, dropped = read_trace(args.trace)
    except (OSError, ValueError) as error:
        parser.exit(2, f"AppKit pump trace unavailable: {error}\n")
    result = summarize(rows, dropped)
    if args.all_records:
        result["records"] = rows
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
