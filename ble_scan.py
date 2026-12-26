"""Continuously display nearby BLE advertisements on a USB terminal."""

import asyncio


def display(devices, cycle):
    print("\x1b[2J\x1b[HNearby BLE devices (%d) | Scan only | Ctrl+C to stop" % len(devices))
    print("RSSI closer to zero is stronger (-54 dBm is stronger than -65 dBm).")
    print("Refresh every 3 seconds. * = last seen in an earlier scan.\n")
    print("%-24s %9s   %s" % ("Name", "RSSI", "Device"))
    rows = sorted(devices.items(), key=lambda row: (not row[1][0], row[1][0].lower(), row[0]))
    for address, (name, rssi, last) in rows:
        marker = " " if last == cycle else "*"
        print("%-24s %5d dBm %s %s" % (name or "[unnamed]", rssi, marker, address))


async def scan():
    import aioble

    devices = {}
    cycle = 0
    print("Scanning for nearby BLE devices without connecting...")
    while True:
        cycle += 1
        async with aioble.scan(3000, interval_us=30000, window_us=30000,
                               active=True) as scanner:
            async for result in scanner:
                address = str(result.device)
                name = result.name() or ""
                # Keep terminal control characters out of advertised names.
                name = "".join(c for c in name if c >= " " and not 127 <= ord(c) <= 159).strip()
                if not name and address in devices:
                    name = devices[address][0]
                devices[address] = (name, result.rssi, cycle)
        for address in list(devices):
            if cycle - devices[address][2] >= 3:
                del devices[address]
        display(devices, cycle)


if __name__ == "__main__":
    asyncio.run(scan())
