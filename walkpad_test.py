"""Stream SpaceWalk treadmill notifications to the USB console.

On Linux, with the xiao-c5 virtual environment active:
    mpremote connect /dev/ttyACM0 mip install aioble
    mpremote connect /dev/ttyACM0 run walkpad_test.py
"""

import asyncio
from binascii import hexlify

PAD_NAME = "URTM024"


def decode_treadmill(packet):
    """Decode one FTMS Treadmill Data notification, in Bluetooth wire order."""
    offset = 0

    def take(size):
        nonlocal offset
        end = offset + size
        if end > len(packet):
            raise ValueError("incomplete field at byte %d" % offset)
        data = packet[offset:end]
        offset = end
        return data

    def number(size):
        return int.from_bytes(take(size), "little")

    flags = number(2)
    fields = []
    if not flags & 1:
        fields.append("speed=%.2f km/h" % (number(2) / 100))
    if flags & (1 << 1):
        fields.append("avg_speed=%.2f km/h" % (number(2) / 100))
    if flags & (1 << 2):
        fields.append("distance=%d m" % number(3))
    if flags & (1 << 3):
        incline = number(2)
        if incline >= 32768:
            incline -= 65536
        fields.append("incline=%.1f%%" % (incline / 10))
        take(2)  # Ramp angle
    if flags & (1 << 4):
        take(4)  # Positive and negative elevation gain
    if flags & (1 << 5):
        take(2)  # Instantaneous pace
    if flags & (1 << 6):
        take(2)  # Average pace
    if flags & (1 << 7):
        fields.append("energy=%d kcal" % number(2))
        take(3)  # Energy per hour and per minute
    if flags & (1 << 8):
        take(1)  # Heart rate
    if flags & (1 << 9):
        take(1)  # Metabolic equivalent
    if flags & (1 << 10):
        fields.append("elapsed=%d s" % number(2))
    if flags & (1 << 11):
        fields.append("remaining=%d s" % number(2))
    if flags & (1 << 12):
        take(4)  # Force on belt and power output
    if offset < len(packet):
        fields.append("extra=" + hexlify(packet[offset:]).decode())
    return "  ".join(fields)


SERVICE_NAMES = (
    (0x1800, "Generic Access"),
    (0x1801, "Generic Attribute"),
    (0x180A, "Device Information"),
    (0x1826, "Fitness Machine (FTMS)"),
)


async def discover_services(connection):
    import bluetooth

    print("\n--- GATT services ---")
    fitness = None
    count = 0
    async for service in connection.services():
        count += 1
        label = "Unidentified service"
        for code, name in SERVICE_NAMES:
            if service.uuid == bluetooth.UUID(code):
                label = name
                if code == 0x1826:
                    fitness = service
                    label += "  [used for treadmill data]"
                break
        print("  %d. %s  %s" % (count, service.uuid, label))
    print("Services discovered:", count)
    return fitness


async def connect_pad():
    import aioble

    print("RSSI closer to zero means a stronger signal (-54 dBm is stronger than -65 dBm).")
    print("Scanning for %s (15 seconds)..." % PAD_NAME)
    seen = {}
    async with aioble.scan(15000, interval_us=30000, window_us=30000,
                           active=True) as scanner:
        async for result in scanner:
            device = result.device
            name = result.name()
            address = str(device)
            # An active scan response can supply a name after the first advertisement.
            if name == PAD_NAME:
                print("Treadmill: %s | RSSI: %d dBm | %s" % (name, result.rssi, address))
                break
            if address not in seen or (name and not seen[address]):
                print("Nearby: %s | RSSI: %d dBm | %s" %
                      (name or "[unnamed]", result.rssi, address))
                seen[address] = name
        else:
            print("Pad not found. Wake it, disconnect the phone app, and run again.")
            return

    print("Connecting...")
    return await device.connect(timeout_ms=30000)


async def stream():
    import bluetooth

    for attempt in range(1, 4):
        print("Attempt %d/3" % attempt)
        try:
            connection = await connect_pad()
        except asyncio.TimeoutError:
            print("Connection timed out. Disconnect any phone app using the pad.")
            if attempt == 3:
                return
            await asyncio.sleep(2)
            continue
        if connection is None:
            return
        break

    async with connection:
        print("Connected to", PAD_NAME)
        service = await discover_services(connection)
        if service is None:
            print("Fitness Machine service (1826) was not found.")
            return
        print("\n--- Fitness Machine (0x1826) ---\nLooking for Treadmill Data (0x2ACD)...")
        data = await service.characteristic(bluetooth.UUID(0x2ACD))
        if data is None:
            print("Treadmill Data (2ACD) was not found.")
            return
        print("Subscribing to Treadmill Data...")
        await data.subscribe(notify=True)
        print("Subscribed. Ctrl+C stops monitoring.\n\n--- Live treadmill data ---")
        while True:
            try:
                packet = await data.notified(timeout_ms=15000)
            except asyncio.TimeoutError:
                print("Still connected; no treadmill notification in the last 15 seconds.")
                continue
            try:
                description = decode_treadmill(packet)
            except ValueError as exc:
                description = "Cannot decode: %s" % exc
            print(description or "No decoded fields")
            print("2ACD", hexlify(packet).decode(), "| %d bytes\n" % len(packet))


if __name__ == "__main__":
    import aioble

    try:
        asyncio.run(stream())
    except aioble.DeviceDisconnectedError:
        print("Pad disconnected. Run the script again to reconnect.")
    except asyncio.TimeoutError:
        print("Bluetooth operation timed out. Check the pad and run again.")
