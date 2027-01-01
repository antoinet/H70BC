"""Small library for drawing on a Govee H70BC curtain over the LAN.
Python 3.8+, no dependencies. LAN Control must be on in the Govee app.

    from h70bc import Canvas, Curtain

    curtain = Curtain("192.168.1.23")
    picture = Canvas()
    picture.dot(0, 0, "#ff0000")
    curtain.show(picture)

The format is explained in docs/pictures-and-animations.md. It relies on Govee's unofficial
"ptReal" command, so a firmware update could change it.
"""
import argparse
import base64
import colorsys
import json
import re
import socket
import struct
import time
import unicodedata
import zlib

SIZE = 20
GROUP, SCAN_PORT, REPLY_PORT, CONTROL_PORT = "239.255.255.250", 4001, 4002, 4003
PER_MESSAGE, MESSAGE_GAP = 12, 0.04  # packets per datagram, seconds between datagrams
MAX_FPS = 10

# 5x7 letters from space to Z: five columns each, lowest bit at the top.
FONT = (
        "0000000000 00005F0000 0007000700 147F147F14 242A7F2A12 2313086462 3649552250 0005030000 "
        "001C224100 0041221C00 14083E0814 08083E0808 0050300000 0808080808 0060600000 2010080402 "
        "3E5149453E 00427F4000 4261514946 2141454B31 1814127F10 2745454539 3C4A494930 0171090503 "
        "3649494936 064949291E 0036360000 0056360000 0814224100 1414141414 0041221408 0201510906 "
        "324979413E 7E1111117E 7F49494936 3E41414122 7F4141221C 7F49494941 7F09090901 3E4149497A "
        "7F0808087F 00417F4100 2040413F01 7F08142241 7F40404040 7F020C027F 7F0408107F 3E4141413E "
        "7F09090906 3E4151215E 7F09192946 4649494931 01017F0101 3F4040403F 1F2040201F 3F4038403F "
        "6314081463 0708700807 6151494543 "
).split()


# ---------------------------------------------------------------- packets
def seal(body):
    """Pad to 19 bytes and append the XOR of all bytes."""
    body = bytes(body).ljust(19, b"\0")
    checksum = 0
    for b in body:
        checksum ^= b
    return body + bytes([checksum])


def upload(data):
    """Split data into numbered 20-byte A3 packets."""
    parts = [data[:15]] + [data[i:i + 17] for i in range(15, len(data), 17)]
    packets = [seal(bytes([0xA3, 0, 1, len(parts)]) + parts[0])]
    for i, part in enumerate(parts[1:], 1):
        packets.append(seal(bytes([0xA3, 0xFF if i == len(parts) - 1 else i]) + part))
    return packets


def png(pixels):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    row = SIZE * 3
    raw = b"".join(b"\0" + pixels[i:i + row] for i in range(0, len(pixels), row))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def drawing(pixels, background=b"\0\0\0", motion=0, speed=0):
    """Packets for one picture. motion: 0 still, 1 up, 2 down, 3 left, 4 right."""
    image = png(pixels)
    layer = (b"\0" + struct.pack("<H", len(image)) + image
             + bytes([motion, speed if motion else 0, 100, 1]) + struct.pack("<H", 10000))
    data = b"\x53" + background + bytes([100, 0, 1]) + struct.pack("<H", len(layer)) + layer
    return upload(data) + [seal(b"\x33\x05\x0A\x20\x03")]


# ---------------------------------------------------------------- drawing
def to_rgb(value):
    """Three bytes from "#ff8800", "ff8800", "off" or (255, 136, 0)."""
    if isinstance(value, str):
        text = value.strip().lstrip("#")
        if text.lower() in ("off", "black"):
            return b"\0\0\0"
        if not re.fullmatch(r"[0-9a-fA-F]{6}", text):
            raise ValueError(f'"{value}" is not a colour like #ff8800')
        return bytes.fromhex(text)
    return bytes(max(0, min(255, round(v))) for v in value)


class Canvas:
    """One picture to draw on. Coordinates start at 0,0 in the top left corner."""
    size = SIZE

    def __init__(self):
        self.data = bytearray(SIZE * SIZE * 3)

    def dot(self, x, y, color, brightness=1.0):
        """Light one LED. Where dots overlap, the brighter value wins."""
        x, y = round(x), round(y)
        if 0 <= x < SIZE and 0 <= y < SIZE:
            i = (y * SIZE + x) * 3
            for k, v in enumerate(to_rgb(color)):
                self.data[i + k] = max(self.data[i + k], min(255, max(0, round(v * brightness))))

    def set(self, x, y, color):
        """Replace one LED, also with a darker colour or "off"."""
        x, y = round(x), round(y)
        if 0 <= x < SIZE and 0 <= y < SIZE:
            i = (y * SIZE + x) * 3
            self.data[i:i + 3] = to_rgb(color)

    def line(self, x1, y1, x2, y2, color, brightness=1.0):
        steps = max(1, round(max(abs(x2 - x1), abs(y2 - y1))))
        for i in range(steps + 1):
            self.dot(x1 + (x2 - x1) * i / steps, y1 + (y2 - y1) * i / steps, color, brightness)

    def rect(self, x, y, width, height, color, brightness=1.0):
        for yy in range(height):
            for xx in range(width):
                self.dot(x + xx, y + yy, color, brightness)

    def picture(self, x, y, rows, colors):
        """Draw text rows; colors maps characters to colours, others stay as they are."""
        for dy, row in enumerate(rows):
            for dx, key in enumerate(row):
                if key in colors:
                    self.set(x + dx, y + dy, colors[key])

    def text(self, x, y, text, color, size=1):
        """Letters 7 LEDs high (times size). Returns the x position after the text."""
        for char in text.replace("ß", "SS").upper():
            parts = unicodedata.normalize("NFD", char)
            index = ord(parts[0]) - 32
            glyph = bytes.fromhex(FONT[index] if index < len(FONT) else FONT[31]).strip(b"\0") or b"\0\0"
            for dx, bits in enumerate(glyph):
                dots = 7 * ("\u0308" in parts and dx in (0, len(glyph) - 1))  # umlaut above the letter
                for dy in range(7):
                    if bits >> dy & 1:
                        self.rect(x + dx * size, y + dy * size, size, size, color)
                if dots:
                    self.rect(x + dx * size, y - 2 * size, size, size, color)
            x += (len(glyph) + 1) * size
        return x

    @staticmethod
    def hue(position, brightness=1.0):
        """Rainbow colour; position runs from 0 to 1 and then repeats."""
        return tuple(round(v * 255) for v in colorsys.hsv_to_rgb(position % 1, 1, brightness))


# ---------------------------------------------------------------- curtain
class Curtain:
    def __init__(self, ip):
        self.ip = ip
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    @classmethod
    def find(cls, seconds=3):
        """The first H70BC that answers a scan, or None."""
        request = json.dumps({"msg": {"cmd": "scan", "data": {"account_topic": "reserve"}}}).encode()
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.bind(("", REPLY_PORT))
            sock.sendto(request, (GROUP, SCAN_PORT))
            end = time.monotonic() + seconds
            while time.monotonic() < end:
                sock.settimeout(max(0.01, end - time.monotonic()))
                try:
                    raw, (ip, _) = sock.recvfrom(4096)
                    if json.loads(raw)["msg"]["data"]["sku"] == "H70BC":
                        return cls(ip)
                except (OSError, ValueError, KeyError, TypeError):
                    continue
        return None

    def send(self, cmd, data):
        """Send one LAN command, such as send("brightness", {"value": 50})."""
        message = json.dumps({"msg": {"cmd": cmd, "data": data}}).encode()
        self.sock.sendto(message, (self.ip, CONTROL_PORT))

    def send_packets(self, packets):
        """Send 20-byte packets through ptReal; returns the number of datagrams."""
        encoded = [base64.b64encode(p).decode() for p in packets]
        groups = [encoded[i:i + PER_MESSAGE] for i in range(0, len(encoded), PER_MESSAGE)]
        for i, group in enumerate(groups):
            if i:
                time.sleep(MESSAGE_GAP)
            self.send("ptReal", {"command": group})
        return len(groups)

    def show(self, canvas, background="off", motion=0, speed=0):
        """Show one picture. motion: 0 still, 1 up, 2 down, 3 left, 4 right."""
        self.send_packets(drawing(bytes(canvas.data), to_rgb(background), motion, speed))

    def play(self, draw, frames, fps=MAX_FPS, background="off", loops=0):
        """Call draw(canvas, number) for each picture and stream them. loops=0: forever."""
        ready = []
        for number in range(frames):
            canvas = Canvas()
            draw(canvas, number)
            ready.append(drawing(bytes(canvas.data), to_rgb(background)))
        datagrams = max(-(-len(packets) // PER_MESSAGE) for packets in ready)
        interval = max(1 / min(fps, MAX_FPS), datagrams * MESSAGE_GAP + 0.02)
        due, sent, sent_at, count = time.monotonic(), None, 0, 0
        while not loops or count < loops * frames:
            packets, now = ready[count % frames], time.monotonic()
            if packets != sent or now - sent_at > 60:  # a repeat makes the curtain dim briefly, so only rarely
                self.send_packets(packets)
                sent, sent_at = packets, now
            count += 1
            due = max(due + interval, time.monotonic() - interval)
            time.sleep(max(0, due - time.monotonic()))


def run(draw, frames, fps=MAX_FPS, background="off", description=None):
    """Command line for an animation: optional address, --loops, and Ctrl+C to stop."""
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("ip", nargs="?", help="the curtain's address; searched for if left out")
    parser.add_argument("--loops", type=int, default=0, help="stop after this many rounds (default: never)")
    args = parser.parse_args()
    try:
        curtain = Curtain(args.ip) if args.ip else Curtain.find()
    except OSError as error:
        raise SystemExit(f"Cannot search the network: {error}. Give the curtain's address instead.")
    if not curtain:
        raise SystemExit("No H70BC found. Is LAN Control on? You can also give its address.")
    print(f"Playing {frames} pictures on {curtain.ip}. Press Ctrl+C to stop.")
    try:
        curtain.play(draw, frames, fps, background, args.loops)
    except KeyboardInterrupt:
        print("\nStopped. The last picture stays on the curtain.")
