#!/usr/bin/env python3
"""A snowman in falling snow on a Govee H70BC.

  python snowman.py 192.168.1.23     leave out the address to search for the curtain

The picture is drawn as text: each character is one LED, and a dot stays unlit.
"""
from h70bc import run

fps, frames, background = 4, 19, "#000014"

COLORS = {"W": "#ffffff", "K": "#302010", "R": "#ff0000", "O": "#ff7000", "S": "#a0c8ff"}

SNOWMAN = ["....................",
           "....................",
           ".......KKKKKK.......",
           ".......KKKKKK.......",
           ".......RRRRRR.......",
           ".....KKKKKKKKKK.....",
           ".......WWWWWW.......",
           "......WWWWWWWW......",
           "......WWKWWKWW......",
           "......WWWOOOOW......",
           "......WWWWWWWW......",
           ".......WWWWWW.......",
           ".....RRRRRRRRRR.....",
           ".....WWWWWWWRRW.....",
           "....WWWWWKWWRRWW....",
           "....WWWWWWWWRRWW....",
           "....WWWWWKWWWWWW....",
           "....WWWWWWWWWWWW....",
           ".....WWWWWWWWWW.....",
           "SSSSSSSSSSSSSSSSSSSS"]

FLAKES = [(1, 0), (17, 3), (3, 7), (18, 10), (1, 13),
          (16, 14), (4, 2), (15, 8), (0, 17), (19, 17)]


def draw(c, n):
    for x, y in FLAKES:
        c.set(x, (y + n) % 19, "#80a0ff")
    c.picture(0, 0, SNOWMAN, COLORS)  # drawn last, so snow falls behind him
    if n in (9, 10):  # blink
        c.set(8, 8, "#ffffff")
        c.set(11, 8, "#ffffff")


if __name__ == "__main__":
    run(draw, frames, fps, background, "Snowman in falling snow")
