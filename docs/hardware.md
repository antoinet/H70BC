# Hardware and interfaces

## Specifications

| | | Source |
| --- | --- | --- |
| Model | H70BC (retail code H70BCCA1), "Curtain Lights, Netflix edition" | [1], [3] |
| Manufacturer | Shenzhen Qianyan Technology Ltd. | [2] |
| Size | 1.5 × 1.5 m (4.9 × 4.9 ft) | [1], [2] |
| LEDs | 400 RGBIC, teardrop shaped; [probably with fixed addresses, chip unknown](#which-leds-are-these) | [3] |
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

Probably **not ordinary WS2812B**, although that is a common assumption. The wiring points to LEDs that understand a WS2812B-type signal but have a
**fixed address set at the factory**, all connected to the same data line. The exact chip is unknown.

### What is known

- **Three wires everywhere:** from the control box to the curtain, along the top strand that feeds all strings, and within every hanging
  string. **Verified** on the tested curtain.
- **The wires are 5 V, ground and one data line.** The FCC photos of an opened H70BC control box show pads marked `5V`, `GND` and `RGB` [4]. There is no clock line, which
  rules out LEDs such as APA102 or WS2801.
- **Every LED can show its own colour. Verified.**
- **The H70B1 main board is used.** It is printed `H70B1_MAIN_V1.1` [4], so the larger curtain's electronics were reused.

### Why this does not fit ordinary WS2812B

WS2812B LEDs form a chain. Each one takes the first colour it receives and passes the rest on to the next. To continue from the bottom of one
string to the top of the next, the data would need a fourth wire back up.

```
Ordinary chain: 4 wires per string       Shared data line: 3 wires per string

data ─┐  ┌───┐  ┌── next string          data ─┬───────┬───────┬──
     LED │  LED │                              LED 0   LED 20  LED 40
      │  │   │  │                              LED 1   LED 21  LED 41
     LED │  LED │                              LED 2   LED 22  LED 42
      └──┘   └──┘                              ...     ...     ...
```

(Power and ground are not drawn. The numbering on the right is only an example; the real order is unknown.)

With three wires, all strings receive the same data. Ordinary WS2812B LEDs would then show the same picture on every string, which is not what happens. LEDs with
fixed addresses solve this: each one counts the colours going by and picks its own.

Such LEDs exist and are used in similar products:

- A [400-LED curtain with three wires per string](https://atomic14.substack.com/p/interesting-addressable-led-curtain) from another maker was taken apart. All its LEDs share one data
  line, know their position, and can be driven by WLED.
- [Fairy lights with fixed addresses](https://todbot.com/blog/2021/01/01/ws2812-compatible-fairy-light-leds-that-know-their-address/) keep their address even when cut out of the string.

### How certain is this?

| Statement | Status |
| --- | --- |
| Three wires: 5 V, ground, one data line | Verified (wire count), FCC photos (labels) |
| One shared data line, LEDs with fixed addresses | Inferred; the simplest explanation for the wiring |
| WS2812B-type signal (800 kHz, 24 bits per LED) | Inferred from similar products, not measured |
| Exact chip | Unknown |

One other explanation is possible: electronics in the white blocks where the strings meet the top strand could hand each string its own part of the data. Ordinary
WS2812B LEDs would then work within a string. No photo of the inside of these blocks was found.

Marketplace listings often give SK6812 as the type, but the same products also turn up under WS2812 and WS2801. They are not evidence.

### If you want to repair or rewire it

- **Do not expect to cut and rejoin it like a WS2812B strip.** With fixed addresses, a replacement LED must have the same address as the one it replaces.
- **Your own controller**, such as an ESP32 with WLED, might drive the curtain directly if the signal is WS2812B-type. This has not been tried. You would also have to find out the order of the LEDs.
- **Limit the brightness.** 3 A for 400 LEDs is only about 7.5 mA each, far less than such LEDs can draw at full white.
- **Unplug the curtain before you open the control box.** Opening it also ends its protection against water.

### How to find out more

1. **Look closely at one LED in a string.** If the data wire runs past it unbroken, the data line is shared. If it is cut at the LED, it is a chain.
2. **Measure the `RGB` line** with a logic analyser. Bits of about 1.25 µs, 24 per LED, mean a WS2812B-type signal.
3. **Look at the chip under a microscope.** Only this can identify it, and it destroys the LED.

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
