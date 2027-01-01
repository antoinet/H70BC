#!/usr/bin/env python3
"""New Year fireworks on a Govee H70BC.

  python fireworks.py 192.168.1.23     leave out the address to search for the curtain
"""
import math
import random

from h70bc import run

fps, frames, background = 10, 120, "#000000"

random.seed(2027)  # another number gives another show
SPARKS = 14        # sparks per rocket
RISE, BURST = 9, 14  # pictures a rocket climbs, and its sparks glow

# One rocket every 12 pictures: start, x position, height of the burst, colour
rockets = [(start, random.randint(4, 15), random.randint(4, 9), random.random())
           for start in range(0, frames, 12)]


def draw(c, n):
    for start, x, top, hue in rockets:
        age = (n - start) % frames  # wraps around, so the loop has no visible seam
        if age < RISE:
            y = 19 - (19 - top) * age / RISE
            c.dot(x, y, "#ffd080")
            c.dot(x, y + 1, "#ff6000", 0.4)
        elif age < RISE + BURST:
            t = age - RISE
            fade = 1 - t / BURST
            reach = 7 * (1 - (1 - (t + 1) / BURST) ** 2)
            fall = 0.02 * t * t
            for i in range(SPARKS):
                angle = 2 * math.pi * i / SPARKS
                color = "#ffffff" if t == 0 else c.hue(hue + 0.08 * (i % 2))
                for part, light in ((1, 1), (0.55, 0.5)):  # outer ring, dimmer inner ring
                    c.dot(x + reach * part * math.cos(angle), top + reach * part * math.sin(angle) + fall,
                          color, round(fade * light, 1))


if __name__ == "__main__":
    run(draw, frames, fps, background, "New Year fireworks")
