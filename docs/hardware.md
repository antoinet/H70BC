# Hardware and interfaces

## Specifications

| | | Source |
| --- | --- | --- |
| Model | H70BC (retail code H70BCCA1), "Curtain Lights, Netflix edition" | [1], [3] |
| Manufacturer | Shenzhen Qianyan Technology Ltd. | [2] |
| Size | 1.5 × 1.5 m (4.9 × 4.9 ft) | [1], [2] |
| LEDs | 400 RGBIC, teardrop shaped; [chip not identified](#which-leds-are-these) | [3] |
| Layout | 20 strings of 20 LEDs, about 7.5 cm apart | layout verified, spacing [2] |
| Adapter input | 100-240 V AC, 50/60 Hz | [1], [2] |
| Curtain input | 5 V DC, 3 A (15 W) | [1], [2], label in [4] |
| Protection | IP65; adapter IP44 | [1], [3] |
| Operating temperature | -10 to 40 °C | [1] |
| Wi-Fi | 2.4 GHz only, 802.11 b/g/n | [2] |
| Bluetooth | Bluetooth Low Energy | verified |
| Control | app, control box, voice assistants | [1] |
| FCC ID | 2A7VD-H70B1, shared with the larger H70B1 | [1], [4] |

Shops disagree with the manuals in places. Some list 5 V at 4 A or 5 A, but the label on the control box in the
FCC photos says 3 A. The two manuals give different cord lengths (1.5 m and 4 m).

"RGBIC" is Govee's name for LEDs that can each show their own colour, as opposed to a strip that
is one colour throughout.

## Which LEDs are these?

A common assumption is **WS2812B**. The available evidence fits LEDs of that kind, but it does not identify the chip.

The FCC filing from January 2024 has photos of an opened H70BC control box [4]. They show:

- **Three wires** to the curtain, soldered to pads marked `5V`, `GND` and `RGB`.
- **One data line and no clock.** This rules out LEDs with a separate clock wire, such as APA102 or WS2801, and plain
  RGB strings with one wire per colour.
- **The H70B1 main board.** It is printed `H70B1_MAIN_V1.1`, so the larger curtain's electronics were reused.

| Statement | Status |
| --- | --- |
| 5 V, individually addressable RGB LEDs on a single data line | Strongly supported: the photos, and every LED can show its own colour |
| The signal is the one WS2812B uses (800 kHz, 24 bits per LED) | Inferred; no measurement found |
| The chip is a WS2812B | **Not confirmed** |

The last point matters less than it seems. SK6812 and many other chips understand the same signal and are often used in place of a WS2812B.
Marketplace listings do name a type for this curtain, usually SK6812, but the same products also turn up under WS2812 and WS2801. They are not evidence.

It is also open how 20 hanging strings share one data line. Either the signal runs down each string and back up, or all LEDs sit on the same line and
each has an address set at the factory, as in some fairy lights. The second kind cannot be cut and rejoined like an ordinary WS2812B strip.

### How to find out

1. **Count the wires in one hanging string.** Four suggest a return line for the data. Three suggest factory-set addresses.
2. **Measure the `RGB` line** with a logic analyser. Bits of about 1.25 µs in groups of 24 per LED mean a WS2812B-type signal. This
   identifies the protocol, not the manufacturer.
3. **Look at a bead under a microscope.** Only this can tell a WS2812B from a compatible chip, and it destroys the bead.

Unplug the curtain before you open the control box. Opening it also ends its protection against water. If you connect your own controller, limit the
brightness: 3 A for 400 LEDs is only about 7.5 mA each, far less than such LEDs can draw at full white.

Results are welcome as an issue, ideally with photos.

## Coordinates

Seen from the front, a picture starts at the top left. `x` runs right and `y` runs down, both
from 0 to 19. **Verified.**

```
        x = 0                    x = 19
y = 0   (0,0) . . . . . . . . . (19,0)
          .                        .
y = 19  (0,19). . . . . . . . . (19,19)
```

The `razer` stream counts the other way: its segment 0 is the **rightmost** string. **Verified.**

## Interfaces at a glance

| Interface | Meant for | Range | Individual LEDs |
| --- | --- | --- | --- |
| Bluetooth | setup, and the app when you are near | room | yes |
| Wi-Fi, LAN API | home automation by third parties | your network | not officially; yes through `ptReal` |
| Wi-Fi, Govee cloud | the app when you are away, voice assistants | anywhere | not covered here |
| Matter | smart home platforms | your network | no |
| Control box | use without a phone | at the curtain | no |

### Bluetooth

The Govee Home app uses Bluetooth to set the curtain up and to control it nearby. Scenes,
finger sketches and uploads all travel as [20-byte packets](packets.md). On the tested firmware
they are **not encrypted**. Some newer Govee models do encrypt them. **Verified.**

One controller can be connected at a time, so close the app before connecting with your own code.
(Inferred: this is how [other Govee lights](https://github.com/damient/govee-toolkit/blob/main/docs/protocol/ble.md) behave.)

### Wi-Fi: the LAN API

Govee offers a small, official [LAN API](https://app-h5.govee.com/user-manual/wlan-guide) for local
control. It is off by default. Switch on **LAN Control** in the app under the device settings. Govee's
guide lists the H70BC as supported ("400LED Curtain Lights").

The same port also takes two commands that the guide does not mention, and they are what makes this
curtain interesting:

- [`ptReal`](lan-api.md#ptreal-bluetooth-packets-over-the-lan) carries Bluetooth packets, so the LAN can do what the app does
- [`razer`](lan-api.md#razer-live-colours-per-string) streams colours for games and music ("DreamView", Razer Chroma)

### Wi-Fi: the cloud

The app can also reach the curtain through Govee's servers. This guide does not cover that path. Govee
has a separate [developer platform](https://developer.govee.com/) with API keys.

### Matter

Several shops list Matter support for the H70BC, for example [3]. It was not tested here. Matter describes a light as
one device with one colour, so do not expect pictures from it.

## Sources

1. [H70BC user manual, November 2023, with FCC documents](https://device.report/manual/11397587) (device.report)
2. [H70BC user manual, version 1.0](https://manuals.plus/m/054eb0fd54c26f89cc88ed2b715531d2d33f18cad1826d871b09a6236d2e661f) (Manuals+)
3. [Product page at JDK Benelux](https://shop.jdkbenelux.com/en/Govee-Curtain-Lights-Netflix-1-5x1-5m/H70BCCA1)
4. [FCC filing 2A7VD-H70B1, January 2024](https://fccid.io/2A7VD-H70B1): [internal photos](https://fccid.io/2A7VD-H70B1/Internal-Photos/Internal-Photos-7026721), [external photos](https://fccid.io/2A7VD-H70B1/External-Photos/External-Photos-7026720) with the model label
