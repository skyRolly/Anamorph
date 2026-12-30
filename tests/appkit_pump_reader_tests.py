#!/usr/bin/env python3
"""Portable AKTPUMP controls. No AppKit events, launcher or archived executables."""

import json
from pathlib import Path
import runpy
import struct
import subprocess
import sys
import tempfile
import unittest


READER = Path(__file__).resolve().parents[1] / "scripts" / "read-appkit-pump.py"
decode = runpy.run_path(str(READER))["decode"]
# Independent wire fixtures. The two observed physical key codes are 36 and 76.
POST = [(2, 36), (1, 1), (3, 123), (4, 1), (5, 123)]
DELIVERY = [(12, 0), (13, 123), (14, 1), (15, 0), (16, 0), (17, 0), (18, 0)]
PHASES = [(20, (depth << 32) | activity)
          for depth, activity in [(1, 1), (1, 4), (2, 1), (2, 32), (2, 64), (2, 128), (1, 128)]]
FAILURE = POST + [(6, 0), (7, 4), (8, 0), (9, 1), (10, 0), (11, 0), (19, 0)]
SUCCESS = POST + [(6, 1)] + PHASES + [(7, 4), (8, 0)] + DELIVERY + [(9, 0), (19, 1)]


def fixture(rows, version=3, drops=0):
    slots = 16384 if version == 2 else 32768
    data = bytearray(32 + 32 * slots)
    struct.pack_into("<8sIIIIQ", data, 0, {2: b"AKTPUMP2", 3: b"AKTPUMP3", 4: b"AKTPUMP4"}[version],
                     version, slots, len(rows), drops, 0)
    case = 0
    for index, (point, value) in enumerate(rows, 1):
        case += point == 2
        timed = point in (6, 7, 20) or (version == 4 and point in (8, 9, 10, 11))
        cpu = index * 5 if timed else 2**64 - 1
        struct.pack_into("<QQQII", data, index * 32, index * 100, cpu, value, point, case)
    return data


class Readback(unittest.TestCase):
    def test_v2_failed_wait(self):
        data = fixture(FAILURE, version=2)
        struct.pack_into("<Q", data, 12 * 32, 3_000_000_567)
        case, = decode(data)["cases"]
        self.assertEqual((case["post_result"], case["wait_result"]), (1, 0))
        self.assertIsNone(case["last_callback_marker"])
        self.assertEqual(case["observed_excess_ns"], 67)
        cf = case["events"][6]
        self.assertEqual((cf["elapsed_ns"], cf["thread_cpu_ns"], cf["value"]), (100, 5, 4))
        self.assertNotIn("observer_installed", case["events"][5])

    def test_v3_nesting_and_multiple_cases(self):
        first, second = decode(fixture(SUCCESS + [(2, 76)] + FAILURE[1:]))["cases"]
        events = first["events"]
        self.assertTrue(events[5]["observer_installed"])
        self.assertEqual((events[9]["depth"], events[9]["activity"]), (2, "beforeWaiting"))
        self.assertEqual((events[13]["elapsed_ns"], events[13]["thread_cpu_ns"]), (800, 40))
        self.assertEqual((first["last_callback_marker"], first["wait_result"]), ("publishEnd", 1))
        self.assertEqual(first["post_to_callback_ns"], 1300)
        self.assertEqual((events[-5]["point"], events[-5]["elapsed_ns"]), ("insertEnd", 100))
        self.assertFalse(second["events"][5]["observer_installed"])
        self.assertIsNone(second["post_to_callback_ns"])
        self.assertEqual(second["events"][0]["value"], 76)

    def test_v4_appkit_spans(self):
        # The same callback can execute inside dequeue (even with no event)
        # or send. Measure the enclosing interval, including that callback.
        for rows, end, event in [(SUCCESS, "dequeueEnd", 0),
                                 (FAILURE[:-2] + DELIVERY + [(11, 0), (19, 1)], "sendEnd", 1)]:
            with self.subTest(end=end):
                trace = decode(fixture(rows, version=4))
                case, = trace["cases"]
                self.assertEqual((trace["missing_cpu"], case["wait_result"]), (0, 1))
                self.assertEqual(case["last_callback_marker"], "publishEnd")
                self.assertEqual(next(e["value"] for e in case["events"] if e["point"] == "dequeueEnd"), event)
                outer = case["events"][-2]
                self.assertEqual((outer["point"], outer["elapsed_ns"], outer["thread_cpu_ns"]),
                                 (end, 800, 40))
        for version in (2, 3):
            trace = decode(fixture(FAILURE, version=version))
            self.assertEqual(trace["missing_cpu"], 0)
            for e in trace["cases"][0]["events"][7:11]:
                self.assertNotIn("thread_cpu_ns", e)

    def test_v4_slow_dequeue_and_incomplete_evidence(self):
        data = fixture(FAILURE, version=4)
        for i in range(9, 13):
            struct.pack_into("<Q", data, i * 32, 3_000_000_000 + i * 100)
        case, = decode(data)["cases"]
        self.assertEqual((case["wait_result"], case["observed_excess_ns"]), (0, 700))
        self.assertIsNone(case["last_callback_marker"])
        dequeue, send = case["events"][8:11:2]
        self.assertEqual((dequeue["elapsed_ns"], dequeue["thread_cpu_ns"]), (3_000_000_100, 5))
        self.assertEqual((send["elapsed_ns"], send["thread_cpu_ns"]), (100, 5))
        for i in (8, 9, 10, 11):
            changed = data.copy()
            struct.pack_into("<Q", changed, i * 32 + 8, 2**64 - 1)
            trace = decode(changed)
            self.assertEqual(trace["missing_cpu"], 1)
            events = trace["cases"][0]["events"]
            self.assertEqual([e.get("thread_cpu_ns") for e in events[8:11:2]],
                             [None, 5] if i < 10 else [5, None])
        partial = decode(fixture(FAILURE[:8], version=4))["cases"][0]
        self.assertEqual(partial["open_spans"], ["waitBegin", "dequeueBegin"])
        self.assertIsNone(partial["wait_result"])
        dropped = decode(fixture(FAILURE, version=4, drops=1))["cases"][0]
        self.assertFalse(any("thread_cpu_ns" in e for e in dropped["events"]))

    def test_v4_invalid_pairs(self):
        for end in (9, 11):
            data = fixture(FAILURE, version=4)
            struct.pack_into("<Q", data, end * 32 + 8, 1)
            with self.assertRaisesRegex(ValueError, "CPU clock"):
                decode(data)
            with self.assertRaisesRegex(ValueError, "unpaired"):
                decode(fixture(POST + [(end, 0)], version=4))
        with self.assertRaisesRegex(ValueError, "dequeue result"):
            decode(fixture(POST + [(8, 0), (9, 2)], version=4))

    def test_incomplete_and_failed_posts(self):
        post, = decode(fixture(POST[:3] + [(4, 0)]))["cases"]
        self.assertEqual(post["post_result"], 0)
        self.assertIsNone(post["wait_result"])
        data = fixture(POST + [(6, 1)] + DELIVERY[:4])
        data[11 * 32] = 7  # unfinished store beyond count
        trace = decode(data)
        self.assertTrue(trace["nonzero_tail"])
        case, = trace["cases"]
        self.assertEqual(case["last"], "insertBegin")
        self.assertEqual(case["open_spans"], ["waitBegin", "cfBegin", "insertBegin"])
        self.assertEqual(len(case["events"]), 10)
        self.assertIsNone(case["wait_ns"])

    def test_missing_cpu_and_dropped_records(self):
        data = fixture(FAILURE)
        struct.pack_into("<Q", data, 6 * 32 + 8, 2**64 - 1)
        trace = decode(data)
        self.assertEqual(trace["missing_cpu"], 1)
        self.assertNotIn("thread_cpu_ns", trace["cases"][0]["events"][6])
        partial = decode(fixture(SUCCESS, drops=1))
        self.assertEqual(partial["dropped"], 1)
        self.assertIsNone(partial["cases"][0]["wait_ns"])
        self.assertNotIn("thread_cpu_ns", partial["cases"][0]["events"][13])

    def test_unknown_record_does_not_become_a_phase(self):
        trace = decode(fixture(POST + [(20, 1)], version=2))
        self.assertEqual(trace["phases"], 0)
        self.assertIn("unknown point 20", trace["cases"][0]["issues"][0])

    def test_malformed(self):
        data = fixture(SUCCESS)
        for offset, word in [(0, 0), (8, 4), (12, 5), (16, 32769), (24, 1),
                             (6 * 32 + 16, 0), (7 * 32 + 20, 2), (8 * 32 + 28, 2)]:
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                changed = data.copy()
                struct.pack_into("<I", changed, offset, word)
                decode(changed)
        for broken in (data[:31], data[:-1], data + b"x"):
            with self.assertRaises(ValueError):
                decode(broken)

    def test_phase_budget(self):
        rows = POST + [(6, 1), (20, 2**32 + 1)] + [(20, 2**32 + 4)] * 16383
        self.assertEqual(decode(fixture(rows))["phases"], 16384)
        with self.assertRaisesRegex(ValueError, "phase limit"):
            decode(fixture(rows + [(20, 2**32 + 128)]))

    def test_v3_cpu_phase_order(self):
        phases = [(20, (1 << 32) | activity) for activity in (1, 2, 4, 128)]
        rows = POST + [(6, 1)] + phases + [(7, 4), (6, 0), (7, 4), (19, 0)]
        for cpus, backwards in [
            ((30, 35, 33, 45, 50, 55), (8, 7)),
            ((30, 35, 2**64 - 1, 33, 50, 55), (9, 7)),
            ((30, 35, 40, 45, 60, 55), (11, 10)),
            ((30, 35, 35, 2**64 - 1, 50, 55), None),
        ]:
            with self.subTest(cpus=cpus):
                data = fixture(rows)
                for index, value in enumerate(cpus, 6):
                    struct.pack_into("<Q", data, index * 32 + 8, value)
                case, = decode(data)["cases"]
                events = case["events"]
                marked = [(e["index"], e["cpu_clock_backwards_from"])
                          for e in events if "cpu_clock_backwards_from" in e]
                self.assertEqual(marked, [] if backwards is None else [backwards])
                self.assertEqual([e["cpu_ns"] for e in events[5:11]],
                                 [None if v == 2**64 - 1 else v for v in cpus])
                self.assertEqual(events[10]["elapsed_ns"], 500)
                self.assertEqual(events[10].get("thread_cpu_ns"), 25 if backwards is None else None)
                self.assertEqual(events[12]["thread_cpu_ns"], 5)
                self.assertEqual((case["post_result"], case["wait_result"], case["wait_ns"]), (1, 0, 900))

    def test_incompatible_endpoints(self):
        with self.assertRaisesRegex(ValueError, "CPU clock"):
            data = fixture(FAILURE)
            struct.pack_into("<Q", data, 7 * 32 + 8, 12)
            decode(data)
        with self.assertRaisesRegex(ValueError, "unpaired"):
            decode(fixture(POST + [(6, 1), (19, 1)]))
        foreign = SUCCESS.copy()
        foreign[16] = (13, 456)
        case, = decode(fixture(foreign))["cases"]
        self.assertIn("thread identity differs", case["issues"][0])
        self.assertIsNone(case["post_to_callback_ns"])

    def test_process_and_observations_are_independent(self):
        with tempfile.TemporaryDirectory() as path:
            root = Path(path)
            for data, code, status in [(fixture(FAILURE), 0, 0), (fixture(SUCCESS), 17, 0),
                                       (b"partial", -9, 2), (None, 1, 2)]:
                trace = root / "appkit-pump.bin"
                if data is None:
                    trace.unlink()
                else:
                    trace.write_bytes(data)
                receipt = dict(process_exit=code, timed_out=code == -9, evidence_errors=["fixture"])
                (root / "result.json").write_text(json.dumps(receipt), encoding="ascii")
                run = subprocess.run([sys.executable, str(READER), path], capture_output=True, timeout=10)
                self.assertEqual(run.returncode, status, run.stderr)
                report = json.loads(run.stdout)
                self.assertEqual(report["result"], receipt)
                self.assertEqual("trace_error" in report, status == 2)
                if status == 0:
                    self.assertEqual(report["trace"]["cases"][0]["wait_result"], 0 if code == 0 else 1)


if __name__ == "__main__":
    unittest.main()
