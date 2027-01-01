# Curtain Studio

A drawing and animation editor for the H70BC that runs in your browser. Python 3.8 or later, no other software.

![Curtain Studio with a red heart on the curtain](../../docs/images/curtain_studio.png)

## Start

Turn on **LAN Control** in the Govee Home app, then:

```sh
python curtain_studio.py 192.168.1.23
```

Use your curtain's address, or leave it out to search for it. The editor opens at `http://127.0.0.1:8070/`. Keep the terminal open while you use it,
and press Ctrl+C there to quit.

| Option | Use |
| --- | --- |
| `--port 8071` | if port 8070 is in use |
| `--no-browser` | do not open the browser |

## Use

| | |
| --- | --- |
| **Draw** | Draw, Erase, Fill and Pick colour (keys B, E, F, I). The right mouse button erases. Ctrl+Z and Ctrl+Y undo and redo |
| **Background** | the colour that unlit LEDs show |
| **Show picture on curtain** | send the current picture once; it stays when you quit |
| **Update the curtain while I draw** | send every change at once |
| **Pictures** | the strip below the curtain is your animation. Add, duplicate, reorder, and preview it |
| **Play animation** | stream it to the curtain, up to 10 pictures a second. Stops when you quit |
| **Let the curtain move it** | the curtain moves a single picture by itself; [not fully tested](../../docs/pictures-and-animations.md#layer-settings) |
| **Scrolling text** | makes the pictures for a running text, including umlauts |
| **Image or GIF** | crops to a square and reduces to 20 × 20. Animated GIFs need Chrome or Edge |
| **Designs** | save and open your work |

With the keyboard: select the curtain with Tab, move with the arrow keys, and draw with Space.

## Good to know

- **Designs** are saved as JSON in a `designs` folder next to the script: colours and settings, nothing else. The editor never runs code from a file.
- **Detailed pictures play more slowly**, because they need more packets. The editor tells you the real speed.
- **Only your computer** can open the editor. It listens on `127.0.0.1` and refuses requests from other websites.

## How it works

One file holds a small web server and the page. The browser sends the pixels of each picture to the server, which turns them into PNG files and
[packets](../../docs/packets.md) and sends them to the curtain over UDP. A browser cannot send UDP itself, which is why the script is needed. Playback
runs in the server, so it stays steady when the browser tab is in the background.
