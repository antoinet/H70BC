# Govee H70BC curtain lights: an unofficial technical guide

The Govee **H70BC** is a 1.5 × 1.5 m LED curtain, sold as the "Netflix edition" of Govee's
Curtain Lights. Behind the app it is a **20 × 20 pixel RGB display** that accepts ordinary PNG
images over your own network, up to 10 a second, with no cloud and no account.

Govee documents only on/off, brightness and one colour for the whole curtain. This repository
documents the rest: how to address every single LED, how pictures and animations are encoded,
and how each of it was found.

> Unofficial and not affiliated with Govee or Netflix. Everything beyond Govee's
> [LAN guide](https://app-h5.govee.com/user-manual/wlan-guide) was worked out by observation
> and can change with a firmware update. Use it at your own risk.

## What you can do

| Goal | How | Resolution |
| --- | --- | --- |
| Switch on/off, set brightness, one colour | [Official LAN API](docs/lan-api.md#official-commands) | whole curtain |
| Start one of the scenes stored in the curtain | [`ptReal`](docs/lan-api.md#ptreal-bluetooth-packets-over-the-lan) | |
| Stream colours to the strings (waves, music) | [`razer` stream](docs/lan-api.md#razer-live-colours-per-string) | 20 columns |
| **Show a picture** | [PNG upload through `ptReal`](docs/pictures-and-animations.md) | **20 × 20** |
| **Play an animation** | [Stream pictures, or let the curtain move a layer](docs/pictures-and-animations.md#animations) | **20 × 20** |

## Documentation

1. [Hardware and interfaces](docs/hardware.md): specifications, and what Bluetooth, Wi-Fi and Matter are for
2. [LAN API](docs/lan-api.md): discovery, official commands, `ptReal` and `razer`
3. [Packets and Bluetooth](docs/packets.md): the 20-byte packet, uploads, commands and replies
4. [Pictures and animations](docs/pictures-and-animations.md): the image format, layers, motion, and a complete worked example
5. [How this was found](docs/research-notes.md): method, dead ends and open questions
6. [Related projects](docs/related-projects.md): other Govee models, and tools to build on

## Examples

![Snowman](docs/images/snowman.gif) ![Fireworks](docs/images/fireworks.gif) ![French pharmacy cross](docs/images/pharmacy.gif)

The [`examples`](examples/README.md) folder has ready-to-run Python programs without dependencies: a connection check, a minimal "light one LED"
script, three animations, and [Curtain Studio](examples/curtain_studio/README.md), a drawing editor for your browser.

A larger project built on these findings: [sn3k](https://github.com/antoinet/sn3k), a snake game on the curtain that passers-by play from their phones.

```sh
cd examples
python check_connection.py                  # find your curtain
python light_one_led.py 192.168.1.23        # use the address it prints
```

## The short version

Turn on **LAN Control** in the Govee Home app (device settings). Then a picture takes one UDP
message to port 4003 of the curtain:

```
JSON   {"msg":{"cmd":"ptReal","data":{"command":[ <base64 packet>, ... ]}}}
packet 19 bytes, zero-padded, plus the XOR of those 19 bytes
upload A3 packets carrying:  53 <background> <layers> <PNG 20x20>
show   33 05 0A 20 03
```

The [worked example](docs/pictures-and-animations.md#worked-example) has a complete message you
can send as it is. It lights the top left LED in red.

## Tested with

| | |
| --- | --- |
| Model | H70BC |
| Wi-Fi firmware | 2.00.31 |
| Bluetooth firmware | 1.00.07 |
| Date | December 2026 |

All of this comes from **one curtain**. Claims in the documentation carry one of these labels:

- **Verified**: seen working on that curtain, or recorded from the Govee app talking to it
- **Govee**: stated in Govee's own documentation
- **Inferred**: a reading of the recorded data, or taken from another model, and not tested by itself

If your curtain behaves differently, please open an issue with your firmware versions.

## Safety

- Flashing lights can trigger seizures in people with photosensitive epilepsy. Avoid flashing
  large areas more than three times a second.
- The LAN API has no password. Anyone on your network can control the curtain while LAN Control is on.
- If the curtain stops responding after an experiment, unplug it for a few seconds.
