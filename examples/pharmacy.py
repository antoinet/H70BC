#!/usr/bin/env python3
"""The light show of a French pharmacy cross on a Govee H70BC.

  python pharmacy.py 192.168.1.23     leave out the address to search for the curtain

The show is a list of scenes; see SHOW at the bottom.
Reorder, remove or repeat scenes there, or change the colours here.
"""
import math

from h70bc import run

fps, background = 10, "#000000"

BRIGHT, GREEN, DIM, IDLE = "#50ff70", "#00ff30", "#008018", "#001c06"
TEXT = "PHARMACIE"
MIDDLE = 9.5      # centre between the LEDs 9 and 10
ARM = 0.4         # width of the arms compared to their length

CORNERS = [(6, 0), (13, 0), (13, 6), (19, 6), (19, 13), (13, 13), (13, 19),
           (6, 19), (6, 13), (0, 13), (0, 6), (6, 6), (6, 0)]


def ring(x, y):
    """Size of the cross that has this LED on its outline: 0.5 in the middle, 9.5 outside."""
    u, v = abs(x - MIDDLE), abs(y - MIDDLE)
    return min(max(u, v / ARM), max(v, u / ARM))


INSIDE = [(x, y) for y in range(20) for x in range(20) if ring(x, y) <= 9.6]

OUTLINE = []
for (x1, y1), (x2, y2) in zip(CORNERS, CORNERS[1:]):
    for i in range(max(abs(x2 - x1), abs(y2 - y1))):
        OUTLINE.append((x1 + i * ((x2 > x1) - (x2 < x1)), y1 + i * ((y2 > y1) - (y2 < y1))))


def cross(c, color):
    for x, y in INSIDE:
        c.set(x, y, color)


def outline(c, color):
    for x, y in OUTLINE:
        c.set(x, y, color)


# ---- scenes: t runs from 0 to the scene's length

def trace(c, t):
    """Two lights run around the edge and leave the outline behind."""
    cross(c, IDLE)
    half = len(OUTLINE) // 2
    done = min(half, t * 2)
    for start in (0, half):
        for i in range(done):
            c.set(*OUTLINE[start + i], GREEN if done - i > 3 or done == half else "#ffffff")


def fill(c, t):
    """The cross fills up from the edge to the middle."""
    for x, y in INSIDE:
        c.set(x, y, GREEN if ring(x, y) > 8.6 - t else IDLE)


def empty(c, t):
    """And goes dark again from the middle outwards."""
    for x, y in INSIDE:
        c.set(x, y, GREEN if ring(x, y) > t else IDLE)


def pulse(c, t):
    """Crosses grow out of the middle, one after another."""
    for x, y in INSIDE:
        phase = (ring(x, y) - t * 0.8) % 4.8
        c.set(x, y, GREEN if phase > 3 else DIM if phase > 1.8 else IDLE)


def spin(c, t):
    """The whole cross turns around its upright axis; one turn takes 20 pictures."""
    width = math.cos(2 * math.pi * t / 20)
    for y in range(20):
        for x in range(20):
            side = x - MIDDLE
            if abs(side) > 1:  # the two middle columns stay, so the cross never vanishes
                side /= max(abs(width), 0.06)
            size = ring(MIDDLE + side, y)
            if size <= 9.6:
                edge_on = abs(width) < 0.15
                c.set(x, y, BRIGHT if size > 8.6 or edge_on else GREEN if width > 0 else DIM)


def stripes(c, t):
    """Diagonal stripes mirrored in the middle, so they fold into arrows."""
    for x, y in INSIDE:
        band = (abs(x - MIDDLE) + abs(y - MIDDLE) - t) % 6
        c.set(x, y, GREEN if band < 3 else IDLE)
    outline(c, GREEN)


def blinds(c, t):
    """Four blinds close and open again."""
    level = 5 - abs(t % 10 - 5)
    for x, y in INSIDE:
        c.set(x, y, GREEN if y % 5 < level else IDLE)


def scroll(c, t):
    """The word runs through the crossbar."""
    for x, y in INSIDE:
        if not 6 <= y <= 13:
            c.set(x, y, DIM if ring(x, y) > 8.6 else IDLE)
    c.text(20 - t, 7, TEXT, BRIGHT)


CUP = ["....................",
       "..........SS........",
       ".........SwSS.......",
       ".........SSSS.......",
       "...........SS.......",
       "....GGGGGGGSSGGG....",
       "....GggggggSSggG....",
       ".....GgggggggSS.....",
       "......GgggggGSS.....",
       ".......GGGGGGSS.....",
       ".........GGSSS......",
       ".......SSSSS........",
       "......SSSGG.........",
       "......SS.GG.........",
       "......SSSGG.........",
       ".......SSSSSS.......",
       ".........GGSSS......",
       ".........GG..S......",
       ".......GGGGGG.......",
       "......GGGGGGGG......"]


def cup(c, t):
    """The cup and the snake, the old sign of pharmacists. The snake shimmers."""
    for y, row in enumerate(CUP):
        if y > t * 2:  # appears from the top
            break
        for x, key in enumerate(row):
            if key == "S":
                c.set(x, y, "#ffffff" if (y - t) % 9 < 2 else "#b0ff40")
            elif key in "Gg":
                c.set(x, y, GREEN if key == "G" else "#004010")
            elif key == "w":
                c.set(x, y, "#ff0000")


def blink(c, t):
    """Slow blinking, once a second."""
    cross(c, GREEN if t % 10 < 5 else IDLE)
    outline(c, BRIGHT)


SCROLL_LENGTH = 20 + len(TEXT) * 6 + 2
SHOW = [(trace, 24), (fill, 12), (blink, 20), (empty, 11), (pulse, 36), (spin, 40),
        (stripes, 30), (blinds, 20), (scroll, SCROLL_LENGTH), (cup, 34), (spin, 20), (empty, 11)]

frames = sum(length for _, length in SHOW)


def draw(c, n):
    for scene, length in SHOW:
        if n < length:
            scene(c, n)
            return
        n -= length


if __name__ == "__main__":
    run(draw, frames, fps, background, "French pharmacy cross")
