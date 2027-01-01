# Related projects

None of these projects documents pictures on the H70BC, but this guide would not exist without them. Checked on 1 January 2027.

## Other curtain lights

| Project | Models | What it offers |
| --- | --- | --- |
| [bluedragon-ctrl/Govee](https://github.com/bluedragon-ctrl/Govee) | H70B3 (20 × 26) | Web editor and animations over the LAN. Showed that PNG pictures travel through `ptReal`, and measured the datagram limits |
| [smokkelaar/govee-individual-led-control](https://github.com/smokkelaar/govee-individual-led-control) | H70B3 and others | Home Assistant integration for single LEDs, with protocol notes |
| [justinmahood/wavefront](https://github.com/justinmahood/wavefront/issues/238) | H70B6 (30 × 32) | Notes on PNG and GIF uploads to the Curtain Lights Pro |
| [iamclaudia-ai/lightmoji](https://github.com/iamclaudia-ai/lightmoji/issues/11) | H70B5 | Research on sending art without the app |
| [pcooley/govee-net-lights-gif-maker](https://github.com/pcooley/govee-net-lights-gif-maker/issues/55) | several | GIFs at the right size for the app's import |
| [Wajo357/govee-lan-bridge](https://github.com/Wajo357/govee-lan-bridge) | H70B1 and others | SmartThings bridge; replays designs saved in the app |

## Protocol references

| Project | Useful for |
| --- | --- |
| [damient/govee-toolkit](https://github.com/damient/govee-toolkit) | The most complete protocol documentation: Bluetooth, LAN and cloud, for many models. Start here for another light |
| [gavin-vbmedia/govee-ha-show](https://github.com/gavin-vbmedia/govee-ha-show) | `ptReal`, finger sketches on string lights, razer limits, and decoding Android Bluetooth logs |
| [AlgoClaw/Govee](https://github.com/AlgoClaw/Govee) | Decoded scene libraries of many models |
| [wez/govee2mqtt](https://github.com/wez/govee2mqtt) | Home Assistant bridge; LAN, Bluetooth packets and the cloud API |
| [homebridge-plugins/homebridge-govee](https://github.com/homebridge-plugins/homebridge-govee) | HomeKit bridge; replays app shortcuts through `ptReal` |

## Colour streaming (`razer`)

| Project | Notes for curtains |
| --- | --- |
| [LedFx](https://github.com/LedFx/LedFx) | Music effects. Its [Govee page](https://docs.ledfx.app/en/latest/devices/govee.html) gives the H70B1 one colour per string and advises against curtains |
| [OpenRGB](https://github.com/CalcProgrammer1/OpenRGB) | Clear source code for the frame format and the `status` query |

## How models differ

Govee lights share the 20-byte packet but not the picture format. Trying another model's bytes on the H70BC simply does nothing,
so check yours before you reuse any of this.

| Model | Grid | Upload packets | Picture type | Content | Shown by |
| --- | --- | --- | --- | --- | --- |
| **H70BC** | 20 × 20 | `A3`, 20 bytes | `53` | PNG | `33 05 0A 20 03` |
| H70B3 | 20 × 26 | `A4`, 20 bytes | `58 5F` | PNG | `33 05 0A FE` |
| H70B6 | 30 × 32 | `A6`, up to 505 bytes | `58 5E` | PNG | `33 05 0A 20 03` |
| H6022 (lamp) | 132 cells | `A3`, 20 bytes | `58 5A` | lists of cells per colour | `33 05 0A 20 03 5A` |
| H70C5 (string) | 300 bulbs | `A3`, 20 bytes | `03` | lists of bulbs per colour | `33 05 0A 20 03` |

The values for other models come from the projects above and were not tested here. The H70B1 is a likely candidate for the H70BC's format, because
the two share an FCC ID and the same kind of `razer` behaviour. That is a guess. If you own one, please try it.
