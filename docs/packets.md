# Packets and Bluetooth

The Govee app controls the curtain with short binary packets. The same packets work over Bluetooth and, wrapped in
[`ptReal`](lan-api.md#ptreal-bluetooth-packets-over-the-lan), over the LAN.

All numbers below are hexadecimal unless noted. Two-byte numbers are little-endian (low byte first).

## The 20-byte packet

```
byte   0 ............................ 18   19
       content, padded with zeros          XOR of bytes 0-18
```

```python
def seal(content):
    body = bytes(content).ljust(19, b"\0")
    checksum = 0
    for b in body:
        checksum ^= b
    return body + bytes([checksum])
```

The first byte gives the kind of packet:

| First byte | Kind |
| --- | --- |
| `33` | command |
| `A3` | one part of an upload |
| `AA` | query; the app sends these regularly |

## Commands

| Packet (without padding and checksum) | Effect | Status |
| --- | --- | --- |
| `33 01 00` | off | Verified |
| `33 01 01` | on | Inferred; only tested together with the official `turn` command |
| `33 05 04 <code:2>` | play a scene | Verified |
| `33 05 0A 20 03` | show the uploaded drawing | Verified |

`20 03` is 800, the code the app uses for a drawing that is being shown but not saved as a scene.

Scene codes come from the [scene library](#the-scene-library). Scenes of type 0 are stored in the curtain and need only
this one packet. Rainbow is code 36 in decimal, so `33 05 04 24 00` plays it. **Verified.** All other scenes need their data
uploaded first. Without it, the code only brings back whatever picture was last stored.

## Uploads

Anything longer than one packet is cut into `A3` packets:

```
first    A3 00 01 <packets> <first 15 bytes of data>   <XOR>
middle   A3 01 .. A3 FE     <next 17 bytes>            <XOR>
last     A3 FF              <remaining bytes, zeros>   <XOR>
```

`<packets>` is the number of `A3` packets, including the first and the last. The data starts with a type:

| Data starts with | Content | Shown by |
| --- | --- | --- |
| `53` | a [drawing](pictures-and-animations.md#drawing) | `33 05 0A 20 03` |
| `0C 53` | a [scene](pictures-and-animations.md#scene) made of pictures | `33 05 04 <code>` |

**Verified**, both recorded from the app and replayed over the LAN. These two values are specific to this model. Other Govee lights
use the same `A3` scheme with [other types](related-projects.md#how-models-differ).

```python
def upload(data):
    parts = [data[:15]] + [data[i:i + 17] for i in range(15, len(data), 17)]
    packets = [seal(bytes([0xA3, 0, 1, len(parts)]) + parts[0])]
    for i, part in enumerate(parts[1:], 1):
        number = 0xFF if i == len(parts) - 1 else i
        packets.append(seal(bytes([0xA3, number]) + part))
    return packets
```

(The data must be longer than 15 bytes, which every picture is.)

## Replies over Bluetooth

The curtain confirms each upload and each `33 05` command. **Verified.**

| Reply | Meaning |
| --- | --- |
| `A3 0C 00` | scene upload accepted |
| `A3 53 00` | drawing upload accepted |
| `33 05 00` | command accepted |

The byte after `A3` repeats the type. The last byte is `00` for success; no failure was recorded, so other values
are unknown. The app waits for the upload reply before it sends the command that shows the picture.

Timing from the recording: the app sends one packet every 2 to 5 ms, the reply follows about 80 ms after the last one, and
a whole picture takes roughly 0.15 to 0.25 s. Over the LAN no replies arrive.

## Connecting over Bluetooth

These identifiers are common to Govee lights and come from
[govee-toolkit](https://github.com/damient/govee-toolkit/blob/main/docs/protocol/ble.md). They were not checked separately on the H70BC.

| | |
| --- | --- |
| Service | `00010203-0405-0607-0809-0a0b0c0d1910` |
| Write (without response) | `00010203-0405-0607-0809-0a0b0c0d2b11` |
| Notify | `00010203-0405-0607-0809-0a0b0c0d2b10` |

On the tested firmware the app's packets are sent in plain form. Several newer Govee models require an encrypted
session that starts with `E7` packets. None appeared in this recording.

Sending to the H70BC directly over Bluetooth has not been tried here. All tests of our own pictures used the LAN.

## The scene library

Govee's server lists the scenes of every model, without an account:

```
GET https://app2.govee.com/appsku/v1/light-effect-libraries?sku=H70BC
AppVersion: 7.6.20
```

Without the `AppVersion` header the list is empty. The interesting fields are in `data.categories[].scenes[].lightEffects[]`:

| Field | Meaning |
| --- | --- |
| `sceneCode` | the code for `33 05 04` |
| `sceneType` | 0: stored in the curtain. 5: carries data |
| `scenceParam` (Govee's spelling) | the data, in base64 |

In December 2026 the list for the H70BC had 45 scenes:

| Type | Data starts with | Scenes | Content |
| --- | --- | --- | --- |
| 0 | (empty) | 12 | built in, such as Rainbow, Bubble and Meteor |
| 5 | `34` | 32 | [layers of PNG pictures](pictures-and-animations.md#scene) |
| 5 | `32` | 1 | Fire; 14 bytes, format unknown |

The pictures in the library are Govee's work, so this repository describes the format but does not include them.
