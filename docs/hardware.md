# Hardware and interfaces

## Specifications

| | | Source |
| --- | --- | --- |
| Model | H70BC (retail code H70BCCA1), "Curtain Lights, Netflix edition" | [1], [3] |
| Manufacturer | Shenzhen Qianyan Technology Ltd. | [2] |
| Size | 1.5 × 1.5 m (4.9 × 4.9 ft) | [1], [2] |
| LEDs | 400 RGBIC, teardrop shaped; [type not identified](#which-leds-are-these) | [3] |
| Layout | 20 strings of 20 LEDs, about 7.5 cm apart | layout verified, spacing [2] |
| Adapter input | 100-240 V AC, 50/60 Hz | [1], [2] |
| Wiring | 3 wires throughout: 5 V, ground, data | wire count verified, labels [4] |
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

**WS2812B** is a common assumption. The curtain probably uses that kind of signal, but whether the LEDs are ordinary WS2812B depends on what is inside the
white blocks at the top of each string. That is not known yet.

### What is known

- **Three wires everywhere:** from the control box to the curtain, along the top strand that feeds all strings, and within every hanging
  string. **Verified** on the tested curtain.
- **The wires are 5 V, ground and one data line.** The FCC photos of an opened H70BC control box show pads marked `5V`, `GND` and `RGB` [4]. There is no clock line, which
  rules out LEDs such as APA102 or WS2801.
- **Every LED can show its own colour. Verified.**
- **A white block joins each string to the top strand**, so the three wires split there. Its contents are unknown.
- **All three wires enter each teardrop and leave it again.** The teardrop is sealed, so you cannot see whether the data wire is interrupted inside.
- **The H70B1 main board is used.** It is printed `H70B1_MAIN_V1.1` [4], so the larger curtain's electronics were reused.

### Two designs that fit

WS2812B LEDs form a chain. Each one takes the first colour it receives and passes the rest on to the next. To continue from the bottom of one string to the
top of the next, the data would need a fourth wire back up. There is none, so a single chain through the whole curtain is ruled out. If the blocks
were plain wire joints and the LEDs ordinary WS2812B, all 20 strings would show the same picture, which is not the case either.

That leaves two designs:

| | A: fixed addresses | B: active blocks |
| --- | --- | --- |
| White block | a plain wire joint | electronics that give each string its own part of the data |
| Data within a string | the same everywhere | passed from LED to LED |
| LEDs | each has an address set at the factory | ordinary WS2812B or compatible |
| Cut and rejoin a string | a new LED needs the right address | as with a WS2812B strip |

Design A is known from similar products:

- A [400-LED curtain with three wires per string](https://atomic14.substack.com/p/interesting-addressable-led-curtain) from another maker was taken apart. All its LEDs share one data
  line, know their position, and can be driven by WLED.
- [Fairy lights with fixed addresses](https://todbot.com/blog/2021/01/01/ws2812-compatible-fairy-light-leds-that-know-their-address/) keep their address even when cut out of the string.

No example of design B was found, but that does not rule it out.

### How certain is this?

| Statement | Status |
| --- | --- |
| Three wires: 5 V, ground, one data line | Verified (wire count), FCC photos (labels) |
| No single WS2812B chain through the whole curtain | Follows from the wiring |
| Design A or design B | Open |
| WS2812B-type signal (800 kHz, 24 bits per LED) | Inferred from similar products, not measured |
| Exact chip | Unknown |

Marketplace listings often give SK6812 as the type, but the same products also turn up under WS2812 and WS2801. They are not evidence.

### If you want to repair or rewire it

- **Do not count on cutting and rejoining a string.** With fixed addresses (design A), a replacement LED must have the same address as the one it replaces.
- **Your own controller**, such as an ESP32 with WLED, might drive the curtain directly if the signal is WS2812B-type. This has not been tried. You would also have to find out the order of the LEDs.
- **Limit the brightness.** 3 A for 400 LEDs is only about 7.5 mA each, far less than such LEDs can draw at full white.
- **Unplug the curtain before you open the control box.** Opening it also ends its protection against water.

### How to find out more

**Without opening anything**, an oscilloscope may be enough. Hold the probe tip against the insulation of the data wire. Fast signals often couple through well enough to
see when data is being sent, and only the **length** of each burst matters. With a WS2812B-type signal, one LED takes about 30 µs:

| Where you measure | A: fixed addresses | B: active blocks |
| --- | --- | --- |
| Between control box and curtain | about 12 ms (400 LEDs) | about 12 ms |
| Top of a string, below the block | about 12 ms | about 0.6 ms (20 LEDs) |
| Just above the last LED of a string | about 12 ms | about 0.03 ms (1 LED) |

These are calculated values, and this method has not been tried on the curtain. Show a moving picture meanwhile, so that data keeps flowing.

**With tools that damage the curtain:** a white block opened up shows whether there is a chip inside, and a microscope can identify the LED chip itself.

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
