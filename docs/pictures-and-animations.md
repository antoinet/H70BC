# Pictures and animations

A picture is an ordinary PNG file, wrapped in a few bytes that describe a background and one or more layers. It is then
[cut into `A3` packets](packets.md#uploads).

Two-byte numbers are little-endian.

## The image

| Property | Value |
| --- | --- |
| Format | PNG, 8 bits per channel, RGB (colour type 2), not interlaced |
| Size | 20 × 20 pixels |
| First pixel | top left, seen from the front |
| Black (`00 00 00`) | **transparent**: the background or the layer behind shows |

**Verified.** A PNG with just the chunks `IHDR`, `IDAT` and `IEND` and no row filters is accepted. The app's own files
sometimes add `sBIT` and `sRGB`. Palette images, greyscale and alpha channels were not tested.

Because black is transparent, a truly dark pixel on a coloured background needs a nearly black colour such as `01 01 01`.

## Drawing

This is what the app sends for a finger sketch, and the simplest way to show your own picture.

```
53                       type: drawing
<r> <g> <b>              background colour
<brightness>             background brightness, 0-100 (64 hex = 100)
00                       "show type", always 00 in the recordings
<layers>                 number of layers
then for each layer:
  <length:2>             bytes that follow in this layer
  00                     layer type: PNG
  <png length:2>
  <PNG file>
  <motion>               see below
  <speed>
  <brightness>           100 (64 hex) in most recordings
  <priority>
  <duration:2>
```

Upload it, then send `33 05 0A 20 03`.

For a still picture, the last six bytes are `00 00 64 01 10 27`. `length` is the PNG length plus 9.

```python
import struct

def drawing(png, background=(0, 0, 0), motion=0, speed=0):
    layer = (b"\0" + struct.pack("<H", len(png)) + png
             + bytes([motion, speed, 100, 1]) + struct.pack("<H", 10000))
    data = (b"\x53" + bytes(background) + bytes([100, 0, 1])
            + struct.pack("<H", len(layer)) + layer)
    return upload(data) + [seal([0x33, 0x05, 0x0A, 0x20, 0x03])]
```

`seal` and `upload` are on the [packets page](packets.md).

## Scene

Govee's picture scenes have the same structure behind a different type:

```
0C 53 <r> <g> <b> <brightness> 00 <layers> <layer> ...
```

In the [scene library](packets.md#the-scene-library) this data starts with `34`. Replace that one byte with `0C 53`, upload the
result, and send `33 05 04 <code:2>`. **Verified**: the packets built this way are identical to the app's, and
play over the LAN.

## Layer settings

These are the values found in the recordings:

| Picture | Layer | Motion | Speed | Brightness | Priority | Duration |
| --- | --- | --- | --- | --- | --- | --- |
| Finger sketch | 1 | 0 | 0 | 100 | 1 | 10000 |
| Scene with a figure | 1 | 3 | 89 | 255 | 1 | 65535 |
| Scene with a still object and snow | object | 0 | 0 | 100 | 2 | 65535 |
| | snow | 2 | 91 | 100 | 1 | 65535 |
| Scene with a landscape and white shapes | landscape | 3 | 96 | 255 | 2 | 65535 |
| | shapes | 4 | 96 | 100 | 1 | 65535 |

What they most likely mean:

| Field | Reading | Status |
| --- | --- | --- |
| Motion | 0 still, 1 up, 2 down, 3 left, 4 right | 0 verified; 2 and 3 inferred from the scenes; 1 and 4 inferred from the [H6022](https://github.com/damient/govee-toolkit/blob/main/docs/protocol/ble.md) |
| Speed | higher is faster | Inferred |
| Brightness | of this layer | Inferred; why some layers use 255 is unknown |
| Priority | the layer with the lower number is in front | Inferred from two scenes |
| Duration | unknown unit; perhaps when layers take turns | Unknown |

The order motion, then speed differs from the H6022, which stores speed first.

## Animations

There are two ways to make things move.

### Stream pictures

Send one complete drawing after the other. This gives full control over every frame, and it is how you get fireworks,
scrolling text or a clock. The animation stops on the last picture when your program stops.

- **10 pictures a second works.** **Verified** with simple pictures that fit into one datagram. Faster was not tried.
- **Detail costs time.** A PNG of a few flat shapes takes 80 to 200 bytes, which is 7 to 13 packets. Photos and noise can exceed
  1200 bytes, or more than 70 packets. Those need several datagrams with short gaps, so the frame rate drops.
- **Few colours and flat areas** keep files small. So does the highest zlib compression level.
- **Do not resend a still picture every second.** The curtain dims briefly each time, even if the picture is the same. **Verified.** The examples repeat one only
  after a minute, in case a packet was lost.

Number of packets for a PNG of `n` bytes, including the one that shows it: `ceil((n + 3) / 17) + 2`.

### Let the curtain do it

Set a motion and speed for a layer and upload it once. The curtain moves the layer by itself, and your computer can be switched off.
Govee's own scenes work this way: a still object in one layer, and falling snow in another.

Motion on pictures of our own has only been tested in simulation so far.

### GIF files

The Govee app also accepts GIFs for this curtain. How it sends them to the H70BC was not recorded. The larger H70B6
takes [the GIF file itself](https://github.com/justinmahood/wavefront/issues/238), so a similar upload may exist here. If
it does, the curtain could play long animations without a computer.

## Worked example

One red LED at the top left, on black.

**1. The PNG**, 77 bytes:

```
89504e470d0a1a0a0000000d494844520000001400000014080200000002eb8a5a
000000144944415478da63f8cf300a46c128180543160000c33d0100f9665693
0000000049454e44ae426082
```

**2. The data.** The layer is 77 + 9 = 86 bytes, or `56 00`. The PNG length 77 is `4D 00`.

```
53  00 00 00  64  00  01      drawing, black background at 100, 1 layer
56 00  00  4D 00  <PNG>       layer length, type, PNG length, PNG
00 00 64 01 10 27             still, full brightness
```

**3. The packets:**

```
a3 00 01 06 53 00 00 00 64 00 01 56 00 00 4d 00 89 50 4e 1e
a3 01 47 0d 0a 1a 0a 00 00 00 0d 49 48 44 52 00 00 00 14 fc
a3 02 00 00 00 14 08 02 00 00 00 02 eb 8a 5a 00 00 00 14 92
a3 03 49 44 41 54 78 da 63 f8 cf 30 0a 46 c1 28 18 05 43 85
a3 04 16 00 00 c3 3d 01 00 f9 66 56 93 00 00 00 00 49 45 18
a3 ff 4e 44 ae 42 60 82 00 00 64 01 10 27 00 00 00 00 00 0a
33 05 0a 20 03 00 00 00 00 00 00 00 00 00 00 00 00 00 00 1f
```

**4. The message**, 262 bytes, sent to UDP port 4003 of the curtain:

```json
{"msg":{"cmd":"ptReal","data":{"command":["owABBlMAAABkAAFWAABNAIlQTh4=","owFHDQoaCgAAAA1JSERSAAAAFPw=","owIAAAAUCAIAAAAC64paAAAAFJI=","owNJREFUeNpj+M8wCkbBKBgFQ4U=","owQWAADDPQEA+WZWkwAAAABJRRg=","o/9ORK5CYIIAAGQBECcAAAAAAAo=","MwUKIAMAAAAAAAAAAAAAAAAAAB8="]}}}
```

To try it, save the message without a line break as `dot.json` and send it, with your curtain's address in place of the example:

```sh
nc -u -w1 192.168.1.23 4003 < dot.json
```
