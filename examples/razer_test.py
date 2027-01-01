#!/usr/bin/env python3
"""Light one razer (DreamView) segment at a time. Python 3.8+, no dependencies.

  python razer_test.py 192.168.1.23               20 segments
  python razer_test.py 192.168.1.23 --count 40    try another number of segments (1-255)
  python razer_test.py 192.168.1.23 --delay 1     slower walk, seconds per segment

Ctrl+C stops early. Razer mode is switched off again either way.
"""
import argparse
import base64
import json
import socket
import time

CONTROL_PORT = 4003
FRAME_GAP = 0.1  # resend every frame 10x a second, so a lost packet doesn't matter
BACKGROUND, MARKER = (0, 0, 40), (255, 255, 255)


def packet(command, payload):
    """BB, payload length (2 bytes), command, payload, XOR of everything before."""
    body = bytes([0xBB]) + len(payload).to_bytes(2, "big") + bytes([command]) + payload
    checksum = 0
    for b in body:
        checksum ^= b
    return body + bytes([checksum])


def switch(on):
    return packet(0xB1, bytes([on]))


def frame(colors, blend=False):
    return packet(0xB0, bytes([blend, len(colors)]) + b"".join(map(bytes, colors)))


def main():
    ap = argparse.ArgumentParser(description="Light one razer segment at a time")
    ap.add_argument("ip")
    ap.add_argument("--count", type=int, default=20, help="number of segments, 1-255 (default 20)")
    ap.add_argument("--delay", type=float, default=0.5, help="seconds per segment (default 0.5)")
    args = ap.parse_args()
    if not 1 <= args.count <= 255:
        ap.error("--count must be 1 to 255")

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    def send(data):
        msg = {"msg": {"cmd": "razer", "data": {"pt": base64.b64encode(data).decode()}}}
        sock.sendto(json.dumps(msg).encode(), (args.ip, CONTROL_PORT))

    def show(colors, seconds):
        end = time.monotonic() + seconds
        while True:
            send(frame(colors))
            if time.monotonic() >= end:
                return
            time.sleep(FRAME_GAP)

    try:
        send(switch(True))
        time.sleep(0.2)
        print("A. Whole curtain dim blue, 3 seconds")
        show([BACKGROUND] * args.count, 3)
        print("B. First segment red, last segment green, 5 seconds")
        ends = [BACKGROUND] * args.count
        ends[-1] = (0, 255, 0)
        ends[0] = (255, 0, 0)
        show(ends, 5)
        print("C. One white segment walking from first to last")
        for i in range(args.count):
            print(f"   segment {i}", end="\r", flush=True)
            colors = [BACKGROUND] * args.count
            colors[i] = MARKER
            show(colors, args.delay)
        print("\nDone.")
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        send(switch(False))
        sock.close()


if __name__ == "__main__":
    main()
