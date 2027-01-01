#!/usr/bin/env python3
"""Light a single LED on a Govee H70BC. Python 3.8+, no dependencies.

  python light_one_led.py 192.168.1.23                     top left, red
  python light_one_led.py 192.168.1.23 19 0 00ff00         x, y, colour: top right, green

Everything needed is in this file, in the order it happens:
pixels -> PNG -> drawing -> 20-byte packets -> one UDP message.
"""
import base64
import json
import socket
import struct
import sys
import zlib

SIZE = 20


def png(pixels):
    """A plain RGB PNG from SIZE x SIZE x 3 bytes."""
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    row = SIZE * 3
    lines = b"".join(b"\0" + pixels[i:i + row] for i in range(0, len(pixels), row))
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(lines, 9))
            + chunk(b"IEND", b""))


def seal(content):
    """One 20-byte packet: content, zero padding, XOR checksum."""
    body = bytes(content).ljust(19, b"\0")
    checksum = 0
    for b in body:
        checksum ^= b
    return body + bytes([checksum])


def upload(data):
    """Cut data into numbered A3 packets; the last one has number FF."""
    parts = [data[:15]] + [data[i:i + 17] for i in range(15, len(data), 17)]
    packets = [seal(bytes([0xA3, 0, 1, len(parts)]) + parts[0])]
    for i, part in enumerate(parts[1:], 1):
        packets.append(seal(bytes([0xA3, 0xFF if i == len(parts) - 1 else i]) + part))
    return packets


def main():
    if len(sys.argv) not in (2, 5):
        raise SystemExit(__doc__)
    ip = sys.argv[1]
    try:
        x, y = (int(v) for v in sys.argv[2:4] or (0, 0))
        color = bytes.fromhex(sys.argv[4] if len(sys.argv) == 5 else "ff0000")
    except ValueError:
        raise SystemExit("Use numbers for x and y, and a colour like 00ff00.")
    if not (0 <= x < SIZE and 0 <= y < SIZE and len(color) == 3):
        raise SystemExit("x and y go from 0 to 19, and a colour has six digits.")

    pixels = bytearray(SIZE * SIZE * 3)  # all black, which means unlit
    i = (y * SIZE + x) * 3
    pixels[i:i + 3] = color

    image = png(bytes(pixels))
    layer = (b"\0" + struct.pack("<H", len(image)) + image   # layer type 0: PNG
             + bytes([0, 0, 100, 1]) + struct.pack("<H", 10000))  # still, speed 0, 100 %, priority 1, duration
    drawing = (b"\x53" + bytes([0, 0, 0, 100])               # drawing, black background
               + bytes([0, 1])                               # show type 0, one layer
               + struct.pack("<H", len(layer)) + layer)
    packets = upload(drawing) + [seal([0x33, 0x05, 0x0A, 0x20, 0x03])]  # upload, then show it

    command = [base64.b64encode(p).decode() for p in packets]
    message = json.dumps({"msg": {"cmd": "ptReal", "data": {"command": command}}}).encode()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.sendto(message, (ip, 4003))
    print(f"Sent {len(packets)} packets in one message of {len(message)} bytes.")


if __name__ == "__main__":
    main()
