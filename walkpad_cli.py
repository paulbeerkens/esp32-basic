"""Run the MicroPython treadmill monitor from Linux."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import time


def record(lines, output):
    start = None
    for line in lines:
        now = time.monotonic_ns()
        match = re.match(r"^2ACD ((?:[0-9a-fA-F]{2})+) \|", line)
        if match:
            if start is None:
                start = now
            sample = {"t_ms": (now - start) // 1_000_000, "hex": match[1]}
            output.write(json.dumps(sample) + "\n")
            output.flush()
        print(line, end="", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--scan", action="store_true", help="list nearby BLE devices without connecting")
    mode.add_argument("--record", type=Path, metavar="FILE",
                        help="save timestamped raw 2ACD packets to a new JSON Lines file")
    args = parser.parse_args()
    script = Path(__file__).with_name("ble_scan.py" if args.scan else "walkpad_test.py")
    command = [sys.executable, "-u", "-m", "mpremote", "connect",
               "/dev/ttyACM0", "run", str(script)]
    if args.record is None:
        return subprocess.call(command)

    try:
        output = args.record.open("x", encoding="utf-8")
    except OSError as exc:
        parser.error(str(exc))
    print("Recording to", args.record, flush=True)
    with output, subprocess.Popen(command, stdout=subprocess.PIPE, text=True) as process:
        record(process.stdout, output)
        return process.wait()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
