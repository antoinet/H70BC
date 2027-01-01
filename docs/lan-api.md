# LAN API

Everything is JSON in UDP datagrams. There is no login, no encryption and, for most commands, no reply.

| UDP port | Who listens | Purpose |
| --- | --- | --- |
| 4001 | curtain, multicast group 239.255.255.250 | discovery requests |
| 4002 | your computer | **all** replies, whatever port you sent from |
| 4003 | curtain | commands |

Two consequences worth knowing:

- Only one program per computer can normally listen on 4002. SignalRGB, LedFx or Home Assistant may already hold it.
- Your firewall must allow incoming UDP 4002, or discovery finds nothing.

```mermaid
sequenceDiagram
    participant PC as Your computer
    participant C as Curtain
    PC->>C: scan (239.255.255.250:4001)
    C->>PC: scan reply with IP, model, firmware (:4002)
    PC->>C: devStatus (curtain IP:4003)
    C->>PC: devStatus reply (:4002)
    PC->>C: turn / brightness / colorwc / ptReal / razer (:4003)
    Note over PC,C: no reply to these
```

## Discovery

Send this to 239.255.255.250:4001. **Verified.**

```json
{"msg":{"cmd":"scan","data":{"account_topic":"reserve"}}}
```

Reply on port 4002 (address and ID are examples):

```json
{"msg":{"cmd":"scan","data":{
  "ip":"192.168.1.23","device":"1F:80:C5:32:32:36:72:4E","sku":"H70BC",
  "bleVersionHard":"3.01.01","bleVersionSoft":"1.00.07",
  "wifiVersionHard":"1.00.10","wifiVersionSoft":"2.00.31"}}}
```

The reply contains no port number. Commands always go to 4003. If multicast does not work on your
network, for example across Wi-Fi access points, use the curtain's IP address directly.

## Official commands

Send these to port 4003.

| Command | `data` | Notes | Status |
| --- | --- | --- | --- |
| `turn` | `{"value":1}` | 1 on, 0 off | Govee |
| `brightness` | `{"value":20}` | 1 to 100 percent | Govee |
| `colorwc` | `{"color":{"r":60,"g":0,"b":60},"colorTemInKelvin":0}` | one colour for the whole curtain | Verified |
| `colorwc` | `{"color":{"r":0,"g":0,"b":0},"colorTemInKelvin":4000}` | white by temperature, 2000 to 9000 K; `color` is ignored | Govee |
| `devStatus` | `{}` | the only one of these with a reply | Verified |

Each is wrapped the same way, for example `{"msg":{"cmd":"turn","data":{"value":1}}}`.

Reply to `devStatus`:

```json
{"msg":{"cmd":"devStatus","data":{
  "onOff":1,"brightness":67,"color":{"r":170,"g":20,"b":170},"colorTemInKelvin":0}}}
```

`colorwc` ends a running scene or picture and is a handy way to get back to a known state.

## `ptReal`: Bluetooth packets over the LAN

Unofficial. `ptReal` takes a list of [20-byte packets](packets.md), each in base64, and handles them as
if they had arrived over Bluetooth. **Verified.**

```json
{"msg":{"cmd":"ptReal","data":{"command":["MwEAAAAAAAAAAAAAAAAAAAAAADI="]}}}
```

That packet is `33 01 00 ... 32`, which switches the curtain off. `devStatus` then reports `onOff: 0`, which makes
it a good first test that `ptReal` gets through.

There is no reply, so the curtain does not tell you whether it understood a packet.

### How much fits in a message

| Observation | Status |
| --- | --- |
| Up to 12 packets in one datagram, repeated 10 times a second, plays smoothly | Verified |
| 21 packets split into datagrams of 12 and 9, 40 ms apart, arrive as one picture | Verified |
| A datagram over about 1 KB is dropped | Measured on the [H70B3](https://github.com/bluedragon-ctrl/Govee), not tested here |

A base64 packet takes 31 bytes including quotes and comma, so 12 packets make a datagram of about 420 bytes.

UDP gives no guarantee. If one packet of an upload is lost, that picture does not appear. Resending helps, but the curtain dims briefly with every upload
of a still picture, so do it rarely: once a second is visible as a flicker. In an animation, simply carry on with the next picture.

## `razer`: live colours per string

Unofficial. This is the stream used by Razer Chroma and DreamView. On the H70BC each colour fills **one
whole string**, 20 in all, so it suits waves and music but not pictures. **Verified.**

```json
{"msg":{"cmd":"razer","data":{"pt":"<base64>"}}}
```

`pt` holds a binary packet in this form:

```
BB  <length:2, big-endian>  <command>  <payload>  <XOR of all previous bytes>
```

The length counts the **payload only**, without the command byte.

| Command | Payload | Meaning |
| --- | --- | --- |
| `B1` | `01` or `00` | razer mode on or off |
| `B0` | `<blend> <count> <r g b> × count` | one frame; blend 0 gives hard edges, 1 blends neighbours |

| Packet | Bytes | base64 |
| --- | --- | --- |
| On | `BB 00 01 B1 01 0A` | `uwABsQEK` |
| Off | `BB 00 01 B1 00 0B` | `uwABsQAL` |
| Two segments, red and blue | `BB 00 08 B0 00 02 FF 00 00 00 00 FF 01` | `uwAIsAAC/wAAAAD/AQ==` |

Procedure:

1. Send the "on" packet and wait about 0.2 s.
2. Send frames of 20 colours. Segment 0 is the **rightmost** string seen from the front. Ten frames a second works.
3. Send the "off" packet when you are done.

Blending (`1`) and counts other than 20 were not tested on the H70BC.

### Asking whether razer is supported

`{"msg":{"cmd":"status","data":{}}}` is a harmless query. The H70BC answers on port 4002 with a `status` message whose `pt`
decodes to `BB 00 01 B2 <0 or 1> <XOR>`. The last data byte says whether razer mode is on. **Verified.** The
query comes from [OpenRGB](https://github.com/CalcProgrammer1/OpenRGB).
