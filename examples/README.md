# Examples

Small Python programs for the H70BC. They need Python 3.8 or later and nothing else.

| Example | What it shows | Level |
| --- | --- | --- |
| [`check_connection.py`](#check_connectionpy) | Finding the curtain and reading its status | start here |
| [`light_one_led.py`](#light_one_ledpy) | The whole picture protocol in one short file | read this to learn the format |
| [`razer_test.py`](#razer_testpy) | Streaming one colour per string | |
| [`snowman.py`](#snowmanpy) | An animation drawn as text | easy to change |
| [`fireworks.py`](#fireworkspy) | An animation that is calculated | |
| [`pharmacy.py`](#pharmacypy) | A longer show made of scenes | |
| [`curtain_studio/`](curtain_studio/README.md) | A drawing and animation editor in your browser | no programming |
| [`h70bc.py`](#h70bcpy) | The module the animations share | build your own on this |

## Before you start

1. Turn on **LAN Control** for the curtain in the Govee Home app.
2. Connect your computer to the same network, and allow incoming UDP port 4002 in the firewall.
3. Download this repository and open a terminal in the `examples` folder.

`192.168.1.23` stands for your curtain's address everywhere below. `check_connection.py` tells you what it is. On Windows, use `python`
or `py`; on macOS and Linux it is usually `python3`.

To get back to normal lighting after any example, pick a scene or colour in the Govee app.

---

## `check_connection.py`

Finds Govee lights, prints their model, firmware and status, and asks whether they support the `razer` stream. It changes nothing unless
you add `--blink`.

```sh
python check_connection.py
```

```
[1] Scanning 239.255.255.250:4001 from 192.168.1.10 ...

    H70BC at 192.168.1.23
    firmware: wifi 2.00.31, ble 1.00.07
[2] Asking 192.168.1.23:4003 for its status ...
    {"onOff": 1, "brightness": 67, "color": {"r": 170, "g": 20, "b": 170}, "colorTemInKelvin": 0}
[3] Asking whether it knows razer mode (unofficial, read-only) ...
    yes; razer mode is currently off
```

| Option | Use |
| --- | --- |
| `--ip ADDRESS` | also ask this address directly, if multicast does not work on your network |
| `--iface ADDRESS` | use the network card with this address, if you have several or a VPN |
| `--blink` | switch the light off for two seconds and on again |

**No reply?** Check LAN Control and the firewall first. "Cannot listen on UDP 4002" means another program, such as SignalRGB, LedFx or
Home Assistant, is using the port.

Background: [LAN API](../docs/lan-api.md)

## `light_one_led.py`

Lights one LED and leaves the rest dark. The file contains every step from pixels to network message and imports nothing from this
repository, so it is the best place to see how the format works or to port it to another language.

```sh
python light_one_led.py 192.168.1.23                # top left, red
python light_one_led.py 192.168.1.23 19 0 00ff00    # x, y, colour: top right, green
```

`x` and `y` run from 0 to 19, starting at the top left. Without further options it sends exactly the packets from the
[worked example](../docs/pictures-and-animations.md#worked-example).

**Ideas:** light a second pixel, change the background colour, or set the first two bytes after the PNG (motion and speed) to let the pixel drift.

## `razer_test.py`

Shows how the live colour stream divides the curtain.

```sh
python razer_test.py 192.168.1.23
```

| Step | On an H70BC |
| --- | --- |
| A | the whole curtain is dim blue for 3 seconds |
| B | the rightmost string is red, the leftmost green |
| C | one white string moves from right to left |

`--count N` tries another number of segments (default 20), and `--delay SECONDS` changes the speed of step C. The script turns razer mode off
at the end, also after Ctrl+C.

It is useful for other Govee lights too, because it shows how many segments they have and in what order.

Background: [`razer`](../docs/lan-api.md#razer-live-colours-per-string)

---

## Animations

The animations stream pictures from your computer. They search for the curtain if you leave out the address, and repeat until you press
Ctrl+C. Add `--loops 1` to play once. The last picture stays on the curtain.

### `snowman.py`

![Snowman in falling snow](../docs/images/snowman.gif)

```sh
python snowman.py 192.168.1.23
```

The snowman is drawn as text in the source, one character per LED. `COLORS` says what each character means, and a dot is unlit. Change
the rows to draw your own figure. The snow is drawn first, so it falls behind him.

### `fireworks.py`

![Fireworks](../docs/images/fireworks.gif)

```sh
python fireworks.py 192.168.1.23
```

A rocket starts every 1.2 seconds. Each picture is calculated from its number alone, which makes the loop seamless. `random.seed` picks the
show, and `SPARKS`, `RISE` and `BURST` change its character.

### `pharmacy.py`

![French pharmacy cross](../docs/images/pharmacy.gif)

```sh
python pharmacy.py 192.168.1.23
```

The light show of a French pharmacy sign, 33 seconds long: outline, pulsing crosses, a spin around the vertical axis, stripes, scrolling text, and the cup
with the snake. Each scene is a small function. The list `SHOW` at the bottom sets their order and length, and `TEXT` holds the
scrolling word.

---

## `h70bc.py`

The module behind the animations. It is not a program to run. To make your own animation, write a function that draws picture number `n`:

```python
from h70bc import run

def draw(c, n):
    c.dot(n % 20, 10, "#ff8800")
    c.text(1, 1, "HI", "#00ff00")

if __name__ == "__main__":
    run(draw, frames=20, fps=10)
```

Every picture starts empty.

| Drawing | |
| --- | --- |
| `c.dot(x, y, color, brightness=1)` | light one LED; where dots overlap the brighter value wins |
| `c.set(x, y, color)` | replace one LED, also with a darker colour or `"off"` |
| `c.line(x1, y1, x2, y2, color)` | a straight line |
| `c.rect(x, y, width, height, color)` | a filled rectangle |
| `c.picture(x, y, rows, colors)` | text rows, as in the snowman |
| `c.text(x, y, text, color, size=1)` | capitals and digits, 7 LEDs high; returns the x position after the text |
| `c.hue(position)` | a rainbow colour; 0 to 1 is one round |

Colours are `"#ff8800"` or `(255, 136, 0)`. Anything outside the curtain is ignored.

To control the curtain from your own program:

```python
from h70bc import Canvas, Curtain

curtain = Curtain("192.168.1.23")               # or Curtain.find()
picture = Canvas()
picture.text(2, 6, "OK", "#00ff00")
curtain.show(picture, background="#000010")
curtain.send("brightness", {"value": 50})       # any LAN command
```

`show` also takes `motion` and `speed` to let the curtain move the picture by itself. This part is
[not fully tested](../docs/pictures-and-animations.md#layer-settings).

**Speed:** 10 pictures a second is the limit that was tested. If your pictures are so detailed that they need several datagrams, `play` slows
down by itself. See [Stream pictures](../docs/pictures-and-animations.md#stream-pictures).
