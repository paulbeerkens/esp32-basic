# Run test.py on the XIAO ESP32-C5

Connect the board to `linux1` over USB. Open a terminal and run:

```bash
cd /home/pbeerkens/src/esp32-basic
source ~/.venvs/xiao-c5/bin/activate
mpremote connect /dev/ttyACM0 run test.py
```

`mpremote` reads `test.py` from this directory, runs it in RAM on the board, and prints the result in your Linux terminal. After editing the script, rerun the last command.

Example output from the board:

```text
['boot.py']
8320464
```

The first line lists files in the board’s current directory. The second gives the free MicroPython heap in bytes and can vary between runs.

## Record a treadmill walk for Linux replay

With the pad awake and the C5 connected, run from this directory:

```bash
./run.sh --record walk.jsonl
```

Press Ctrl+C to stop. Use a new filename for each session. The recorder
flushes each packet to Linux immediately and refuses to overwrite files.
An empty file means no packets arrived. Use `./run.sh` for monitoring only.

Each JSON line contains `t_ms` (Linux monotonic milliseconds since the first
packet arrived) and `hex` (the complete FTMS 2ACD notification). Repeated
packets and unknown bytes are preserved. Timing includes USB delivery delays.
Service discovery and other console messages stay out of the file.

To check the capture on Linux without a board, run:

```bash
python3 - <<'PY'
import json
from walkpad_test import decode_treadmill

with open("walk.jsonl") as recording:
    for line in recording:
        sample = json.loads(line)
        print(sample["t_ms"], decode_treadmill(bytes.fromhex(sample["hex"])))
PY
```

## Scan nearby BLE devices without connecting

Run `./run.sh --scan` in a terminal. The list refreshes every three seconds
with the latest RSSI for each address. Named devices appear alphabetically,
followed by unnamed devices in address order. An asterisk marks an older
reading. Devices disappear after three missed scans. Press Ctrl+C to stop.

This mode lists devices sending Bluetooth Low Energy advertisements, including
the treadmill. It cannot detect Bluetooth Classic-only devices. Scan mode
and `--record` are mutually exclusive.
